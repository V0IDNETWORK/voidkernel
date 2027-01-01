import io
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'distro'))
import install_root


class PackageBudget(unittest.TestCase):
    def test_resolved_full_upgrade_reserves_unpacked_and_download_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sync = root/'var/lib/pacman/sync'
            sync.mkdir(parents=True)
            with tarfile.open(sync/'core.db', 'w:gz') as archive:
                payload = b'%NAME%\nexample\n\n%VERSION%\n1.0-1\n\n%ISIZE%\n4096\n\n'
                entry = tarfile.TarInfo('example-1.0-1/desc')
                entry.size = len(payload)
                archive.addfile(entry, io.BytesIO(payload))
            with patch.object(install_root.subprocess, 'check_output', return_value='example 1.0-1 100\n') as query:
                result = install_root.package_budget(root, ['example'])
            self.assertIn('-Sup', query.call_args.args[0])
            self.assertEqual(result['required_bytes'], 2*1024**3+4196)
            self.assertEqual(result['packages'], 1)

    def test_missing_size_and_unexpected_output_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            for output in ('example 1.0-1 100\n', 'unexpected prompt\n'):
                with patch.object(install_root.subprocess, 'check_output', return_value=output):
                    with self.assertRaises(ValueError):
                        install_root.package_budget(Path(directory), ['example'])


if __name__ == '__main__':
    unittest.main()
