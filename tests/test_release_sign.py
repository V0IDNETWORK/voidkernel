"""End-to-end release signing with disposable keys and tiny stand-in files."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / 'tools/void_release_sign.py'
ISO = 'void-os-linux-x86_64-20261231.iso'
FILES = (ISO, 'voidkernel.zip', 'checks.json', 'inventory.json', 'sbom.cdx.json', 'INSTALL.md')


@unittest.skipUnless(sys.platform == 'linux' and all(shutil.which(name) for name in
                     ('gpg', 'gpgv', 'gpgconf')), 'Requires Linux with GnuPG')
class ReleaseSigning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.home = Path(temp.name)
        cls.env = dict(os.environ, GNUPGHOME=temp.name)
        cls.addClassCleanup(subprocess.run, ['gpgconf', '--kill', 'gpg-agent'],
                            env=cls.env, capture_output=True, timeout=15)
        cls.pin, cls.public = cls.generate_key('Release', 'cert')
        cls.gpg('--quick-add-key', cls.pin, 'ed25519', 'sign', '1d')
        cls.public.write_bytes(cls.gpg('--armor', '--export', cls.pin))
        cls.other_pin, cls.other_public = cls.generate_key('Other', 'sign')

    @classmethod
    def gpg(cls, *args, data=b''):
        return subprocess.run(['gpg', '--no-options', '--batch', '--pinentry-mode',
                               'loopback', '--passphrase', '', *args], env=cls.env,
                              capture_output=True, input=data, check=True, timeout=30).stdout

    @classmethod
    def generate_key(cls, name, usage):
        uid = f'Disposable {name} <{name.lower()}@example.invalid>'
        cls.gpg('--quick-generate-key', uid, 'ed25519', usage, '1d')
        listing = cls.gpg('--with-colons', '--list-keys', uid).decode().splitlines()
        pin = next(row.split(':')[9] for row in listing if row.startswith('fpr:'))
        public = cls.home / (name + '.asc')
        public.write_bytes(cls.gpg('--armor', '--export', pin))
        return pin, public

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.bundle = self.work / 'downloads'
        self.bundle.mkdir()
        self.manifest = self.bundle / 'SHA256SUMS.txt'
        self.signature = self.bundle / 'SHA256SUMS.txt.asc'
        for name in FILES:
            (self.bundle / name).write_bytes(name.encode())
        self.rows = [f'{hashlib.sha256(name.encode()).hexdigest()}  {name}\n' for name in FILES]
        self.manifest.write_text(''.join(self.rows))

    def run_tool(self, action, *, success=True, public=None, pin=None, bundle=None):
        env = self.env if action == 'sign' else dict(self.env, GNUPGHOME=str(self.work / 'unused'))
        result = subprocess.run([sys.executable, '-B', TOOL, action, '--bundle', bundle or self.bundle,
                                 '--public-key', public or self.public, '--fingerprint', pin or self.pin],
                                env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0 if success else 1, result.stdout + result.stderr)
        self.assertFalse((self.work / 'unused').exists())

    def test_signing_subkey_and_empty_verifier_home(self):
        self.run_tool('sign')
        self.assertTrue(self.signature.read_bytes().startswith(b'-----BEGIN PGP SIGNATURE-----'))
        self.run_tool('verify', pin=self.pin.lower())
        self.run_tool('sign', success=False)
        self.run_tool('verify')

    def test_tampered_file_and_reordered_manifest(self):
        self.run_tool('sign')
        (self.bundle / ISO).write_bytes(b'different')
        self.run_tool('verify', success=False)
        (self.bundle / ISO).write_bytes(ISO.encode())
        # Reordering keeps every individual checksum correct but breaks the signature.
        self.manifest.write_text(''.join(reversed(self.rows)))
        self.run_tool('verify', success=False)

    def test_independently_pinned_key_required(self):
        self.run_tool('sign', pin=self.other_pin, public=self.other_public)
        self.run_tool('verify', pin=self.other_pin, public=self.other_public)
        self.run_tool('verify', success=False)
        self.run_tool('verify', public=self.other_public, success=False)
        self.run_tool('verify', pin=self.other_pin[-16:], public=self.other_public, success=False)
        both = self.work / 'both.asc'
        both.write_bytes(self.public.read_bytes() + self.other_public.read_bytes())
        self.run_tool('verify', public=both, success=False)

    def test_only_complete_unambiguous_manifest_can_be_signed(self):
        first, *rest = self.rows
        for invalid in ['', first + first, first.replace(ISO, '../' + ISO),
                        first.replace(ISO, '/' + ISO), first.upper(), first.replace('  ', ' '),
                        '0' * 64 + first[64:], first.replace(ISO, 'other.iso')]:
            with self.subTest(row=invalid):
                self.manifest.write_text(invalid + ''.join(rest))
                self.run_tool('sign', success=False)
                self.assertFalse(self.signature.exists())

    def test_incomplete_and_extra_files(self):
        self.run_tool('sign')
        extra = self.bundle / 'extra'
        extra.write_bytes(b'unlisted')
        self.run_tool('verify', success=False)
        extra.unlink()
        (self.bundle / 'checks.json').unlink()
        self.run_tool('verify', success=False)

    def test_symlinks_in_files_and_directories(self):
        self.run_tool('sign')
        for original in (self.manifest, self.signature, self.bundle / ISO):
            with self.subTest(name=original.name):
                target = original.rename(self.work / original.name)
                original.symlink_to(target)
                self.run_tool('verify', success=False)
                target.replace(original)
        linked_root = self.work / 'link'
        linked_root.symlink_to(self.work, target_is_directory=True)
        self.run_tool('verify', bundle=linked_root / self.bundle.name, success=False)
        linked_key = self.work / 'key.asc'
        linked_key.symlink_to(self.public)
        self.run_tool('verify', public=linked_key, success=False)
        self.signature.unlink()
        self.signature.symlink_to(self.work / 'absent')
        self.run_tool('sign', success=False)
        self.assertFalse(self.signature.exists())


if __name__ == '__main__':
    unittest.main()
