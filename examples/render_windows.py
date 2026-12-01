"""Static chart windows for blog posts; no NeoStudio or video runtime."""
from pathlib import Path
from pyiv import get_injector
from unchartable import (
    Chart, Series, ChartKind, Figure, Window, ChartView, TerminalView, Column,
    FigureService, ChartConfig, PillowChartConfig, WidgetSkin, AquaSkin,
)


def main():
    out = Path('build/windows')
    out.mkdir(parents=True, exist_ok=True)
    chart = Chart(
        ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'),
        (Series('Measured', (12, 19, 17, 27, 31, 38)), Series('Reference', (10, 16, 22, 25, 28, 34))),
        kind=ChartKind.LINE, title='Signal comparison',
        y_label='Amplitude (arbitrary units)', x_label='Synthetic observations / 2026',
    )
    content = Column((ChartView(chart), TerminalView((
        '$ python compare.py --series measured reference',
        'Loaded 6 observations per series.',
        'Chart layout: shared axes / explicit units',
        'Rendered with Unchartable. No screenshot required.',
    ))), weights=(4, 1), gap=18)
    for name, skin in (('neutral', WidgetSkin), ('aqua', AquaSkin)):
        for base, extension in ((ChartConfig, 'svg'), (PillowChartConfig, 'png')):
            class Config(base):
                def get_widget_skin(self):
                    return skin()
            service = get_injector(Config).inject(FigureService)
            figure = Figure(Window('Signal inspector', content), 1280, 900, '#c6d8e8', 44)
            (out / f'{name}.{extension}').write_bytes(service.render(figure).data)
            if extension == 'png':
                transparent = Figure(Window('Signal inspector', content), 1280, 900, padding=44)
                (out / f'{name}-transparent.png').write_bytes(service.render(transparent).data)


if __name__ == '__main__':
    main()
