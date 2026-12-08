"""Portable bubble artwork and reproducible distribution regressions."""
import json
from pathlib import Path
import tempfile
import unittest
from unchartable import load_skin_pack, export_skin_pack
from unchartable.skin_pack.bubble_trouble import bake_bubble_trouble


class BubbleTroubleTests(unittest.TestCase):
    def test_reproducible_complete_pack_and_zip(self):
        bundled = load_skin_pack('bubble-trouble')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bake_bubble_trouble(root / 'baked')
            for name in ('manifest.json', 'skin-defs.svg', 'LICENSE'):
                self.assertEqual((root / 'baked' / name).read_bytes(),
                                 (bundled.root / name).read_bytes())
            archive = export_skin_pack(bundled, root / 'bubble.skinpack')
            restored = load_skin_pack(archive)
            self.assertEqual(restored.manifest.profile, 'desktop-instruments-v1')
            self.assertEqual(set(restored.manifest.families),
                             {'chrome', 'instrument', 'glyph', 'flowchart', 'terrain'})
            self.assertLess(archive.stat().st_size, 100_000)

    def test_frontier_states_have_distinct_artwork(self):
        pack = load_skin_pack('bubble-trouble')
        manifest = json.loads((pack.root / 'manifest.json').read_text())
        states = manifest['families']['glyph']['chamber']['state_symbols']
        self.assertEqual(len({states[s] for s in
                              ('idle', 'recent', 'occupied', 'running', 'failed')}), 5)
        artwork = pack.defs_path.read_text()
        for colour in ('#281840', '#6850a0', '#b098dc'):
            self.assertIn(colour, artwork)
        for unsupported in ('<filter', '<linearGradient', '<radialGradient', '<image'):
            self.assertNotIn(unsupported, artwork)

    def test_red_nucleus_tracks_knob_value_and_omits_missing(self):
        from io import BytesIO
        from PIL import Image
        from unchartable import Figure, NumericWidget, NumericValue, PillowChartConfig, render
        pack = load_skin_pack('bubble-trouble')
        class Config(PillowChartConfig):
            def get_skin_pack(self):return pack
        positions = []
        for value in (0, 50, 100, None):
            result = render(Figure(NumericWidget('position', NumericValue(value, 0, 100),
                                                'knob'), 128, 168, padding=0), config=Config)
            image = Image.open(BytesIO(result.data)).convert('RGB')
            points = [(x,y) for y in range(128) for x in range(128)
                      if (lambda c: c[0] > 140 and c[0] > c[1]*1.5 and c[1] < 150)(image.getpixel((x,y)))]
            if value is None:
                self.assertFalse(points)
            else:
                self.assertTrue(points)
                positions.append(tuple(sum(p[i] for p in points)/len(points) for i in (0,1)))
        self.assertLess(positions[0][0], positions[1][0])
        self.assertLess(positions[1][0], positions[2][0])
        self.assertGreater(positions[0][1], positions[1][1])
        self.assertGreater(positions[2][1], positions[1][1])


    def test_native_tile_title_and_resize_geometry(self):
        import xml.etree.ElementTree as ET
        from unchartable.skin_pack.bubble_trouble import art, terrain, RAMPS
        pack=load_skin_pack('bubble-trouble');chrome=pack.manifest.families['chrome']
        self.assertEqual(chrome['desktop'].fit,'tile')
        self.assertEqual((chrome['resize_grip'].intrinsic_width,chrome['resize_grip'].intrinsic_height),(32,32))
        for state in ('normal','active','running','pressed','inactive'):
            self.assertEqual('#b9a0d0' in art('title_bar',320,40,RAMPS[state],state),state=='active')
        for seed in range(3):
            tile=ET.fromstring('<g>'+terrain(128,128,RAMPS['normal'],seed,True)+'</g>')
            for use in tile.iter('use'):
                for position,extent in (('x','width'),('y','height')):
                    self.assertGreaterEqual(float(use.get(position)),0)
                    self.assertLessEqual(float(use.get(position))+float(use.get(extent)),128)
        self.assertIn('opacity="0.35"',art('desktop',128,128,RAMPS['normal']))
