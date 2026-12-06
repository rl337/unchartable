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
                self.assertTrue(root.exists(), f'fixture missing from tree: {root}')
                with self.assertRaises(SkinPackError) as raised:
                    validate_skin_pack(root)
                self.assertIn(needle, str(raised.exception))
                with self.assertRaises(SkinPackError):
                    load_skin_pack(root)

    def test_reject_event_handlers_and_foreign_object(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'unsafe'
            bake_svg_skin_pack(WidgetSkin(), root, pack_id='unsafe')
            defs = root / 'skin-defs.svg'
            text = defs.read_text(encoding='utf-8')
            for payload, needle in (
                (text.replace('<defs>', '<defs><rect width="1" height="1" onerror="alert(1)"/>'), 'event handlers'),
                (text.replace('<defs>', '<defs><rect width="1" height="1" onerror = "alert(1)"/>'), 'event handlers'),
                (text.replace('<defs>', '<defs><a href="javascript:alert(1)"><rect width="1" height="1"/></a>'), 'event handlers'),
                (text.replace('<defs>', '<defs><foreignObject width="1" height="1"></foreignObject>'), 'foreignObject'),
            ):
                with self.subTest(needle=needle, sample=payload[:40]):
                    defs.write_text(payload, encoding='utf-8')
                    with self.assertRaises(SkinPackError) as raised:
                        validate_skin_pack(root)
                    self.assertTrue(
                        needle in str(raised.exception) or 'script' in str(raised.exception).lower()
                    )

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

    def test_zip_rejects_traversal_and_drive_relative(self):
        with tempfile.TemporaryDirectory() as tmp:
            cases = (
                ('../evil.json', 'traversal'),
                ('C:evil.json', 'drive-relative'),
                ('D:/outside/evil.json', 'drive-relative'),
            )
            for member, needle in cases:
                archive = Path(tmp) / f'bad-{needle}.zip'
                with zipfile.ZipFile(archive, 'w') as zf:
                    zf.writestr(member, '{}')
                    zf.writestr('manifest.json', '{}')
                with self.subTest(member=member):
                    with self.assertRaises(SkinPackError) as raised:
                        load_skin_pack(archive)
                    self.assertIn(needle, str(raised.exception).lower())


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
                defs = (out / 'skin-defs.svg').read_text(encoding='utf-8')
                self.assertNotIn('>Button</text>', defs)
                self.assertIn('id="chrome-button"', defs)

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

    def test_bake_flowchart_family(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'flow'
            manifest = bake_svg_skin_pack(
                SkinPackConfig(id='flow', surface='#edf1f7', ink='#253048', accent='#4459b8'),
                out,
                families=('chrome', 'flowchart'),
            )
            self.assertEqual(set(manifest.families['flowchart']), {
                'process', 'decision', 'terminator', 'input', 'subroutine',
            })
            self.assertTrue((out / 'skin-defs.svg').read_text(encoding='utf-8').count('id="flowchart-'))
            pack = load_skin_pack(out)
            self.assertIn('flowchart', pack.manifest.families)

    def test_bake_bubble_trouble_stub_glyph_frontier(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'bt'
            manifest = bake_svg_skin_pack(
                SkinPackConfig(id='bt', surface='#edf1f7', ink='#253048', accent='#4459b8'),
                out,
                families=('chrome', 'glyph'),
                profile='june-bubble-trouble',
            )
            self.assertEqual(manifest.profile, 'june-bubble-trouble')
            self.assertEqual(set(manifest.families['glyph']), {
                'chamber', 'door', 'dive', 'bead', 'plaque', 'badge',
            })
            self.assertEqual(
                set(manifest.states['frontier']),
                {'idle', 'recent', 'occupied', 'running', 'failed'},
            )

    def test_bake_biscuitbox_desktop_minimum(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'bb'
            manifest = bake_svg_skin_pack(
                SkinPackConfig(id='bb', surface='#edf1f7', ink='#253048', accent='#4459b8'),
                out,
                families=('chrome',),
                profile='biscuitbox-desktop-v1',
            )
            self.assertEqual(manifest.profile, 'biscuitbox-desktop-v1')
            self.assertEqual(set(manifest.families['chrome']), {'window', 'button', 'launcher'})

    def test_packaged_family_packs_validate(self):
        expectations = {
            'flowchart-basic': ('chrome-basic', {'chrome', 'flowchart'}),
            'bubble-trouble': ('june-bubble-trouble', {'chrome', 'glyph'}),
            'biscuitbox-desktop': ('biscuitbox-desktop-v1', {'chrome'}),
        }
        for pack_id, (profile, families) in expectations.items():
            with self.subTest(pack_id=pack_id):
                pack = load_packaged_skin_pack(pack_id)
                self.assertEqual(pack.manifest.profile, profile)
                self.assertEqual(set(pack.manifest.families), families)

    def test_reject_incomplete_biscuitbox_and_frontier(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'partial'
            bake_svg_skin_pack(
                SkinPackConfig(id='partial', surface='#edf1f7', ink='#253048', accent='#4459b8'),
                out,
            )
            data = json.loads((out / 'manifest.json').read_text(encoding='utf-8'))
            data['profile'] = 'biscuitbox-desktop-v1'
            (out / 'manifest.json').write_text(json.dumps(data), encoding='utf-8')
            with self.assertRaises(SkinPackError) as raised:
                validate_skin_pack(out)
            self.assertIn('launcher', str(raised.exception))

    def test_profile_requirements_use_stripped_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'padded'
            bake_svg_skin_pack(
                SkinPackConfig(id='padded', surface='#edf1f7', ink='#253048', accent='#4459b8'),
                out,
            )
            data = json.loads((out / 'manifest.json').read_text(encoding='utf-8'))
            data['profile'] = ' biscuitbox-desktop-v1\n'
            (out / 'manifest.json').write_text(json.dumps(data), encoding='utf-8')
            with self.assertRaises(SkinPackError) as raised:
                validate_skin_pack(out)
            self.assertIn('launcher', str(raised.exception))
            data['profile'] = ' june-bubble-trouble '
            (out / 'manifest.json').write_text(json.dumps(data), encoding='utf-8')
            with self.assertRaises(SkinPackError) as raised:
                validate_skin_pack(out)
            message = str(raised.exception)
            self.assertTrue('glyph' in message or 'frontier' in message)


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
        with self.assertRaises(SkinPackError):
            plan_nine_slice(320, 200, 10, 0)
        with self.assertRaises(SkinPackError):
            plan_nine_slice(320, 200, 0, 16)
        pack = load_packaged_skin_pack('neutral')
        chrome = instantiate_chrome_window(pack, 'Title', 400, 240)
        self.assertTrue(any(getattr(item, 'role', '').startswith('chrome-window') for item in chrome))
        corner_pieces = [
            item for item in chrome
            if getattr(item, 'role', '') in {
                'chrome-window-nw', 'chrome-window-ne', 'chrome-window-sw', 'chrome-window-se',
            }
        ]
        self.assertFalse(corner_pieces)
        body = next(item for item in chrome if type(item).__name__ == 'Path' and item.fill)
        self.assertEqual(body.fill, pack.manifest.tokens['surface'])
        self.assertEqual(body.stroke, pack.manifest.tokens['edge_idle'])
        self.assertEqual(body.commands[0][0], 'M')
        self.assertTrue(any(cmd[0] == 'Q' for cmd in body.commands))

    def test_js_loader_enforces_profiles(self):
        source = (Path(__file__).resolve().parents[1] / 'js/svg-skin-pack/loader.js').read_text(encoding='utf-8')
        self.assertIn('assertProfileAndFamilies', source)
        self.assertIn('biscuitbox-desktop-v1', source)
        self.assertIn('june-bubble-trouble', source)
        self.assertIn('launcher', source)
        self.assertIn('states.frontier', source)


if __name__ == '__main__':
    unittest.main()
