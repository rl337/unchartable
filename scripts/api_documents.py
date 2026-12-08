"""Build searchable public reference and standalone recipes from tested sources."""
import doctest
from html import escape
import inspect
from pathlib import Path
import re
import unchartable

API_GROUPS = {
    'Skin discovery': ('SkinRegistry','SkinSource','export_skin_library','skin_pack_palette'),
    'External desktop and instruments': ('bake_desktop_skin_pack','SkinSymbol','NumericValue','NumericWidget','ChoiceValue','SkinControl','SkinPanel','browser_loader_root','export_skin_pack'),
    'Compact observations': ('CompactWaveform','CompactSpectrum','CompactMeter'),
    'Measured graph metadata': ('GraphPlan','SymbolMetadata'),
    'Native figure composition': ('CompositionOptions','FigureComposer','create_figure_composer','RenderingService'),
    'Explicit scientific panels': ('ScientificPanels','ScientificPanel','PanelSeries','PanelScale','PanelMarker'),
    'Displays and indicators': ('SevenSegmentDisplay','ScreenPointer','ScreenCaret'),
    'Typed diagrams': ('TypedDiagram','DiagramNode','DiagramEdge','DiagramGroup','DiagramRegion'),
    'Literal source figures': ('CodeFigure','TokenSpan','syntax_spans'),
    'Reusable rendering': ('ResolvedSceneService','RenderSession','RenderCacheOptions','create_render_session'),
    'Scenes and typography': ('Scene', 'Text', 'Group', 'Rectangle', 'Circle', 'Polyline', 'SceneImage', 'SceneService', 'SceneLimits', 'create_scene_service', 'TextRun', 'TextLayout', 'FontProvider'),
    'Explained figures': ('CategoryShareRings', 'FigureAnnotation', 'AnnotatedFigure', 'GaussianScatter', 'gaussian_grid'),
    'Render and save': ('render', 'RenderedChart', 'ChartConfig', 'PillowChartConfig', 'create_chart_service', 'create_figure_service', 'ChartService', 'FigureService'),
    'Cartesian data and axes': ('Chart', 'Series', 'ChartKind', 'BarMode', 'Axis', 'Scale', 'Annotation'),
    'Radial charts': ('PieChart', 'DoughnutChart', 'RingChart'),
    'Scientific charts': ('Heatmap', 'ColorScale', 'PanelChart', 'waveform', 'spectrum', 'density', 'LevelMeter'),
    'Graphs': ('DirectedGraph', 'GraphNode', 'GraphPort', 'GraphEdge', 'SchematicSymbols'),
    'Additional composition': ('Component', 'TerminalView', 'Column', 'Row', 'TextBlock', 'Button', 'Desktop', 'PlacedWindow', 'MeasuredColumn', 'Sized', 'RichText', 'Span', 'ImageView', 'PathView', 'Path'),
    'Diagram extension points': ('ConnectionStyle', 'GraphLayout', 'GraphOptions', 'SchematicStyle', 'NodeShape', 'BombNodeShape', 'ConnectionPalette'),
    'Palette and signal helpers': ('PaletteSkin', 'palette_skin', 'dbfs'),
    'Composition and styling': ('Figure', 'ChartView', 'Grid', 'Window', 'Skin', 'WidgetSkin', 'AquaSkin', 'ConnectionSkin', 'FuseConnectionSkin', 'QuarterInchCableSkin'),
    'SVG Skin Pack v1': ('SkinPackConfig', 'SkinPack', 'SkinPackError', 'PackManifest', 'validate_skin_pack', 'load_skin_pack', 'bake_svg_skin_pack'),
}


def prose(text):
    """Render the limited heading/paragraph/code subset used in our recipe files."""
    lines = text.splitlines()
    result = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif i+1 < len(lines) and lines[i+1] and set(lines[i+1]) <= {'=', '-'}:
            result.append(f'<h2>{escape(line)}</h2>')
            i += 2
        elif line.startswith(('>>>', '...', '    ')):
            block = []
            while i < len(lines) and lines[i].strip():
                block.append(lines[i]); i += 1
            result.append('<pre><code>'+escape('\n'.join(block))+'</code></pre>')
        else:
            block = []
            while i < len(lines) and lines[i].strip():
                if i+1 < len(lines) and lines[i+1] and set(lines[i+1]) <= {'=', '-'}:
                    break
                block.append(lines[i]); i += 1
            result.append('<p>'+escape(' '.join(block))+'</p>')
    return ''.join(result)



def runnable_script(text):
    """Keep the complete render/save example, excluding doctest-only probes."""
    statements = []
    for case in doctest.DocTestParser().get_examples(text):
        statements.append(case.source.rstrip())
        if 'write_bytes(image.data)' in case.source:
            break
    return '\n'.join(statements)+'\n'


def reference(name):
    obj = getattr(unchartable, name)
    try:
        signature = str(inspect.signature(obj))
    except (ValueError, TypeError):
        signature = ''
    return f'<h2 id="api-{name}">{name}</h2><pre><code>{escape(name+signature)}</code></pre><pre class="reference">{escape(inspect.getdoc(obj) or "")}</pre>'


def build_api_pages(root, output, entries, page):
    install = '''<h2>Install and render</h2><p>Requires Python 3.11 or later. Install the released package:</p><pre><code>python -m pip install "unchartable==0.2.0"</code></pre><p>PNG needs the optional Pillow backend:</p><pre><code>python -m pip install "unchartable[pillow]==0.2.0"</code></pre>'''
    quickstart = '''<pre><code>from pathlib import Path
from unchartable import Chart, Series, render

chart = Chart(("Q1", "Q2"), (Series("Orders", (12, 18)),))
Path("build").mkdir(exist_ok=True)
Path("build/orders.svg").write_bytes(render(chart).data)</code></pre>'''
    targeted = {}
    for recipe in sorted((root / 'docs/reference/charts').glob('*.rst')):
        text = recipe.read_text(encoding='utf-8')
        api = re.search(r'^API: (\w+)$', text, re.M).group(1)
        code = runnable_script(text)
        targeted.setdefault(api, '<pre><code>'+escape(code)+'</code></pre>')
    links = []
    for title, names in API_GROUPS.items():
        links.append('<h2>'+escape(title)+'</h2><ul>'+''.join(f'<li><a href="api-{name}.html">{name}</a> — {escape((inspect.getdoc(getattr(unchartable, name)) or "").splitlines()[0])}</li>' for name in names)+'</ul>')
        for name in names:
            page(f'api-{name}.html', f'{name}: Python API',
                 'Constructor, parameters, validation and executable examples.',
                 install+targeted.get(name, quickstart)+reference(name)+'<p><a href="api.html">Complete API index</a> · <a href="index.html">Chart examples</a></p>')
    page('api.html', 'Python API reference',
         'Create data. Render an image. Save its bytes. Start with render(); use Config hooks when you need custom styling or services.',
         install+quickstart+'<p>Chart is the Cartesian data model. Radial charts, heatmaps and diagrams are components. render() accepts both, or an explicit Figure for composition and sizing. Returned data is bytes; filenames never choose the renderer.</p>'+''.join(links))
    downloads = output / 'recipes'
    downloads.mkdir(exist_ok=True)
    for entry in entries:
        path = root / 'docs/reference/charts' / f'{entry.slug}.rst'
        text = path.read_text(encoding='utf-8')
        # Fail the site build if a published example is broken.
        result = doctest.testfile(str(path), module_relative=False, verbose=False)
        if result.failed or not result.attempted:
            raise ValueError(f'Broken or empty chart recipe: {path}')
        code = runnable_script(text)
        (downloads / f'{entry.slug}.py').write_text(code, encoding='utf-8')
        # Preview exactly the recipe, rather than a different gallery dataset.
        recipe_image = root / 'build/examples' / f'{entry.slug}.svg'
        (output / 'assets' / f'recipe-{entry.slug}.svg').write_bytes(recipe_image.read_bytes())
        api = re.search(r'^API: (\w+)$', text, re.M).group(1)
        before, rest = text.split('Copy and run\n------------', 1)
        after = rest.split(f'API: {api}', 1)[1]
        content = ('<p><a href="#run-example">Jump to runnable example</a> · <a href="#api-'+api+'">Parameter reference</a></p><figure><img class="recipe-image" src="assets/recipe-'+entry.slug+'.svg" alt="'+escape(entry.title+' rendered by the complete example below')+'"></figure>'
                   +prose(before)+'<h2 id="run-example">Complete runnable script</h2><p>Save and run this as a Python file. All data is synthetic.</p><pre><code>'+escape(code)+'</code></pre>'
                   +f'<p><a href="recipes/{entry.slug}.py">Download Python script</a> · <a href="assets/recipe-{entry.slug}.svg">Open full-size SVG</a></p>'
                   +prose(after)+reference(api)+f'<p><a href="{entry.family}.html">Back to {entry.family} examples</a> · <a href="api.html">API index</a></p>')
        page(f'example-{entry.slug}.html', f'{entry.title} in Python', entry.description, content)
