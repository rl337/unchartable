"""Original bubble-biome artwork for June's portable role vocabulary.

Norfair's clustered terrain is the reference, not sprites copied from a game.
All shading is discrete solid geometry; no glow, gradients or runtime painting.
"""
from pathlib import Path
import json
from .full_bake import bake_desktop_skin_pack
from .model import SkinPackConfig
from .validate import validate_skin_pack
from .catalogue import STATES

VOID='#080410'
INK='#eee8fc'
RAMPS={
 'normal':('#281840','#6850a0','#b098dc'),
 'idle':('#281840','#6850a0','#b098dc'),
 'recent':('#183840','#388888','#88d8c0'),
 'occupied':('#382850','#8860b0','#d0a0e0'),
 'running':('#603018','#d87828','#ffd878'),
 'failed':('#501828','#b83848','#ff8890'),
 'disabled':('#202030','#484858','#787888'),
 'unavailable':('#202030','#484858','#787888'),
 'hover':('#383058','#8870c0','#d8c8f8'),
 'focused':('#183850','#4088b0','#a0e8f8'),
 'selected':('#183850','#4088b0','#a0e8f8'),
 'checked':('#184038','#409870','#a0e8a0'),
 'pressed':('#603018','#d87828','#ffd878'),
 'active':('#603018','#d87828','#ffd878'),
 'inactive':('#201828','#504060','#887898'),
 'connected':('#184038','#409870','#a0e8a0'),
 'disconnected':('#201828','#504060','#887898'),
}

def rect(x,y,w,h,color):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>'

def path(points,color):
    return '<path d="M'+' L'.join(f'{x} {y}' for x,y in points)+' Z" fill="'+color+'"/>'

def orb_art(x,y,size,ramp):
    """A stepped round silhouette with an asymmetric solid crescent highlight."""
    dark,mid,light=ramp;s=size/16
    def shape(coords,c):return path([(x+a*s,y+b*s) for a,b in coords],c)
    return (shape(((5,0),(11,0),(11,1),(14,1),(14,3),(15,3),(15,5),(16,5),(16,11),(15,11),(15,13),(13,13),(13,15),(10,15),(10,16),(5,16),(5,15),(2,15),(2,13),(0,13),(0,5),(1,5),(1,3),(3,3),(3,1),(5,1)),dark)
        +shape(((5,1),(11,1),(11,2),(13,2),(13,4),(14,4),(14,10),(12,10),(12,12),(4,12),(4,11),(2,11),(2,5),(3,5),(3,3),(5,3)),mid)
        +shape(((5,2),(10,2),(10,3),(6,3),(6,4),(4,4),(4,8),(3,8),(3,5),(4,5),(4,3),(5,3)),light)
        +rect(x+11*s,y+12*s,2*s,s,mid))

def orb(x,y,size,ramp):
    key=next(name for name,colors in RAMPS.items() if colors==ramp) if ramp in RAMPS.values() else ('blue' if ramp[0]=='#183858' else 'green')
    return f'<use href="#bubble-{key}" x="{x}" y="{y}" width="{size}" height="{size}"/>'


def frame(w,h,ramp,bubbles=True):
    dark,mid,light=ramp
    out=rect(0,0,w,h,VOID)+rect(2,2,w-4,h-4,dark)+rect(6,6,w-12,h-12,VOID)
    if bubbles:
        for x in range(0,int(w)-15,16):out+=orb(x,0,16,ramp)+orb(x,h-16,16,ramp)
        for y in range(16,int(h)-16,16):out+=orb(0,y,16,ramp)+orb(w-16,y,16,ramp)
    else:out+=rect(4,4,w-8,2,mid)+rect(4,4,2,h-8,light)
    return out

def art(name,w,h,ramp):
    dark,mid,light=ramp
    if name=='desktop':return rect(0,0,w,h,VOID)
    if name in ('bubble_wall','bubble_floor','bubble_cluster'):
        out=rect(0,0,w,h,VOID)
        for y in range(0,int(h),16):
            for x in range(0,int(w),16):out+=orb(x,y,16,ramp)
        return out
    if name in ('chamber','dive'):
        out=frame(w,h,ramp)
        if name=='dive':out+=orb(w-36,h/2-10,20,ramp)+path(((w-28,h/2-4),(w-22,h/2),(w-28,h/2+4)),INK)
        return out
    if name in ('bead','badge','lamp','knob','gauge','socket','plug','launcher'):
        size=min(w,h);out=orb((w-size)/2,0,size,ramp)
        if name in ('socket','plug'):out+=rect(w/2-6,h/2-6,12,12,VOID)
        if name=='launcher':out+=orb(w/2-8,h/2-8,16,('#183840','#388888','#88d8c0'))
        return out
    if name in ('dial_pointer','gauge_pointer'):
        return path(((w/2-2,h/2+4),(w/2-2,12),(w/2+2,12),(w/2+2,h/2+4)),INK)
    if name=='door':
        return frame(w,h,ramp,False)+orb(w/2-16,8,32,('#183858','#3868b8','#88d8f8'))+rect(w/2-12,32,24,h-44,dark)+rect(w/2-8,34,4,h-48,light)+rect(w/2+4,34,4,h-48,mid)
    if name in ('meter_fill','progress','segment','selection','legend_swatch'):
        return rect(0,0,w,h,dark)+rect(2,2,max(1,w-4),max(1,h-4),mid)+rect(2,2,max(1,w-4),2,light)
    if name in ('meter_peak','caret'):return rect(0,0,w,h,light)
    if name in ('checkbox','radio','toggle'):
        out=orb(0,0,min(w,h),ramp)
        if name.endswith('toggle'):out+=orb(w-16,0,16,ramp)
        return out
    if name=='pointer':return path(((0,0),(0,24),(6,18),(12,28),(16,24),(10,16),(22,16)),INK)
    if name in ('title_close','title_minimize','title_maximize','title_restore'):
        out=orb(0,0,16,ramp)
        if name=='title_close':out+=path(((4,4),(6,4),(8,6),(10,4),(12,4),(12,6),(10,8),(12,10),(12,12),(10,12),(8,10),(6,12),(4,12),(4,10),(6,8),(4,6)),VOID)
        else:out+=rect(4,7,8,2,INK)
        return out
    if name in ('slider_thumb','scrollbar_thumb','detent'):
        return orb(0,0,min(w,h),ramp)
    if name=='window':
        return frame(w,h,ramp)+rect(8,6,w-16,22,dark)
    if name in ('menu_separator','splitter'):return rect(0,h//2,w,2,mid)
    if name in ('dropdown','tree_expander','scrollbar_arrow'):
        return frame(w,h,ramp,False)+path(((w-18,12),(w-6,12),(w-12,18)),light)
    if name=='stepper':return frame(w,h,ramp,False)+rect(8,14,12,2,light)+rect(13,9,2,12,light)+rect(w-20,14,12,2,light)
    if name in ('taskbar','dock','panel','dialog','group','tooltip','tab_panel','button','trigger_pad','plaque','readout'):
        return frame(w,h,ramp)
    return frame(w,h,ramp,False)


def bake_bubble_trouble(destination):
    """Bake the complete bubble-biome pack and preserve June's semantic names."""
    root=Path(destination)
    config=SkinPackConfig('bubble-trouble',VOID,INK,'#d87828',selected='#88d8f8',edge_idle='#6850a0',edge_live='#ffd878',title_height=40,padding=16,window_radius=0,button_radius=0,nine_slice_corner=16,nine_slice_edge=16,title_fill=VOID)
    bake_desktop_skin_pack(config,root)
    manifest=json.loads((root/'manifest.json').read_text());manifest['version']=2
    families=manifest['families'];families['glyph']={};families['flowchart']={};families['terrain']={}
    for name in ('chamber','door','dive','bead','plaque','badge'):
        w,h=(48,80) if name=='door' else ((32,32) if name in ('bead','badge') else (160,96))
        families['glyph'][name]={'symbol':'glyph-'+name,'fit':'stretch','intrinsic':{'width':w,'height':h},'min_width':w,'min_height':h}
    for name in ('process','decision','terminator','input','subroutine'):
        families['flowchart'][name]={'symbol':'flowchart-'+name,'fit':'stretch','intrinsic':{'width':160,'height':96}}
    for name in ('bubble_wall','bubble_floor','bubble_cluster'):
        families['terrain'][name]={'symbol':'terrain-'+name,'fit':'tile','intrinsic':{'width':32,'height':32}}
    # Bubble-led shells need space for their silhouette rather than a painted hairline.
    for family in ('chrome','instrument'):
        for name,entry in families[family].items():
            if name in ('knob','gauge','lamp','socket','plug','launcher','pointer'):
                entry['intrinsic']={'width':64,'height':64}
            if name in ('checkbox','radio','toggle','title_close','title_minimize','title_maximize','title_restore'):
                entry['intrinsic']={'width':32,'height':32}
            if name in ('panel','group','dialog','tab_panel'):entry['intrinsic']={'width':160,'height':96}
            if name=='desktop':entry['intrinsic']={'width':32,'height':32}
    symbols=[]
    def add(id,w,h,body):symbols.append(f'<symbol id="{id}" viewBox="0 0 {w} {h}" preserveAspectRatio="none">{body}</symbol>')
    for name,ramp in {**RAMPS,'blue':('#183858','#3868b8','#88d8f8'),'green':('#183840','#388888','#88d8c0')}.items():
        add('bubble-'+name,16,16,orb_art(0,0,16,ramp))
    shared={}
    all_states=tuple(dict.fromkeys((*STATES,'idle','recent','occupied','running','failed')))
    for family,entries in families.items():
        for name,entry in entries.items():
            w,h=entry['intrinsic']['width'],entry['intrinsic']['height'];identifier=entry['symbol']
            entry['state_symbols']={}
            for state in all_states:
                sid=identifier if state=='normal' else identifier+'-'+state
                body=art(name,w,h,RAMPS[state])
                if family=='flowchart':
                    body=art('chamber' if name in ('process','subroutine') else 'dive',w,h,RAMPS[state])
                    if name=='decision':body=path(((80,0),(160,48),(80,96),(0,48)),RAMPS[state][1])+path(((80,8),(148,48),(80,88),(12,48)),VOID)+orb(64,32,32,RAMPS[state])
                    elif name=='input':body=path(((16,0),(160,0),(144,96),(0,96)),RAMPS[state][1])+path(((24,8),(148,8),(136,88),(12,88)),VOID)+orb(116,32,32,RAMPS[state])
                    elif name=='subroutine':body+=rect(24,24,2,48,RAMPS[state][2])+rect(134,24,2,48,RAMPS[state][2])
                if name in ('checkbox','radio','toggle') and state=='checked':body+=rect(12,12,8,8,INK)
                identity=(w,h,body)
                if identity in shared:
                    target=shared[identity]
                    if state=='normal':add(sid,w,h,f'<use href="#{target}" width="{w}" height="{h}"/>')
                    else:sid=target
                else:
                    add(sid,w,h,body);shared[identity]=sid
                entry['state_symbols'][state]=sid
    # Nine-slice pieces keep border bubbles their native size at all window sizes.
    for piece in ('nw','n','ne','w','c','e','sw','s','se'):
        body=rect(0,0,16,16,VOID) if piece=='c' else orb(0,0,16,RAMPS['normal'])
        add('chrome-window-'+piece,16,16,body)
    # Stroke declarations act as semantic fallback colours; authored parts use fills
    # exclusively so state-symbol ramps retain their distinct three-tone shading.
    manifest['states']={family:{state:{'stroke':RAMPS[state][2]} for state in all_states} for family in families}
    manifest['states']['frontier']={s:{'fill':RAMPS[s][0],'stroke':RAMPS[s][2]} for s in ('idle','recent','occupied','running','failed')}
    manifest['palette']={'canvas':VOID,'text':INK,'grid':'#281840','series':['#b098dc','#88d8f8','#ffd878','#88d8c0','#ff8890','#8860b0']}
    (root/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (root/'skin-defs.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"><defs>\n'+'\n'.join(symbols)+'\n</defs></svg>\n')
    return validate_skin_pack(root)
