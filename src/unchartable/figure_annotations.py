"""Measured figure explanations shared by adapters and public components."""
from dataclasses import dataclass
import math
from .scene import Text, Rectangle, Circle
from .components import label
from .chart_model import finite_number


@dataclass(frozen=True)
class FigureAnnotation:
    """A note, legend, colour scale or bubble-area key in an annotation panel.

    kind is note/legend/scale/bubble. colour is an optional hex override; otherwise
    palette_index selects a skin colour. scale values are (low, high), bubble
    values are nonnegative sample sizes with a positive maximum. Text wraps at
    measured word boundaries; an unbreakable word that cannot fit fails.

    >>> from unchartable import FigureAnnotation
    >>> FigureAnnotation('Measured voltage', kind='legend').kind
    'legend'
    """
    text: str
    kind: str = 'note'
    values: tuple = ()
    colour: str | None = None
    palette_index: int = 0

    def __post_init__(self):
        label(self.text)
        object.__setattr__(self,'values',tuple(self.values))
        if self.kind not in ('note','legend','scale','bubble'): raise ValueError('Unknown annotation kind')
        if type(self.palette_index) is not int or self.palette_index<0: raise ValueError('Invalid palette index')
        if self.colour is not None:
            import re
            if not re.fullmatch(r'#[0-9a-fA-F]{6}',self.colour): raise ValueError('Annotation colour must be hex RGB')
        for v in self.values: finite_number(v)
        if self.kind=='scale' and (len(self.values)!=2 or self.values[0]>=self.values[1]): raise ValueError('Scale key needs increasing endpoints')
        if self.kind=='bubble' and (not self.values or min(self.values)<0 or max(self.values)<=0 or len(self.values)>6): raise ValueError('Bubble key needs 1–6 nonnegative values and a positive maximum')


def annotation_layout(entries, renderer, palette, width, start=0):
    items=[]; y=start
    for entry in entries:
        if not isinstance(entry,FigureAnnotation): raise ValueError('Expected FigureAnnotation entries')
        ink=entry.colour or palette.colors[entry.palette_index%len(palette.colors)]
        indent=24 if entry.kind=='legend' else 0
        if indent: items.append(Rectangle(0,y+3,12,12,ink))
        line=''
        for word in entry.text.split():
            if renderer.measure_text(word,16)>width-indent: raise ValueError('Annotation word exceeds panel width')
            candidate=(line+' '+word).strip()
            if renderer.measure_text(candidate,16)>width-indent:
                items.append(Text(indent,y,line,palette.text,16));y+=22;line=word
            else: line=candidate
        if line: items.append(Text(indent,y,line,palette.text,16));y+=22
        if entry.kind=='scale':
            from .connection_palette import blend
            for i in range(32): items.append(Rectangle(i*width/32,y,width/32+.1,12,blend(palette.background,ink,i/31)))
            y+=18
            for x,v,anchor in ((0,entry.values[0],'start'),(width,entry.values[1],'end')):
                if renderer.measure_text(f'{v:g}',14)>width/2: raise ValueError('Scale endpoint labels exceed panel width')
                items.append(Text(x,y,f'{v:g}',palette.text,14,anchor))
            y+=20
        if entry.kind=='bubble':
            cell=width/len(entry.values)
            for i,v in enumerate(entry.values):
                radius=18*math.sqrt(v/max(entry.values))
                if max(36,renderer.measure_text(f'{v:g}',14))>cell: raise ValueError('Bubble key exceeds panel width')
                items += [Circle((i+.5)*cell,y+18,radius,ink),Text((i+.5)*cell,y+42,f'{v:g}',palette.text,14,'middle')]
            y+=64
        y+=12
    return tuple(items), y


@dataclass(frozen=True)
class AnnotatedFigure:
    """Compose a chart/component with measured side explanations.

    side is left or right; entries are FigureAnnotation objects. title/subtitle/
    source remain visible captions. The allocated Figure size is fixed; use the
    FigureComposer compact policy when content-driven height is desired. Overflow
    raises rather than shrinking text or discarding notes.

    >>> from unchartable import AnnotatedFigure, FigureAnnotation, PieChart, render
    >>> figure = AnnotatedFigure(PieChart(('A','B'), (2,3)), (FigureAnnotation('Source: measured counts'),))
    >>> render(figure).media_type
    'image/svg+xml'
    """
    content: object
    entries: tuple = ()
    title: str = ''
    subtitle: str = ''
    source: str = ''
    side: str = 'left'

    def __post_init__(self):
        if self.side not in ('left','right'): raise ValueError('Annotation side must be left or right')
        object.__setattr__(self,'entries',tuple(self.entries))
        for value in (self.title,self.subtitle,self.source): label(value)
        if any(not isinstance(v,FigureAnnotation) for v in self.entries): raise ValueError('Expected FigureAnnotation entries')

    def arrange(self, context, width, height):
        from .figure_composer import compose_figure
        options=self._options(width,height)
        if context.composer:
            return context.composer.layout(self.content,options,context=context).items
        return compose_figure(self.content,options,context).items

    def _options(self,width,height):
        from .figure_composer import CompositionOptions
        return CompositionOptions(width,height,self.side,False,
                                  getattr(self.content,'minimum_height',520),
                                  self.title,self.subtitle,self.source,self.entries)
