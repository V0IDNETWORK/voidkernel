"""Version-one read service; inject a platform adapter without importing a UI or OS backend."""
import uuid
from . import API_VERSION
from .contracts import request, result, VoidError


class Dispatcher:
    OPERATIONS = {
        'system.snapshot': ('metrics', 'snapshot'),
        'network.inspect': ('interfaces', 'interfaces'),
        'hardware.inspect': ('hardware', 'hardware'),
    }

    def __init__(self, adapter):
        if type(getattr(adapter, 'api_version', None)) is not int or adapter.api_version != API_VERSION:
            raise ValueError('adapter API version is incompatible')
        self.adapter = adapter

    def dispatch(self, value):
        value = request(value)
        identity = value['request_id']; operation = value['operation']
        if value.get('parameters'):
            return self.failure(identity, 'invalid_parameters', 'This read operation accepts no parameters')
        if operation == 'system.capabilities':
            return result(identity, dict(platform_id=self.adapter.platform_id,
                capabilities=list(self.adapter.capabilities), api_version=API_VERSION))
        route = self.OPERATIONS.get(operation)
        if route is None:
            return self.failure(identity, 'unsupported_operation', 'Operation is unavailable in API version one')
        capability, method = route
        if capability not in self.adapter.capabilities:
            return self.failure(identity, 'unsupported_capability', 'Platform does not provide '+capability)
        try:
            return result(identity, getattr(self.adapter, method)())
        except (OSError, ValueError, KeyError) as error:
            return self.failure(identity, 'platform_unavailable', (str(error) or 'Platform data is unavailable')[:500])

    @staticmethod
    def failure(identity, code, description):
        return result(identity, error=VoidError('VOID-'+uuid.uuid4().hex, code,
            'ERROR', 'core.read_service', description))
