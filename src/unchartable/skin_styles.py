"""Deterministic semantic appearance resolution shared with the browser stub."""
from copy import deepcopy
import math
import re

TEXT_ROLES=('body','title','subtitle','menu','caption','source','axis','legend','diagram','card','code','line_number')
SYNTAX_ROLES=('text','comment','keyword','string','number','operator','name','constant','error')
ALIASES={'entity':'name','punctuation':'operator','plain':'text'}
HEX=re.compile(r'^#[0-9a-fA-F]{6}$')


def contrast(a,b):
    def lum(c):
        values=[int(c[i:i+2],16)/255 for i in (1,3,5)]
        return sum((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4)*k for v,k in zip(values,(.2126,.7152,.0722)))
    lo,hi=sorted((lum(a),lum(b)));return (hi+.05)/(lo+.05)


def readable(colour,background):
    target=max(('#000000','#ffffff'),key=lambda c:contrast(c,background))
    for step in range(101):
        value='#'+''.join(f'{int(int(colour[i:i+2],16)+(int(target[i:i+2],16)-int(colour[i:i+2],16))*step/100+.5):02x}' for i in (1,3,5))
        if contrast(value,background)>=4.5:return value
    return target


def _merge(default,override):
    if not isinstance(override,dict) or set(override)-set(default):raise ValueError('Unknown skin style role')
    result=deepcopy(default)
    for key,value in override.items():
        result[key]=_merge(default[key],value) if isinstance(default[key],dict) else value
    return result


def resolve_skin_styles(manifest):
    """Resolve optional manifest styles without skin-name branches.

    Missing roles inherit shared defaults; syntax colours are adjusted by the
    same 1%-step sRGB algorithm on both backends to meet 4.5:1 contrast.
    Unknown fields are errors. Tokenizers map unknown roles to text.
    """
    raw=manifest.as_dict() if hasattr(manifest,'as_dict') else manifest
    t=raw['tokens'];p=raw.get('palette') or dict(canvas=t['surface'],text=t['ink'],grid=t['edge_idle'],series=[t['accent'],t['selected'],t['edge_live'],t['ink'],t['edge_idle'],t['surface']])
    typography={r:dict(family='monospace' if r in ('code','line_number') else 'sans-serif',size=22 if r=='title' else 12 if r in ('caption','source','line_number') else 16 if r in ('subtitle','code') else 14,weight=400,style='normal',line_height=1.6,fallback=['symbols']) for r in TEXT_ROLES}
    syntax=dict(zip(SYNTAX_ROLES,(p['text'],p['grid'],p['series'][0],p['series'][2],p['series'][3],p['text'],p['series'][1],p['series'][1],p['series'][0])))
    defaults=dict(window=dict(controls=['minimize','maximize','close'],side='right',control_size=20,gap=4,margin=4,title_height=32,minimum_width=160,minimum_height=80,title_background=(raw.get('states') or {}).get('chrome',{}).get('inactive',{}).get('fill',p['canvas']),active_title_background=(raw.get('states') or {}).get('chrome',{}).get('active',{}).get('fill',p['canvas'])),typography=typography,syntax=dict(background=p['canvas'],emphasis_background=p['canvas'],emphasis=p['series'][0],line_number=p['grid'],continuation=p['text'],roles=syntax),diagram=dict(foreground=p['text'],background=p['canvas'],border=p['grid'],edge_colour=p['text'],accent=p['series'][0],stroke_width=1.8,border_width=1,edge_width=3,radius=5,separator=p['grid'],label_background=p['canvas'],selection=t['selected'],fills={r:p['canvas'] for r in ('process','decision','terminator','input','subroutine','class','interface','provider','group','region')}),palette=dict(canvas=p['canvas'],text=p['text'],muted=p['grid'],grid=p['grid'],series=p['series'],regions=p['series'],continuous=[[0,p['series'][0]],[1,p['series'][-1]]],missing=p['grid'],emphasis=p['series'][0]))
    result=_merge(defaults,raw.get('styles',{}))
    w=result['window']
    if w['side'] not in ('left','right') or not isinstance(w['controls'],list) or len(w['controls'])!=len(set(w['controls'])) or set(w['controls'])-{'close','minimize','maximize'}:raise ValueError('Invalid window controls')
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0 or v>4096 for k,v in w.items() if k not in ('controls','side','title_background','active_title_background')) or w['control_size']<1:raise ValueError('Invalid window metrics')
    for role,spec in result['typography'].items():
        if spec['family'] not in ('sans-serif','monospace','serif') or spec['style'] not in ('normal','italic') or spec['fallback']!=['symbols']:raise ValueError('Unsupported portable typography family/style/fallback')
        if spec['family']=='serif' and spec['weight'] not in (400,700):raise ValueError('Packaged serif supports 400/700')
        if role in ('code','line_number') and (spec['family']!='monospace' or spec['style']!='normal' or spec['weight']!=400):raise ValueError('Code roles require upright regular monospace metrics')
        for key,lo,hi in (('size',8,72),('weight',100,900),('line_height',1,3)):
            v=spec[key]
            if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi or key=='weight' and not isinstance(v,int):raise ValueError('Invalid typography metric')
    def colour(c):
        if not isinstance(c,str) or not HEX.fullmatch(c):raise ValueError('Invalid style colour')
    colour(w['title_background']);colour(w['active_title_background'])
    d=result['diagram']
    for k,v in d.items():
        if k=='fills':
            for c in v.values():colour(c)
        elif k in ('stroke_width','border_width','edge_width','radius'):
            upper={'stroke_width':3.5,'border_width':4,'edge_width':5,'radius':32}[k]
            if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not (0 if k=='radius' else .5)<=v<=upper:raise ValueError('Invalid diagram metric')
        else:colour(v)
    pal=result['palette']
    for k,v in pal.items():
        if k in ('series','regions'):
            if not isinstance(v,list) or not v:raise ValueError('Empty categorical palette')
            for c in v:colour(c)
        elif k=='continuous':
            if not isinstance(v,list) or len(v)<2:raise ValueError('Continuous scale requires stops')
            previous=-1
            for stop in v:
                if not isinstance(stop,list) or len(stop)!=2 or isinstance(stop[0],bool) or not isinstance(stop[0],(int,float)) or not previous<stop[0]<=1:raise ValueError('Invalid continuous stops')
                previous=stop[0];colour(stop[1])
            if v[0][0]!=0 or v[-1][0]!=1:raise ValueError('Continuous stops must span 0..1')
        else:colour(v)
    syn=result['syntax']
    for k,v in syn.items():
        for c in (v.values() if k=='roles' else (v,)):colour(c)
    for role in ('line_number','continuation'):syn['emphasis_'+role]=readable(syn[role],syn['emphasis_background'])
    syn['emphasis_marker']=readable(syn['emphasis'],syn['emphasis_background'])
    syn['emphasis_roles']={r:readable(c,syn['emphasis_background']) for r,c in syn['roles'].items()}
    syn['roles']={r:readable(c,syn['background']) for r,c in syn['roles'].items()}
    for role in ('line_number','continuation','emphasis'):syn[role]=readable(syn[role],syn['background'])
    return result


def continuous_colour(styles,value,minimum,maximum):
    """Piecewise sRGB scale on an explicit domain; None uses the missing mask."""
    p=styles['palette']
    if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in (minimum,maximum)) or minimum>=maximum:raise ValueError('Invalid colour-scale domain')
    if value is None:return p['missing']
    if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value):raise ValueError('Invalid colour-scale value')
    f=max(0,min(1,(value-minimum)/(maximum-minimum)));stops=p['continuous']
    for (a,ca),(b,cb) in zip(stops,stops[1:]):
        if f<=b:
            t=(f-a)/(b-a)
            return '#'+''.join(f'{int(int(ca[i:i+2],16)+(int(cb[i:i+2],16)-int(ca[i:i+2],16))*t+.5):02x}' for i in (1,3,5))
