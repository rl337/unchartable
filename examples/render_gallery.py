"""Create reproducible SVG/PNG examples; no browser or external data required."""
from pathlib import Path
from unchartable import Chart, Series, ChartKind, BarMode, create_chart_service, PillowChartConfig


def main():
    output = Path('build/gallery')
    output.mkdir(parents=True, exist_ok=True)
    for kind in ChartKind:
        chart = Chart(('Q1', 'Q2', 'Q3', 'Q4'), (Series('North', (12, -4, 18, 23)), Series('South', (8, 6, 14, 17))), kind=kind, title=f'{kind.value.title()}: quarterly change (synthetic)', x_label='Quarter', y_label='Change in units')
        for service, suffix in ((create_chart_service(), 'svg'), (create_chart_service(PillowChartConfig), 'png')):
            (output / f'{kind.value}.{suffix}').write_bytes(service.render(chart).data)
    chart = Chart(('Q1', 'Q2', 'Q3'), (Series('North', (1, 2, 3)), Series('South', (3, 2, 1))), bar_mode=BarMode.SHARE, title='Regional share (synthetic)', y_label='Share of total')
    (output / 'share.png').write_bytes(create_chart_service(PillowChartConfig).render(chart).data)


if __name__ == '__main__':
    main()
