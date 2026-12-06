"""Conformance and bake tests for SVG Skin Pack v1."""
import json
import tempfile
import unittest
from pathlib import Path

from unchartable import (
    AquaSkin,
    WidgetSkin,
    SkinPackConfig,
    SkinPackError,
    bake_svg_skin_pack,
    load_skin_pack,
    validate_skin_pack,
)
from unchartable.skin_pack.model import SCHEMA

FIXTURES = Path(__file__).parent / 'fixtures' / 'skin_pack'


class SkinPackValidationTests(unittest.TestCase):
    def test_valid_fixture_loads(self):
        pack = load_skin_pack(FIXTURES / 'chrome_basic_valid')
        self.assertEqual(pack.manifest.schema, SCHEMA)
        self.assertEqual(pack.manifest.id, 'fixture-chrome')
        self.assertEqual(pack.manifest.profile, 'chrome-basic')
        self.assertIn('window', pack.manifest.families['chrome'])
        self.assertTrue(pack.defs_path.is_file())

    def test_reject_cases(self):
        cases = (
            ('missing_manifest', 'missing manifest.json'),
            ('bad_schema', 'schema must be'),
            ('unknown_fit', 'fit must be one of'),
            ('missing_symbol', 'missing symbol id'),
            ('script_in_defs', 'must not include script'),
        )
        for stem, needle in cases:
            root = FIXTURES / stem
            with self.subTest(stem=stem):
                with self.assertRaises(SkinPackError) as raised:
                    validate_skin_pack(root)
                self.assertIn(needle, str(raised.exception))
                with self.assertRaises(SkinPackError):
                    load_skin_pack(root)

    def test_archive_path_refused_for_now(self):
        with tempfile.NamedTemporaryFile(suffix='.zip') as handle:
            with self.assertRaises(SkinPackError) as raised:
                load_skin_pack(handle.name)
            self.assertIn('Archive skin packs are not loaded yet', str(raised.exception))


class SkinPackBakeTests(unittest.TestCase):
    def test_bake_neutral_and_aqua_validate(self):
        cases = (
            ('neutral', WidgetSkin(), SkinPackConfig(
                id='neutral', surface='#edf1f7', ink='#253048', accent='#4459b8',
            )),
            ('aqua', AquaSkin(), None),
        )
        for pack_id, skin, explicit in cases:
            with self.subTest(pack_id=pack_id), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / pack_id
                if explicit is not None:
                    manifest = bake_svg_skin_pack(explicit, out)
                else:
                    manifest = bake_svg_skin_pack(skin, out, pack_id=pack_id)
                self.assertEqual(manifest.id, pack_id)
                self.assertEqual(manifest.schema, SCHEMA)
                self.assertEqual(manifest.baker, 'unchartable')
                self.assertEqual(manifest.profile, 'chrome-basic')
                reloaded = load_skin_pack(out)
                self.assertEqual(reloaded.manifest.tokens['surface'], skin.surface)
                self.assertEqual(
                    set(reloaded.manifest.families['chrome']),
                    {'window', 'button'},
                )
                window = reloaded.manifest.families['chrome']['window']
                self.assertEqual(window.fit, 'nine_slice')
                self.assertIsNotNone(window.nine_slice)

    def test_bake_output_rejects_when_tampered(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'neutral'
            bake_svg_skin_pack(WidgetSkin(), out, pack_id='neutral')
            manifest_path = out / 'manifest.json'
            data = json.loads(manifest_path.read_text(encoding='utf-8'))
            data['families']['chrome']['window']['fit'] = 'nope'
            manifest_path.write_text(json.dumps(data), encoding='utf-8')
            with self.assertRaises(SkinPackError):
                load_skin_pack(out)

    def test_bake_requires_pack_id_for_widget_skin(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SkinPackError):
                bake_svg_skin_pack(WidgetSkin(), Path(tmp) / 'x')


if __name__ == '__main__':
    unittest.main()
