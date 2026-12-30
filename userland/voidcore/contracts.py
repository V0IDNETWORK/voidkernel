"""Versioned in-process envelopes; transport and platform dispatch are separate."""
from dataclasses import asdict, dataclass
from typing import Any
from . import API_VERSION

SEVERITIES = ('INFO', 'WARNING', 'ERROR', 'CRITICAL', 'FATAL')


def _text(value, field, limit):
    if (not isinstance(value, str) or not value.strip() or len(value) > limit
            or any(ord(character) < 32 or ord(character) == 127 for character in value)):
        raise ValueError(f'{field} required (1..{limit} printable characters)')
    return value


@dataclass(frozen=True)
class VoidError:
    id: str
    code: str
    severity: str
    component: str
    description: str
    recovery_status: str = 'not_attempted'

    def __post_init__(self):
        for field, limit in (('id', 80), ('code', 80), ('component', 80), ('recovery_status', 80)):
            _text(getattr(self, field), field, limit)
        if (not isinstance(self.description, str) or not self.description.strip()
                or len(self.description) > 2048):
            raise ValueError('description required (1..2048 characters)')
        if self.severity not in SEVERITIES:
            raise ValueError('invalid error severity')


def request(value: Any) -> dict:
    if (not isinstance(value, dict) or type(value.get('api_version')) is not int
            or value['api_version'] != API_VERSION):
        raise ValueError('unsupported API version; an integer major version is required')
    _text(value.get('request_id'), 'request_id', 80)
    _text(value.get('operation'), 'operation', 80)
    if not isinstance(value.get('parameters', {}), dict):
        raise ValueError('parameters must be an object')
    # Preserve additive fields and avoid returning the caller's top-level object.
    return {**value, 'parameters': dict(value.get('parameters', {}))}


def result(request_id: str, data=None, error: VoidError | None = None) -> dict:
    _text(request_id, 'request_id', 80)
    if error is not None and not isinstance(error, VoidError):
        raise ValueError('error must be a VoidError')
    if error is not None and data is not None:
        raise ValueError('a result cannot contain both data and an error')
    value = dict(api_version=API_VERSION, request_id=request_id, ok=error is None)
    value['error' if error else 'data'] = asdict(error) if error else data
    return value
