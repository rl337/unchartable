"""The same connection skins adapt to three diagram palettes."""
from pathlib import Path
from pyiv import get_injector
from unchartable import ChartConfig,PillowChartConfig,FigureService,SchematicStyle,FuseConnectionSkin,QuarterInchCableSkin,ConnectionStyle
from unchartable.scene import Scene,Rectangle,Text


def main():
    items=[]
    for i,(name,bg,fg,accent) in enumerate((('Indigo','#f5f7fc','#253048','#6276d9'),
                                         ('Night / copper','#18202b','#ebd6b8','#e58c58'),
                                         ('Forest','#edf5ed','#234939','#3c9372'))):
        x=i*400;paint=SchematicStyle(background=bg,foreground=fg,accent=accent)
        items.extend((Rectangle(x,0,400,380,bg),Text(x+28,28,name,fg,22)))
        for y,label,skin in ((150,'Fuse',FuseConnectionSkin(.55)),(290,'Quarter-inch cable',QuarterInchCableSkin())):
            items.append(Text(x+28,y-65,label,fg,14))
            points=((x+30,y),(x+370,y))
            items.extend(skin.geometry(points,ConnectionStyle.ELECTRICAL,paint))
            items.extend(skin.node_overlay(points,ConnectionStyle.ELECTRICAL,paint))
    out=Path('build/diagrams');out.mkdir(parents=True,exist_ok=True)
    for config,ext in ((ChartConfig,'svg'),(PillowChartConfig,'png')):
        renderer=get_injector(config).inject(FigureService).renderer
        (out/f'connection-palettes.{ext}').write_bytes(renderer.render(Scene(1200,380,tuple(items))).data)


if __name__=='__main__':main()
