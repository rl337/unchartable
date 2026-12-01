"""Execute installed-package pydoc examples and self-contained web recipes."""
import doctest
import importlib
from pathlib import Path
import pkgutil
import unittest
import inspect
import sys
import unchartable

ROOT = Path(__file__).resolve().parents[1]


def load_tests(loader, tests, pattern):
    modules = [unchartable]
    modules.extend(importlib.import_module(info.name)
                   for info in pkgutil.walk_packages(unchartable.__path__, unchartable.__name__ + '.'))
    for module in modules:
        tests.addTests(doctest.DocTestSuite(module))
    recipes = sorted((ROOT / 'docs/reference/charts').glob('*.rst'))
    if not recipes:
        raise RuntimeError('Public chart recipes are missing')
    for path in recipes:
        tests.addTests(doctest.DocFileSuite(str(path), module_relative=False))
    return tests


class DocumentationCoverageTests(unittest.TestCase):
    def test_public_reference_has_real_docstrings_and_executable_examples(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        from api_documents import API_GROUPS
        from unchartable.compat import __all__ as compatibility_names
        documented = {name for group in API_GROUPS.values() for name in group}
        self.assertFalse(set(unchartable.__all__) - documented - set(compatibility_names))
        for names in API_GROUPS.values():
            for name in names:
                with self.subTest(api=name):
                    obj = getattr(unchartable, name)
                    doc = inspect.getdoc(obj) or ''
                    self.assertGreater(len(doc.splitlines()), 5)
                    self.assertTrue(doctest.DocTestParser().get_examples(doc), name)

    def test_every_gallery_entry_has_a_standalone_render_and_save_recipe(self):
        sys.path.insert(0, str(ROOT / 'examples'))
        from site_gallery import examples
        for entry in examples():
            with self.subTest(example=entry.slug):
                path = ROOT / 'docs/reference/charts' / f'{entry.slug}.rst'
                self.assertTrue(path.is_file())
                text = path.read_text()
                self.assertIn('python -m pip install', text)
                source = '\n'.join(case.source for case in doctest.DocTestParser().get_examples(text))
                self.assertIn('image = render(', source)
                self.assertIn('write_bytes(image.data)', source)
                self.assertIn('ET.fromstring(image.data)', source)
