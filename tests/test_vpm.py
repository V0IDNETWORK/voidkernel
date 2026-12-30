"""VPM refusal, effective policy and interrupted-transaction regressions; no package mutations."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'userland'))
import vpm


class PackagePlanTests(unittest.TestCase):
    def test_invalid_plan_has_no_side_effects(self):
        for source, action, packages in (
                ('unknown', 'install', ['vim']), ('arch', 'install', ['--root=/']),
                ('kali', 'remove', []), ('arch', 'update', ['vim']),
                ('ubuntu', 'delete', ['curl'])):
            with self.subTest(source=source, action=action, packages=packages):
                with patch.object(vpm, 'target_guard') as guard, patch.object(vpm, 'invoke') as invoke, \
                        patch.object(vpm, 'state_directory') as state:
                    with self.assertRaises(ValueError):
                        vpm.transaction(source, action, packages)
                    guard.assert_not_called()
                    invoke.assert_not_called()
                    state.assert_not_called()

    def test_apt_refresh_rejects_partial_mirror_failure(self):
        for source in ('ubuntu', 'kali'):
            command = vpm.execute_plan(source, 'update', [])
            self.assertEqual(command[-4:], ['apt-get', '-o', 'APT::Update::Error-Mode=any', 'update'])
            self.assertIn('void-'+source, command)
        self.assertEqual(vpm.execute_plan('arch', 'update', []), ['pacman', '-Syu'])


class SignaturePolicyTests(unittest.TestCase):
    def test_resolved_policy_is_checked_for_every_repository(self):
        outputs = ['core\nextra\n', 'PackageRequired\nPackageTrustedOnly\nDatabaseOptional\nDatabaseTrustedOnly\n', '',
                   'PackageRequired\nPackageTrustedOnly\nDatabaseRequired\nDatabaseTrustedOnly\n']
        with patch.object(vpm, 'invoke', side_effect=outputs) as invoke:
            self.assertEqual(set(vpm.signature_guard(Path('/fixture/pacman.conf'))), {'core', 'extra'})
        self.assertEqual(invoke.call_args_list[0].args[0],
                         ['pacman-conf', '--config', '/fixture/pacman.conf', '--repo-list'])
        self.assertEqual(invoke.call_args_list[3].args[0],
                         ['pacman-conf', '--config', '/fixture/pacman.conf', '--repo', 'extra', 'SigLevel'])

    def test_unsafe_or_unresolved_policy_is_rejected(self):
        for policy in ('PackageOptional PackageTrustedOnly', 'PackageNever PackageTrustedOnly',
                       'PackageRequired PackageTrustAll', 'Required TrustedOnly', ''):
            with self.subTest(policy=policy):
                with patch.object(vpm, 'invoke', side_effect=['untrusted\n', '', policy]):
                    with self.assertRaises(RuntimeError):
                        vpm.signature_guard()
        with patch.object(vpm, 'invoke', return_value=''):
            with self.assertRaises(RuntimeError):
                vpm.signature_guard()

    def test_database_policy_and_strict_mode(self):
        base = 'PackageRequired PackageTrustedOnly '
        with tempfile.TemporaryDirectory() as tmp, patch.object(vpm, 'STRICT_DATABASES', Path(tmp)/'strict'):
            for repo, policy in [('community', 'DatabaseOptional DatabaseTrustedOnly'),
                                 ('core', 'DatabaseNever DatabaseTrustedOnly'),
                                 ('extra', 'DatabaseRequired DatabaseTrustAll'), ('extra', '')]:
                with self.subTest(repo=repo, policy=policy), patch.object(vpm, 'invoke', side_effect=[repo, base+policy, '']):
                    with self.assertRaisesRegex(RuntimeError, 'database signature'):
                        vpm.signature_guard()
            vpm.STRICT_DATABASES.touch()
            with patch.object(vpm, 'invoke', side_effect=['core', base+'DatabaseOptional DatabaseTrustedOnly', '']):
                with self.assertRaisesRegex(RuntimeError, 'database signature'):
                    vpm.signature_guard()
            with patch.object(vpm, 'invoke', side_effect=['void-stable', base+'DatabaseRequired DatabaseTrustedOnly', '']):
                self.assertIn('void-stable', vpm.signature_guard())

    def test_real_pacman_conf_includes_and_repository_overrides(self):
        # An optional read-only command prefix lets WSL exercise the target parser via
        # its loader. Production VPM never reads this test-only environment variable.
        configured = os.environ.get('VPM_TEST_PACMAN_CONF_COMMAND')
        command = json.loads(configured) if configured else ([shutil.which('pacman-conf')] if shutil.which('pacman-conf') else [])
        if not command:
            self.skipTest('pacman-conf unavailable; provide VPM_TEST_PACMAN_CONF_COMMAND for parser fixtures')
        def query(argv, capture=False, timeout=20):
            result = subprocess.run([*command, *argv[1:]], text=True, capture_output=True, timeout=timeout, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            included = root/'repositories.conf'
            config = root/'pacman.conf'
            config.write_text('[options]\nArchitecture = auto\nSigLevel = Required DatabaseOptional\nInclude = '+str(included)+'\n')
            for policy in ('PackageOptional', 'PackageNever', 'PackageRequired PackageTrustAll'):
                with self.subTest(policy=policy):
                    included.write_text('[untrusted]\nSigLevel = '+policy+'\nServer = https://example.invalid/$repo/os/$arch\n')
                    with patch.object(vpm, 'invoke', side_effect=query):
                        with self.assertRaises(RuntimeError):
                            vpm.signature_guard(config)
            for policy in ('', 'DatabaseRequired', 'PackageRequired'):
                with self.subTest(safe_policy=policy):
                    override = 'SigLevel = '+policy+'\n' if policy else ''
                    included.write_text('[core]\n'+override+'Server = https://example.invalid/$repo/os/$arch\n')
                    with patch.object(vpm, 'invoke', side_effect=query):
                        self.assertIn('core', vpm.signature_guard(config))


class TransactionTests(unittest.TestCase):
    def test_lost_receipt_cannot_bypass_installed_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(vpm, 'invoke') as invoke, \
                patch.object(vpm, 'INSTALL_RECEIPT', Path(tmp)/'missing'), \
                patch.object(vpm, 'BOOT_ARGUMENTS', Path(tmp)/'cmdline'):
            vpm.BOOT_ARGUMENTS.write_text('root=UUID=1234 rw')
            for action in ('update', 'upgrade'):
                with self.assertRaisesRegex(RuntimeError, 'receipt'):
                    vpm.run_locked(Path(tmp), 'arch', action, [])
            invoke.assert_not_called()
            vpm.BOOT_ARGUMENTS.write_text('archisobasedir=void quiet')
            vpm.run_locked(Path(tmp), 'arch', 'update', [])
            invoke.assert_called_once_with(['pacman','-Syu'])

    def test_failed_installed_upgrade_blocks_followup(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(vpm, 'INSTALL_RECEIPT', Path(__file__)), \
                patch.object(vpm, 'update_snapshot', side_effect=lambda name: dict(snapshot=name)), \
                patch.object(vpm, 'invoke', side_effect=RuntimeError('mirror failed')), \
                contextlib.redirect_stderr(io.StringIO()):
            path = Path(tmp)
            with self.assertRaisesRegex(RuntimeError, 'pre-update-'):
                vpm.run_locked(path, 'arch', 'upgrade', [])
            record = json.loads(next(path.glob('*.json')).read_text())
            self.assertEqual(vpm.unresolved_transactions(path, 'arch'), [record['id']])
            self.assertEqual(vpm.unresolved_transactions(path, 'ubuntu'), [])
            self.assertEqual(record['rollback']['snapshot'], 'pre-update-'+record['id'])

    def test_timeout_records_unknown_outcome_and_blocks_retry(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            with patch.object(vpm, 'target_guard'), patch.object(vpm, 'container_guard'), \
                    patch.object(vpm, 'state_directory', return_value=state), \
                    patch.object(vpm, 'invoke', side_effect=subprocess.TimeoutExpired(['podman', 'exec'], 1)) as invoke:
                with self.assertRaisesRegex(RuntimeError, 'outcome unknown'):
                    vpm.transaction('ubuntu', 'install', ['curl'])
                records = list(state.glob('*.json'))
                self.assertEqual(len(records), 1)
                record = json.loads(records[0].read_text())
                self.assertEqual(record['state'], 'interrupted')
                self.assertEqual(record['outcome'], 'unknown')
                self.assertTrue(record['recovery_required'])
                self.assertEqual(records[0].stat().st_mode & 0o777, 0o600)
                self.assertEqual(invoke.call_count, 1)
                with self.assertRaisesRegex(RuntimeError, 'requires reconciliation'):
                    vpm.transaction('ubuntu', 'install', ['curl'])
                self.assertEqual(invoke.call_count, 1)

    def test_success_and_process_error_are_distinct(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            with patch.object(vpm, 'target_guard'), patch.object(vpm, 'container_guard'), \
                    patch.object(vpm, 'state_directory', return_value=state), \
                    patch.object(vpm, 'invoke', return_value=''), contextlib.redirect_stdout(io.StringIO()):
                vpm.transaction('kali', 'install', ['nmap'])
            record = json.loads(next(state.glob('*.json')).read_text())
            self.assertEqual(record['state'], 'committed')
            with patch.object(vpm, 'target_guard'), patch.object(vpm, 'container_guard'), \
                    patch.object(vpm, 'state_directory', return_value=state), \
                    patch.object(vpm, 'invoke', side_effect=RuntimeError('package command rejected')):
                with self.assertRaises(RuntimeError):
                    vpm.transaction('kali', 'remove', ['nmap'])
            states = {json.loads(path.read_text())['state'] for path in state.glob('*.json')}
            self.assertEqual(states, {'committed', 'failed'})

    def test_truncated_previous_journal_refuses_new_operation(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            (state/'broken.json').write_text('{}')
            with patch.object(vpm, 'target_guard'), patch.object(vpm, 'container_guard'), \
                    patch.object(vpm, 'state_directory', return_value=state), patch.object(vpm, 'invoke') as invoke:
                with self.assertRaisesRegex(RuntimeError, 'requires reconciliation'):
                    vpm.transaction('kali', 'install', ['nmap'])
                invoke.assert_not_called()


if __name__ == '__main__':
    unittest.main()
