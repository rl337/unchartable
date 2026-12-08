"""Render complete external packs as desktop and instrument snapshots, and export ZIPs.

Run: python examples/desktop_skin_gallery.py (install unchartable[pillow]).
Output: build/skin-gallery; the ZIPs need only the ordinary loaders.
"""
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from unchartable import (Figure,Window,NumericValue,NumericWidget,SkinControl,SkinSymbol,SkinPanel,
    ChartConfig,PillowChartConfig,render,Group,Text)
from unchartable.skin_pack import load_packaged_skin_pack


@dataclass(frozen=True)
class Desktop:
    def arrange(self,context,width,height):
        pack=context.skin_pack;ink=pack.manifest.tokens['ink'];items=[]
        def put(component,x,y,w,h):items.append(Group(tuple(component.arrange(context,w,h)),x,y))
        put(SkinSymbol('chrome','desktop'),0,0,width,height)
        put(SkinSymbol('chrome','taskbar'),0,0,width,36)
        items.append(Text(20,10,'WORKSPACE     File     Edit     View',ink,14))
        put(Window('Environment / controlled values',Instruments()),24,58,710,430)
        put(SkinPanel(SkinControl('power','boolean',True,'Enabled'),'System settings'),758,58,300,140)
        put(SkinPanel(SkinControl('save','command',label='Save snapshot'),'Actions'),758,218,300,140)
        put(SkinSymbol('chrome','list'),758,380,300,108)
        for i,text in enumerate(('Documents','  Session notes','  Measurement history')):items.append(Text(772,396+i*24,text,ink,14))
        put(SkinSymbol('chrome','dock'),200,height-72,680,52)
        for i in range(4):put(SkinSymbol('chrome','launcher'),224+i*64,height-70,48,48)
        return tuple(items)


@dataclass(frozen=True)
class Instruments:
    def arrange(self,context,width,height):
        widgets=(NumericWidget('temperature',NumericValue(21.5,-20,100,.5,'°C','21.50'),'knob','Temperature'),
            NumericWidget('load',NumericValue(.62,0,1,.01,'%','62'),'gauge','Machine load'),
            NumericWidget('left',NumericValue(-9,-60,0,.1,'dBFS','-9.0'),'segmented','Left channel'),
            NumericWidget('right',NumericValue(-18,-60,0,.1,'dBFS','-18.0'),'meter','Right channel',peak=-6))
        result=[]
        for i,widget in enumerate(widgets):
            x=(i%2)*width/2;y=(i//2)*height/2
            result.append(Group(widget.arrange(context,width/2-16,height/2-12),x,y))
        return tuple(result)


def build(destination=Path('build/skin-gallery')):
    destination.mkdir(parents=True,exist_ok=True)
    for name in ('studio-digital','studio-analogue'):
        pack=load_packaged_skin_pack(name)
        for base,ext in ((ChartConfig,'svg'),(PillowChartConfig,'png')):
            class Config(base):
                def get_skin_pack(self):return pack
            image=render(Figure(Desktop(),1080,600,padding=0),config=Config)
            (destination/f'{name}.{ext}').write_bytes(image.data)
        with ZipFile(destination/f'{name}.zip','w',ZIP_DEFLATED) as z:
            for file in sorted(pack.root.iterdir()):z.write(file,file.name)
    return destination

if __name__=='__main__':print(build())
