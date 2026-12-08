"""Use the same role metrics for measurement and rendered text."""
from .scene import Text


def role_spec(skin, role, size=14):
    styles=getattr(skin,'resolved_styles',None)
    return (styles or {}).get('typography',{}).get(role,dict(size=size,family='sans-serif',weight=400,style='normal',line_height=1.6))


def font(spec):
    return {key:spec[key] for key in ('size','family','weight','style')}


def measure(renderer,text,spec):
    return renderer.text_layout.shape(text,**font(spec),font_path=getattr(getattr(renderer,'options',None),'font_path',None)).width


def text(x,y,value,ink,spec,**kwargs):
    return Text(x,y,value,ink,**font(spec),**kwargs)
