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
        lines=(('june@bubble-desktop:~ $ skins list','#88d8f8'),('bubble-trouble   bundled   v5','#eee8fc'),('my-amplifier     local     v1','#eee8fc'),('','#eee8fc'),('3 sessions active. Workspace ready.','#b098dc'),('june@bubble-desktop:~ $ _','#ffd878'))
        return tuple(label(8,8+i*28,line,13,color) for i,(line,color) in enumerate(lines))


@dataclass(frozen=True)
class Instruments:
    def arrange(self,c,w,h):
        result=[]
        for x,value,title in ((12,-42,'INPUT'),(172,-12,'DRIVE')):
            widget=NumericWidget(title,NumericValue(value,-60,0,.25,'dB'), 'knob', title)
            result.append(place(widget,c,x,12,124,172))
        result.append(label(300,12,'STEREO OUTPUT',12,'#b098dc'))
        # Host-owned threshold bands; each cell is the same pack-authored symbol.
        # Two hollow bubbles per column, with dark cells beyond the observed level.
        for row,(value,caption) in enumerate(((-3,'L  -3.0 dBFS'),(-9,'R  -9.0 dBFS'))):
            y=40+row*78
            for i in range(16):
                state=('checked' if i<10 else 'running' if i<14 else 'failed') if i<round((value+60)/60*16) else 'inactive'
                result.append(place(SkinSymbol('instrument','segment',state),c,300+i*17,y,16,32))
            result.append(label(300,y+38,caption,12))
        result.append(label(12,205,'RED CORE = POSITION',11,'#a0b4ac'))
        return tuple(result)


@dataclass(frozen=True)
class DesktopWindow:
    title: str
    content: object
    resizable: bool = True
    active: bool = False
    def arrange(self,c,w,h):
        items=list(Window(self.title,self.content).arrange(c,w,h))
        items.append(place(SkinSymbol('chrome','title_bar','active' if self.active else 'normal'),c,0,0,w,40))
        items.append(label(18,13,self.title,16,'#180f24' if self.active else '#eee8fc'))
        for i,name in enumerate(('title_minimize','title_maximize','title_close')):
            items.append(place(SkinSymbol('chrome',name),c,w-112+i*32,4,28,28))
        if self.resizable:
            items.append(place(SkinSymbol('chrome','resize_grip'),c,w-24,h-24,24,24))
        return tuple(items)


@dataclass(frozen=True)
class Execution:
    def arrange(self,c,w,h):
        result=[]
        specs=(('COLLECT','recent',0),('RENDER','running',184),('EXPORT','idle',368))
        for title,state,x in specs:
            result.append(place(SkinSymbol('glyph','chamber',state),c,x,4,160,96))
            result.append(label(x+24,42,title,13))
            result.append(label(x+24,64,state.upper(),10,'#ffd878' if state=='running' else '#b098dc'))
        for x in (160,344):result.extend((Rectangle(x,48,24,4,'#6850a0'),Rectangle(x+16,44,4,12,'#b098dc')))
        result.append(label(4,124,'2 done  /  1 running  /  1 queued',12,'#b098dc'))
        return tuple(result)


@dataclass(frozen=True)
class BubbleDesktop:
    def arrange(self,c,w,h):
        items=[place(SkinSymbol('chrome','desktop'),c,0,0,w,h)]
        # One continuous dimmed biome, including the pixels beneath every window.
        wallpaper=[]
        for y in range(44,int(h),128):
            for x in range(0,int(w),128):
                name=('green_wall','bubble_cluster','purple_cluster','bubble_floor')[(x//128+y//128)%4]
                wallpaper.append(place(SkinSymbol('terrain',name),c,x,y,128,128))
        items.append(Group(tuple(wallpaper),clip=(0,44,w,h-44),opacity=0.42))
        for x,y in ((32,400),(w-64,620),(644,400)):
            items.append(place(SkinSymbol('terrain','breakable'),c,x,y,32,96))
        items.append(Rectangle(0,0,w,44,'#181020'))
        items.extend((label(24,13,'BUBBLE / OS',17,'#d0b8f0'),label(238,15,'File   Edit   View   Workspace',14),label(w-236,15,'LOCAL   09:41   [ON]',13,'#88d8f8')))
        items.append(place(DesktopWindow('FILES / Skin library',Files()),c,70,90,580,432))
        items.append(place(DesktopWindow('TERMINAL',Terminal()),c,730,106,640,304))
        items.append(place(DesktopWindow('INSTRUMENTS',Instruments(),active=True),c,730,450,640,300))
        items.append(place(DesktopWindow('EXECUTION',Execution()),c,70,564,580,244))
        # The dock is host layout. Buttons and coloured beads are pack resources.
        items.append(Rectangle(310,h-66,820,54,'#080410'))
        for i,(name,state) in enumerate((('FILES','selected'),('TERMINAL','normal'),('MONITOR','normal'),('SETTINGS','normal'))):
            x=300+i*194;items.append(place(SkinControl(name,'command',label=name,state=state),c,x,h-61,178,42))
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
