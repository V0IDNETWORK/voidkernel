from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'distro'))
import live_boot


class LiveBoot(unittest.TestCase):
    def target(self, root):
        modules = root/'usr/lib/modules/test-version'
        modules.mkdir(parents=True)
        (root/'boot').mkdir()
        (modules/'vmlinuz').write_bytes(b'kernel')
        (root/'boot/vmlinuz-linux-lts').write_bytes(b'kernel')
        (root/'boot/void-live-initramfs.img').write_bytes(b'previous')

    def test_kernel_mismatch_refuses_mount_or_replacement(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.target(root)
            (root/'boot/vmlinuz-linux-lts').write_bytes(b'wrong')
            with patch.object(live_boot.subprocess, 'run') as execute:
                with self.assertRaisesRegex(ValueError, 'kernel.*differ'):
                    live_boot.regenerate(root)
            execute.assert_not_called()
            self.assertEqual((root/'boot/void-live-initramfs.img').read_bytes(), b'previous')

    def test_regeneration_uses_installed_version_and_microcode_before_replace(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.target(root)
            def execute(argv, **kwargs):
                if argv[0] == 'arch-chroot':
                    self.assertEqual(argv[4], 'test-version')
                    (root/argv[-1].lstrip('/')).write_bytes(b'new initramfs')
            with patch.object(live_boot.os.path, 'ismount', return_value=False), \
                 patch.object(live_boot.subprocess, 'run', side_effect=execute) as run:
                live_boot.regenerate(root)
            self.assertEqual(run.call_args.args[0], ['umount', str(root)])
            self.assertIn('microcode', (root/'etc/mkinitcpio.conf.d/void-live.conf').read_text())
            self.assertEqual((root/'boot/void-live-initramfs.img').read_bytes(), b'new initramfs')


if __name__ == '__main__':
    unittest.main()
