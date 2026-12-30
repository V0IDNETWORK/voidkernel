"""Headless Core boundaries, contracts, persistence, redaction and real timezone rules."""
import ast
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest
from zoneinfo import ZoneInfo, available_timezones
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'userland'))
from voidcore.contracts import request, result, VoidError
from voidcore.settings import DEFAULT, MAX_SETTINGS_BYTES, load, save, validate
from voidcore.events import EventLog, redact
from voidcore.service import Dispatcher
from voidcore.themes import THEMES
from vpm import checked_packages, execute_plan


class FakeAdapter:
    api_version = 1
    platform_id = 'test-platform'
    capabilities = ['metrics']
    def __init__(self): self.calls = 0
    def snapshot(self):
        self.calls += 1
        return {'measurement': 7, 'missing_sensor': None}


class CoreTests(unittest.TestCase):
    def test_request_validation(self):
        value = dict(api_version=1, request_id='a', operation='system.snapshot', future_optional=True)
        validated = request(value)
        self.assertEqual(validated['parameters'], {})
        self.assertTrue(validated['future_optional'])
        self.assertIsNot(validated, value)
        for version in (None, True, False, 1.0, '1', 0, 2):
            with self.subTest(version=version), self.assertRaises(ValueError):
                request({**value, 'api_version': version})
        for field in ('request_id', 'operation'):
            for invalid in (None, '', '   ', 'a\nline', '\x00', 'x'*81):
                with self.subTest(field=field, invalid=invalid), self.assertRaises(ValueError):
                    request({**value, field: invalid})
        for invalid in (None, [], 'text', 1):
            with self.assertRaises(ValueError): request({**value, 'parameters': invalid})
        for invalid in (None, [], {}):
            with self.assertRaises(ValueError): request(invalid)

    def test_results_and_errors(self):
        self.assertEqual(result('a', {'value': 1})['data'], {'value': 1})
        error = VoidError('VOID-E-1', 'unsupported', 'ERROR', 'power', 'Unavailable')
        response = result('a', error=error)
        self.assertFalse(response['ok'])
        self.assertEqual(response['error']['recovery_status'], 'not_attempted')
        multiline = VoidError('id', 'code', 'ERROR', 'component', 'Failure\nRelated context')
        self.assertIn('\n', result('a', error=multiline)['error']['description'])
        with self.assertRaises(ValueError): VoidError('id', 'code', 'TRACE', 'component', 'Description')
        with self.assertRaises(ValueError): result('a', error={'code': 'untyped'})
        with self.assertRaises(ValueError): result('', {})
        with self.assertRaises(ValueError): result('a', data={}, error=error)

    def test_dispatcher_capabilities_and_no_side_effects(self):
        adapter = FakeAdapter(); service = Dispatcher(adapter)
        def call(operation, **fields):
            return service.dispatch(dict(api_version=1, request_id='probe', operation=operation, **fields))
        metadata = call('system.capabilities')['data']
        self.assertEqual(metadata['platform_id'], adapter.platform_id)
        self.assertEqual(metadata['api_version'], 1)
        self.assertEqual(call('system.snapshot')['data']['measurement'], 7)
        for operation, code in (('network.inspect', 'unsupported_capability'), ('package.install', 'unsupported_operation')):
            response = call(operation)
            self.assertFalse(response['ok']); self.assertEqual(response['error']['code'], code)
        self.assertEqual(call('system.snapshot', parameters={'unexpected': True})['error']['code'], 'invalid_parameters')
        with self.assertRaises(ValueError):
            service.dispatch(dict(api_version=True, request_id='probe', operation='system.snapshot'))
        self.assertEqual(adapter.calls, 1)

    def test_dispatcher_incompatible_adapter_and_failure(self):
        for version in (None, True, 1.0, '1', 2):
            adapter = FakeAdapter(); adapter.api_version = version
            with self.subTest(version=version), self.assertRaises(ValueError): Dispatcher(adapter)
        class DeniedAdapter(FakeAdapter):
            def snapshot(self): raise PermissionError('diagnostics permission denied')
        response = Dispatcher(DeniedAdapter()).dispatch(dict(api_version=1, request_id='denied', operation='system.snapshot'))
        self.assertFalse(response['ok'])
        self.assertEqual(response['error']['code'], 'platform_unavailable')

    def test_core_import_direction_ast(self):
        forbidden = {'platforms', 'desktop', 'pyside6', 'pyside2', 'pyqt6', 'pyqt5', 'kde', 'dbus', 'gi'}
        for file in (ROOT/'userland/voidcore').glob('*.py'):
            tree = ast.parse(file.read_text(encoding='utf-8'), filename=str(file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import): modules = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0: modules = [node.module or '']
                else: continue
                for module in modules:
                    self.assertNotIn(module.split('.')[0].lower(), forbidden, (str(file), node.lineno, module))

    def test_core_imports_without_ui_or_platform(self):
        program = textwrap.dedent('''
            import importlib.abc
            import pathlib
            import sys
            forbidden = {'platforms', 'desktop', 'pyside6', 'pyside2', 'pyqt6', 'pyqt5', 'kde', 'dbus', 'gi'}
            class BlockPlatform(importlib.abc.MetaPathFinder):
                def find_spec(self, fullname, path=None, target=None):
                    if fullname.split('.')[0].lower() in forbidden:
                        raise ImportError('Core crossed the UI/platform boundary: '+fullname)
            sys.meta_path.insert(0, BlockPlatform())
            sys.path.insert(0, sys.argv[1])
            for path in sorted((pathlib.Path(sys.argv[1])/'voidcore').glob('*.py')):
                __import__('voidcore' if path.stem == '__init__' else 'voidcore.'+path.stem)
            assert not any(name.split('.')[0].lower() in forbidden for name in sys.modules)
            print('HEADLESS_CORE_IMPORT_OK')
        ''')
        environment = {key: value for key, value in os.environ.items() if key not in ('DISPLAY', 'WAYLAND_DISPLAY', 'DBUS_SESSION_BUS_ADDRESS')}
        completed = subprocess.run([sys.executable, '-I', '-B', '-c', program, str(ROOT/'userland')],
                                   capture_output=True, text=True, env=environment, timeout=15, check=False)
        self.assertEqual(completed.returncode, 0, completed.stdout+completed.stderr)
        self.assertIn('HEADLESS_CORE_IMPORT_OK', completed.stdout)

    def test_settings_roundtrip_and_invalid_save(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'settings.json'
            initial = load(path); initial['timezone'] = 'Europe/Paris'
            self.assertEqual(load(path), DEFAULT)
            save(path, initial); original = path.read_bytes()
            self.assertEqual(load(path), initial)
            self.assertEqual(list(path.parent.glob('.void-settings-*')), [])
            if os.name == 'posix': self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            for values in ({'timezone': '../../etc/passwd'}, {'timezone': 'Not/AZone'}, {'timezone': ''},
                           {'schema_version': True}, {'schema_version': 1.0}, {'hour24': 1}, {'profile': []}, {'theme': []}):
                with self.subTest(values=values), self.assertRaises(ValueError): save(path, {**DEFAULT, **values})
                self.assertEqual(path.read_bytes(), original)

    def test_settings_preserve_invalid_files_and_io_failures(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'settings.json'
            invalid = (b'{broken', b'\xff', json.dumps({**DEFAULT, 'schema_version': 2}).encode(),
                       json.dumps({**DEFAULT, 'timezone': 'Not/AZone'}).encode(), b' '*(MAX_SETTINGS_BYTES+1))
            for content in invalid:
                path.write_bytes(content)
                with self.subTest(size=len(content)), self.assertRaises(ValueError): load(path)
                self.assertEqual(path.read_bytes(), content)
            with self.assertRaises(OSError): load(Path(temporary))
            self.assertEqual(validate({**DEFAULT, 'future_optional': 'ignored'}), DEFAULT)

    def test_credentials_redacted_in_events(self):
        secrets = ['bearer-credential', 'dXNlcjpwYXNzd29yZA==', 'private cookie value', 'quoted password',
                   'single quoted secret', 'nested-token', 'PRIVATE-MATERIAL', 'uri-password', 'standalone-value']
        event = dict(headers='Authorization: Bearer bearer-credential\nProxy-Authorization: Basic dXNlcjpwYXNzd29yZA==\nCookie: sid=private cookie value\nPublic: keep',
            message='password="quoted password"; secret=\'single quoted secret\'', nested=({'access_token': 'nested-token'},),
            pem='-----BEGIN '+'PRIVATE KEY-----\nPRIVATE-MATERIAL\n-----END '+'PRIVATE KEY-----',
            uri='https://user:uri-password@example.invalid/path', credential='Bearer standalone-value')
        cleaned = redact(event)
        for secret in secrets: self.assertNotIn(secret, json.dumps(cleaned))
        self.assertIn('Public: keep', cleaned['headers'])
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'events.jsonl'
            EventLog(path).write('VOID-E-1', 'core', 'ERROR', 'token=private', details=event)
            saved = path.read_text(encoding='utf-8')
            for secret in [*secrets, 'token=private']: self.assertNotIn(secret, saved)
            self.assertEqual(json.loads(saved)['severity'], 'ERROR')
            if os.name == 'posix': self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    @unittest.skipUnless(hasattr(os, 'O_NOFOLLOW') and hasattr(os, 'symlink'), 'requires no-follow support')
    def test_event_log_refuses_symlink(self):
        with tempfile.TemporaryDirectory() as temporary:
            private = Path(temporary)/'private.txt'; private.write_text('preserve', encoding='utf-8')
            log = Path(temporary)/'events.jsonl'; log.symlink_to(private)
            with self.assertRaises(OSError): EventLog(log).write('VOID-E-1', 'core', 'ERROR', 'No symlink writes')
            self.assertEqual(private.read_text(), 'preserve')

    def test_ten_accessible_theme_palettes(self):
        self.assertEqual(len(THEMES), 10)
        def luminance(color):
            values = [int(color[index:index+2], 16)/255 for index in (1, 3, 5)]
            values = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in values]
            return .2126*values[0]+.7152*values[1]+.0722*values[2]
        for theme in THEMES:
            background = luminance(theme['surface'])
            for key in ('text', 'muted', 'accent'):
                foreground = luminance(theme[key]); ratio = (max(background, foreground)+.05)/(min(background, foreground)+.05)
                self.assertGreaterEqual(ratio, 4.5, (theme['name'], key, ratio))

    def test_iana_database_and_dst(self):
        zones = available_timezones(); self.assertGreater(len(zones), 400)
        for name in zones:
            self.assertIsNotNone(datetime(2026, 12, 30, tzinfo=timezone.utc).astimezone(ZoneInfo(name)).utcoffset())
        paris = ZoneInfo('Europe/Paris'); tehran = ZoneInfo('Asia/Tehran')
        self.assertNotEqual(datetime(2026, 1, 1, tzinfo=paris).utcoffset(), datetime(2026, 7, 1, tzinfo=paris).utcoffset())
        self.assertEqual(datetime(2026, 1, 1, tzinfo=tehran).utcoffset(), datetime(2026, 7, 1, tzinfo=tehran).utcoffset())

    def test_package_domains_and_argv(self):
        for invalid in ('--root=/', ';rm', '../../bad', 'a b', ''):
            with self.assertRaises(ValueError): checked_packages([invalid])
        self.assertEqual(execute_plan('arch', 'update', []), ['pacman', '-Syu'])
        ubuntu = execute_plan('ubuntu', 'install', ['curl']); kali = execute_plan('kali', 'install', ['nmap'])
        self.assertIn('void-ubuntu', ubuntu); self.assertIn('void-kali', kali)
        self.assertNotIn('pacman', ubuntu)


if __name__ == '__main__': unittest.main()
