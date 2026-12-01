"""A playful connection skin, exported through the SVG and Pillow renderers."""
from pathlib import Path
from pyiv import get_injector
from unchartable import (ChartConfig, PillowChartConfig, FigureService, Figure,
                         DirectedGraph, GraphNode, GraphPort, GraphEdge,
                         FuseConnectionSkin, SchematicStyle, ConnectionStyle)
from unchartable.scene import Scene, Rectangle, Circle, Text


class FuseConfig(ChartConfig):
    def get_connection_skin(self):
        return FuseConnectionSkin(progress=.6)


def preview():
    paint=SchematicStyle(background='#fff8eb')
    items=[Rectangle(0,0,1120,620,paint.background),
           Text(48,32,'A connection with a little suspense', '#3a3439',30),
           Text(48,78,'Charred behind the flame. Fresh cord ahead. A socket at the destination.', '#786b60',16)]
    for row,(progress,caption) in enumerate(((.3,'Just lit'),(.7,'Getting closer'),(1.,'Burned through'))):
        y=200+row*160
        items.extend((Text(48,y-62,caption,'#786b60',15),
                      Rectangle(48,y-22,120,44,'#eee2ce',radius=12),Text(108,y-8,'Source','#3a3439',16,'middle')))
        items.extend(FuseConnectionSkin(progress=progress).geometry(((168,y),(948,y)),ConnectionStyle.ELECTRICAL,paint))
        items.extend((Circle(1000,y,52,'#252633'),Circle(983,y-19,10,'#555666'),
                      Text(1000,y+66,'Destination','#786b60',13,'middle')))
    return Scene(1120,620,tuple(items))


def main():
    out=Path('build/diagrams');out.mkdir(parents=True,exist_ok=True)
    for config,ext in ((ChartConfig,'svg'),(PillowChartConfig,'png')):
        renderer=get_injector(config).inject(FigureService).renderer
        (out/f'fuse-preview.{ext}').write_bytes(renderer.render(preview()).data)
    graph=DirectedGraph((GraphNode('source','Source',(GraphPort('out','out'),)),
                         GraphNode('target','Destination',(GraphPort('in','in'),))),
                        (GraphEdge('source','out','target','in'),),'Fuse connection skin')
    result=get_injector(FuseConfig).inject(FigureService).render(Figure(graph,800,420))
    (out/'fuse-graph.svg').write_bytes(result.data)


if __name__=='__main__':main()
