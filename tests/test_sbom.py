"""Pacman inventory conversion and binding to a single checked ISO export."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from void_sbom import GateError, build_sbom, generate


class SbomTests(unittest.TestCase):
    def setUp(self):
        self.iso = b'test media'
        self.sha = hashlib.sha256(self.iso).hexdigest()
        self.records = dict(
            schema_version=1, iso_sha256=self.sha, package_count=2,
            architectures={'any': 1, 'x86_64': 1}, missing_license_count=1,
            missing_license_packages=['fonts'], packages=[
                dict(name='c++', version='2:3.0+test-1', architecture='x86_64',
                     licenses=['custom:Example', 'MIT OR Apache-2.0']),
                dict(name='fonts', version='1-1', architecture='any', licenses=[]),
            ])

    def export(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        folder = Path(directory.name)
        (folder / 'live.iso').write_bytes(self.iso)
        (folder / 'SHA256SUMS.txt').write_text(self.sha + '  live.iso\n', encoding='utf-8')
        path = folder / 'inventory.json'
        path.write_bytes(json.dumps(self.records).encode())
        return path

    def test_preserves_identity_and_declared_evidence(self):
        data = json.dumps(self.records).encode()
        bom = build_sbom(data, self.sha)
        self.assertEqual((bom['bomFormat'], bom['specVersion']), ('CycloneDX', '1.6'))
        self.assertEqual(bom['metadata']['component']['hashes'],
                         [{'alg': 'SHA-256', 'content': self.sha}])
        self.assertIn({'name': 'void:inventory:sha256', 'value': hashlib.sha256(data).hexdigest()},
                      bom['metadata']['properties'])
        first, second = bom['components']
        self.assertEqual((first['name'], first['version']), ('c++', '2:3.0+test-1'))
        self.assertEqual(first['properties'][0]['value'], 'x86_64')
        self.assertEqual(second['properties'][0]['value'], 'any')
        self.assertNotIn('licenses', first)
        self.assertEqual(first['evidence']['licenses'], [
            {'license': {'name': 'custom:Example', 'acknowledgement': 'declared'}},
            {'license': {'name': 'MIT OR Apache-2.0', 'acknowledgement': 'declared'}},
        ])
        self.assertNotIn('evidence', second)

    def test_rejects_inconsistent_inventory(self):
        for field, wrong in [('schema_version', 2), ('iso_sha256', '0' * 64), ('package_count', 1),
                             ('architectures', {'any': 2}), ('missing_license_packages', []),
                             ('missing_license_count', 0)]:
            with self.subTest(field=field), self.assertRaises(GateError):
                build_sbom(json.dumps({**self.records, field: wrong}).encode(), self.sha)
        for field, wrong in [('name', 'fonts'), ('version', ''), ('licenses', 'GPL')]:
            with self.subTest(field=field), self.assertRaises(GateError):
                first, second = self.records['packages']
                packages = [{**first, field: wrong}, second]
                build_sbom(json.dumps({**self.records, 'packages': packages}).encode(), self.sha)

    def test_checks_iso_bytes_and_refuses_ambiguous_media(self):
        path = self.export()
        (path.parent / 'live.iso').write_bytes(b'changed')
        with self.assertRaisesRegex(GateError, 'checksum'):
            generate(path)
        (path.parent / 'live.iso').write_bytes(self.iso)
        (path.parent / 'second.iso').write_bytes(self.iso)
        with self.assertRaisesRegex(GateError, 'one regular ISO'):
            generate(path)
        self.assertFalse(path.with_name('sbom.cdx.json').exists())

    def test_repeatable_without_overwriting(self):
        path = self.export()
        output = path.with_name('sbom.cdx.json')
        count, digest = generate(path)
        self.assertEqual(count, 2)
        self.assertEqual(digest, hashlib.sha256(output.read_bytes()).hexdigest())
        self.assertEqual(generate(path), (count, digest))
        output.write_bytes(b'previous SBOM')
        with self.assertRaisesRegex(GateError, 'already exists'):
            generate(path)
        self.assertEqual(output.read_bytes(), b'previous SBOM')


if __name__ == '__main__':
    unittest.main()
