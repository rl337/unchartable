"""Host-owned window state and portable control/hit geometry."""
import math
from .skin_styles import resolve_skin_styles, contrast


def window_layout(manifest,state):
    """Resolve a window without changing host bounds, presentation or focus.

    A control's stable id survives maximize/restore. Its intent changes; hosts
    accept/reject intents and return authoritative state. Missing variants fail
    when rendered through ordinary SkinSymbol/createInstance adapters.
    """
    if not isinstance(state,dict) or not isinstance(state.get('id'),str) or not state['id'] or not isinstance(state.get('title',''),str):raise ValueError('Window requires stable id and title')
    if state.get('presentation','normal') not in ('normal','minimized','maximized'):raise ValueError('Invalid window presentation')
    if any(k in state and type(state[k]) is not bool for k in ('active','focused','resizable')):raise ValueError('Window flags must be booleans')
    raw=manifest.as_dict() if hasattr(manifest,'as_dict') else manifest
    spec=raw['families']['chrome']['window'];style=resolve_skin_styles(raw)['window']
    width,height=state.get('width'),state.get('height')
    minimum=(max(spec.get('min_width',1),style['minimum_width']),max(spec.get('min_height',1),style['minimum_height']))
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<minimum[i] for i,v in enumerate((width,height))):raise ValueError('Window bounds below declared minimum')
    visible=state.get('visible_controls',style['controls']);enabled=state.get('enabled_controls',style['controls'])
    if not isinstance(visible,(list,tuple)) or not isinstance(enabled,(list,tuple)) or len(set(visible))!=len(visible) or set(visible)-set(style['controls']) or set(enabled)-set(style['controls']):raise ValueError('Invalid window control set')
    controls=[];size=style['control_size'];gap=style['gap'];margin=style['margin']
    names=[n for n in style['controls'] if n in visible]
    start=margin if style['side']=='left' else width-margin-len(names)*(size+gap)+gap
    if start<margin or style['title_height']<size+2*margin:raise ValueError('Window controls do not fit')
    for i,name in enumerate(names):
        intent='restore' if name=='maximize' and state.get('presentation')=='maximized' else name
        controls.append(dict(id=state['id']+'/'+name,intent=intent,symbol='title_'+intent,enabled=name in enabled,x=start+i*(size+gap),y=margin,width=size,height=size))
    left=start+len(names)*(size+gap) if style['side']=='left' else margin
    right=width-margin if style['side']=='left' else start-gap
    inset=spec.get('content_inset',dict(left=margin,top=style['title_height'],right=margin,bottom=margin))
    top=max(inset['top'],style['title_height']);content=dict(x=inset['left'],y=top,width=width-inset['left']-inset['right'],height=height-top-inset['bottom'])
    if right<=left or min(content['width'],content['height'])<=0:raise ValueError('Window leaves no title/content area')
    return dict(id=state['id'],width=width,height=height,minimum=list(minimum),title=dict(x=left,y=margin,width=right-left,height=style['title_height']-2*margin),content=content,content_visible=state.get('presentation','normal')!='minimized',controls=controls,resize=dict(x=width-16,y=height-16,width=16,height=16,enabled=state.get('resizable',True) and state.get('presentation','normal')=='normal'))


from dataclasses import dataclass
@dataclass(frozen=True)
class SkinWindow:
    """Static controlled-window composition; state contains authoritative bounds.

    Content uses the resolved clipped inset. Minimized windows render only chrome;
    commands and application focus/z-order remain the host's responsibility.
    """
    state: dict
    content: object | None = None

    def arrange(self,context,width,height):
        from .skin_widgets import symbol_items
        from .scene import Group,Text
        model={**self.state,'width':width,'height':height};pack=context.skin_pack
        plan=window_layout(pack.manifest,model);style=resolve_skin_styles(pack.manifest)
        active='active' if model.get('active',False) else 'inactive';title=style['typography']['menu']
        h=height if plan['content_visible'] else style['window']['title_height']
        items=list(symbol_items(pack,'chrome','window',width,h)) if plan['content_visible'] else []
        items.extend(symbol_items(pack,'chrome','title_bar' if 'title_bar' in pack.manifest.families['chrome'] else 'toolbar',width,style['window']['title_height'],active))
        box=plan['title'];text=model.get('title','')
        run=context.renderer.text_layout.shape(text,title['size'],title['family'],weight=title['weight'],style=title['style'])
        if run.width>box['width'] or title['size']>box['height']:raise ValueError('Window title exceeds measured bounds')
        background=style['window']['active_title_background' if model.get('active',False) else 'title_background']
        ink=pack.manifest.tokens['ink']
        if contrast(ink,background)<4.5:ink=max(('#000000','#ffffff'),key=lambda c:contrast(c,background))
        items.append(Text(box['x'],box['y'],text,ink,title['size'],family=title['family'],weight=title['weight'],style=title['style']))
        for c in plan['controls']:items.append(Group(symbol_items(pack,'chrome',c['symbol'],c['width'],c['height'],('normal' if model.get('active',False) else 'inactive') if c['enabled'] else 'disabled'),c['x'],c['y']))
        if plan['content_visible']:
            if self.content is not None:
                c=plan['content'];items.append(Group(tuple(self.content.arrange(context,c['width'],c['height'])),c['x'],c['y'],clip=(0,0,c['width'],c['height'])))
            if plan['resize']['enabled']:
                r=plan['resize'];items.append(Group(symbol_items(pack,'chrome','resize_grip',r['width'],r['height']),r['x'],r['y']))
        if model.get('focused',False):
            ring=symbol_items(pack,'chrome','focus_ring',width,h,'focused')
            for clip in ((0,0,width,2),(0,h-2,width,2),(0,0,2,h),(width-2,0,2,h)):items.append(Group(ring,clip=clip))
        return tuple(items)
