"""Conformance and bake tests for SVG Skin Pack v1."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from unchartable import (
    AquaSkin,
    WidgetSkin,
    SkinPackConfig,
    SkinPackError,
    bake_svg_skin_pack,
    load_skin_pack,
    validate_skin_pack,
    render,
    Window,
    Button,
    TextBlock,
    ChartConfig,
    FigureService,
)
from unchartable.skin_pack.model import SCHEMA
from unchartable.skin_pack.builtin import load_packaged_skin_pack
from unchartable.skin_pack.instantiate import plan_nine_slice, instantiate_chrome_window
from pyiv import get_injector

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

    def test_zip_and_skinpack_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baked = root / 'neutral'
            bake_svg_skin_pack(WidgetSkin(), baked, pack_id='neutral')
            for suffix in ('.zip', '.skinpack'):
                archive = root / f'pack{suffix}'
                with zipfile.ZipFile(archive, 'w') as zf:
                    for path in baked.rglob('*'):
                        if path.is_file():
                            zf.write(path, path.relative_to(baked).as_posix())
                pack = load_skin_pack(archive)
                self.assertEqual(pack.manifest.id, 'neutral')
                self.assertEqual(pack.manifest.schema, SCHEMA)

    def test_zip_rejects_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / 'bad.zip'
            with zipfile.ZipFile(archive, 'w') as zf:
                zf.writestr('../evil.json', '{}')
                zf.writestr('manifest.json', '{}')
            with self.assertRaises(SkinPackError) as raised:
                load_skin_pack(archive)
            self.assertIn('traversal', str(raised.exception).lower())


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


class SkinPackHostConsumptionTests(unittest.TestCase):
    def test_window_button_use_packaged_packs(self):
        self.assertEqual(render(Window('Pack', TextBlock('Ready'))).media_type, 'image/svg+xml')
        self.assertEqual(render(Button('Export')).media_type, 'image/svg+xml')
        self.assertFalse(hasattr(WidgetSkin(), 'window_chrome'))
        self.assertFalse(hasattr(WidgetSkin(), 'button'))

    def test_aqua_config_selects_aqua_pack(self):
        class Config(ChartConfig):
            def get_widget_skin(self):
                return AquaSkin()
        service = get_injector(Config).inject(FigureService)
        self.assertEqual(service.skin_pack.manifest.id, 'aqua')
        self.assertEqual(load_packaged_skin_pack('aqua').manifest.id, 'aqua')

    def test_nine_slice_plan_keeps_edge_pitch(self):
        pieces = plan_nine_slice(320, 200, 10, 16)
        self.assertTrue(any(p['piece'] == 'n' and abs(p['h'] - 10) < 1e-9 for p in pieces))
        pack = load_packaged_skin_pack('neutral')
        chrome = instantiate_chrome_window(pack, 'Title', 400, 240)
        self.assertTrue(any(getattr(item, 'role', '').startswith('chrome-window') for item in chrome))


if __name__ == '__main__':
    unittest.main()
