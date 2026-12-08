"""Public gallery coverage and real rendered asset/link checks."""
import importlib.util
from html.parser import HTMLParser
from pathlib import Path
import sys
import runpy
import unittest
import xml.etree.ElementTree as ET
from unchartable import ChartKind, ConnectionStyle, SkinRegistry
from unchartable.widget_skin import NAMED_PALETTES as PALETTES

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'examples'))
from site_gallery import examples


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []
        self.alts = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a':
            self.targets.append(attrs.get('href', ''))
        if tag == 'img':
            self.targets.append(attrs.get('src', ''))
            self.alts.append(attrs.get('alt', ''))


class GalleryTests(unittest.TestCase):
    def test_inventory_and_standalone_native_recipes(self):
        import unchartable
        from rendering_inventory import CAPABILITIES
        from capability_gallery import RECIPES
        slugs = {e.slug for e in examples()}
        for capability, apis, samples in CAPABILITIES:
            with self.subTest(capability=capability):
                self.assertTrue(samples)
                self.assertFalse(set(samples)-slugs)
                self.assertFalse(set(apis)-set(unchartable.__all__))
        covered = {name for _, apis, _ in CAPABILITIES for name in apis}
        renderables = {name for name in unchartable.__all__ if hasattr(getattr(unchartable,name),'arrange')} - {'Component'}
        self.assertFalse(renderables-covered, 'New renderable APIs need gallery inventory coverage')
        for recipe in RECIPES:
            text = (ROOT / 'docs/reference/charts' / (recipe.slug+'.rst')).read_text(encoding='utf-8')
            import doctest
            statements = '\n'.join(e.source.rstrip() for e in doctest.DocTestParser().get_examples(text))
            self.assertIn('\n'.join(line for line in recipe.source.splitlines() if not line.lstrip().startswith('#')), statements)
            self.assertNotIn('compat', recipe.source)

    def test_supported_kinds_and_skins_have_examples(self):
        entries = tuple(examples())
        slugs = {e.slug for e in entries}
        expected = {'digital-display-neutral', 'typed-flow', 'code-watercolor', 'typed-composition', 'typed-implementation', 'digital-display-aqua', 'screen-indicators-neutral', 'code-dusk', 'typed-injection', 'code-skittles', 'code-benthic', 'code-literal', 'code-markdown', 'typed-association', 'typed-signal', 'screen-indicators-aqua', 'code-columns', 'typed-regions-paired', 'typed-regions-radial', 'typed-dependency', 'code-yaml', 'typed-class'}
        expected |= {f'external-{s.id}' for s in SkinRegistry().discover()
                     if s.profile == 'desktop-instruments-v1'}
        expected |= {kind.value for kind in ChartKind}
        expected |= {f'skin-{name}' for name in PALETTES}
        expected |= {f'line-{style.value}' for style in ConnectionStyle}
        expected |= {f'category-rings-{name}' for name in PALETTES}
        expected |= {f'gaussian-{name}' for name in PALETTES}
        expected |= {'gaussian-density', 'gaussian-circles', 'gaussian-both', 'annotated-figure', 'rings-zero-cutout'}
        expected |= {'pie', 'doughnut', 'rings', 'heatmap', 'density', 'waveform',
                     'spectrum', 'panels', 'meter', 'directed', 'schematic',
                     'skin-neutral', 'skin-aqua', 'connection-arrows',
                     'connection-fuse', 'connection-cable'}
        self.assertFalse(expected - slugs, expected - slugs)
        self.assertEqual(len(slugs), len(entries))

    def test_build_renders_examples_and_links_resolve(self):
        spec = importlib.util.spec_from_file_location('gallery_builder', ROOT / 'scripts/build_site.py')
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        stale = ROOT / 'build/site/obsolete-release-page.html'
        stale.parent.mkdir(parents=True, exist_ok=True)
        stale.write_text('Obsolete generated page')
        builder.main()
        self.assertFalse(stale.exists())
        output = ROOT / 'build/site'
        for example in examples():
            self.assertTrue((output / f'example-{example.slug}.html').is_file())
            self.assertTrue((output / 'recipes' / f'{example.slug}.py').is_file())
            runpy.run_path(str(output / 'recipes' / f'{example.slug}.py'), run_name='__main__')
            self.assertEqual((output / 'assets' / f'recipe-{example.slug}.svg').read_bytes(),
                             (ROOT / 'build/examples' / f'{example.slug}.svg').read_bytes())
            svg = ET.parse(output / 'assets' / f'{example.slug}.svg').getroot()
            self.assertTrue(svg.tag.endswith('svg'))
            self.assertGreater(len(list(svg.iter())), 10)
        self.assertTrue((output/'skin-playground.js').is_file())
        self.assertIn('id="desktop"',(output/'skin-playground.html').read_text(encoding='utf-8'))
        for html_path in output.glob('*.html'):
            text = html_path.read_text(encoding='utf-8')
            parser = Links()
            parser.feed(text)
            if not html_path.name.startswith('api') and html_path.name!='skin-playground.html':
                self.assertTrue(parser.alts, html_path.name)
            self.assertTrue(all(parser.alts))
            for target in parser.targets:
                if not target.startswith(('https:', '#')):
                    self.assertTrue((output / target.split('#')[0]).is_file(), target)
            # Named recreated resource packs are public IDs, not consumer adapters.
            public_text = text.lower()
            for pack_id in ('neostudio-macos','neostudio-linux','neostudio-vscode','neostudio-lm-studio'):
                public_text = public_text.replace(pack_id, '')
            for forbidden in ('submediant', 'neostudio', 'socials'):
                self.assertNotIn(forbidden, public_text)
