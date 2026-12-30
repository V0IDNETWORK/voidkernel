"""Local structured logging with bounded retention and defensive credential redaction.

Redaction is a fallback, not permission to collect arbitrary private files or secrets.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re

_SENSITIVE = re.compile(r'(?i)(password|passwd|secret|token|authorization|cookie|private.?key|api.?key)')
_HEADERS = re.compile(r'(?im)\b((?:proxy-)?authorization|(?:set-)?cookie)\s*:\s*[^\r\n]*')
_ASSIGNMENTS = re.compile(
    r'''(?ix)\b(password|passwd|secret|(?:access[_-]?|refresh[_-]?)?token|api[_-]?key|authorization|cookie)\s*[:=]\s*
    (?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\r\n,;]+)''')
_AUTH_SCHEME = re.compile(r'(?i)\b(Bearer|Basic)\s+[A-Za-z0-9+/_=.\-]+')
_PRIVATE_KEY = re.compile(r'(?is)-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----.*?(?:-----END (?:[A-Z0-9]+ )*PRIVATE KEY-----|\Z)')
_URL_CREDENTIALS = re.compile(r'(?i)([a-z][a-z0-9+.\-]*://)[^\s/@:]+:[^\s/@]+@')


def redact(value):
    if isinstance(value, dict):
        return {str(key): '[REDACTED]' if _SENSITIVE.search(str(key)) else redact(item)
                for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(item) for item in value]
    if isinstance(value, str):
        value = _PRIVATE_KEY.sub('[REDACTED PRIVATE KEY]', value)
        value = _URL_CREDENTIALS.sub(r'\1[REDACTED]@', value)
        value = _HEADERS.sub(r'\1: [REDACTED]', value)
        value = _ASSIGNMENTS.sub(r'\1=[REDACTED]', value)
        value = _AUTH_SCHEME.sub(r'\1 [REDACTED]', value)
        return value[:2048]
    return value


class EventLog:
    def __init__(self, path):
        self.path = Path(path)

    def write(self, event_id, component, severity, description, **details):
        if severity not in ('INFO', 'WARNING', 'ERROR', 'CRITICAL', 'FATAL'):
            raise ValueError('invalid severity')
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.path.exists() and self.path.stat().st_size > 1024 * 1024:
            self.path.replace(self.path.with_suffix('.previous.jsonl'))
        event = redact(dict(timestamp=datetime.now(timezone.utc).isoformat(), id=event_id,
            component=component, severity=severity, description=description, **details))
        descriptor = os.open(self.path, os.O_APPEND | os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(descriptor, 'a', encoding='utf-8') as stream:
            stream.write(json.dumps(event, ensure_ascii=True) + '\n')
        return event
