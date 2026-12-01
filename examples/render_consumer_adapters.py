"""Render compatibility fixtures without installing or modifying consumer repos.

Optional --mock uses the larger NeoStudio desktop. Supply its original font files
and an explicit symbol fallback; fonts are never discovered or downloaded.
"""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace
from pyiv import get_injector
from unchartable import (ChartConfig, PillowChartConfig, SocialsChartService,
                         SocialsPanelService, SubmediantDiagramService,
                         NeoStudioSceneService)
from unchartable.font_provider import FontProvider


def record(value):
    if isinstance(value, dict):
        return SimpleNamespace(**{key: record(v) for key, v in value.items()})
    if isinstance(value, list):
        return tuple(record(v) for v in value)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mock', action='store_true')
    parser.add_argument('--ui-font', type=Path)
    parser.add_argument('--mono-font', type=Path)
    parser.add_argument('--symbol-font', type=Path)
    args = parser.parse_args()
    class Fonts(FontProvider):
        def path(self, family='sans-serif'):
            return (args.mono_font if family == 'monospace' else args.ui_font) or super().path(family)

        def fallback_paths(self, family='sans-serif'):
            return (args.symbol_font,) if args.symbol_font else ()

    fixtures = Path(__file__).resolve().parents[1]/'tests'/'fixtures'/'consumers'
    out = Path('build/consumers'); out.mkdir(parents=True, exist_ok=True)
    load = lambda name: json.loads((fixtures/name).read_text())
    for base, extension in ((ChartConfig, 'svg'), (PillowChartConfig, 'png')):
        class Config(base):
            def get_font_provider_class(self): return Fonts
        injector = get_injector(Config)
        outputs = {
            'socials-bars': injector.inject(SocialsChartService).render(
                {'headers': ['Quarter', 'Revenue', 'Cost'], 'rows': [['Q1', '12', '8'], ['Q2', '18', '10'], ['Q3', '15', '9']]},
                dict(type='bar', x='Quarter', series=['Revenue', 'Cost'], title='Quarterly comparison',
                     subtitle='Synthetic values for the Socials compatibility example.', source='Units: thousands', skin='dusk')),
            'socials-panels': injector.inject(SocialsPanelService).render(load('socials-panels.json'),
                dict(title='Audio analysis', subtitle='Synthetic observations; compatibility example.', skin='benthic', bandPalette='roy-g-biv')),
            'submediant-studio': injector.inject(SubmediantDiagramService).studio(record(load('submediant-ensemble.json'))),
            'neostudio-screen': injector.inject(NeoStudioSceneService).render(load('neostudio-mock.json' if args.mock else 'neostudio-linux.json')),
        }
        for name, result in outputs.items():
            path = out/f'{name}.{extension}'
            path.write_bytes(result.data)
            print(path)


if __name__ == '__main__':
    main()
