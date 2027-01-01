"""Offline provenance validation with temporary report fixtures."""
from copy import deepcopy
from datetime import date
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from void_research_check import ResearchError, SECTIONS, validate


class ResearchCheck(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = dict(id='test-source', name='Example', url='https://example.org/docs/',
                           version='unversioned documentation snapshot', investigated='2027-01-01',
                           source_type='official-documentation', status='reviewed',
                           architectures=['x86_64'], report='report.md')
        self.registry = dict(schema_version=1, sources=[self.source])
        self.text = ('2027-01-01\nhttps://example.org/docs/\nunversioned documentation snapshot\n' +
                     ''.join('## ' + section + '\nOriginal summary.\n' for section in SECTIONS))
        (self.root / 'report.md').write_text(self.text, encoding='utf-8')

    def check(self):
        return validate(self.registry, self.root, date(2027, 1, 1))

    def test_valid(self):
        self.assertEqual(self.check(), (1, 1))

    def test_duplicate_source(self):
        self.registry['sources'].append(deepcopy(self.source))
        with self.assertRaises(ResearchError):
            self.check()

    def test_invalid_provenance(self):
        cases = [('url', 'http://example.org/'), ('url', 'https://user:secret@example.org/'),
                 ('investigated', '2027-01-02'), ('investigated', 'not-a-date'),
                 ('version', 'latest'), ('version', 'latest '), ('version', ' current'),
                 ('version', 'unknown\t'), ('status', 'queued'), ('source_type', 'blog'),
                 ('architectures', []), ('name', ''), ('id', None)]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                saved = self.source[field]
                self.source[field] = value
                with self.assertRaises(ResearchError):
                    self.check()
                self.source[field] = saved

    def test_report_confinement(self):
        for value in ('../outside.md', str(self.root / 'report.md'), 'missing.md'):
            self.source['report'] = value
            with self.subTest(value=value), self.assertRaises(ResearchError):
                self.check()

    def test_incomplete_report(self):
        (self.root / 'report.md').write_text(self.text.replace('## Security', 'Security'), encoding='utf-8')
        with self.assertRaises(ResearchError):
            self.check()

    def test_empty_and_wrong_schema(self):
        for registry in ({}, dict(schema_version=True, sources=[self.source]),
                         dict(schema_version=1, sources=[])):
            self.registry = registry
            with self.assertRaises(ResearchError):
                self.check()

    def test_fenced_and_empty_sections_are_not_evidence(self):
        for text in ('```markdown\n' + self.text + '```\n',
                     '<!--\n' + self.text + '-->\n',
                     '<!--\n' + self.text,
                     self.text.replace('Original summary.', '')):
            (self.root / 'report.md').write_text(text, encoding='utf-8')
            with self.subTest(text=text[:30]), self.assertRaises(ResearchError):
                self.check()

    def test_actual_registry(self):
        import json
        root = Path(__file__).resolve().parents[1] / 'research'
        registry = json.loads((root / 'sources.json').read_text(encoding='utf-8'))
        self.assertGreaterEqual(validate(registry, root, date(2027, 1, 1))[0], 10)


if __name__ == '__main__':
    unittest.main()
