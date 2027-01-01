"""Check the on-demand catalog without network access or package operations.

To also verify availability on a target image, set VOID_PACMAN_SYNC to its
var/lib/pacman/sync directory before running this suite.
"""
import json
import os
from pathlib import Path
import sys
import tarfile
import unittest

USERLAND = Path(__file__).resolve().parents[1] / 'userland'
sys.path.insert(0, str(USERLAND))
import vpm


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('Duplicate JSON key in main tools catalog')
    return result


class MainToolsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((USERLAND / 'main_tools.json').read_bytes(),
                                 object_pairs_hook=unique_keys)
        cls.tools = cls.catalog['tools']

    def test_schema_and_count(self):
        self.assertEqual(set(self.catalog), {'version', 'tools'})
        self.assertIs(type(self.catalog['version']), int)
        self.assertEqual(self.catalog['version'], 1)
        self.assertIsInstance(self.tools, list)
        self.assertEqual(len(self.tools), 300)
        for tool in self.tools:
            with self.subTest(tool=tool):
                self.assertEqual(set(tool), {'name', 'package', 'category', 'description'})
                for value in tool.values():
                    self.assertIsInstance(value, str)
                    self.assertTrue(value.isprintable())
                    self.assertEqual(value, ' '.join(value.split()))
                    self.assertTrue(value)

    def test_unique_names_packages_and_descriptions(self):
        for field in ('name', 'package', 'description'):
            with self.subTest(field=field):
                values = [tool[field].casefold() for tool in self.tools]
                self.assertEqual(len(values), len(set(values)))

    def test_native_package_identifiers(self):
        packages = [tool['package'] for tool in self.tools]
        vpm.checked_packages(packages)
        for package in packages:
            self.assertRegex(package, r'^[a-z0-9][a-z0-9._+-]*$')

    def test_searchable_descriptions(self):
        for tool in self.tools:
            with self.subTest(package=tool['package']):
                description = tool['description']
                self.assertGreaterEqual(len(description.split()), 4)
                self.assertLessEqual(len(description), 100)
                self.assertTrue(description.endswith('.'))
                self.assertNotIn('://', description)

    def test_coverage(self):
        categories = {}
        for tool in self.tools:
            categories.setdefault(tool['category'], set()).add(tool['package'])
        self.assertGreaterEqual(len(categories), 15)
        for category, packages in categories.items():
            self.assertGreaterEqual(len(packages), 5, category)
        examples = {
            'Office and writing': {'libreoffice-fresh', 'xournalpp'},
            'Reading and scanning': {'okular', 'skanpage'},
            'Photos and graphics': {'krita', 'inkscape'},
            'Audio and music': {'audacity'},
            'Video and recording': {'kdenlive', 'ffmpeg'},
            'Languages and fonts': {'ttf-scheherazade-new', 'noto-fonts-cjk'},
            'Learning and accessibility': {'orca', 'kmag'},
            'Programming languages': {'python', 'gcc', 'go', 'rust', 'nodejs'},
            'Build and version control': {'git', 'cmake'},
            'Files and search': {'dolphin', 'ripgrep'},
        }
        for category, expected in examples.items():
            self.assertLessEqual(expected, categories[category], category)

    @unittest.skipUnless('VOID_PACMAN_SYNC' in os.environ, 'Target Pacman databases not specified')
    def test_target_repository_metadata(self):
        sync = Path(os.environ['VOID_PACMAN_SYNC'])
        available = set()
        for repo in ('core', 'extra'):
            with tarfile.open(sync / (repo + '.db'), 'r|*') as database:
                for entry in database:
                    if not entry.isfile() or not entry.name.endswith('/desc'):
                        continue
                    with database.extractfile(entry) as stream:
                        fields = stream.read().splitlines()
                    arch = fields[fields.index(b'%ARCH%') + 1]
                    if arch in (b'any', b'x86_64'):
                        available.add(fields[fields.index(b'%NAME%') + 1].decode())
        missing = {tool['package'] for tool in self.tools} - available
        self.assertEqual(missing, set())


if __name__ == '__main__':
    unittest.main()
