"""Show original symbol geometry under light/thin and dark/heavy skins."""
from pathlib import Path
from pyiv import get_injector
from unchartable import WidgetSkin, SchematicStyle, ChartConfig, PillowChartConfig, FigureService
from unchartable.scene import Rectangle, Text, Group, Scene


class LightSkin(WidgetSkin):
    def schematic_style(self):
        return SchematicStyle('#253048','#ffffff','#dfe3ec',1)


class DarkSkin(WidgetSkin):
    def schematic_style(self):
        return SchematicStyle('#f5dc90','#141c30','#708090',3,2)


def main():
    output=Path('build/symbol-skins');output.mkdir(parents=True,exist_ok=True)
    names=('instrument-bowed-strings','recording-mic','processor-mixer','processor-compressor','generator-square','output-speaker')
    for base,extension in ((ChartConfig,'svg'),(PillowChartConfig,'png')):
        items=[]
        for row,skin_type in enumerate((LightSkin,DarkSkin)):
            class Config(base):
                def get_widget_skin(self):return skin_type()
            service=get_injector(Config).inject(FigureService)
            paint=service.skin.schematic_style();y=row*190
            items.extend((Rectangle(0,y,1000,190,paint.background),Text(24,y+16,f'{skin_type.__name__}: {paint.stroke_width:g} px strokes',paint.foreground,20)))
            for i,name in enumerate(names):
                x=40+i*160
                items.append(Group(service.graphs.symbols.geometry(name,style=paint),x+36,y+62))
                items.append(Text(x+68,y+143,name.split('-',1)[1],paint.foreground,13,'middle'))
        result=service.renderer.render(Scene(1000,380,tuple(items)))
        (output/f'comparison.{extension}').write_bytes(result.data)


if __name__=='__main__':main()
