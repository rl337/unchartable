"""Render a Submediant equipment studio's actual routed signal graph.

Run in an environment with both projects installed, passing a Submediant
equipment studio descriptor as the first argument.
"""
from pathlib import Path
import sys
from pyiv import get_injector
from submediant.equipment_model import EquipmentStudioDefinition
from unchartable import Figure, FigureService, ChartConfig, PillowChartConfig, studio_graph


def main():
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python examples/render_submediant_studio.py STUDIO.equipment.json')
    studio = EquipmentStudioDefinition.load(sys.argv[1])
    graph = studio_graph(studio)
    out = Path('build/audio-graphs')
    out.mkdir(parents=True, exist_ok=True)
    for config, extension in ((ChartConfig, 'svg'), (PillowChartConfig, 'png')):
        result = get_injector(config).inject(FigureService).render(Figure(graph, 1900, 1450))
        path = out / f'{studio.id}-routing.{extension}'
        path.write_bytes(result.data)
        print(path)


if __name__ == '__main__':
    main()
