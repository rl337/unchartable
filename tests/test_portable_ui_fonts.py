"""Portable UI glyph coverage and real Python rendering across bundled skins."""
import unittest
import json
from pathlib import Path
from unchartable import FontProvider,TextLayout,Figure,Text,ChartConfig,PillowChartConfig,load_skin_pack,render
from fontTools.ttLib import TTFont

SYMBOLS='▸▾▴◂▶▼▲◀✓✕×−+…→←↑↓↗↘⚠☑☐●○■□⏵⏸⏹⌘⌥⇧⌄⌃'

class PortableUIFontsTests(unittest.TestCase):
    def test_packaged_glyph_coverage_and_styles(self):
        provider=FontProvider();layout=TextLayout(provider)
        for family in ('sans-serif','monospace','serif'):
            cmap=set()
            for p in (provider.resolve(family),*provider.fallback_paths(family)):
                with TTFont(p) as font:cmap.update(font.getBestCmap())
            self.assertFalse(set(map(ord,SYMBOLS))-cmap)
            for weight,style in ((400,'normal'),(700,'normal'),(400,'italic')):
                run=layout.shape(SYMBOLS,18,family,weight=weight,style=style)
                self.assertTrue(run.commands)
                self.assertGreater(run.width,100)

    def test_glyphs_render_in_both_backends_for_all_bundled_skins(self):
        root=Path(__file__).parents[1]/'src/unchartable/data/skins'
        class Labels:
            def arrange(self,c,w,h):
                return (Text(8,8,SYMBOLS,c.skin_pack.manifest.tokens['ink'],16),
                        Text(8,40,SYMBOLS,c.skin_pack.manifest.tokens['ink'],16,family='monospace'))
        for entry in json.loads((root/'skins.json').read_text())['skins']:
            pack=load_skin_pack(entry['id'])
            for base in (ChartConfig,PillowChartConfig):
                with self.subTest(skin=entry['id'],backend=base.__name__):
                    class Config(base):
                        def get_skin_pack(self):return pack
                    result=render(Figure(Labels(),800,80,padding=0),config=Config)
                    self.assertGreater(len(result.data),100)
