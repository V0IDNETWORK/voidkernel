"""Validated local preferences. Unknown schemas are preserved for future migration."""
import json
import os
from pathlib import Path
import tempfile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from .themes import THEMES, PROFILES

DEFAULT = dict(schema_version=1, theme='VOID BLACK', profile='Balanced', timezone='UTC', hour24=True)
MAX_SETTINGS_BYTES = 65536


def load(path):
    try:
        with Path(path).open('r', encoding='utf-8') as stream:
            content = stream.read(MAX_SETTINGS_BYTES + 1)
    except FileNotFoundError:
        return DEFAULT.copy()
    except UnicodeError as error:
        raise ValueError('settings must contain UTF-8 JSON; original file preserved') from error
    if len(content.encode('utf-8')) > MAX_SETTINGS_BYTES:
        raise ValueError('settings file is too large; original file preserved')
    try:
        data = json.loads(content)
    except ValueError as error:
        raise ValueError('invalid settings JSON; original file preserved') from error
    return validate(data)


def validate(data):
    if (not isinstance(data, dict) or type(data.get('schema_version')) is not int
            or data['schema_version'] != 1):
        raise ValueError('unsupported settings schema; migration required; original file preserved')
    if not isinstance(data.get('theme'), str) or data['theme'] not in {theme['name'] for theme in THEMES}:
        raise ValueError('unknown theme')
    profile = data.get('profile')
    if not isinstance(profile, str) or profile not in PROFILES:
        raise ValueError('unknown performance profile')
    zone = data.get('timezone')
    if (not isinstance(zone, str) or not 1 <= len(zone) <= 100 or '..' in zone
            or zone.startswith('/') or '\x00' in zone):
        raise ValueError('invalid timezone identifier')
    try:
        ZoneInfo(zone)
    except (ValueError, ZoneInfoNotFoundError) as error:
        raise ValueError('unknown IANA timezone or timezone database unavailable') from error
    if type(data.get('hour24')) is not bool:
        raise ValueError('hour24 must be boolean')
    return {key: data[key] for key in DEFAULT}


def save(path, data):
    data = validate(data)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor, temporary = tempfile.mkstemp(prefix='.void-settings-', dir=target.parent)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
            json.dump(data, stream, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
        if hasattr(os, 'O_DIRECTORY'):
            directory = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
    finally:
        if Path(temporary).exists():
            Path(temporary).unlink()
