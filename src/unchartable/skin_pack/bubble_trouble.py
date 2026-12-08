"""Original bubble-biome artwork for June's portable role vocabulary.

Norfair's clustered terrain is the reference, not sprites copied from a game.
All shading is discrete solid geometry; no glow, gradients or runtime painting.
"""
from pathlib import Path
import json
import re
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
    """Three-tone pixel membrane with painted glints and a deep offset cavity."""
    dark,mid,light=ramp
    diameter=max(4,round(size));size=min(diameter,32);pitch=diameter/size
    x=round(x);y=round(y)
    runs={}
    def pixel(col,row):
        nx=(col+.5)/size*2-1;ny=(row+.5)/size*2-1
        # Slightly asymmetric silhouette, sampled on at most 32 pixels per diameter.
        outer=nx*nx+(ny*(1+.035*nx))**2
        if outer>1:return None
        cavity=((nx-.14)/.66)**2+((ny-.16)/.69)**2
        if cavity<.84:return VOID
        if cavity<1:return dark
        # Flat, deliberately graphic shading: no interpolated colours or
        # simulated lighting. Broad dark walls make the cavity read as hollow.
        tone=mid if (nx<-.30 or ny<-.43) else dark
        # Broken pixel clusters imitate the original painted specular glints.
        # Their straight edges stay obvious even on the larger 32px sprites.
        if (-.57<nx<-.24 and -.76<ny<-.47
                or -.70<nx<-.48 and -.57<ny<-.27):
            tone=light
        # A short lower-right reflection gives the membrane thickness without
        # outlining the whole circle with an equally bright ring.
        if .35<nx<.67 and .40<ny<.63 and outer>.70:
            tone=mid
        if outer>.94:tone=dark
        return tone
    for row in range(size):
        start=0;previous=pixel(0,row)
        for col in range(1,size+1):
            colour=pixel(col,row) if col<size else None
            if colour!=previous or col==size:
                if previous is not None:
                    runs.setdefault(previous,[]).append((start,col,row))
                start=col;previous=colour
    output=[]
    for colour,spans in runs.items():
        columns={}
        for start,end,row in spans:
            bands=columns.setdefault((start,end),[])
            if bands and bands[-1][1]==row:bands[-1][1]=row+1
            else:bands.append([row,row+1])
        parts=[f'M{x+start*pitch:g} {y+top*pitch:g} L{x+end*pitch:g} {y+top*pitch:g} L{x+end*pitch:g} {y+bottom*pitch:g} L{x+start*pitch:g} {y+bottom*pitch:g} Z'
               for (start,end),bands in columns.items() for top,bottom in bands]
        output.append('<path d="'+' '.join(parts)+'" fill="'+colour+'"/>')
    return ''.join(output)


def core(x,y,size):
    """Red-orange nucleus; its position, rather than a needle, carries direction."""
    return (orb_art(x,y,size,('#521828','#bc3038','#ff8050')).replace(
                f'fill="{VOID}"', 'fill="#f05830"')
            +rect(round(x+size*.3),round(y+size*.25),max(1,round(size*.15)),max(1,round(size*.15)),'#ffc060'))



def terrain(w,h,ramp,seed=0,cores=False):
    # A multi-scale cell arrangement with explicit negative-space fillers. Three
    # arrangements keep adjacent tiles coherent without repeating a bead grid.
    cells=((0,0,32),(34,0,16),(52,0,12),(68,0,28),(100,0,28),
           (0,34,16),(18,34,12),(34,20,48),(84,30,20),(106,30,20),
           (0,54,28),(0,84,44),(30,70,20),(52,72,16),(72,70,56),
           (48,94,32),(0,130,16),(84,0,12),(18,116,12),(34,116,12),
           (80,112,16),(100,128,12),(112,112,16),(20,66,12),(88,52,16))
    out=rect(0,0,w,h,VOID)
    for i,(x,y,z) in enumerate(cells):
        if y>=128:continue
        if seed%2:x=128-x-z
        if seed==2:y=128-y-z
        out+=orb(x,y,z,ramp)
        if cores and z>=28 and i%3==0:out+=core(x+z*.42,y+z*.48,z*.3)
        elif z<=16:out+=rect(x+z*.3,y+z*.3,max(2,z*.2),max(2,z*.2),ramp[1])
    return out


def block(w,h,ramp=None):
    out=rect(0,0,w,h,'#161c20')+rect(2,2,w-4,h-4,'#68747a')
    out+=rect(3,3,w-6,3,'#c0c8c4')+rect(3,3,3,h-6,'#9ca8a8')
    out+=rect(w-6,6,3,h-9,'#384448')+rect(6,h-6,w-9,3,'#384448')
    for y in (h*.35,h*.5,h*.65):out+=rect(w*.32,y,w*.4,2,'#263238')
    return out


def pipe(w,h,vertical=False):
    if w>=h and not vertical:
        return rect(0,h*.2,w,h*.6,'#344448')+rect(0,h*.3,w,h*.2,'#a0b4ac')+rect(0,h*.7,w,h*.12,'#16282c')+rect(0,0,4,h,'#708880')+rect(w-4,0,4,h,'#708880')
    return rect(w*.2,0,w*.6,h,'#344448')+rect(w*.3,0,w*.2,h,'#a0b4ac')+rect(w*.7,0,w*.12,h,'#16282c')+rect(0,0,w,4,'#708880')+rect(0,h-4,w,4,'#708880')


def orb(x,y,size,ramp):
    key=next(name for name,colors in RAMPS.items() if colors==ramp) if ramp in RAMPS.values() else ('blue' if ramp[0]=='#183858' else 'green')
    return f'<use href="#bubble-{key}-s{size:g}" x="{x}" y="{y}" width="{size}" height="{size}"/>'


def frame(w,h,ramp,bubbles=True):
    dark,mid,light=ramp
    out=rect(0,0,w,h,VOID)+rect(2,2,w-4,h-4,dark)+rect(6,6,w-12,h-12,VOID)
    if bubbles:
        for x in range(0,int(w)-15,16):out+=orb(x,0,16,ramp)+orb(x,h-16,16,ramp)
        for y in range(16,int(h)-16,16):out+=orb(0,y,16,ramp)+orb(w-16,y,16,ramp)
    else:out+=rect(4,4,w-8,2,mid)+rect(4,4,2,h-8,light)
    return out

def art(name,w,h,ramp,state='normal'):
    dark,mid,light=ramp
    if name in ('knob','gauge'):
        return orb(0,0,min(w,h),('#184038','#409870','#a0e8a0'))
    if name in ('dial_pointer','gauge_pointer'):
        size=min(w,h)
        return core(w/2-size*.12,h/2-size*.36,size*.24)
    if name in ('bubble_wall','bubble_floor','bubble_cluster','green_wall','purple_cluster'):
        green=name in ('green_wall','bubble_cluster')
        return terrain(w,h,('#184038','#409870','#a0e8a0') if green else ramp,
                       {'bubble_wall':0,'bubble_floor':1,'purple_cluster':2,'green_wall':2,'bubble_cluster':0}[name],green)
    if name=='metal_block':return block(w,h)
    if name in ('pipe_h','pipe_v'):return pipe(w,h,name=='pipe_v')
    if name=='breakable':
        return block(w,h)+orb(4,4,min(w,h)-8,('#501828','#b83848','#ff8890'))+core(w*.3,h*.3,min(w,h)*.4)
    if name=='segment':
        size=min(w,h/2)
        return orb((w-size)/2,0,size,ramp)+orb((w-size)/2,h-size,size,ramp)
    if name=='meter_track':return rect(0,0,w,h,VOID)
    if name=='resize_grip':
        return block(w,h)+rect(w*.6,h*.55,2,h*.3,INK)+rect(w*.75,h*.4,2,h*.45,INK)
    if name=='title_bar':
        active=state=='active'
        return rect(0,0,w,h,'#b9a0d0' if active else '#243034')+rect(0,0,w,3,'#e8d8f8' if active else '#a0b4ac')+rect(0,h-2,w,2,'#786088' if active else '#506860')
    if name.startswith('title_'):
        out=block(w,h)
        if name=='title_close':
            out+=path(((8,8),(11,8),(16,13),(21,8),(24,8),(24,11),(19,16),(24,21),(24,24),(21,24),(16,19),(11,24),(8,24),(8,21),(13,16),(8,11)), '#ff9878')
        elif name=='title_minimize':out+=rect(8,22,16,3,INK)
        elif name=='title_maximize':out+=rect(8,8,16,16,INK)+rect(10,12,12,10,VOID)
        else:out+=rect(12,7,13,13,INK)+rect(14,9,9,9,VOID)+rect(7,12,13,13,INK)+rect(9,14,9,9,VOID)
        return out
    if name in ('button','readout','numeric_field','stepper','tab','menu_item'):
        return rect(0,0,w,h,ramp[0])+rect(0,h-2,w,2,ramp[1])+rect(0,0,2,h,ramp[2])
    if name=='desktop':return rect(0,0,w,h,VOID)+'<g opacity="0.35">'+terrain(w,h,('#184038','#409870','#a0e8a0'),2,True)+'</g>'
    if name in ('chamber','dive'):
        out=frame(w,h,ramp)
        if name=='dive':out+=orb(w-36,h/2-10,20,ramp)+path(((w-28,h/2-4),(w-22,h/2),(w-28,h/2+4)),INK)
        return out
    if name in ('bead','badge','lamp','socket','plug','launcher'):
        size=min(w,h);out=orb((w-size)/2,0,size,ramp)
        if name in ('socket','plug'):out+=rect(w/2-6,h/2-6,12,12,VOID)
        if name=='launcher':out+=orb(w/2-8,h/2-8,16,('#183840','#388888','#88d8c0'))
        return out
    if name=='door':
        return frame(w,h,ramp,False)+orb(w/2-16,8,32,('#183858','#3868b8','#88d8f8'))+rect(w/2-12,32,24,h-44,dark)+rect(w/2-8,34,4,h-48,light)+rect(w/2+4,34,4,h-48,mid)
    if name in ('meter_fill','progress','selection','legend_swatch'):
        return rect(0,0,w,h,dark)+rect(2,2,max(1,w-4),max(1,h-4),mid)+rect(2,2,max(1,w-4),2,light)
    if name in ('meter_peak','caret'):return rect(0,0,w,h,light)
    if name in ('checkbox','radio','toggle'):
        out=orb(0,0,min(w,h),ramp)
        if name.endswith('toggle'):out+=orb(w-16,0,16,ramp)
        return out
    if name=='pointer':return path(((0,0),(0,24),(6,18),(12,28),(16,24),(10,16),(22,16)),INK)
    if name in ('slider_thumb','scrollbar_thumb','detent'):
        return orb(0,0,min(w,h),ramp)
    if name=='window':
        return rect(0,0,w,h,VOID)+rect(0,0,w,28,'#243034')+rect(0,0,w,3,'#a0b4ac')+rect(0,26,w,2,'#506860')
    if name in ('menu_separator','splitter'):return rect(0,h//2,w,2,mid)
    if name in ('dropdown','tree_expander','scrollbar_arrow'):
        return frame(w,h,ramp,False)+path(((w-18,12),(w-6,12),(w-12,18)),light)
    if name in ('taskbar','dock','panel','dialog','group','tooltip','tab_panel','trigger_pad','plaque'):
        return frame(w,h,ramp)
    return frame(w,h,ramp,False)


def bake_bubble_trouble(destination):
    """Bake the complete bubble-biome pack and preserve June's semantic names."""
    root=Path(destination)
    config=SkinPackConfig('bubble-trouble',VOID,INK,'#d87828',selected='#88d8f8',edge_idle='#6850a0',edge_live='#ffd878',title_height=40,padding=16,window_radius=0,button_radius=0,nine_slice_corner=16,nine_slice_edge=16,title_fill=VOID)
    bake_desktop_skin_pack(config,root)
    manifest=json.loads((root/'manifest.json').read_text());manifest['version']=6
    manifest['styles']={'window':{'title_height':40,'margin':10,'title_background':'#243034','active_title_background':'#b9a0d0'}}
    families=manifest['families'];families['glyph']={};families['flowchart']={};families['terrain']={}
    families['chrome']['title_bar']={'symbol':'chrome-title_bar','fit':'stretch','intrinsic':{'width':320,'height':40}}
    for name in ('chamber','door','dive','bead','plaque','badge'):
        w,h=(48,80) if name=='door' else ((32,32) if name in ('bead','badge') else (160,96))
        families['glyph'][name]={'symbol':'glyph-'+name,'fit':'stretch','intrinsic':{'width':w,'height':h},'min_width':w,'min_height':h}
    for name in ('process','decision','terminator','input','subroutine'):
        families['flowchart'][name]={'symbol':'flowchart-'+name,'fit':'stretch','intrinsic':{'width':160,'height':96}}
    for name in ('bubble_wall','bubble_floor','bubble_cluster','green_wall','purple_cluster','metal_block','breakable','pipe_h','pipe_v'):
        families['terrain'][name]={'symbol':'terrain-'+name,'fit':'tile','intrinsic':{'width':128 if 'bubble' in name or name in ('green_wall','purple_cluster') else 32,'height':128 if 'bubble' in name or name in ('green_wall','purple_cluster') else 32}}
    # Bubble-led shells need space for their silhouette rather than a painted hairline.
    for family in ('chrome','instrument'):
        for name,entry in families[family].items():
            if name in ('knob','gauge','lamp','socket','plug','launcher','pointer'):
                entry['intrinsic']={'width':64,'height':64}
            if name in ('checkbox','radio','toggle','title_close','title_minimize','title_maximize','title_restore','resize_grip'):
                entry['intrinsic']={'width':32,'height':32}
            if name in ('panel','group','dialog','tab_panel'):entry['intrinsic']={'width':160,'height':96}
            if name=='desktop':entry.update(fit='tile',intrinsic={'width':128,'height':128})
            if name in ('knob','gauge','dial_pointer','gauge_pointer'):entry['intrinsic']={'width':124,'height':124}
            if name=='segment':entry['intrinsic']={'width':16,'height':32}
    symbols=[]
    def add(id,w,h,body):symbols.append(f'<symbol id="{id}" viewBox="0 0 {w} {h}" preserveAspectRatio="none">{body}</symbol>')
    shared={}
    all_states=tuple(dict.fromkeys((*STATES,'idle','recent','occupied','running','failed')))
    for family,entries in families.items():
        for name,entry in entries.items():
            w,h=entry['intrinsic']['width'],entry['intrinsic']['height'];identifier=entry['symbol']
            entry['state_symbols']={}
            for state in all_states:
                sid=identifier if state=='normal' else identifier+'-'+state
                body=art(name,w,h,RAMPS[state],state)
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
    # Nine-slice pieces keep blocks and pipe joints at native size.
    for piece in ('nw','n','ne','w','c','e','sw','s','se'):
        body=('<g opacity="0.90">'+rect(0,0,16,16,VOID)+'</g>') if piece=='c' else (block(16,16) if len(piece)==2 else pipe(16,16, piece in ('w','e')))
        add('chrome-window-'+piece,16,16,body)
    # Deduplicate diameter-specific artwork while retaining a common pixel grid.
    ramps={**RAMPS,'blue':('#183858','#3868b8','#88d8f8'),'green':('#183840','#388888','#88d8c0')}
    references=sorted(set(re.findall(r'href="#bubble-([a-z]+)-s([0-9.]+)"', ''.join(symbols))))
    for name,diameter in references:
        size=float(diameter)
        add(f'bubble-{name}-s{diameter}',size,size,orb_art(0,0,size,ramps[name]))
    # Stroke declarations act as semantic fallback colours; authored parts use fills
    # exclusively so state-symbol ramps retain their distinct three-tone shading.
    manifest['states']={family:{state:{'stroke':RAMPS[state][2]} for state in all_states} for family in families}
    manifest['states']['frontier']={s:{'fill':RAMPS[s][0],'stroke':RAMPS[s][2]} for s in ('idle','recent','occupied','running','failed')}
    manifest['palette']={'canvas':VOID,'text':INK,'grid':'#281840','series':['#b098dc','#88d8f8','#ffd878','#88d8c0','#ff8890','#8860b0']}
    (root/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n', encoding="utf-8", newline="\n")
    (root/'skin-defs.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"><defs>\n'+'\n'.join(symbols)+'\n</defs></svg>\n', encoding="utf-8", newline="\n")
    return validate_skin_pack(root)
