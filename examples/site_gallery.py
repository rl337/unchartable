"""Deterministic examples for the public gallery; all observations are synthetic."""
from dataclasses import dataclass, replace
import math
from unchartable import (
    CategoryShareRings, GaussianScatter, FigureAnnotation, AnnotatedFigure,
    Chart, Series, ChartKind, BarMode, ChartView, Figure, Grid, Window,
    WidgetSkin, AquaSkin, PieChart, DoughnutChart, RingChart, Heatmap,
    PanelChart, waveform, spectrum, density, LevelMeter, DirectedGraph,
    GraphNode, GraphPort, GraphEdge, ConnectionStyle, ConnectionSkin,
    FuseConnectionSkin, QuarterInchCableSkin, SchematicSymbols, SchematicStyle,
)
from unchartable.widget_skin import NAMED_PALETTES as PALETTES
from unchartable import palette_skin
from unchartable.scene import Group, Text


@dataclass(frozen=True)
class Example:
    slug: str
    family: str
    title: str
    description: str
    figure: object
    skin: WidgetSkin = WidgetSkin()
    connection: ConnectionSkin | None = None


class LightSymbolSkin(WidgetSkin):
    def schematic_style(self):
        return SchematicStyle('#253048', '#ffffff', '#dfe3ec', 1)


class DarkSymbolSkin(WidgetSkin):
    def schematic_style(self):
        return SchematicStyle('#f5dc90', '#141c30', '#708090', 3, 2)


class SymbolSheet:
    def arrange(self, context, width, height):
        names = SchematicSymbols().ids
        columns = 5
        rows = math.ceil(len(names) / columns)
        items = []
        for i, name in enumerate(names):
            x = (i % columns + .5) * width / columns
            y = (i // columns) * height / rows
            items.extend((Group(context.graphs.symbols.geometry(name, style=context.skin.schematic_style()), x-32, y+10),
                          Text(x, y+85, name, context.skin.ink, 10, 'middle')))
        return tuple(items)


def routing(symbols=False, style=ConnectionStyle.ELECTRICAL):
    return DirectedGraph((
        GraphNode('source', 'Source', (GraphPort('out', 'out', 'signal'),), 'generator-sine' if symbols else None),
        GraphNode('process', 'Processor', (GraphPort('in', 'in', 'signal'), GraphPort('out', 'out', 'result')), 'processor-compressor' if symbols else None),
        GraphNode('output', 'Output', (GraphPort('in', 'in', 'result'),), 'output-speaker' if symbols else None),
    ), (GraphEdge('source', 'out', 'process', 'in', style=style),
        GraphEdge('process', 'out', 'output', 'in', style=style)), 'Signal routing')


def examples():
    base = Chart(('Q1', 'Q2', 'Q3', 'Q4'),
                 (Series('North', (12, 18, 15, 25)), Series('South', (8, 10, 19, 14))),
                 title='Quarterly observations', y_label='Units')
    def entry(slug, family, title, description, component, **kwargs):
        if isinstance(component, Chart):
            component = ChartView(component)
        return Example(slug, family, title, description,
                       Figure(component, 1000, 800 if isinstance(component, PanelChart) else (360 if isinstance(component, DirectedGraph) else 640), '#ffffff', padding=24), **kwargs)
    for kind in ChartKind:
        yield entry(kind.value, 'cartesian', kind.value.title(),
                    {'bar': 'Compare values across categories.', 'line': 'Follow changes across ordered observations.',
                     'area': 'Compare filled trends on a shared scale.', 'scatter': 'Explore relationships between numeric coordinates.'}[kind.value],
                    replace(base, kind=kind, x_values=(1, 2, 4, 8) if kind == ChartKind.SCATTER else None))
    for kind in (ChartKind.BAR, ChartKind.AREA):
        for mode in (BarMode.STACKED, BarMode.SHARE):
            yield entry(f'{kind.value}-{mode.value}', 'cartesian', f'{mode.value.title()} {kind.value}',
                        'Show contributions to totals.' if mode == BarMode.STACKED else 'Compare proportions normalised to each total.',
                        replace(base, kind=kind, bar_mode=mode))
    yield entry('mixed', 'cartesian', 'Bars and lines', 'Combine series geometries on a shared axis.',
                replace(base, series=(base.series[0], replace(base.series[1], kind='line'))))
    yield entry('bubble', 'cartesian', 'Bubble', 'Marker area encodes a third observation.',
                replace(base, kind='scatter', x_values=(1, 2, 4, 8), series=(replace(base.series[0], sizes=(70, 250, 500, 900)),)))
    for slug, cls in (('pie', PieChart), ('doughnut', DoughnutChart)):
        yield entry(slug, 'radial', slug.title(), 'Read parts of a single whole.', cls(('North', 'South', 'West'), (4, 3, 2), title='Regional share'))
    yield entry('rings', 'radial', 'Dataset rings', 'Compare category proportions across multiple datasets.',
                RingChart(base.categories, base.series, title='Regional proportions'))
    signal = waveform(tuple(math.sin(i*.13)*math.exp(-i/300) for i in range(400)), 400, title='Decaying signal')
    yield entry('waveform', 'scientific', 'Waveform', 'Show sampled amplitude against time.', signal)
    yield entry('spectrum', 'scientific', 'Spectrum', 'Show supplied magnitudes on a logarithmic frequency axis.',
                spectrum((20, 50, 100, 200, 500, 1000, 5000), (1, 3, 8, 5, 2, 1, .2), title='Frequency magnitudes'))
    yield entry('heatmap', 'scientific', 'Heatmap', 'Encode a labelled matrix with colour.',
                Heatmap(('Low', 'Mid', 'High'), ('A', 'B', 'C'), ((.8,.4,.1),(.2,.9,.3),(.1,.5,.8)), title='Band energy', show_values=True))
    yield entry('density', 'scientific', 'Binned density', 'Count observations in two-dimensional bins; not a smoothed density estimate.',
                density(tuple(math.sin(i*.7) for i in range(200)), tuple(math.cos(i*.31) for i in range(200)), bins=(8,6)))
    yield entry('panels', 'scientific', 'Shared-axis panels', 'Align multiple measurements for comparison.', PanelChart((base, replace(base, kind='line'))))
    yield entry('meter', 'scientific', 'Level meter', 'Display channel levels and peak markers in dBFS.', LevelMeter((-18,-9,-24), ('Left','Right','Aux'), peaks=(-10,-3,-17)))
    yield entry('directed', 'diagrams', 'Directed graph', 'Connect explicit input and output ports.', routing())
    yield entry('schematic', 'diagrams', 'Schematic graph', 'Use symbols to describe the role of each node.', routing(True))
    yield Example('symbols', 'diagrams', 'Symbol vocabulary', 'Every built-in schematic symbol, drawn by the library.',
                  Figure(SymbolSheet(), 1300, max(640, math.ceil(len(SchematicSymbols().ids)/5)*115), '#ffffff', padding=24))
    yield entry('grid', 'composition', 'Chart grid', 'Arrange independent views in one figure.', Grid((ChartView(base), PieChart(('A','B','C'),(4,3,2))), columns=2))
    yield entry('window', 'composition', 'Chart window', 'Embed a chart inside static window chrome.', Window('Quarterly report', ChartView(base)))
    for name, skin in (('neutral', WidgetSkin()), ('aqua', AquaSkin()), *((name, palette_skin(name)) for name in PALETTES)):
        yield entry(f'skin-{name}', 'skins', name.title(), 'The same observations, with a different visual skin.', Window('Quarterly report', ChartView(base)) if name in ('neutral', 'aqua') else base, skin=skin)
    for name, connection in (('arrows', ConnectionSkin()), ('fuse', FuseConnectionSkin(.55)), ('cable', QuarterInchCableSkin())):
        yield entry(f'connection-{name}', 'skins', f'{name.title()} connections', 'The same routing with a different connection skin.', routing(), connection=connection)
    for name, skin in (('light-symbols', LightSymbolSkin()), ('dark-symbols', DarkSymbolSkin())):
        yield entry(f'skin-{name}', 'skins', name.replace('-', ' ').title(), 'Schematic symbols with coordinated colours and stroke weights.', routing(True), skin=skin)
    for style in ConnectionStyle:
        yield entry(f'line-{style.value}', 'diagrams', style.value.replace('-', ' ').title(), 'A distinct line vocabulary for this connection meaning.', routing(style=style))

    for name in PALETTES:
        yield entry(f'category-rings-{name}', 'radial', f'Category shares: {name}',
                    'Each ring uses the same denominator; muted arcs show the remainder.',
                    CategoryShareRings(('A','B','C'), (2,3,5), title='Shares of ten'), skin=palette_skin(name))
        yield entry(f'gaussian-{name}', 'scientific', f'Gaussian density: {name}',
                    'Displayed-axis density and highlighted observations with explicit keys.',
                    GaussianScatter((1,2,3,4,5),(2,4,3,5,4),groups=('A','B','A','B','A'),highlighted=('A',),sizes=(1,2,3,4,5)),skin=palette_skin(name))
    for mode in ('density','circles','both'):
        yield entry(f'gaussian-{mode}', 'scientific', f'Gaussian scatter: {mode}',
                    'Relative Gaussian density, observations, or their combination.',
                    GaussianScatter((1,2,3,4,5),(2,4,3,5,4),mode=mode))
    yield entry('annotated-figure', 'composition', 'Explained figure',
                'Measured legends, notes and scales alongside a chart.',
                AnnotatedFigure(PieChart(('A','B'),(2,3)),
                    (FigureAnnotation('Synthetic observations; all quantities share one denominator.'),
                     FigureAnnotation('A','legend'),FigureAnnotation('Relative scale','scale',(0,1))),title='An explained comparison'))
    yield entry('rings-zero-cutout', 'radial', 'Dataset rings with filled centre',
                'Multiple independently normalised datasets with a filled innermost ring.',
                RingChart(('A','B'),(Series('Now',(2,3)),Series('Before',(3,2))),hole=0))

    from release_gallery import remaining_examples
    yield from remaining_examples(Example)

    import adoption_gallery
    from capability_gallery import capability_examples
    yield from capability_examples(Example)
