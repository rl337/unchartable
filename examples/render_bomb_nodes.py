"""The same fuse connected to regular, round, and rounded rectangle nodes."""
from pathlib import Path
from pyiv import get_injector
from unchartable import (ChartConfig, PillowChartConfig, FigureService, Figure, Column,
                         DirectedGraph, GraphNode, GraphPort, GraphEdge,
                         FuseConnectionSkin, BombNodeShape, GraphOptions)


def graph(shape, title):
    return DirectedGraph((
        GraphNode('source','Trigger',(GraphPort('out','out'),),'generator-impulse'),
        GraphNode('destination','Release job',(GraphPort('in','in'),),
                  symbol='processor-mixer' if shape is None else None,shape=shape),
    ),(GraphEdge('source','out','destination','in'),),title)


def main():
    content=Column((graph(None,'Regular node / fuse socket'),
                    graph(BombNodeShape(),'Round bomb / labelled node'),
                    graph(BombNodeShape(rounded_rectangle=True),'Rounded rectangle bomb / labelled node')),gap=16)
    out=Path('build/diagrams');out.mkdir(parents=True,exist_ok=True)
    for base,ext in ((ChartConfig,'svg'),(PillowChartConfig,'png')):
        class Config(base):
            def get_connection_skin(self):return FuseConnectionSkin(.6)
            def get_graph_options(self):return GraphOptions(column_gap=400)
        result=get_injector(Config).inject(FigureService).render(Figure(content,930,1170,padding=12))
        (out/f'bomb-nodes.{ext}').write_bytes(result.data)


if __name__=='__main__':main()
