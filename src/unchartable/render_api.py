"""Convenient rendering through locally scoped, configurable pyiv services."""
from .chart_model import Chart
from .scene import Scene
from .components import Component, Figure
from .chart_config import ChartConfig, create_chart_service, create_figure_service
from .renderers.base import RenderedChart


def render(value: Chart | Figure | Component | Scene, *, config: type[ChartConfig] = ChartConfig) -> RenderedChart:
    """Render a chart, component or figure to self-contained image bytes.

    Parameters
    ----------
    value : Chart, Figure, Component or Scene
        A Chart retains its width/height. A Figure controls its own canvas,
        padding and background. A resolved Scene is validated before encoding.
        Any other component (for example PieChart,
        Heatmap or DirectedGraph) is wrapped in a default 1280-by-800 Figure
        with 24 units of padding. Wrap it explicitly to change these defaults.
    config : type[ChartConfig], keyword-only
        Composition-root class, not an instance. ChartConfig produces SVG;
        PillowChartConfig produces PNG and needs the ``pillow`` package extra.
        Subclasses customise services, fonts and skins through Config hooks.

    Returns
    -------
    RenderedChart
        ``data`` contains bytes; ``media_type`` identifies their format.
        Rendering performs no file writes and does not infer a format from a
        filename. Save ``data`` with pathlib.Path.write_bytes().

    Raises
    ------
    TypeError
        value is neither a Scene, Chart, Figure nor an object with callable arrange().
    ValueError
        Invalid model data, unsupported glyphs or insufficient layout space.
        Increase the Figure size or shorten labels when a viewport is too small.

    Examples
    --------
    Every import and input needed for this example is included:

    >>> from unchartable import Chart, Series, render
    >>> chart = Chart(('Jan', 'Feb'), (Series('Orders', (12, 18)),))
    >>> image = render(chart)
    >>> image.media_type
    'image/svg+xml'
    >>> import xml.etree.ElementTree as ET
    >>> ET.fromstring(image.data).tag.endswith('svg')
    True
    >>> from pathlib import Path
    >>> Path('build/doctest').mkdir(parents=True, exist_ok=True)
    >>> _ = Path('build/doctest/orders.svg').write_bytes(image.data)

    Radial charts use the same entry point:

    >>> from unchartable import PieChart, Figure
    >>> image = render(Figure(PieChart(('A', 'B'), (2, 3)), 700, 500))
    >>> ET.fromstring(image.data).attrib['width']
    '700'
    """
    from .scene import Scene
    from .chart_config import create_scene_service
    if isinstance(value, Scene):
        return create_scene_service(config).render(value)
    if isinstance(value, Chart):
        return create_chart_service(config).render(value)
    if not isinstance(value, Figure):
        if not callable(getattr(value, 'arrange', None)):
            raise TypeError('render expects Scene, Chart, Figure or Component with arrange()')
        service = create_figure_service(config)
        if callable(getattr(value, 'preferred_height', None)):
            from .components import LayoutContext
            import math
            context = LayoutContext(service.renderer, service.chart_layout, service.skin, service.graphs)
            height = max(64, math.ceil(value.preferred_height(context, 1232))+48)
            return service.render(Figure(value, height=height))
        value = Figure(value)
    return create_figure_service(config).render(value)
