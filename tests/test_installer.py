"""Installer safety contracts; these tests never open or format a disk."""
import copy
import io
import json
import tempfile
from contextlib import ExitStack
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'userland'))
import void_installer as installer
import void_recovery


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.disk = dict(path='/dev/vda', bytes=20*1024**3, model='QEMU', serial='VOID_ACCEPTANCE',
                         device_number='254:0', existing_partitions=[])

    def test_confirmation_binds_disk_identity_layout_and_account(self):
        plan = installer.make_plan(self.disk, 'alice', 'workstation', 'UTC')
        for key, value in [('bytes', 32*1024**3), ('serial', 'OTHER'), ('device_number', '254:16'), ('disk_sequence', '23')]:
            changed = copy.deepcopy(self.disk)
            changed[key] = value
            self.assertNotEqual(plan['confirmation'], installer.make_plan(changed, 'alice', 'workstation', 'UTC')['confirmation'])
        self.assertNotEqual(plan['confirmation'], installer.make_plan(self.disk, 'bob', 'workstation', 'UTC')['confirmation'])

    def test_wizard_requires_the_reviewed_phrase_before_asking_for_password(self):
        with patch.object(sys, 'argv', ['void-install', 'wizard']), \
             patch.object(sys.stdin, 'isatty', return_value=True), \
             patch.object(sys, 'stdout', new_callable=io.StringIO) as preview, \
             patch.object(sys, 'stderr', new_callable=io.StringIO), \
             patch('builtins.input', side_effect=['/dev/vda', 'alice', '', '', 'ERASE /dev/vda']), \
             patch.object(installer, 'run', return_value='disks'), \
             patch.object(installer, 'inspect_disk', return_value=self.disk), \
             patch.object(installer.getpass, 'getpass') as password, \
             patch.object(installer, 'install') as install:
            with self.assertRaises(SystemExit) as error:
                installer.main()
            self.assertEqual(error.exception.code, 2)
            self.assertIn('ERASE WHOLE DISK', preview.getvalue())
            self.assertIn('ERASE /dev/vda ', preview.getvalue())
            password.assert_not_called()
            install.assert_not_called()

    def test_invalid_credentials_never_touch_disks(self):
        for password in ['short', 'a'*12+':', 'a'*12+'\n', 'a'*12+'\x00']:
            with self.subTest(password_length=len(password)), patch.object(installer, 'run') as run:
                with self.assertRaises(ValueError):
                    installer.install({}, 'ERASE', password)
                run.assert_not_called()
        for username, host, zone in [('--root', 'void', 'UTC'), ('root', 'void', 'UTC'),
                                     ('valid', 'a;reboot', 'UTC'), ('valid', 'void', '../etc/passwd')]:
            with self.assertRaises((ValueError, KeyError)):
                installer.make_plan(self.disk, username, host, zone)

    def test_partition_paths_and_installed_boot_parameters(self):
        self.assertEqual(installer.partition_path('/dev/vda', 3), '/dev/vda3')
        self.assertEqual(installer.partition_path('/dev/nvme0n1', 3), '/dev/nvme0n1p3')
        config = installer.boot_config('12345678-1234-1234-1234-123456789abc')
        self.assertIn('rootflags=subvol=@', config)
        self.assertIn('/@/boot/initramfs-linux-lts.img', config)
        self.assertIn('systemd.unit=multi-user.target', config)
        self.assertNotIn('archisolabel', config)
        self.assertNotIn('void.qa=', config)


class DiskGuardTests(unittest.TestCase):
    def inspect(self, node, swaps='Filename Type Size Used Priority\n'):
        import stat
        from types import SimpleNamespace
        with patch.object(installer.Path, 'stat', return_value=SimpleNamespace(st_mode=stat.S_IFBLK)), \
             patch.object(installer.Path, 'resolve', lambda path: path), \
             patch.object(installer.Path, 'read_text', return_value=swaps), \
             patch.object(installer, 'run', return_value=json.dumps({'blockdevices':[node]})):
            return installer.inspect_disk('/dev/vda')

    def node(self):
        return dict(path='/dev/vda', type='disk', size=20*1024**3, ro=False,
                    mountpoints=[None], model='QEMU', serial='QA', **{'maj:min':'254:0'})

    def test_mounted_descendants_readonly_small_and_optical_targets_are_refused(self):
        for field, value in [('ro', True), ('size', 1024), ('type', 'rom'), ('mountpoints', ['/run/archiso/bootmnt'])]:
            node = self.node()
            node[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.inspect(node)
        node = self.node()
        node['children'] = [dict(path='/dev/vda3', mountpoints=[None],
            children=[dict(path='/dev/mapper/system', mountpoints=['/'])])]
        with self.assertRaisesRegex(ValueError, 'mounted'):
            self.inspect(node)

    def test_active_swap_is_refused_without_swapon_json_support(self):
        node = self.node()
        node['children'] = [dict(path='/dev/vda3', type='part', mountpoints=[None])]
        swaps = 'Filename Type Size Used Priority\n/dev/vda3 partition 1048576 0 -2\n'
        with self.assertRaisesRegex(ValueError, 'active swap'):
            self.inspect(node, swaps)
        self.assertEqual(self.inspect(node, swaps.replace('vda3', 'vdb3'))['path'], '/dev/vda')

    def test_mapped_but_unmounted_descendant_is_refused(self):
        for mapping in ['crypt', 'lvm', 'raid1']:
            node = self.node()
            node['children'] = [dict(path='/dev/vda3', type='part', mountpoints=[None],
                children=[dict(path='/dev/mapper/volume', type=mapping, mountpoints=[None])])]
            with self.subTest(mapping=mapping), self.assertRaisesRegex(ValueError, 'mapped'):
                self.inspect(node)


class RecoverySafetyTests(unittest.TestCase):
    def test_unmount_error_propagates_and_cleanup_preserves_content(self):
        with tempfile.TemporaryDirectory() as temp:
            mountpoint = Path(temp) / 'target'
            mountpoint.mkdir()
            probe = mountpoint / 'keep'
            probe.write_text('saved')
            with self.assertRaisesRegex(RuntimeError, 'busy'), ExitStack() as cleanup:
                cleanup.callback(installer.remove_empty_directory, mountpoint)
                def failed_unmount():
                    raise RuntimeError('busy')
                cleanup.callback(failed_unmount)
            self.assertEqual(probe.read_text(), 'saved')

    def test_snapshot_denies_missing_or_wrong_mounts_before_writing(self):
        system = {'fstype':'btrfs', 'fsroot':'/@', 'uuid':'volume'}
        valid = dict(system, fsroot='/@snapshots')
        for invalid in [[], [system], [dict(valid, uuid='other')], [dict(valid, fstype='tmpfs')]]:
            with self.subTest(mount=invalid), patch.object(void_recovery.os, 'geteuid', return_value=0), \
                 patch.object(Path, 'is_file', return_value=True), patch.object(Path, 'is_symlink', return_value=False), \
                 patch.object(Path, 'read_text', return_value=json.dumps({'filesystem_uuid':'volume'})), \
                 patch.object(void_recovery, 'run', side_effect=[json.dumps({'filesystems':[system]}),
                                                               json.dumps({'filesystems':invalid})]) as run:
                with self.assertRaisesRegex(RuntimeError, '@snapshots'):
                    void_recovery.create('test')
                self.assertEqual([call.args[0][0] for call in run.call_args_list], ['findmnt', 'findmnt'])

    def test_atomic_exchange_preserves_both_roots(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old, new = root/'current', root/'staged'
            old.mkdir();new.mkdir()
            (old/'probe').write_text('old')
            (new/'probe').write_text('new')
            void_recovery.exchange(old, new)
            self.assertEqual((old/'probe').read_text(), 'new')
            self.assertEqual((new/'probe').read_text(), 'old')

    def test_snapshot_name_cannot_escape_snapshot_directory(self):
        for name in ['', '../root', '/root', '--delete', 'a/b', 'x'*65]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                void_recovery.snapshot_name(name)


if __name__ == '__main__':
    unittest.main()
