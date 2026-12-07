"""Render a bubble-biome desktop using the installed resource pack, SVG and PNG.

Static OS simulation: window geometry/content and values belong to the host.
Every textured border, bubble, control and dial appearance comes from the pack.
"""
from pathlib import Path
from dataclasses import dataclass
from unchartable import (Figure, Window, SkinSymbol, NumericWidget, NumericValue,
    SkinControl, ChartConfig, PillowChartConfig, render, Group, Rectangle, Text,
    load_skin_pack, skin_pack_palette)


def label(x,y,value,size=14,color='#eee8fc'):
    return Text(x,y,value,color,size,family='monospace')


def place(component,context,x,y,w,h):
    return Group(tuple(component.arrange(context,w,h)),x,y)


@dataclass(frozen=True)
class Files:
    def arrange(self,c,w,h):
        result=[Rectangle(0,0,164,h,'#181020'),label(12,12,'PLACES',12,'#b098dc')]
        for i,name in enumerate(('Home','Projects','Skins','Exports','Archive')):
            y=44+i*36
            if name=='Skins':result.append(place(SkinSymbol('chrome','selection'),c,8,y-6,148,28))
            result.append(label(18,y,name))
        result.extend((label(184,10,'/workspace/skins',14,'#88d8f8'),label(184,46,'NAME                    TYPE',12,'#b098dc')))
        rows=(('bubble-trouble','ACTIVE'),('studio-digital','PACK'),('neostudio-linux','PACK'),('skittles','PACK'),('my-amplifier','LOCAL'))
        for i,(name,kind) in enumerate(rows):
            y=78+i*39;result.append(place(SkinSymbol('glyph','bead', 'running' if i==0 else 'idle'),c,184,y-6,32,32));result.append(label(220,y,name,13));result.append(label(w-58,y,kind,11,'#ffd878' if i==0 else '#b098dc'))
        result.append(label(184,h-24,'5 items   |   1 project source',11,'#b098dc'))
        return tuple(result)


@dataclass(frozen=True)
class Terminal:
    def arrange(self,c,w,h):
        lines=(('june@bubble-desktop:~ $ skins list','#88d8f8'),('bubble-trouble   bundled   v2','#eee8fc'),('my-amplifier     local     v1','#eee8fc'),('','#eee8fc'),('Loaded 3 observers. Host state is authoritative.','#b098dc'),('june@bubble-desktop:~ $ _','#ffd878'))
        return tuple(label(8,8+i*28,line,13,color) for i,(line,color) in enumerate(lines))


@dataclass(frozen=True)
class Instruments:
    def arrange(self,c,w,h):
        result=[]
        widgets=(NumericWidget('gain',NumericValue(-3.25,-60,0,.25,'dB','-3.250'),'knob','GAIN'),NumericWidget('level',NumericValue(-12,-60,0,.1,'dBFS','-12.0'),'segmented','OUTPUT',segments=10,peak=-6))
        result.append(place(widgets[0],c,8,0,170,h-8))
        result.append(place(widgets[1],c,208,0,w-224,h-8))
        return tuple(result)


@dataclass(frozen=True)
class Execution:
    def arrange(self,c,w,h):
        result=[]
        specs=(('COLLECT','recent',0),('RENDER','running',184),('EXPORT','idle',368))
        for title,state,x in specs:
            result.append(place(SkinSymbol('glyph','chamber',state),c,x,4,160,96))
            result.append(label(x+24,42,title,13))
            result.append(label(x+24,72,state.upper(),10,'#ffd878' if state=='running' else '#b098dc'))
        for x in (160,344):result.extend((Rectangle(x,48,24,4,'#6850a0'),Rectangle(x+16,44,4,12,'#b098dc')))
        result.append(label(4,124,'2 completed   /   1 running   /   1 queued',12,'#b098dc'))
        return tuple(result)


@dataclass(frozen=True)
class BubbleDesktop:
    def arrange(self,c,w,h):
        items=[place(SkinSymbol('chrome','desktop'),c,0,0,w,h)]
        # Exposed biome at the screen edges and floor; quiet working space inside.
        items.extend((place(SkinSymbol('terrain','bubble_wall'),c,0,48,32,h-48),place(SkinSymbol('terrain','bubble_wall'),c,w-32,48,32,h-48),place(SkinSymbol('terrain','bubble_floor'),c,0,h-80,w,80)))
        for x,y,s in ((18,35,64),(w-94,46,64),(566,h-110,48),(608,h-92,32),(40,h-102,48),(w-150,h-108,48)):
            items.append(place(SkinSymbol('glyph','bead'),c,x,y,s,s))
        items.append(Rectangle(0,0,w,44,'#181020'))
        items.extend((label(24,13,'BUBBLE / OS',17,'#d0b8f0'),label(238,15,'File   Edit   View   Workspace',14),label(w-236,15,'LOCAL   09:41   [ON]',13,'#88d8f8')))
        items.append(place(Window('FILES  /  Skin library',Files()),c,50,90,620,432))
        items.append(place(Window('TERMINAL  /  Host console',Terminal()),c,708,106,680,304))
        items.append(place(Window('INSTRUMENTS  /  Shared skin, supplied values',Instruments()),c,708,450,680,330))
        items.append(place(Window('EXECUTION  /  June role vocabulary',Execution()),c,50,564,620,244))
        # The dock is host layout. Buttons and coloured beads are pack resources.
        items.append(Rectangle(310,h-66,820,54,'#080410'))
        for i,(name,state) in enumerate((('FILES','selected'),('TERMINAL','normal'),('MONITOR','normal'),('SETTINGS','normal'))):
            x=330+i*194;items.append(place(SkinControl(name,'command',label=name,state=state),c,x,h-61,178,42))
        return tuple(items)


def build(destination=Path('build/bubble-trouble')):
    destination.mkdir(parents=True,exist_ok=True)
    pack=load_skin_pack('bubble-trouble')
    for base,extension in ((ChartConfig,'svg'),(PillowChartConfig,'png')):
        class Config(base):
            def get_skin_pack(self):return pack
            def get_widget_skin(self):return skin_pack_palette(pack)
        result=render(Figure(BubbleDesktop(),1440,940,padding=0),config=Config)
        (destination/f'bubble-desktop.{extension}').write_bytes(result.data)
    return destination

if __name__=='__main__':print(build())
