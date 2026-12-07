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
