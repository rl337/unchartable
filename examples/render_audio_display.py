"""Export a chart and a level meter in a static desktop mockup."""
from pathlib import Path
from pyiv import get_injector
from unchartable import (Chart, Series, ChartView, ChartConfig, PillowChartConfig,
                         Figure, FigureService, Window, Desktop, PlacedWindow,
                         LevelMeter, dbfs)


def main():
    chart = Chart(categories=('Intro', 'Verse', 'Chorus', 'Outro'),
                  series=(Series('Peak', (-14, -8, -4, -10)),), title='Track levels')
    desktop = Desktop((
        PlacedWindow(Window('Track overview', ChartView(chart)), 30, 56, 670, 450),
        PlacedWindow(Window('Levels', LevelMeter((dbfs(.5), dbfs(.35)), ('L', 'R'), peaks=(-3, -5))),
                     720, 100, 270, 360),
    ), menu_title='Unchartable Studio')
    out = Path('build/audio-graphs')
    out.mkdir(parents=True, exist_ok=True)
    for config, suffix in ((ChartConfig, 'svg'), (PillowChartConfig, 'png')):
        result = get_injector(config).inject(FigureService).render(Figure(desktop, 1024, 560, padding=0))
        (out / f'audio-desktop.{suffix}').write_bytes(result.data)


if __name__ == '__main__':
    main()
