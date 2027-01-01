import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import linux_acceptance


class MediaCopy(unittest.TestCase):
    def test_copy_is_verified_and_does_not_replace_an_existing_medium(self):
        with tempfile.TemporaryDirectory() as directory:
            source, target = Path(directory)/'source.iso', Path(directory)/'media.iso'
            source.write_bytes(b'bootable test fixture, not an actual ISO')
            with patch.object(linux_acceptance.os, 'posix_fadvise', create=True):
                checksum = linux_acceptance.copy_media(source, target)
            self.assertEqual(checksum, hashlib.sha256(source.read_bytes()).hexdigest())
            self.assertEqual(target.read_bytes(), source.read_bytes())
            with self.assertRaises(FileExistsError):
                linux_acceptance.copy_media(source, target)

    def test_corrupt_copy_is_not_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            source, target = Path(directory)/'source.iso', Path(directory)/'media.iso'
            source.write_bytes(b'fixture')
            with patch.object(linux_acceptance, 'iso_digest', return_value='bad'):
                with self.assertRaisesRegex(RuntimeError, 'checksum'):
                    linux_acceptance.copy_media(source, target)


if __name__ == '__main__':
    unittest.main()
