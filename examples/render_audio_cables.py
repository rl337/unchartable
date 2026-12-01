"""Quarter-inch cable connectors, rendered identically as vectors and bitmaps."""
from pathlib import Path
from pyiv import get_injector
from unchartable import (ChartConfig,PillowChartConfig,QuarterInchCableSkin,FigureService,
                         Figure,DirectedGraph,GraphNode,GraphPort,GraphEdge,GraphOptions)


def main():
    graph=DirectedGraph((
        GraphNode('guitar','Electric guitar',(GraphPort('out','out','output'),),'instrument-plucked-strings',position=(24,80)),
        GraphNode('amp','Amplifier',(GraphPort('in','in','input'),GraphPort('out','out','output')),'processor-amp',position=(470,170)),
        GraphNode('cabinet','Speaker cabinet',(GraphPort('in','in','input'),),'output-speaker',position=(916,80)),
    ),(GraphEdge('guitar','out','amp','in'),GraphEdge('amp','out','cabinet','in')),
        'Quarter-inch cables / square = source / triangle = target')
    out=Path('build/diagrams');out.mkdir(parents=True,exist_ok=True)
    for base,ext in ((ChartConfig,'svg'),(PillowChartConfig,'png')):
        class Config(base):
            def get_connection_skin(self):return QuarterInchCableSkin()
        result=get_injector(Config).inject(FigureService).render(Figure(graph,1180,460,padding=12))
        (out/f'audio-cables.{ext}').write_bytes(result.data)


if __name__=='__main__':main()
