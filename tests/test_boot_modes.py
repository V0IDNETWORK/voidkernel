"""Host-side boot policy tests. No disk devices, image builds or virtual machines."""
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PROJECT/'distro'), str(PROJECT/'userland')]
import build_iso
import stage_installer
import void_installer
import void_release_check
import void_app_launchers
import live_boot


class BootModes(unittest.TestCase):
    def test_gnome_staging_checks_prerequisites_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(ValueError, 'GNOME image prerequisite absent'):
                void_app_launchers.stage_gnome(root)
            self.assertFalse((root/'etc').exists())
            checked = []
            def available(path):
                checked.append(path.relative_to(root).as_posix())
                return True
            with patch.object(Path, 'is_file', available):
                void_app_launchers.gnome_prerequisites(root)
            self.assertIn('usr/bin/Telegram', checked)
            self.assertNotIn('usr/bin/telegram-desktop', checked)
            with patch.object(void_app_launchers, 'gnome_prerequisites'), \
                 patch.object(void_app_launchers.subprocess, 'run') as execute:
                void_app_launchers.stage_gnome(root)
            self.assertIn('AutomaticLogin=void', (root/'etc/gdm/custom.conf').read_text())
            self.assertEqual((root/'etc/void-desktop').read_text(), 'gnome\n')
            self.assertIn('autorun-never=true', (root/'etc/dconf/db/local.d/20-void').read_text())
            self.assertTrue(any(call.args[0][-1] == 'bluetooth.service' for call in execute.call_args_list))
            self.assertFalse(any('tor.service' in call.args[0] for call in execute.call_args_list))

    def test_each_edition_defaults_to_its_own_boot_path(self):
        self.assertEqual(len(set(build_iso.VOLUME_LABELS.values())), 2)
        for edition, label in build_iso.VOLUME_LABELS.items():
            with self.subTest(edition=edition):
                config = build_iso.grub_config(edition)
                self.assertIn('set default=0', config)
                entries = [line.split() for line in config.splitlines() if line.startswith(' linux ')]
                self.assertEqual(len(entries), 6)
                self.assertEqual('void.setup=install' in entries[0], edition == 'installer')
                for mode in ('install','hardware','recovery'):
                    self.assertEqual(sum('void.setup='+mode in row for row in entries), 1)
                self.assertEqual(sum('void.installer=1' in opts for opts in entries), 1)
                for opts in entries:
                    self.assertIn('archisobasedir=void', opts)
                    self.assertIn('archisolabel=' + label, opts)
                    self.assertIn('copytoram=n', opts)
                    self.assertIn('console=ttyS0,115200n8', opts)
                    self.assertEqual('systemd.unit=multi-user.target' in opts, 'void.installer=1' in opts)
                    self.assertEqual('systemd.mask=getty@tty1.service' in opts, 'void.installer=1' in opts)
                    self.assertEqual('void.qa=1' in opts, opts == entries[-1])
                self.assertNotIn('void.installer=1', entries[-1])

    def test_dual_export_compresses_once_and_keeps_independent_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, work, out = base/'root', base/'work', base/'out'
            for folder in ['boot', 'etc/systemd/system']:
                (root/folder).mkdir(parents=True)
            for filename in ['vmlinuz-linux-lts', 'void-live-initramfs.img']:
                (root/'boot'/filename).write_bytes(filename.encode())
            commands = []

            def fake_tool(argv, *, check):
                self.assertTrue(check)
                commands.append(argv[0])
                if argv[0] == 'mksquashfs':
                    Path(argv[2]).write_bytes(b'payload')
                else:
                    self.assertEqual(argv[0], 'grub-mkrescue')
                    config = (Path(argv[3])/'boot/grub/grub.cfg').read_text()
                    self.assertIn('archisolabel=' + argv[-1], config)
                    Path(argv[2]).write_text(config)

            with patch.object(stage_installer, 'stage') as stage, \
                 patch.object(live_boot, 'regenerate') as regenerate, \
                 patch.object(build_iso.subprocess, 'run', side_effect=fake_tool), \
                 patch.object(sys, 'stdout', new_callable=io.StringIO):
                build_iso.build(PROJECT, root, work, out, 'both')
            stage.assert_called_once_with(root, PROJECT)
            regenerate.assert_called_once_with(root)
            self.assertEqual(commands, ['mksquashfs', 'grub-mkrescue', 'grub-mkrescue'])
            self.assertNotIn('Wants=network-online.target', (root/'etc/systemd/system/void-qa.service').read_text())
            for edition in ('live', 'installer'):
                media = out/edition/build_iso.ISO_NAME
                self.assertEqual(media.read_text(), build_iso.grub_config(edition))
                manifest = json.loads((media.parent/'manifest.json').read_bytes())
                self.assertEqual(manifest['edition'], edition)
                self.assertEqual(manifest['volume_label'], build_iso.VOLUME_LABELS[edition])
                void_release_check.verify_artifacts(media, build_iso.sha256(media))
            self.assertEqual(build_iso.edition_outputs(out, 'live'), {'live': out})

    def test_live_wizard_is_console_only_and_removed_from_installed_system(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            stage_installer.stage_installer_console(root)
            stage_installer.stage_installer_console(root)
            unit = root/'etc/systemd/system/void-installer.service'
            link = unit.parent/'multi-user.target.wants'/unit.name
            self.assertEqual(link.resolve(), unit)
            config = unit.read_text()
            self.assertIn('ConditionKernelCommandLine=archisobasedir=void', config)
            self.assertIn('ConditionKernelCommandLine=void.installer=1', config)
            self.assertIn('TTYPath=/dev/tty1', config)
            self.assertIn('ExecStart=/usr/bin/void-install wizard\n', config)
            self.assertIn('OnSuccess=graphical.target', config)
            self.assertNotIn('--confirm', config)
            launcher = root/'usr/share/applications/void-install.desktop'
            launcher.parent.mkdir(parents=True)
            launcher.touch()
            (root/'etc/passwd').write_text('void:x:1000:1000::/home/void:/bin/bash\n')
            plan = dict(username='alice', hostname='workstation', timezone='UTC')
            with patch.object(void_installer, 'run'):
                void_installer.configure_target(root, plan, 'mock password')
            self.assertFalse(link.is_symlink())
            self.assertFalse(unit.exists())
            self.assertFalse(launcher.exists())

    def test_blank_disk_or_confirmation_never_starts_install(self):
        disk = dict(path='/dev/vda', bytes=20*1024**3, model='QEMU', serial='VM', existing_partitions=[])
        for answers in [[''], ['/dev/vda', 'alice', '', '', '']]:
            with self.subTest(answers=answers), patch.dict(os.environ, VOID_INSTALLER_CONSOLE='1'), \
                 patch.object(sys, 'argv', ['void-install', 'wizard']), \
                 patch.object(sys.stdin, 'isatty', return_value=True), \
                 patch.object(sys, 'stdout', new_callable=io.StringIO) as output, \
                 patch('builtins.input', side_effect=answers), \
                 patch.object(void_installer, 'run', return_value='devices'), \
                 patch.object(void_installer, 'inspect_disk', return_value=disk), \
                 patch.object(void_installer.getpass, 'getpass') as password, \
                 patch.object(void_installer, 'install') as install:
                void_installer.main()
                self.assertIn('No disk changes made', output.getvalue())
                password.assert_not_called()
                install.assert_not_called()


if __name__ == '__main__':
    unittest.main()
