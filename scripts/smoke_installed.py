"""Run with the fresh installation's Python, outside the source checkout."""
from io import BytesIO
from pathlib import Path
import argparse
import importlib.metadata
import sys
import xml.etree.ElementTree as ET


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--png', action='store_true')
    args = parser.parse_args()
    import unchartable as u
    from unchartable.font_provider import FontProvider
    location = Path(u.__file__).resolve()
    assert location.is_relative_to(Path(sys.prefix).resolve()), location
    assert 'site-packages' in location.parts, location
    assert all(hasattr(u, name) for name in u.__all__)
    assert Path(FontProvider().path()).is_file()
    assert Path(FontProvider().path('monospace')).is_file()
    assert u.SchematicSymbols().geometry('generator-sine')
    examples = (
        u.Chart(('A', 'B'), (u.Series('Count', (2, 3)),)),
        u.PieChart(('A', 'B'), (2, 3)),
        u.Heatmap(('A', 'B'), ('Row',), ((2, 3),)),
        u.DirectedGraph((u.GraphNode('a', 'Signal', symbol='generator-sine'),), ()),
    )
    for chart in examples:
        svg = u.render(chart)
        assert svg.media_type == 'image/svg+xml'
        tree = ET.fromstring(svg.data)
        assert tree.tag.endswith('svg') and len(list(tree.iter())) > 10
        if args.png:
            from PIL import Image
            png = u.render(chart, config=u.PillowChartConfig)
            assert png.media_type == 'image/png'
            image = Image.open(BytesIO(png.data))
            image.load()
            assert image.width >= 320 and image.height >= 320
    print(f'Installed {importlib.metadata.version("unchartable")} smoke passed: {location}')


if __name__ == '__main__':
    main()
