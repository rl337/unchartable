"""Controlled widget snapshots composed from external pack artwork.

Application events, clocks and measurement calculations remain with the host.
"""
from dataclasses import dataclass
import copy
import math
from .scene import Group, Text, Path, Circle, Rectangle, Polyline
from .skin_pack.model import SkinPackError
from .skin_pack.svg_artwork import instantiate_symbol
from .skin_pack.instantiate import _symbol_index, plan_nine_slice


@dataclass(frozen=True)
class NumericValue:
    """An unmodified bounded value and explicit display domain.

    None denotes unavailable, never zero. formatted is host-supplied exact text;
    mapping is linear or log. step controls proposed edits, not display rounding.

    Examples
    --------
    >>> NumericValue(10, 1, 100, mapping='log').fraction
    0.5
    """
    value: float | None
    minimum: float
    maximum: float
    step: float = 1
    units: str = ''
    formatted: str | None = None
    mapping: str = 'linear'
    range_policy: str = 'reject'

    def __post_init__(self):
        values=(self.minimum,self.maximum,self.step)+(() if self.value is None else (self.value,))
        if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in values):
            raise ValueError('Numeric values must be finite numbers')
        if self.minimum>=self.maximum or self.step<=0 or self.mapping not in ('linear','log'):
            raise ValueError('Invalid numeric domain, step or mapping')
        if self.mapping=='log' and self.minimum<=0:
            raise ValueError('Log domain must be positive')
        if self.range_policy not in ('reject','clamp'):
            raise ValueError('range_policy must be reject or clamp')
        if self.range_policy=='reject' and self.value is not None and not self.minimum<=self.value<=self.maximum:
            raise ValueError('Value outside explicit domain')

    @property
    def fraction(self):
        if self.value is None:return None
        lo,hi,value=self.minimum,self.maximum,max(self.minimum,min(self.maximum,self.value))
        if self.mapping=='log':lo,hi,value=map(math.log,(lo,hi,value))
        return (value-lo)/(hi-lo)

    @property
    def range_state(self):
        if self.value is None:return 'unavailable'
        return 'under' if self.value<self.minimum else 'over' if self.value>self.maximum else 'within'

    @property
    def text(self):
        value='Unavailable' if self.value is None else (self.formatted if self.formatted is not None else str(self.value))
        return value + (f' {self.units}' if self.units else '')


@dataclass(frozen=True)
class SkinSymbol:
    """A named external appearance part, usable inside a Figure.

    state selects the family's declared state paints. Arbitrary fallback is
    forbidden. Hosts compose labels/content separately and supply real bounds.

    Examples
    --------
    >>> SkinSymbol('chrome', 'desktop').state
    'normal'
    """
    family: str
    name: str
    state: str = 'normal'

    def arrange(self, context, width, height):
        return symbol_items(context.skin_pack,self.family,self.name,width,height,self.state)


def symbol_items(pack,family,name,width,height,state='normal'):
    if pack is None:raise SkinPackError('SkinSymbol requires a loaded skin pack')
    try:entry=pack.manifest.families[family][name]
    except KeyError as exc:raise SkinPackError(f'Missing required variant {family}.{name}') from exc
    if not all(math.isfinite(v) for v in (width,height)) or width<(entry.min_width or 1) or height<(entry.min_height or 1):
        raise SkinPackError(f'{family}.{name} below manifest minimum')
    selected_symbol=(entry.state_symbols or {}).get(state,entry.symbol)
    index=_symbol_index(pack)
    if state!='normal':
        try:paints=pack.manifest.states[entry.state_group or family][state]
        except (KeyError,TypeError) as exc:raise SkinPackError(f'Unknown {family} state {state}') from exc
        index=copy.deepcopy(index)
        for symbol in index.values():
            for node in symbol.iter():
                for key,value in paints.items():
                    if node.get(key) not in (None,'none'):node.set(key,value)
    def place(symbol,x,y,w,h):return instantiate_symbol(index,symbol,x=x,y=y,width=w,height=h)
    if entry.fit=='nine_slice':
        n=entry.nine_slice
        return tuple(item for p in plan_nine_slice(width,height,n.corner,n.edge) for item in place(f'{n.symbol_prefix}-{p["piece"]}',p['x'],p['y'],p['w'],p['h']))
    if entry.fit=='none':width,height=entry.intrinsic_width or width,entry.intrinsic_height or height
    if entry.fit=='tile':
        tw,th=entry.intrinsic_width,entry.intrinsic_height
        if math.ceil(width/tw)*math.ceil(height/th)>10000:raise SkinPackError('Too many tiles')
        children=tuple(item for y in range(0,math.ceil(height),th) for x in range(0,math.ceil(width),tw) for item in place(selected_symbol,x,y,tw,th))
        return (Group(children,clip=(0,0,width,height)),)
    return place(selected_symbol,0,0,width,height)


@dataclass(frozen=True)
class NumericWidget:
    """A numeric input or observation with pack-authored geometry.

    presentation: field, stepper, slider, knob, meter, segmented, gauge, indicator.
    Numeric input and meter roles remain distinct. No data is normalized in-place.
    orientation is horizontal/vertical; peak uses the same declared domain.

    Examples
    --------
    >>> widget = NumericWidget('gain', NumericValue(-3, -60, 0), 'knob')
    >>> widget.model.value
    -3
    """
    id: str
    model: NumericValue
    presentation: str = 'field'
    label: str = ''
    mode: str = 'readonly'
    orientation: str = 'horizontal'
    state: str = 'normal'
    peak: float | None = None
    segments: int = 12
    thresholds: tuple[tuple[float, str], ...] = ()
    start_angle: float = -135
    sweep: float = 270
    show_text: bool = True
    segment_gap: float = 2

    def __post_init__(self):
        if not self.id or self.presentation not in ('field','stepper','slider','knob','meter','segmented','gauge','indicator'):
            raise ValueError('Unknown numeric presentation or missing id')
        if self.mode not in ('interactive','readonly','disabled') or self.orientation not in ('horizontal','vertical'):
            raise ValueError('Invalid widget mode/orientation')
        if type(self.segments) is not int or not 1<=self.segments<=256:raise ValueError('segments must be 1..256')
        if not all(math.isfinite(v) for v in (self.start_angle,self.sweep)) or not 0 < self.sweep <= 360:
            raise ValueError('Invalid angular sweep')
        previous=self.model.minimum
        for boundary,state in self.thresholds:
            if not previous<=boundary<=self.model.maximum or not state:
                raise ValueError('Thresholds must be ordered within the declared domain')
            previous=boundary
        if self.model.range_policy=='clamp' and self.presentation not in ('meter','segmented','gauge','indicator'):
            raise ValueError('Clamped display domains are for observations only')
        if type(self.show_text) is not bool or not math.isfinite(self.segment_gap) or self.segment_gap<0:
            raise ValueError('Invalid text visibility or segment gap')
        if not self.show_text and self.presentation not in ('meter','segmented','indicator'):
            raise ValueError('Compact strips require an observation presentation')
        if self.peak is not None: NumericValue(self.peak,self.model.minimum,self.model.maximum,mapping=self.model.mapping,range_policy=self.model.range_policy)

    def arrange(self,context,width,height):
        if width<(48 if self.show_text else 1) or height<(64 if self.show_text else 1):
            raise ValueError('NumericWidget bounds below required minimum')
        styles=getattr(getattr(context,'skin',None),'resolved_styles',None)
        caption=styles['typography']['caption'] if styles else dict(size=12,family='sans-serif',weight=400,style='normal')
        body=styles['typography']['body'] if styles else dict(size=14,family='sans-serif',weight=400,style='normal')
        if self.show_text:
            for text,spec in ((self.label,caption),(self.model.text,body)):
                needed=(context.renderer.text_layout.shape(text,spec['size'],spec['family'],weight=spec['weight'],style=spec['style']).width if styles else context.renderer.measure_text(text,spec['size']))
                if needed>width:raise ValueError(f'NumericWidget text requires width {math.ceil(needed)}; got {width}')
        p=context.skin_pack
        state='disabled' if self.mode=='disabled' else ('unavailable' if self.model.value is None else self.state)
        reserve=max(40,caption['size']+body['size']+14)
        body_h=height-reserve if self.show_text else height
        if body_h<1:raise ValueError('Numeric labels leave no artwork area')
        def art(name,w=width,h=body_h,x=0,y=0,s=state):return Group(symbol_items(p,'instrument',name,w,h,s),x,y)
        f=self.model.fraction
        def zone(value):
            result='active'
            for boundary,threshold_state in self.thresholds:
                if value>=boundary:result=threshold_state
            return result
        active_state=zone(self.model.value) if self.model.value is not None else 'inactive'
        items=[]
        kind=self.presentation
        if kind in ('knob','gauge'):
            size=min(width,body_h)
            items.append(art(kind,size,size,(width-size)/2))
            if f is not None:
                needle=symbol_items(p,'instrument','dial_pointer' if kind=='knob' else 'gauge_pointer',size,size,state)
                angle=math.radians(self.start_angle+self.sweep*f)
                items.append(Group(tuple(_rotate(n,angle,size/2,size/2) for n in needle),(width-size)/2))
        elif kind in ('slider','meter','segmented'):
            vertical=self.orientation=='vertical'
            items.append(art('slider_track' if kind=='slider' else 'meter_track'))
            if f is not None:
                if kind=='slider':
                    items.append(art('slider_thumb',width if vertical else 14,14 if vertical else body_h,0 if vertical else (width-14)*f,(body_h-14)*(1-f) if vertical else 0))
                elif kind=='meter' and f>0:
                    items.append(art('meter_fill',width if vertical else max(1,width*f),max(1,body_h*f) if vertical else body_h,0,body_h*(1-f) if vertical else 0,active_state))
                elif kind=='segmented':
                    for i in range(self.segments):
                        sw,sh=(width,body_h/self.segments-self.segment_gap) if vertical else (width/self.segments-self.segment_gap,body_h)
                        if min(sw,sh)<1:raise ValueError('Segments do not fit')
                        lower=self.model.minimum*(self.model.maximum/self.model.minimum)**(i/self.segments) if self.model.mapping=='log' else self.model.minimum+(self.model.maximum-self.model.minimum)*i/self.segments
                        items.append(art('segment',sw,sh,0 if vertical else i*width/self.segments,body_h-(i+1)*body_h/self.segments if vertical else 0,zone(lower) if (i+1)/self.segments<=f else 'inactive'))
            if self.peak is not None:
                pf=NumericValue(self.peak,self.model.minimum,self.model.maximum,mapping=self.model.mapping,range_policy=self.model.range_policy).fraction
                items.append(art('meter_peak',width if vertical else 3,3 if vertical else body_h,0 if vertical else (width-3)*pf,(body_h-3)*(1-pf) if vertical else 0))
        elif kind=='indicator':
            exceptional=self.mode=='disabled' or f is None
            lamp_state=state if exceptional else active_state if f>0 else 'inactive'
            items.append(Group((art('lamp',s=lamp_state),),opacity=1 if exceptional else 0.2+0.8*f))
        else:items.append(art('numeric_field' if kind=='field' else 'stepper'))
        ink=p.manifest.tokens['ink']
        if self.show_text:
            items.extend((Text(0,body_h+4,self.label,ink,caption['size'],family=caption['family'],weight=caption['weight'],style=caption['style']),Text(0,height-body['size']-4,self.model.text,ink,body['size'],family=body['family'],weight=body['weight'],style=body['style'])))
        return tuple(items)


def _rotate(item,angle,cx,cy):
    """Rotate shared scene primitives; artwork paths remain authored resources."""
    c,s=math.cos(angle),math.sin(angle)
    def point(x,y):return (cx+c*(x-cx)-s*(y-cy),cy+s*(x-cx)+c*(y-cy))
    if isinstance(item,Group):
        # Authored needle is local; nonzero nested translations are converted first.
        if item.x or item.y or item.clip:raise SkinPackError('Rotary artwork cannot contain translated/clipped scene groups')
        return Group(tuple(_rotate(n,angle,cx,cy) for n in item.children),opacity=item.opacity)
    if isinstance(item,Circle):return Circle(*point(item.x,item.y),item.radius,item.fill)
    if isinstance(item,Rectangle):return Polyline(tuple(point(x,y) for x,y in ((item.x,item.y),(item.x+item.width,item.y),(item.x+item.width,item.y+item.height),(item.x,item.y+item.height))),item.fill,0.01,item.fill,True)
    if isinstance(item,Polyline):return Polyline(tuple(point(*p) for p in item.points),item.stroke,item.width,item.fill,item.closed)
    if isinstance(item,Path):
        commands=[]
        for cmd in item.commands:
            coords=tuple(v for i in range(1,len(cmd),2) for v in point(cmd[i],cmd[i+1]))
            commands.append((cmd[0],*coords))
        return Path(tuple(commands),item.fill,item.stroke,item.width)
    raise SkinPackError('Unsupported rotary artwork primitive')


@dataclass(frozen=True)
class ChoiceValue:
    """Stable IDs, labels and authoritative selected ID; no label-based identity.

    Examples
    --------
    >>> ChoiceValue((('a', 'Alpha'), ('b', 'Beta')), 'b').text
    'Beta'
    """
    options: tuple[tuple[str,str], ...]
    selected: str

    def __post_init__(self):
        ids=[key for key,label in self.options]
        if not ids or len(ids)!=len(set(ids)) or any(not key for key in ids) or self.selected not in ids:
            raise ValueError('Invalid options/selected ID')

    @property
    def text(self):return dict(self.options)[self.selected]


@dataclass(frozen=True)
class SkinControl:
    """Command, boolean or choice snapshot with pack appearance and measured label.

    State is host supplied. A static render emits no events. The JS adapter uses
    the same kinds, option IDs, modes and appearances to propose host changes.

    Examples
    --------
    >>> SkinControl('enabled', 'boolean', True).value
    True
    """
    id: str
    kind: str
    value: bool | ChoiceValue | None = None
    label: str = ''
    presentation: str | None = None
    mode: str = 'readonly'
    state: str = 'normal'

    def __post_init__(self):
        if not self.id or self.kind not in ('command','boolean','choice') or self.mode not in ('interactive','readonly','disabled'):
            raise ValueError('Invalid control')
        if self.kind=='boolean' and type(self.value) is not bool:raise ValueError('Boolean value required')
        if self.kind=='choice' and not isinstance(self.value,ChoiceValue):raise ValueError('ChoiceValue required')

    def arrange(self,context,width,height):
        if height<32:raise ValueError('Control requires 32 units of height')
        family='instrument' if self.kind=='choice' else 'chrome'
        name=self.presentation or {'command':'button','boolean':'checkbox','choice':'dropdown'}[self.kind]
        state='checked' if self.kind=='boolean' and self.value else self.state
        glyph_width=min(32,height) if self.kind=='boolean' else width
        items=list(symbol_items(context.skin_pack,family,name,glyph_width,min(32,height) if self.kind=='boolean' else height,state))
        text=self.value.text if self.kind=='choice' else self.label
        text_x=glyph_width+8 if self.kind=='boolean' else 8
        if context.renderer.measure_text(text,14)>width-text_x-8:raise ValueError('Control label overflows width')
        items.append(Text(text_x,(height-14)/2,text,context.skin_pack.manifest.tokens['ink'],14))
        return (Group(tuple(items),opacity=.45),) if self.mode=='disabled' else tuple(items)


@dataclass(frozen=True)
class SkinPanel:
    """Pack-authored panel containing an existing Component with explicit insets.

    Examples
    --------
    >>> from unchartable import TextBlock
    >>> SkinPanel(TextBlock('Ready'), 'Status').padding
    12
    """
    content: object
    title: str = ''
    name: str = 'panel'
    padding: int = 12

    def arrange(self,context,width,height):
        top=self.padding+(24 if self.title else 0)
        if self.padding<0 or width<=2*self.padding or height<=top+self.padding:
            raise ValueError('Panel insets leave no content area')
        items=list(symbol_items(context.skin_pack,'chrome',self.name,width,height))
        if self.title:items.append(Text(self.padding,self.padding,self.title,context.skin_pack.manifest.tokens['ink'],14))
        items.append(Group(tuple(self.content.arrange(context,width-2*self.padding,height-top-self.padding)),self.padding,top,clip=(0,0,width-2*self.padding,height-top-self.padding)))
        return tuple(items)
