"""Center contracts; fixture processes are not package installation acceptance."""
import importlib.util
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PROJECT/'userland/void_apps'), str(PROJECT/'distro')]
import center_backend as backend
import build_space
import build_iso
import void_app_launchers


class CenterBackendTests(unittest.TestCase):
    def test_catalog_merges_priority_installed_and_local_packages(self):
        result = backend.parse_catalog('core alpha 2\nextra alpha 3\nextra beta 4\n', 'alpha 1\nlocal 9\n')
        self.assertEqual([entry['name'] for entry in result], ['alpha', 'beta', 'local'])
        self.assertEqual(result[0], dict(name='alpha', repository='core', version='2', installed='1'))
        self.assertIsNone(result[2]['repository'])
        self.assertIsNone(result[2]['version'])

    def test_invalid_changes_do_not_authenticate_or_execute(self):
        for action, names in [('install', ['--root']), ('remove', ['systemd']), ('upgrade', ['alpha']),
                              ('collection-remove', ['system.base']), ('run', ['anything']),
                              ('collection-install', ['nonexistent'])]:
            with self.subTest(action=action, names=names), patch.object(backend.subprocess, 'run') as run:
                with self.assertRaises(ValueError):
                    backend.helper_command(action, names)
                run.assert_not_called()

    def test_changes_use_installed_isolated_helper_not_checkout_or_shell(self):
        command = backend.helper_command('install', ['tree'])
        self.assertEqual(command, ['/usr/bin/pkexec', '--disable-internal-agent', '/usr/bin/python3',
                                  '-I', '-B', backend.HELPER, 'apply', 'install', 'tree'])
        with patch.object(backend.vpm, 'transaction') as transaction:
            with self.assertRaisesRegex(RuntimeError, 'installed root-owned'):
                backend.apply_change('install', ['tree'])
            transaction.assert_not_called()

    def test_queries_are_read_only_fixed_argv_and_errors_are_not_success(self):
        with patch.object(backend.subprocess, 'run') as run:
            run.return_value = subprocess.CompletedProcess([], 0, 'output', '')
            self.assertEqual(backend.query(['-Q']), 'output')
            self.assertEqual(run.call_args.args[0], ['/usr/bin/pacman', '-Q'])
            self.assertNotIn('shell', run.call_args.kwargs)
            run.return_value = subprocess.CompletedProcess([], 1, '', 'database corrupt')
            with self.assertRaisesRegex(RuntimeError, 'database corrupt'):
                backend.query(['-Qu'], empty_ok=True)
            run.return_value = subprocess.CompletedProcess([], 1, '', '')
            self.assertEqual(backend.query(['-Qu'], empty_ok=True), '')

    def test_prompt_requires_exact_known_final_question(self):
        self.assertTrue(backend.pending_confirmation('Packages...\n:: Proceed with installation? [Y/n] '))
        for value in ('[Y/n]', 'Proceed?', 'Proceed with installation? [Y/n]\nInstalling...', ''):
            self.assertFalse(backend.pending_confirmation(value))

    def test_privileged_dispatch_reuses_transaction_and_ownership_engine(self):
        with patch.object(backend, 'HELPER', str(Path(backend.__file__).resolve())), \
             patch.object(backend.vpm, 'target_guard') as guard, \
             patch.object(backend.os, 'geteuid', return_value=0, create=True), \
             patch.object(backend.vpm, 'transaction') as transaction, \
             patch.object(backend.vpk, 'collection_change', return_value={'status': 'idle'}) as collection:
            backend.apply_change('remove', ['tree'])
            transaction.assert_called_once_with('arch', 'remove-exact', ['tree'], executor=backend.native_transaction)
            backend.apply_change('collection-install', ['network.diagnostics'])
            self.assertEqual(collection.call_args.args[1:], ('collections', 'install', ['network.diagnostics']))
            self.assertEqual(guard.call_count, 2)

    def test_collection_cancel_restores_ownership_and_journal_allows_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory)
            with patch.object(backend.vpk, 'STATE', state/'vpk'), \
                 patch.object(backend.vpm, 'locked_source', return_value=contextlib.nullcontext(state)), \
                 patch.object(backend.vpk, 'inventory', return_value={'coreutils'}), \
                 patch.object(backend.vpm, 'run_locked', side_effect=backend.vpm.TransactionCancelled('declined')):
                with self.assertRaises(backend.vpm.TransactionCancelled):
                    backend.vpk.collection_change(backend.vpk.catalog(), 'collections', 'install', ['security.integrity'])
                recovered = backend.vpk.read_state(state/'vpk/collections.json')
                self.assertEqual(recovered['status'], 'idle')
                self.assertEqual(recovered['collections'], {})
                self.assertNotIn('pending', recovered)
            with patch.object(backend.vpm, 'INSTALL_RECEIPT', state/'not-installed'):
                def decline(arguments):
                    raise backend.vpm.TransactionCancelled('declined')
                with self.assertRaises(backend.vpm.TransactionCancelled):
                    backend.vpm.run_locked(state, 'arch', 'install', ['tree'], executor=decline)
                self.assertEqual(backend.vpm.unresolved_transactions(state, 'arch'), [])

    def test_uncertain_package_outcome_blocks_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory)
            def uncertain(arguments):
                raise backend.vpm.TransactionUncertain('unexpected prompt after approval')
            with self.assertRaisesRegex(RuntimeError, 'outcome unknown'):
                backend.vpm.run_locked(state, 'arch', 'install', ['tree'], executor=uncertain)
            self.assertEqual(len(backend.vpm.unresolved_transactions(state, 'arch')), 1)
            record = json.loads(next(state.glob('*.json')).read_text())
            self.assertEqual(record['state'], 'interrupted')
            self.assertTrue(record['recovery_required'])

    @unittest.skipUnless(os.name == 'posix', 'Linux transaction process supervision')
    def test_native_supervisor_accepts_explicit_preparation_and_final_cancellation(self):
        for prompt in ('Enter a number (default=1): ', ':: Proceed with installation? [Y/n] '):
            reader, writer = os.pipe()
            with os.fdopen(reader, 'rb') as response, os.fdopen(writer, 'wb') as answer:
                answer.write(b'n\n')
                answer.flush()
                command = ['/usr/bin/python3', '-c', 'import sys; print('+repr(prompt)+',end="",flush=True); sys.stdin.readline()']
                with self.assertRaises(backend.vpm.TransactionCancelled):
                    backend.native_transaction(command, response, io.BytesIO(), timeout=5)

    @unittest.skipUnless(os.name == 'posix', 'Linux transaction process supervision')
    def test_native_supervisor_handles_fragmented_removal_prompt_and_approval(self):
        reader, writer = os.pipe()
        with os.fdopen(reader, 'rb') as response, os.fdopen(writer, 'wb') as answer:
            answer.write(bytes([121, 10]))
            answer.flush()
            script = ('import sys,time; print(":: ",end="",flush=True); time.sleep(0.6); '
                      'print("Do you want to remove these packages? [Y/n] ",end="",flush=True); '
                      'sys.exit(0 if sys.stdin.readline().strip()=="y" else 9)')
            backend.native_transaction(['/usr/bin/python3', '-c', script], response, io.BytesIO(), timeout=5)

    def approved_fixture(self, script):
        reader, writer = os.pipe()
        with os.fdopen(reader, 'rb') as response, os.fdopen(writer, 'wb') as answer:
            answer.write(bytes([121, 10]))
            answer.flush()
            backend.native_transaction(['/usr/bin/python3', '-c', script], response, io.BytesIO(), timeout=5)

    @unittest.skipUnless(os.name == 'posix', 'Linux transaction process supervision')
    def test_approved_progress_heading_does_not_interrupt_writes(self):
        self.approved_fixture('import sys,time; print(":: Proceed with installation? [Y/n] ",end="",flush=True); '
                              'sys.stdin.readline(); print("Updating cache:",end="",flush=True); time.sleep(1)')

    @unittest.skipUnless(os.name == 'posix', 'Linux transaction process supervision')
    def test_supported_question_prefix_can_arrive_slowly(self):
        self.approved_fixture('import sys,time; print(":: Proceed with installation?",end="",flush=True); '
                              'time.sleep(1); print(" [Y/n] ",end="",flush=True); sys.stdin.readline()')

    def test_privileged_dispatch_cannot_skip_target_or_authorization(self):
        with patch.object(backend, 'HELPER', str(Path(backend.__file__).resolve())), \
             patch.object(backend.vpm, 'target_guard', side_effect=RuntimeError('not VOID')), \
             patch.object(backend.vpm, 'transaction') as transaction:
            with self.assertRaisesRegex(RuntimeError, 'not VOID'):
                backend.apply_change('install', ['tree'])
            transaction.assert_not_called()
        with patch.object(backend, 'HELPER', str(Path(backend.__file__).resolve())), \
             patch.object(backend.vpm, 'target_guard'), \
             patch.object(backend.os, 'geteuid', return_value=1000, create=True), \
             patch.object(backend.vpm, 'transaction') as transaction:
            with self.assertRaisesRegex(RuntimeError, 'authentication'):
                backend.apply_change('install', ['tree'])
            transaction.assert_not_called()

    def test_staging_includes_actual_center_and_backend(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for title, module, icon in void_app_launchers.APPS.values():
                self.assertTrue((PROJECT/'userland'/module).is_file(), module)
                destination = root/'usr/share/void'/module
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes((PROJECT/'userland'/module).read_bytes())
            void_app_launchers.stage_apps(root, PROJECT)
            self.assertIn('void_apps/center.py', (root/'usr/bin/void-center').read_text())
            self.assertTrue((PROJECT/'userland/void_apps/center_backend.py').is_file())


class CapacityTests(unittest.TestCase):
    @unittest.skipUnless(hasattr(os, 'fchmod'), 'Linux image export filesystem semantics')
    def test_completed_export_does_not_replace_previous_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            source, destination = base/'new', base/'old'
            source.write_bytes(b'candidate')
            destination.write_bytes(b'preserved artifact')
            with self.assertRaises(FileExistsError):
                build_iso.export_completed(source, destination)
            self.assertEqual(destination.read_bytes(), b'preserved artifact')
            self.assertFalse(list(base.glob('.*.tmp')))
            digest = build_iso.export_completed(source, base/'fresh')
            self.assertEqual(digest, build_iso.sha256(source))
            self.assertEqual((base/'fresh').read_bytes(), b'candidate')

    def test_build_entry_refuses_unverified_capacity_before_staging(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = base/'root'
            (root/'etc').mkdir(parents=True)
            (root/'etc/void-release').write_text('VOID test target')
            output = PROJECT/'build/capacity-unit-candidate'
            for failure in (dict(passed=False, blockers=['insufficient space']), ValueError('mounted subtree')):
                with patch.object(sys, 'argv', ['build_iso.py', '--edition', 'both', '--work-dir', str(base/'work'),
                                               '--output-dir', str(output)]), \
                     patch.object(build_iso, 'ROOT', root), \
                     patch.object(build_iso.os, 'geteuid', return_value=0, create=True), \
                     patch.object(build_iso, 'build') as build, \
                     patch.object(build_space, 'plan') as plan, \
                     contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    if isinstance(failure, Exception):
                        plan.side_effect = failure
                    else:
                        plan.return_value = failure
                    with self.assertRaises(SystemExit) as error:
                        build_iso.main()
                    self.assertEqual(error.exception.code, 2)
                    build.assert_not_called()
                    self.assertFalse((base/'work').exists())

    def test_budget_preserves_old_outputs_and_counts_both_editions(self):
        single = build_space.reservations(1000000, 1000)
        dual = build_space.reservations(1000000, 1000, 2, 20*build_space.GIB)
        self.assertEqual(dual['output'], 2*single['output'])
        self.assertEqual(dual['work'], single['work']+20*build_space.GIB)
        for bad in (-1, True, 1.2):
            with self.assertRaises(ValueError):
                build_space.reservations(bad, 0)

    def test_tree_does_not_follow_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'payload').write_bytes(b'12345')
            try:
                (root/'loop').symlink_to(root, target_is_directory=True)
            except OSError:
                self.skipTest('symlink creation unavailable')
            self.assertEqual(build_space.tree_bytes(root), 5)

    def test_mounted_source_directory_is_refused_not_undercounted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'mounted').mkdir()
            (root/'mounted/payload').write_bytes(b'12345')
            original = Path.stat
            def metadata(path, *args, **kwargs):
                result = original(path, *args, **kwargs)
                if path == root/'mounted':
                    return type('Mount', (), {'st_dev': result.st_dev+1})()
                return result
            with patch.object(Path, 'stat', metadata):
                with self.assertRaisesRegex(ValueError, 'mounted subtree'):
                    build_space.tree_bytes(root)

    def test_shared_filesystem_and_wsl_backing_are_not_double_counted_as_free_space(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'boot').mkdir()
            for name in ('vmlinuz-linux-lts', 'void-live-initramfs.img'):
                (root/'boot'/name).write_bytes(b'boot')
            with patch.object(Path, 'read_text', return_value='microsoft-standard-WSL2'), \
                 patch.object(build_space, 'is_windows_volume', return_value=True), \
                 patch.object(build_space.shutil, 'disk_usage', return_value=type('Usage', (), {'free': 1})()):
                result = build_space.plan(root, root/'stage', root/'out', 2, root)
                self.assertFalse(result['passed'])
                self.assertEqual(len(result['checks']), 2)
                self.assertEqual(result['checks'][0]['required_bytes'],
                                 result['budgets']['work']+result['budgets']['output']+2*build_space.GIB)
                missing = build_space.plan(root, root/'stage', root/'out')
                self.assertIn('WSL virtual capacity', missing['blockers'][0])

    def test_wsl_virtual_backing_is_rejected_even_with_ample_logical_space(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'boot').mkdir()
            for name in ('vmlinuz-linux-lts', 'void-live-initramfs.img'):
                (root/'boot'/name).write_bytes(b'boot')
            with patch.object(Path, 'read_text', return_value='microsoft'), \
                 patch.object(build_space, 'is_windows_volume', return_value=False), \
                 patch.object(build_space.shutil, 'disk_usage', return_value=type('Usage', (), {'free': 10**15})()):
                result = build_space.plan(root, root, root, backing=root)
                self.assertFalse(result['passed'])
                self.assertIn('Windows-mounted', result['blockers'][0])

    def test_dual_outputs_are_probed_at_actual_destinations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'boot').mkdir()
            for name in ('vmlinuz-linux-lts', 'void-live-initramfs.img'):
                (root/'boot'/name).write_bytes(b'boot')
            destinations = []
            original = build_space.existing_parent
            def probe(path):
                destinations.append(path)
                return original(path)
            with patch.object(build_space, 'existing_parent', side_effect=probe), \
                 patch.object(Path, 'read_text', return_value='Linux'):
                build_space.plan(root, root/'work', root/'out', editions=2)
            self.assertEqual(destinations, [root/'work', root/'out/live', root/'out/installer'])


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs target Qt runtime')
class CenterGuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        os.environ['QT_QPA_PLATFORM'] = 'offscreen'
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication(['center-tests'])

    def test_search_filters_and_no_automatic_transaction(self):
        from center import Center
        with patch.object(backend, 'helper_command') as helper:
            window = Center(autoload=False)
            window.packages = backend.parse_catalog('extra firefox 1\nextra tree 2\n', 'firefox 1\n')
            window.filter_catalog()
            self.assertEqual(window.table.rowCount(), 2)
            window.search.setText('tree')
            self.assertEqual(window.table.rowCount(), 1)
            window.category.setCurrentIndex(1)
            self.assertEqual(window.table.rowCount(), 0)
            self.assertFalse(window.approve.isEnabled())
            helper.assert_not_called()
            window.close()

    def test_real_process_confirmation_and_failure_reporting(self):
        from center import Center
        window = Center(autoload=False)
        script = "import sys; print(':: Proceed with installation? [Y/n] ',end='',flush=True); print(sys.stdin.readline()); sys.exit(7)"
        window.start(['/usr/bin/python3', '-c', script], changing=True)
        deadline = time.monotonic()+10
        while not window.awaiting_confirmation and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.01)
        self.assertTrue(window.awaiting_confirmation)
        self.assertFalse(window.close())
        window.answer(False)
        while window.busy and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.01)
        self.assertFalse(window.busy)
        self.assertIn('did not complete', window.status.text())
        self.assertIn('n', window.buffer)
        window.close()

    def test_answered_prompt_does_not_reactivate_on_newline(self):
        from center import Center
        window = Center(autoload=False)
        script = ('import sys,time; print(":: Proceed with installation? [Y/n] ",end="",flush=True); '
                  'sys.stdin.readline(); print("",flush=True); time.sleep(0.4)')
        window.start(['/usr/bin/python3', '-c', script], changing=True)
        deadline = time.monotonic()+10
        while not window.awaiting_confirmation and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.01)
        self.assertTrue(window.awaiting_confirmation)
        window.answer(True)
        while window.busy and time.monotonic() < deadline:
            self.app.processEvents()
            self.assertFalse(window.approve.isEnabled())
            time.sleep(0.01)
        self.assertFalse(window.busy)
        window.close()

    def test_unknown_preparation_question_can_be_explicitly_cancelled(self):
        from center import Center
        window = Center(autoload=False)
        script = 'import sys; print("Enter a number (default=1):",end="",flush=True); sys.stdin.readline()'
        window.start(['/usr/bin/python3', '-c', script], changing=True)
        deadline = time.monotonic()+10
        while not window.buffer and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.01)
        self.assertTrue(window.decline.isEnabled())
        self.assertFalse(window.approve.isEnabled())
        window.answer(False)
        while window.busy and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.01)
        self.assertFalse(window.busy)
        window.close()


if __name__ == '__main__':
    unittest.main()
