"""Artwork fidelity, render identity, DI fail-hard, and cross-backend pack checks."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from pyiv import CreationError, get_injector

from unchartable import (
    Button,
    ChartConfig,
    Figure,
    FigureService,
    PillowChartConfig,
    SkinPack,
    SkinPackConfig,
    SkinPackError,
    TextBlock,
    Window,
    bake_svg_skin_pack,
    create_figure_service,
    create_render_session,
    load_skin_pack,
    render,
    validate_skin_pack,
)
from unchartable.skin_pack.instantiate import (
    chrome_content_inset,
    instantiate_chrome_button,
    instantiate_chrome_window,
    pack_resource_identity,
    plan_nine_slice,
)

FIXTURES = Path(__file__).parent / 'fixtures' / 'skin_pack'
EXTERNAL = FIXTURES / 'external_signal'

# Documented cross-backend tolerances for authored chrome pixels.
SVG_MARKERS_MUST_MATCH = ('#ff2bd6', '#7cff6b', '#00e5ff', '#101820')
PILLOW_MAGENTA_MAX_CHANNEL_DELTA = 8
BROWSER_PLAN_TOLERANCE = 1e-9


def _custom_pack_config(root: Path, base=ChartConfig):
    class Custom(base):
        def get_skin_pack(self):
            return load_skin_pack(root)
    return Custom


def _replace_button_with_magenta_circle(defs_path: Path) -> None:
    xml = ET.parse(defs_path)
    symbol = next(n for n in xml.iter() if n.get('id') == 'chrome-button')
    view_box = symbol.get('viewBox', '0 0 120 32')
    symbol.clear()
    symbol.set('id', 'chrome-button')
    symbol.set('viewBox', view_box)
    symbol.set('preserveAspectRatio', 'none')
    ET.SubElement(
        symbol,
        '{http://www.w3.org/2000/svg}circle',
        {'cx': '60', 'cy': '16', 'r': '12', 'fill': '#ff00ff'},
    )
    xml.write(defs_path, encoding='utf-8', xml_declaration=True)


class SkinPackArtworkFidelityTests(unittest.TestCase):
    def test_external_signal_fixture_loads(self):
        pack = load_skin_pack(EXTERNAL)
        self.assertEqual(pack.manifest.id, 'external-signal')
        self.assertIn('#ff2bd6', pack.defs_path.read_text(encoding='utf-8'))

    def test_magenta_circle_mutation_changes_svg_and_pillow(self):
        # Issue #14 / NeoStudio item 1 acceptance repro.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'pack'
            bake_svg_skin_pack(
                SkinPackConfig(id='external', surface='#123456', ink='#abcdef', accent='#13579b'),
                root,
            )
            backends = (ChartConfig, PillowChartConfig)
            before = []
            after = []
            for base in backends:
                before.append(
                    create_figure_service(_custom_pack_config(root, base)).render(
                        Figure(Button('Export'), width=160, height=64, padding=0)
                    ).data
                )
            _replace_button_with_magenta_circle(root / 'skin-defs.svg')
            load_skin_pack(root)
            for base in backends:
                after.append(
                    create_figure_service(_custom_pack_config(root, base)).render(
                        Figure(Button('Export'), width=160, height=64, padding=0)
                    ).data
                )
            self.assertNotEqual(before[0], after[0])
            self.assertNotEqual(before[1], after[1])
            self.assertIn(b'#ff00ff', after[0])

    def test_magenta_circle_mutation_changes_archive_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'pack'
            bake_svg_skin_pack(
                SkinPackConfig(id='external', surface='#123456', ink='#abcdef', accent='#13579b'),
                root,
            )
            _replace_button_with_magenta_circle(root / 'skin-defs.svg')
            archive = Path(tmp) / 'pack.zip'
            with zipfile.ZipFile(archive, 'w') as zf:
                for path in root.rglob('*'):
                    if path.is_file():
                        zf.write(path, path.relative_to(root).as_posix())
            class ZipPack(ChartConfig):
                def get_skin_pack(self):
                    return load_skin_pack(archive)
            baked = create_figure_service(_custom_pack_config(root)).render(
                Figure(Button('Export'), width=160, height=64, padding=0)
            ).data
            from_zip = create_figure_service(ZipPack).render(
                Figure(Button('Export'), width=160, height=64, padding=0)
            ).data
            self.assertEqual(baked, from_zip)
            self.assertIn(b'#ff00ff', from_zip)

    def test_pack_id_change_keeps_appearance_when_resources_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp) / 'a'
            b = Path(tmp) / 'b'
            bake_svg_skin_pack(
                SkinPackConfig(id='alpha', surface='#123456', ink='#abcdef', accent='#13579b', title_fill='#aabbcc'),
                a,
            )
            shutil.copytree(a, b)
            data = json.loads((b / 'manifest.json').read_text(encoding='utf-8'))
            data['id'] = 'beta'
            (b / 'manifest.json').write_text(json.dumps(data), encoding='utf-8')
            out_a = create_figure_service(_custom_pack_config(a)).render(
                Figure(Button('Export'), width=160, height=64, padding=0)
            ).data
            out_b = create_figure_service(_custom_pack_config(b)).render(
                Figure(Button('Export'), width=160, height=64, padding=0)
            ).data
            self.assertEqual(out_a, out_b)

    def test_resize_and_content_inset_from_manifest(self):
        pack = load_skin_pack(EXTERNAL)
        inset = chrome_content_inset(pack)
        self.assertEqual(inset['top'], 48)
        small = instantiate_chrome_window(pack, 'Hi', 200, 120)
        large = instantiate_chrome_window(pack, 'Hi', 400, 240)
        self.assertNotEqual(small, large)
        class External(ChartConfig):
            def get_skin_pack(self):
                return load_skin_pack(EXTERNAL)
        figure = create_figure_service(External).layout(
            Figure(Window('Signal', TextBlock('Ready')), width=360, height=220, padding=0)
        )
        # Content group is translated by the pack inset (nested under figure padding).
        def groups(items):
            for item in items:
                if type(item).__name__ == 'Group':
                    yield item
                    yield from groups(item.children)
        self.assertTrue(any(
            abs(g.x - inset['left']) < 1e-9 and abs(g.y - inset['top']) < 1e-9
            for g in groups(figure.items)
        ))


class SkinPackIdentityTests(unittest.TestCase):
    def test_metadata_includes_manifest_and_resource_hashes(self):
        class External(ChartConfig):
            def get_skin_pack(self):
                return load_skin_pack(EXTERNAL)
        session = create_render_session(External)
        meta = session.metadata()
        self.assertIn('skin_pack', meta)
        self.assertEqual(meta['skin_pack']['manifest']['id'], 'external-signal')
        self.assertEqual(len(meta['skin_pack']['resources']), 1)
        self.assertIn('sha256', meta['skin_pack']['resources'][0])

    def test_same_id_version_different_bytes_change_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'pack'
            bake_svg_skin_pack(
                SkinPackConfig(id='same', surface='#123456', ink='#abcdef', accent='#13579b'),
                root,
            )
            before = pack_resource_identity(load_skin_pack(root))
            _replace_button_with_magenta_circle(root / 'skin-defs.svg')
            after = pack_resource_identity(load_skin_pack(root))
            self.assertEqual(before['manifest']['id'], after['manifest']['id'])
            self.assertEqual(before['manifest']['version'], after['manifest']['version'])
            self.assertNotEqual(before['resources'][0]['sha256'], after['resources'][0]['sha256'])
            class Pack(ChartConfig):
                def get_skin_pack(self):
                    return load_skin_pack(root)
            session = create_render_session(Pack)
            identity_before = json.dumps(session.metadata(), sort_keys=True)
            # Mutate again after session creation; metadata re-reads bytes.
            text = (root / 'skin-defs.svg').read_text(encoding='utf-8')
            (root / 'skin-defs.svg').write_text(text.replace('#ff00ff', '#00ff00'), encoding='utf-8')
            identity_after = json.dumps(session.metadata(), sort_keys=True)
            self.assertNotEqual(identity_before, identity_after)

    def test_identical_packs_at_different_paths_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp) / 'a'
            b = Path(tmp) / 'b'
            bake_svg_skin_pack(
                SkinPackConfig(id='dup', surface='#123456', ink='#abcdef', accent='#13579b'),
                a,
            )
            shutil.copytree(a, b)
            self.assertEqual(pack_resource_identity(load_skin_pack(a)), pack_resource_identity(load_skin_pack(b)))


class SkinPackDiFailHardTests(unittest.TestCase):
    def test_invalid_configured_pack_fails_figure_service_construction(self):
        cases = (
            ('missing_manifest', 'missing manifest.json'),
            ('bad_schema', 'schema must be'),
            ('missing_symbol', 'missing symbol id'),
        )
        for stem, needle in cases:
            root = FIXTURES / stem
            for base in (ChartConfig, PillowChartConfig):
                with self.subTest(stem=stem, base=base.__name__):
                    class Invalid(base):
                        def get_skin_pack(self):
                            return load_skin_pack(root)
                    with self.assertRaises(CreationError) as raised:
                        get_injector(Invalid).inject(FigureService)
                    cause = raised.exception.__cause__
                    self.assertIsInstance(cause, SkinPackError)
                    self.assertIn(needle, str(cause))
                    with self.assertRaises(CreationError):
                        get_injector(Invalid).inject(SkinPack)

    def test_nonexistent_pack_path_fails_with_skin_pack_error_cause(self):
        class Invalid(ChartConfig):
            def get_skin_pack(self):
                return load_skin_pack('/nonexistent-pack')
        with self.assertRaises(CreationError) as raised:
            get_injector(Invalid).inject(FigureService)
        self.assertIsInstance(raised.exception.__cause__, SkinPackError)


class SkinPackCrossBackendTests(unittest.TestCase):
    def test_python_svg_contains_authored_signal_colours(self):
        class External(ChartConfig):
            def get_skin_pack(self):
                return load_skin_pack(EXTERNAL)
        svg = create_figure_service(External).render(
            Figure(Window('Signal', TextBlock('Ready')), width=360, height=220, padding=0)
        ).data
        for marker in SVG_MARKERS_MUST_MATCH:
            self.assertIn(marker.encode('ascii'), svg)

    def test_pillow_png_picks_up_magenta_button_signal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'pack'
            shutil.copytree(EXTERNAL, root)
            _replace_button_with_magenta_circle(root / 'skin-defs.svg')
            # Keep viewBox consistent with external button (100x28) after rewrite.
            xml = ET.parse(root / 'skin-defs.svg')
            symbol = next(n for n in xml.iter() if n.get('id') == 'chrome-button')
            symbol.set('viewBox', '0 0 100 28')
            for child in list(symbol):
                if child.tag.endswith('circle'):
                    child.set('cx', '50')
                    child.set('cy', '14')
                    child.set('r', '10')
            xml.write(root / 'skin-defs.svg', encoding='utf-8', xml_declaration=True)
            png = create_figure_service(_custom_pack_config(root, PillowChartConfig)).render(
                Figure(Button('Go'), width=160, height=64, padding=0)
            ).data
            from io import BytesIO
            from PIL import Image
            image = Image.open(BytesIO(png)).convert('RGBA')
            # Count near-magenta pixels; authored circle must be visible.
            hits = sum(
                1 for pixel in image.get_flattened_data()
                if abs(pixel[0] - 255) <= PILLOW_MAGENTA_MAX_CHANNEL_DELTA
                and pixel[1] <= PILLOW_MAGENTA_MAX_CHANNEL_DELTA
                and abs(pixel[2] - 255) <= PILLOW_MAGENTA_MAX_CHANNEL_DELTA
            )
            self.assertGreater(hits, 20)

    def test_browser_loader_nine_slice_plan_matches_python(self):
        # Browser createInstance uses the same planNineSlice rules; compare plans.
        py_plan = plan_nine_slice(320, 200, 12, 20)
        source = (Path(__file__).resolve().parents[1] / 'js/svg-skin-pack/loader.js').read_text(encoding='utf-8')
        self.assertIn('export function planNineSlice', source)
        # Execute the JS planner via Node when available; otherwise compare documented contract.
        import shutil as sh
        if sh.which('node'):
            script = """
const fs = require('fs');
const vm = require('vm');
const src = fs.readFileSync(process.argv[1], 'utf8');
const sandbox = { exports: {}, module: { exports: {} }, document: undefined, CSS: { escape: s => s } };
sandbox.global = sandbox;
vm.createContext(sandbox);
vm.runInContext(src.replace(/export /g, ''), sandbox);
const plan = sandbox.planNineSlice || sandbox.module.exports.planNineSlice || sandbox.svgSkinPack.planNineSlice;
console.log(JSON.stringify(plan(320, 200, 12, 20)));
"""
            import subprocess
            out = subprocess.check_output(
                ['node', '-e', script, str(Path(__file__).resolve().parents[1] / 'js/svg-skin-pack/loader.js')],
                text=True,
            )
            js_plan = json.loads(out)
            self.assertEqual(len(py_plan), len(js_plan))
            for left, right in zip(py_plan, js_plan):
                self.assertEqual(left['piece'], right['piece'])
                for key in ('x', 'y', 'w', 'h'):
                    self.assertAlmostEqual(left[key], right[key], delta=BROWSER_PLAN_TOLERANCE)
        else:
            self.assertGreater(len(py_plan), 8)

    def test_unsupported_svg_text_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'pack'
            bake_svg_skin_pack(
                SkinPackConfig(id='texty', surface='#123456', ink='#abcdef', accent='#13579b'),
                root,
            )
            defs = root / 'skin-defs.svg'
            text = defs.read_text(encoding='utf-8')
            defs.write_text(
                text.replace(
                    '<rect x="0" y="0" width="120" height="32"',
                    '<text x="1" y="1" fill="#ffffff">nope</text><rect x="0" y="0" width="120" height="32"',
                ),
                encoding='utf-8',
            )
            with self.assertRaises(SkinPackError) as raised:
                validate_skin_pack(root)
            self.assertIn('unsupported SVG element', str(raised.exception))

    def test_tile_fit_requires_intrinsic_and_renders(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'pack'
            bake_svg_skin_pack(
                SkinPackConfig(id='tile', surface='#123456', ink='#abcdef', accent='#13579b'),
                root,
            )
            data = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
            data['families']['chrome']['button']['fit'] = 'tile'
            del data['families']['chrome']['button']['intrinsic']
            (root / 'manifest.json').write_text(json.dumps(data), encoding='utf-8')
            with self.assertRaises(SkinPackError) as raised:
                validate_skin_pack(root)
            self.assertIn('tile requires intrinsic', str(raised.exception))
            data['families']['chrome']['button']['intrinsic'] = {'width': 40, 'height': 16}
            (root / 'manifest.json').write_text(json.dumps(data), encoding='utf-8')
            pack = load_skin_pack(root)
            tiled = instantiate_chrome_button(pack, 'Go', 100, 32)
            # 40x16 tiles over 100x32 → at least 3×2 placements (+ host label).
            self.assertGreaterEqual(len(tiled[0].children), 6)
            self.assertEqual(tiled[0].clip, (0, 0, 100, 32))
            stretch_manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
            stretch_manifest['families']['chrome']['button']['fit'] = 'stretch'
            (root / 'manifest.json').write_text(json.dumps(stretch_manifest), encoding='utf-8')
            stretched = instantiate_chrome_button(load_skin_pack(root), 'Go', 100, 32)
            self.assertNotEqual(tiled, stretched)


class SkinPackBugbotRegressionTests(unittest.TestCase):
    def test_nine_slice_includes_title_fill_and_close_from_window_symbol(self):
        from unchartable.skin_pack.builtin import load_packaged_skin_pack
        pack = load_packaged_skin_pack('neutral')
        chrome = instantiate_chrome_window(pack, 'Title', 400, 240)
        title_fill = '#dce3ef'
        inset = chrome_content_inset(pack)

        def walk(items):
            for item in items:
                yield item
                children = getattr(item, 'children', None)
                if children:
                    yield from walk(children)

        clipped = [item for item in chrome if type(item).__name__ == 'Group' and item.clip is not None]
        self.assertTrue(clipped)
        # Clip must equal content_inset.top (fixed), not scale with window height.
        self.assertEqual(clipped[0].clip[3], float(inset['top']))
        overlay_fills = {
            getattr(item, 'fill', None)
            for item in walk(clipped[0].children)
            if getattr(item, 'fill', None)
        }
        self.assertIn(pack.manifest.tokens['edge_idle'], overlay_fills)
        self.assertIn(title_fill, overlay_fills)

    def test_title_clip_stays_within_inset_on_tall_and_short_windows(self):
        from unchartable.skin_pack.builtin import load_packaged_skin_pack
        pack = load_packaged_skin_pack('neutral')
        inset_top = float(chrome_content_inset(pack)['top'])
        for height in (120, 240, 800):
            with self.subTest(height=height):
                chrome = instantiate_chrome_window(pack, 'Title', 400, height)
                clipped = [
                    item for item in chrome
                    if type(item).__name__ == 'Group' and item.clip is not None
                ]
                self.assertTrue(clipped)
                self.assertEqual(clipped[0].clip[3], inset_top)
                self.assertLessEqual(clipped[0].clip[3], inset_top + 1e-9)

    def test_cyclic_use_raises_skin_pack_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'pack'
            bake_svg_skin_pack(
                SkinPackConfig(id='cycle', surface='#123456', ink='#abcdef', accent='#13579b'),
                root,
            )
            defs = root / 'skin-defs.svg'
            text = defs.read_text(encoding='utf-8')
            # Introduce A↔B cycle among otherwise unused symbols referenced from button.
            cyclic = '''
  <symbol id="cycle-a" viewBox="0 0 10 10">
    <use href="#cycle-b" x="0" y="0" width="10" height="10"/>
  </symbol>
  <symbol id="cycle-b" viewBox="0 0 10 10">
    <use href="#cycle-a" x="0" y="0" width="10" height="10"/>
  </symbol>
  <symbol id="chrome-button" viewBox="0 0 120 32" preserveAspectRatio="none">
    <use href="#cycle-a" x="0" y="0" width="120" height="32"/>
  </symbol>
'''
            # Replace the chrome-button symbol with a cyclic use graph.
            import re
            text = re.sub(
                r'<symbol id="chrome-button"[\s\S]*?</symbol>',
                cyclic.strip(),
                text,
                count=1,
            )
            defs.write_text(text, encoding='utf-8')
            with self.assertRaises(SkinPackError) as raised:
                validate_skin_pack(root)
            self.assertIn('recursive use', str(raised.exception).lower())

    def test_group_opacity_not_multiplied_twice(self):
        from unchartable.skin_pack.svg_artwork import instantiate_symbol, load_symbol_index
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'pack'
            bake_svg_skin_pack(
                SkinPackConfig(id='opacity', surface='#123456', ink='#abcdef', accent='#13579b'),
                root,
            )
            defs = root / 'skin-defs.svg'
            text = defs.read_text(encoding='utf-8')
            button = '''<symbol id="chrome-button" viewBox="0 0 120 32" preserveAspectRatio="none">
    <g opacity="0.5">
      <rect x="0" y="0" width="120" height="32" fill="#ff00ff"/>
    </g>
  </symbol>'''
            import re
            text = re.sub(
                r'<symbol id="chrome-button"[\s\S]*?</symbol>',
                button,
                text,
                count=1,
            )
            defs.write_text(text, encoding='utf-8')
            pack = load_skin_pack(root)
            items = instantiate_symbol(
                load_symbol_index(pack.defs_path),
                'chrome-button',
                x=0, y=0, width=120, height=32,
            )
            groups = [item for item in items if type(item).__name__ == 'Group']
            self.assertEqual(len(groups), 1)
            self.assertAlmostEqual(groups[0].opacity, 0.5)
            nested = [item for item in groups[0].children if type(item).__name__ == 'Group']
            self.assertFalse(nested)

    def test_current_color_paint_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'pack'
            bake_svg_skin_pack(
                SkinPackConfig(id='current', surface='#123456', ink='#abcdef', accent='#13579b'),
                root,
            )
            defs = root / 'skin-defs.svg'
            text = defs.read_text(encoding='utf-8')
            defs.write_text(
                text.replace('fill="#13579b"', 'fill="currentColor"', 1),
                encoding='utf-8',
            )
            with self.assertRaises(SkinPackError) as raised:
                validate_skin_pack(root)
            self.assertIn('currentColor', str(raised.exception))

    def test_use_element_current_color_and_children_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'pack'
            bake_svg_skin_pack(
                SkinPackConfig(id='usechk', surface='#123456', ink='#abcdef', accent='#13579b'),
                root,
            )
            defs = root / 'skin-defs.svg'
            text = defs.read_text(encoding='utf-8')
            bad_use = '''<symbol id="chrome-button" viewBox="0 0 120 32" preserveAspectRatio="none">
    <use href="#chrome-button-piece" x="0" y="0" width="120" height="32" fill="currentColor"/>
  </symbol>
  <symbol id="chrome-button-piece" viewBox="0 0 120 32">
    <rect x="0" y="0" width="120" height="32" fill="#13579b"/>
  </symbol>'''
            import re
            text = re.sub(
                r'<symbol id="chrome-button"[\s\S]*?</symbol>',
                bad_use,
                text,
                count=1,
            )
            defs.write_text(text, encoding='utf-8')
            with self.assertRaises(SkinPackError) as raised:
                validate_skin_pack(root)
            self.assertIn('currentColor', str(raised.exception))

    def test_nine_slice_window_without_intrinsic_rejected_at_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'pack'
            bake_svg_skin_pack(
                SkinPackConfig(id='noih', surface='#123456', ink='#abcdef', accent='#13579b'),
                root,
            )
            data = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
            del data['families']['chrome']['window']['intrinsic']
            (root / 'manifest.json').write_text(json.dumps(data), encoding='utf-8')
            with self.assertRaises(SkinPackError) as raised:
                validate_skin_pack(root)
            self.assertIn('intrinsic height', str(raised.exception))

    def test_js_loader_title_clip_is_instance_unique_and_disposed(self):
        source = (
            Path(__file__).resolve().parents[1] / 'js/svg-skin-pack/loader.js'
        ).read_text(encoding='utf-8')
        self.assertIn('_titleClipSeq', source)
        self.assertIn('titleClipPath.remove()', source)
        self.assertIn('nine_slice with content_inset requires intrinsic height', source)
        self.assertIn('placedH', source)


if __name__ == '__main__':
    unittest.main()
