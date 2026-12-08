"""Reproducible instrument-console identities; appearance stays in pack resources."""
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET
from .full_bake import bake_desktop_skin_pack
from .model import SkinPackConfig
from .validate import validate_skin_pack

NS='{http://www.w3.org/2000/svg}'
STUDIO_CONFIGS={
    'studio-digital':SkinPackConfig('studio-digital','#10242d','#d9f5ee','#20bfa9',edge_idle='#50727d',edge_live='#20bfa9',title_height=40,window_radius=0),
    'studio-analogue':SkinPackConfig('studio-analogue','#f2e3c4','#36291e','#ae6732',edge_idle='#79654c',edge_live='#ae6732',title_height=40,window_radius=8),
}


def rect(x,y,w,h,fill,rx=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"/>'


def path(d,colour,width=1,fill='none'):
    return f'<path d="{d}" stroke="{colour}" stroke-width="{width}" fill="{fill}" vector-effect="non-scaling-stroke"/>'


def circle(x,y,r,fill):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>'


def ticks(colour):
    out=''
    for angle in range(-135,136,27):
        a=math.radians(angle)
        out+=path(f'M{50+math.sin(a)*38:.3f} {50-math.cos(a)*38:.3f} L{50+math.sin(a)*43:.3f} {50-math.cos(a)*43:.3f}',colour,2)
    return out


def studio_art(name,w,h,c,analogue,state):
    live=state in ('hover','pressed','focused','selected','checked','active','connected')
    muted=state in ('disabled','unavailable')
    accent=c.edge_idle if muted else c.accent
    edge=accent if live else c.edge_idle
    def shell():
        if analogue:
            return rect(0,0,w,h,'#79654c',6)+rect(2,2,w-4,h-4,c.surface,5)+rect(4,h-5,w-8,2,'#c9b48d')
        return path(f'M8 1 H{w-2} V{h-9} L{w-10} {h-1} H1 V8 Z',edge,1,c.surface)+path(f'M8 5 H{w-8}',accent,1)
    if name=='desktop':
        if analogue:return rect(0,0,w,h,'#49372b')+path('M0 8 H64 M0 32 H64 M0 56 H64','#604838')+path('M0 22 H64 M0 46 H64','#3b2d25')
        return rect(0,0,w,h,'#08181f')+path('M0 8 V0 H8 M56 64 H64 V56','#27424c')
    if name=='title_bar':
        bg=('#66503c' if state=='active' else '#e0caa4') if analogue else ('#173f4c' if state=='active' else '#10242d')
        out=rect(0,0,w,h,bg)
        if analogue:
            out+=rect(0,h-4,w,4,'#a18a64')
            for x in (6,w-6):out+=circle(x,h/2,2,'#ab9169')
        else:out+=rect(0,h-3,w,3,accent)+rect(0,0,3,h,accent)
        return out
    if name.startswith('title_'):
        d={'title_close':'M10 10 L22 22 M22 10 L10 22','title_minimize':'M8 23 H24','title_maximize':'M8 9 H24 V24 H8 Z','title_restore':'M13 7 H25 V19 H20 M7 13 H19 V25 H7 Z'}[name]
        return shell()+path(d,c.ink,2)
    if name=='resize_grip':
        return path('M8 27 L27 8 M16 27 L27 16 M24 27 L27 24',c.ink,2)
    if name=='knob':
        if analogue:
            points=[]
            for i in range(48):
                a=math.tau*i/48;r=32 if i%2 else 35
                points.append(f'{50+math.sin(a)*r:.3f},{50-math.cos(a)*r:.3f}')
            return ticks(c.ink)+f'<polygon points="{" ".join(points)}" fill="#36291e"/>'+circle(50,50,26,'#554230')+circle(50,50,20,'#463323')
        return path('M25 5 H75 L95 25 V75 L75 95 H25 L5 75 V25 Z',edge,2,c.surface)+ticks(c.ink)+circle(50,50,30,'#08181f')+path('M29 72 H71',accent,2)
    if name=='gauge':
        if analogue:return shell()+rect(6,6,88,88,'#fff2d5',4)+ticks('#36291e')+path('M18 78 Q50 90 82 78','#ae6732',2)
        return shell()+ticks(c.ink)+circle(50,50,4,accent)
    if name in ('dial_pointer','gauge_pointer'):
        if analogue:
            if name=='dial_pointer':return rect(48,20,4,28,'#fff2d5',1)+rect(48,17,4,7,'#ae6732')
            return path('M50 54 L50 13','#9e342c',2)+circle(50,50,4,'#36291e')
        return path('M47 52 V19 L50 12 L53 19 V52 Z',accent,1,accent)
    if name in ('lamp','socket','plug'):
        if analogue:out=circle(50,50,38,'#79654c')+circle(50,50,31,'#36291e')+circle(50,50,24,accent if name=='lamp' and state!='inactive' else c.surface)
        else:out=rect(15,15,70,70,edge)+rect(21,21,58,58,'#08181f')+rect(30,30,40,40,accent if name=='lamp' and state!='inactive' else c.surface)
        if state=='unavailable':out+=path('M35 35 L65 65 M65 35 L35 65',c.ink,3)
        return out
    if name in ('slider_thumb','scrollbar_thumb'):
        out=shell()
        for x in (w*.4,w*.5,w*.6):out+=path(f'M{x} 7 V{h-7}',c.ink,1)
        return out
    if name in ('segment','meter_fill','progress','selection','legend_swatch'):
        if analogue:return rect(1,2,w-2,h-4,accent,4)+rect(3,4,w-6,2,'#e5b87a')
        return path(f'M5 2 H{w-2} V{h-6} L{w-6} {h-2} H2 V5 Z',accent,1,accent)
    if name=='trigger_pad':
        return shell()+rect(7,7,w-14,h-14,accent,8 if analogue else 0)
    return shell()


def bake_studio_skin(name,destination):
    """Bake one bundled studio identity with independent, reproducible state art."""
    config=STUDIO_CONFIGS[name];analogue=name=='studio-analogue';root=Path(destination)
    bake_desktop_skin_pack(config,root,style='analogue' if analogue else 'digital')
    manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    tree=ET.parse(root/'skin-defs.svg');defs=next(n for n in tree.getroot().iter() if n.tag.endswith('defs'))
    symbols={n.get('id'):n for n in defs if n.tag.endswith('symbol')}
    states=tuple(manifest['states']['chrome'])
    # These authored shapes use explicit fills and strokes; an unused fill paint
    # is avoided by putting their state fallback on stroke and authoring state art.
    manifest['states']['studio_art']={s:{'stroke':config.ink} for s in states}
    manifest['styles']={'window':{'title_height':40,'margin':10,
        'title_background':'#e0caa4' if analogue else '#10242d',
        'active_title_background':'#66503c' if analogue else '#173f4c'},
        'typography':{'menu':{'family':'sans-serif' if analogue else 'monospace'},
                      'caption':{'family':'serif' if analogue else 'monospace'}}}
    manifest['version']=2
    names={'desktop','title_bar','resize_grip','title_close','title_minimize','title_maximize','title_restore',
           'knob','gauge','dial_pointer','gauge_pointer','lamp','socket','plug','slider_thumb','scrollbar_thumb',
           'readout','numeric_field','text_field','text_area','plot_frame','panel','group','dialog','toolbar',
           'tab','tab_panel','trigger_pad','meter_fill','segment','progress','selection','legend_swatch'}
    manifest['families']['chrome']['title_bar']={'symbol':'chrome-title_bar','fit':'stretch','intrinsic':{'width':320,'height':40}}
    for family,entries in manifest['families'].items():
        for name,entry in entries.items():
            if name not in names:continue
            if name=='desktop':entry.update(fit='tile',intrinsic={'width':64,'height':64})
            if name=='resize_grip':entry['intrinsic']={'width':32,'height':32}
            w,h=entry['intrinsic']['width'],entry['intrinsic']['height']
            old=symbols.get(entry['symbol'])
            if old is not None:defs.remove(old)
            entry['state_group']='studio_art';entry['state_symbols']={}
            seen={}
            for state in ('normal',*states):
                body=studio_art(name,w,h,config,analogue,state)
                # Shape strokes use fixed ink; live accents remain authored fills.
                if body in seen:sid=seen[body]
                else:
                    sid=entry['symbol']+('' if state=='normal' else '-'+state)
                    node=ET.fromstring(f'<symbol xmlns="http://www.w3.org/2000/svg" id="{sid}" viewBox="0 0 {w} {h}" preserveAspectRatio="none">{body}</symbol>')
                    defs.append(node);seen[body]=sid
                entry['state_symbols'][state]=sid
    ET.register_namespace('','http://www.w3.org/2000/svg')
    (root/'skin-defs.svg').write_text(ET.tostring(tree.getroot(),encoding='unicode'),encoding='utf-8',newline='\n')
    (root/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8',newline='\n')
    return validate_skin_pack(root)
