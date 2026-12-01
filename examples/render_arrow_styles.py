"""Compare graph connection weights and optional outlines on both backends."""
from pathlib import Path
from pyiv import get_injector
from unchartable import ChartConfig, PillowChartConfig, FigureService, ConnectionStyle
from unchartable.scene import Scene, Rectangle, Text, Polyline
from unchartable.graph_layout import styled_line, outlined_line


def main():
    items=[Rectangle(0,0,1050,560,'#ffffff')]
    for column,(title,width,outline) in enumerate((('Previous / 1.8 px',1.8,None),
                                                  ('Default / 3 px',3,None),
                                                  ('Outlined / 3 px',3,'#142b50'))):
        x=column*350+24
        items.append(Text(x,24,title,'#253048',20))
        ink='#628fdb' if outline else '#253048'
        for row,style in enumerate(ConnectionStyle):
            y=110+row*75
            items.append(Text(x,y-33,style.value,'#253048',13))
            points=((x,y),(x+280,y))
            items.extend(outlined_line(styled_line(points,style,ink,'#ffffff',width/1.8),outline,1))
            head=max(8,width*4)
            items.extend(outlined_line([Polyline(((x+280-head,y-head/2),(x+280,y),(x+280-head,y+head/2)),ink,width)],outline,1))
    output=Path('build/audio-graphs');output.mkdir(parents=True,exist_ok=True)
    for config,suffix in ((ChartConfig,'svg'),(PillowChartConfig,'png')):
        renderer=get_injector(config).inject(FigureService).renderer
        (output/f'arrow-styles.{suffix}').write_bytes(renderer.render(Scene(1050,560,tuple(items))).data)


if __name__=='__main__':main()
