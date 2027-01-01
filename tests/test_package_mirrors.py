"""Verify image mirror fallback without touching host package configuration."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'distro'))
import package_mirrors


class PackageMirrors(unittest.TestCase):
    def test_existing_single_mirror_is_replaced_without_changing_signature_policy(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'etc/pacman.d').mkdir(parents=True)
            mirrorlist = root / 'etc/pacman.d/mirrorlist'
            mirrorlist.write_text('Server = https://geo.mirror.pkgbuild.com/$repo/os/$arch\n')
            config = root / 'etc/pacman.conf'
            policy = b'[options]\nSigLevel = Required DatabaseOptional\nLocalFileSigLevel = Required\n'
            config.write_bytes(policy)
            package_mirrors.configure(root)
            first = mirrorlist.read_bytes()
            self.assertEqual([line.removeprefix('Server = ') for line in
                              first.decode().splitlines() if line.startswith('Server = ')],
                             ['https://mirror.pkgbuild.com/$repo/os/$arch',
                              'https://geo.mirror.pkgbuild.com/$repo/os/$arch'])
            self.assertEqual(config.read_bytes(), policy)
            package_mirrors.configure(root)
            self.assertEqual(mirrorlist.read_bytes(), first)
            self.assertEqual(config.read_bytes(), policy)

    def test_symlink_cannot_redirect_a_target_write(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, outside = base / 'root', base / 'outside'
            (root / 'etc/pacman.d').mkdir(parents=True)
            outside.write_bytes(b'preserved')
            try:
                (root / 'etc/pacman.d/mirrorlist').symlink_to(outside)
            except OSError:
                self.skipTest('symlink creation unavailable')
            with self.assertRaisesRegex(ValueError, 'inside the target root'):
                package_mirrors.configure(root)
            self.assertEqual(outside.read_bytes(), b'preserved')

    def test_symlinked_parent_cannot_escape_target(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root, outside = base / 'root', base / 'outside'
            (root / 'etc').mkdir(parents=True)
            outside.mkdir()
            try:
                (root / 'etc/pacman.d').symlink_to(outside, target_is_directory=True)
            except OSError:
                self.skipTest('symlink creation unavailable')
            with self.assertRaisesRegex(ValueError, 'inside the target root'):
                package_mirrors.configure(root)
            self.assertEqual(list(outside.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
