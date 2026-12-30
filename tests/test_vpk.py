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
