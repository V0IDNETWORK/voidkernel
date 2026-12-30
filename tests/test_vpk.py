"""Collection dependency/ownership rules; no host package operations occur here."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'userland'))
import vpk


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.data = vpk.catalog()

    def test_invalid_catalog_entries_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'catalog.json'
            for kind, name, field, value in [
                ('profiles', 'daily', 'collections', ['system.base', 'system.base']),
                ('profiles', 'daily', 'collections', {'system.base': True}),
                ('profiles', 'daily', 'collections', ['unknown']),
                ('profiles', 'daily', 'collections', [[]]),
                ('collections', 'security.integrity', 'packages', ['tree', 'tree']),
                ('collections', 'security.integrity', 'packages', ['--root']),
                ('collections', 'desktop.plasma', 'removable', True),
            ]:
                with self.subTest(name=name, field=field, value=value), self.assertRaises(ValueError):
                    data = vpk.catalog()
                    data[kind][name][field] = value
                    path.write_text(json.dumps(data))
                    vpk.catalog(path)
            path.write_text('{"profiles": {},' + json.dumps(self.data)[1:])
            with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
                vpk.catalog(path)

    def test_status_uses_only_local_inventory_as_regular_user(self):
        output = io.StringIO()
        with (patch.object(sys, 'argv', ['vpk', 'collection', 'status', 'security.integrity']),
              patch.object(vpk.os, 'geteuid', return_value=1000, create=True),
              patch.object(vpk.vpm, 'target_guard') as guard,
              patch.object(vpk.vpm, 'invoke', return_value='coreutils\nbash\n') as invoke,
              patch.object(vpk, 'read_state') as read, patch.object(vpk.vpm, 'locked_source') as lock,
              contextlib.redirect_stdout(output)):
            vpk.main()
        self.assertEqual(json.loads(output.getvalue()), dict(collections=['security.integrity'],
            desired=['coreutils', 'tree'], installed=['coreutils'], missing=['tree'], ownership={'status': 'private'}))
        guard.assert_called_once_with()
        invoke.assert_called_once_with(['pacman', '-Qq'], True, 60)
        read.assert_not_called()
        lock.assert_not_called()

    def test_status_reports_only_relevant_ownership_when_readable(self):
        state = dict(schema_version=1, status='idle', collections={
            'security.integrity': dict(packages=['tree','coreutils'], acquired=['tree']),
            'development.containers': dict(packages=['podman','buildah','skopeo'], acquired=['podman'])})
        with (tempfile.TemporaryDirectory() as tmp, patch.object(vpk, 'STATE', Path(tmp)),
              patch.object(vpk.os, 'geteuid', return_value=0, create=True), patch.object(vpk.vpm, 'target_guard'),
              patch.object(vpk.vpm, 'invoke', return_value='tree\ncoreutils\npodman\n')):
            path = Path(tmp)/'collections.json'
            path.write_text(json.dumps(state))
            status = vpk.selection_status(self.data, 'profiles', ['security'])
            self.assertEqual(status['ownership'], dict(status='available',
                selections=['collections/security.integrity'], acquired=['tree']))
            self.assertEqual(json.loads(path.read_text()), state)
            path.write_text('{')
            status = vpk.selection_status(self.data, 'profiles', ['security'])
            self.assertEqual(status['ownership'], dict(status='requires_reconciliation'))
            self.assertEqual(status['installed'], ['coreutils', 'tree'])
            with patch.object(vpk, 'read_state', side_effect=PermissionError):
                status = vpk.selection_status(self.data, 'profiles', ['security'])
                self.assertEqual(status['ownership'], dict(status='private'))

    def test_daily_security_share_one_base_and_security_has_no_cracking_collection(self):
        daily, base = vpk.expand(self.data, 'profiles', ['daily'])
        groups, security = vpk.expand(self.data, 'profiles', ['security'])
        self.assertLess(set(daily), set(groups))
        self.assertLessEqual(set(base), set(security))
        self.assertFalse({'hashcat','john','hydra'} & set(security))

    def test_removal_preserves_preexisting_packages_and_shared_references(self):
        state = dict(collections={
            'security.integrity': dict(packages=['tree','coreutils','gnupg'],acquired=['tree','gnupg']),
            'security.privacy':dict(packages=['gnupg'],acquired=[])})
        self.assertEqual(vpk.remove_candidates(self.data,state,['security.integrity']),['tree'])
        self.assertEqual(vpk.remove_candidates(self.data,state,['security.privacy','security.integrity']),['gnupg','tree'])

    def test_base_and_unmanaged_removals_are_rejected(self):
        for groups in [['system.base'],['desktop.plasma'],['security.privacy']]:
            with self.assertRaises(ValueError):
                vpk.remove_candidates(self.data,dict(collections={}),groups)

    def test_preview_and_invalid_request_have_no_privileged_side_effects(self):
        with patch.object(vpk.vpm,'invoke') as invoke, patch.object(vpk.vpm,'target_guard') as guard:
            plan=vpk.collection_change(self.data,'profiles','install',['security'],preview=True)
            self.assertIn('tree',plan['requested_packages'])
            with self.assertRaises(ValueError):
                vpk.collection_change(self.data,'profiles','install',['missing'])
            invoke.assert_not_called();guard.assert_not_called()

    def test_non_cascading_remove_and_safe_update_plans(self):
        self.assertEqual(vpk.vpm.execute_plan('arch','remove-exact',['tree']),['pacman','-R','tree'])
        self.assertEqual(vpk.vpm.execute_plan('arch','update',[]),['pacman','-Syu'])

    def test_removal_preview_keeps_the_other_profile_and_explicit_selections(self):
        daily, _ = vpk.expand(self.data, 'profiles', ['daily'])
        security, _ = vpk.expand(self.data, 'profiles', ['security'])
        entries = {g: dict(packages=self.data['collections'][g]['packages'], acquired=[]) for g in security}
        entries['security.integrity']['acquired'] = ['tree']
        entries['security.privacy']['acquired'] = ['gnupg']
        entries['development.base']['acquired'] = ['ninja']
        state = dict(schema_version=1, status='idle', collections=entries,
                     selections={'profiles/daily':daily, 'profiles/security':security,
                                 'collections/security.privacy':['security.privacy']})
        with (tempfile.TemporaryDirectory() as tmp, patch.object(vpk, 'STATE', Path(tmp)),
              patch.object(vpk.vpm, 'locked_source') as lock):
            path = Path(tmp)/'collections.json'
            path.write_text(json.dumps(state))
            plan = vpk.collection_change(self.data, 'profiles', 'remove', ['security'], preview=True)
            self.assertEqual(plan['requested_packages'], ['tree'])
            self.assertEqual(json.loads(path.read_text()), state)
            lock.assert_not_called()


@unittest.skipUnless(sys.platform.startswith('linux'), 'Linux journal locks')
class OwnershipTests(unittest.TestCase):
    def setUp(self):
        self.data = vpk.catalog()
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        directory = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.path = directory/'collections.json'
        stack.enter_context(patch.object(vpk, 'STATE', directory))
        stack.enter_context(patch.object(vpk.vpm, 'locked_source', return_value=contextlib.nullcontext(directory)))
        self.installed = {'bash', 'coreutils'}
        self.invoke = stack.enter_context(patch.object(vpk.vpm, 'invoke', side_effect=self.query))
        self.run = stack.enter_context(patch.object(vpk.vpm, 'run_locked', side_effect=self.apply))

    def query(self, argv, capture, timeout):
        self.assertEqual(argv, ['pacman', '-Qq'])
        return '\n'.join(sorted(self.installed))

    def apply(self, journal, source, action, packages):
        self.assertEqual(source, 'arch')
        if action == 'install':
            self.assertFalse(self.installed.intersection(packages))
            self.installed.update(packages)
        else:
            self.assertEqual(action, 'remove-exact')
            self.installed.difference_update(packages)
        return {'id': 'test'}

    def change(self, action, name, kind='collections'):
        return vpk.collection_change(self.data, kind, action, [name])

    def test_repair_does_not_claim_preexisting_member_or_forget_acquired_member(self):
        self.change('install', 'security.integrity')
        self.change('install', 'security.integrity')
        self.assertEqual(self.run.call_count, 1)
        self.installed.remove('coreutils')
        state = self.change('install', 'security.integrity')
        self.assertEqual(state['collections']['security.integrity']['acquired'], ['tree'])
        self.change('remove', 'security.integrity')
        self.assertEqual(self.installed, {'bash', 'coreutils'})

    def test_removal_skips_already_absent_acquired_packages(self):
        self.change('install', 'security.integrity')
        self.installed.remove('tree')
        state = self.change('remove', 'security.integrity')
        self.assertEqual(state['collections'], {})
        self.assertEqual(self.run.call_count, 1)
        self.assertEqual(self.installed, {'bash', 'coreutils'})

    def test_shared_package_transfers_once_and_protected_groups_remain(self):
        self.change('install', 'development.base')
        self.change('install', 'minimal', 'profiles')
        state = self.change('remove', 'development.base')
        self.assertIn('python', state['collections']['system.base']['acquired'])
        self.change('remove', 'minimal', 'profiles')
        self.change('install', 'security.integrity')
        self.change('remove', 'security.integrity')
        self.assertEqual(self.installed, {'bash', 'coreutils'} | set(self.data['collections']['system.base']['packages']))

    def test_changed_profile_and_collection_block_mutations_without_rewriting_journal(self):
        self.change('install', 'minimal', 'profiles')
        original = self.path.read_bytes()
        self.run.reset_mock()
        self.invoke.reset_mock()
        for kind, name, key, value in [
            ('profiles', 'minimal', 'collections', ['system.base']),
            ('profiles', 'minimal', 'collections', ['system.base','network.diagnostics','development.base']),
            ('collections', 'network.diagnostics', 'packages', ['iproute2']),
            ('collections', 'network.diagnostics', 'removable', False),
        ]:
            with self.subTest(name=name, key=key, value=value):
                self.data = vpk.catalog()
                self.data[kind][name][key] = value
                for action in ('install', 'remove'):
                    with self.assertRaisesRegex(RuntimeError, 'reconciliation'):
                        self.change(action, 'minimal', 'profiles')
                self.assertEqual(self.path.read_bytes(), original)
        self.run.assert_not_called()
        self.invoke.assert_not_called()

    def test_invalid_journal_cannot_grant_removal_rights(self):
        self.change('install', 'minimal', 'profiles')
        original = self.path.read_text()
        self.run.reset_mock()
        self.invoke.reset_mock()
        for key, value in [('acquired', ['bash']), ('acquired', ['iproute2']),
                           ('acquired', ['sudo', 'sudo']), ('acquired', 'sudo'), ('selections', None),
                           ('selections', {}), ('selections', {'profiles/minimal': ['network.diagnostics']}),
                           ('selections', {'collections/network.diagnostics': ['system.base']}),
                           ('selections', {'other/minimal': ['network.diagnostics']}),
                           ('status', 'started'), ('pending', {}), ('schema_version', True)]:
            with self.subTest(key=key, value=value):
                state = json.loads(original)
                # network.diagnostics owns iproute2. system.base also lists it but cannot own it twice.
                entry = state['collections']['system.base'] if key == 'acquired' else state
                if value is None:
                    del entry[key]
                else:
                    entry[key] = value
                self.path.write_text(json.dumps(state))
                with self.assertRaisesRegex(RuntimeError, 'reconciliation'):
                    self.change('remove', 'minimal', 'profiles')
                self.assertEqual(json.loads(self.path.read_text()), state)
        self.run.assert_not_called()
        self.invoke.assert_not_called()

    def test_unexpected_removal_blocks_further_transactions(self):
        self.invoke.side_effect = ['bash\ncoreutils', 'bash\ntree']
        with self.assertRaisesRegex(RuntimeError, 'unexpected package removal'):
            self.change('install', 'security.integrity')
        self.assertEqual(json.loads(self.path.read_text())['status'], 'interrupted')
        with self.assertRaisesRegex(RuntimeError, 'reconciliation'):
            self.change('install', 'security.integrity')
        self.assertEqual(self.run.call_count, 1)


@unittest.skipUnless(sys.platform.startswith('linux'), 'Linux journal locks')
class UpdateTests(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.directory = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        for name, value in [('target_guard', None), ('signature_guard', {}), ('state_directory', self.directory)]:
            stack.enter_context(patch.object(vpk.vpm, name, return_value=value))
        stack.enter_context(patch.object(vpk.vpm.os, 'geteuid', return_value=0))
        stack.enter_context(patch.object(vpk.vpm, 'INSTALL_RECEIPT', Path(__file__)))
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
        self.invoke = stack.enter_context(patch.object(vpk.vpm, 'invoke'))
        self.snapshot = stack.enter_context(patch('void_recovery.create'))

    def test_refuse_unverified_snapshot_before_package_changes(self):
        self.snapshot.return_value = dict(state='failed')
        with self.assertRaisesRegex(RuntimeError, 'pre-update snapshot failed'):
            vpk.vpm.transaction('arch', 'upgrade', [])
        self.invoke.assert_not_called()
        record = json.loads(next(self.directory.glob('*.json')).read_text())
        self.assertEqual((record['state'], record['rollback']), ('failed','snapshot_failed'))

    def test_snapshot_precedes_journal_and_survives_update_error(self):
        def create(name):
            self.assertFalse(list(self.directory.glob('*.json')))
            self.invoke.assert_not_called()
            return dict(state='created_readonly', snapshot=name)
        self.snapshot.side_effect = create
        self.invoke.side_effect = RuntimeError('mirror unavailable')
        with self.assertRaisesRegex(RuntimeError, 'mirror unavailable'):
            vpk.vpm.transaction('arch', 'update', [])
        self.invoke.assert_called_once_with(['pacman','-Syu'])
        record = json.loads(next(self.directory.glob('*.json')).read_text())
        self.assertEqual(record['state'], 'failed')
        self.assertEqual(record['rollback']['snapshot'], 'pre-update-'+record['id'])

    def test_collection_cannot_race_with_native_update(self):
        with (vpk.vpm.locked_source('arch'), self.assertRaisesRegex(RuntimeError, 'in progress'),
              patch.object(vpk, 'STATE', self.directory/'collections')):
            vpk.collection_change(vpk.catalog(), 'collections', 'install', ['security.integrity'])
        self.invoke.assert_not_called()
        self.assertFalse((self.directory/'collections').exists())


if __name__=='__main__':
    unittest.main()
