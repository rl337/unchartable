"""Literal fixed-cell source figures with independently supplied syntax spans."""
from dataclasses import dataclass
import math
from .scene import Rectangle, Text, Polyline
from .components import label

ROLES = ('text','comment','keyword','string','number','entity','punctuation','operator','name','constant','error')


def contrast(a, b):
    def luminance(colour):
        rgb=[int(colour[i:i+2],16)/255 for i in (1,3,5)]
        return sum(v*k for v,k in zip((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb),(.2126,.7152,.0722)))
    x,y=sorted((luminance(a),luminance(b)))
    return (y+.05)/(x+.05)


def readable(colour, background):
    from .connection_palette import blend
    target=max(('#000000','#ffffff'),key=lambda c:contrast(c,background))
    for i in range(101):
        candidate=blend(colour,target,i/100)
        if contrast(candidate,background)>=4.5: return candidate
    return target


@dataclass(frozen=True)
class TokenSpan:
    """A half-open character-offset span in the original LF-normalised source.

    start/end are nonnegative integer offsets, start < end. role is one of text,
    comment, keyword, string, number, entity or punctuation. CodeFigure validates
    bounds and rejects overlapping spans; whitespace and newlines remain source.

    >>> from unchartable import TokenSpan
    >>> TokenSpan(0,3,'keyword').end
    3
    """
    start: int
    end: int
    role: str = 'text'

    def __post_init__(self):
        if type(self.start) is not int or type(self.end) is not int or not 0<=self.start<self.end or not isinstance(self.role,str):
            raise ValueError('Token spans need increasing integer offsets and a string role')
        if self.role not in ROLES:object.__setattr__(self,'role','text')


def syntax_spans(source, language):
    """Optionally tokenize the complete source with the installed Pygments grammar.

    Install unchartable[syntax]. Tokenisation happens before visual wrapping or
    column layout, preserving multiline grammar state. Returns TokenSpan values
    using Python character offsets; does not change source or render anything.
    Unknown languages and a missing optional dependency produce actionable errors.

    >>> from unchartable import syntax_spans
    >>> callable(syntax_spans)
    True
    """
    try:
        from pygments.lexers import get_lexer_by_name
        from pygments.token import Comment, Keyword, String, Number, Name, Punctuation
        from pygments.util import ClassNotFound
    except ImportError as exc:
        raise ValueError('Syntax grammars require unchartable[syntax] (Pygments)') from exc
    try: lexer=get_lexer_by_name(language)
    except ClassNotFound as exc: raise ValueError(f'Unknown syntax language: {language}') from exc
    spans=[]; cursor=0
    for offset,token,value in lexer.get_tokens_unprocessed(source):
        if offset!=cursor or source[offset:offset+len(value)]!=value:
            raise ValueError('Grammar altered source; supply explicit TokenSpan values')
        cursor+=len(value)
        role=next((r for category,r in ((Comment,'comment'),(Keyword,'keyword'),(String,'string'),(Number,'number'),(Name,'entity'),(Punctuation,'punctuation')) if token in category),'text')
        if value: spans.append(TokenSpan(offset,cursor,role))
    if cursor!=len(source): raise ValueError('Grammar did not cover the complete source')
    return tuple(spans)


@dataclass(frozen=True)
class CodeFigure:
    r"""Render literal source on a measured monospace grid, with compact default height.

    source is 1–40,000 characters, at most 800 LF-separated lines. Printable
    ASCII/Latin-1 cells are supported (excluding soft hyphen); controls, wide or
    combining characters fail explicitly. Tabs expand to tab_width stops (2/4/8).
    tokens use source character offsets. columns (1–3) read down then across;
    wrap=False rejects overflow. Wrapped rows use a separate '>' gutter marker.
    emphasis_lines are 1-based; emphasis_ranges are half-open source offsets.
    Syntax and emphasis ink is adjusted to at least 4.5:1 against the skin canvas.

    >>> from unchartable import CodeFigure, render
    >>> render(CodeFigure('value = 3\nprint(value)', line_numbers=True)).media_type
    'image/svg+xml'
    """
    source: str
    tokens: tuple[TokenSpan,...] = ()
    title: str = ''
    font_size: int | None = None
    tab_width: int = 4
    columns: int = 1
    wrap: bool = False
    line_numbers: bool = False
    emphasis_lines: tuple[int,...] = ()
    emphasis_ranges: tuple[tuple[int,int],...] = ()

    def __post_init__(self):
        if not isinstance(self.source,str) or not 1<=len(self.source)<=40000 or len(self.source.split('\n'))>800:
            raise ValueError('Code figure needs 1–40,000 characters and at most 800 lines')
        label(self.title)
        if (self.font_size is not None and (type(self.font_size) is not int or not 8<=self.font_size<=36)) or self.tab_width not in (2,4,8) or self.columns not in (1,2,3):
            raise ValueError('Font size 8–36, tab width 2/4/8 and columns 1–3 required')
        if type(self.wrap) is not bool or type(self.line_numbers) is not bool: raise ValueError('wrap and line_numbers must be booleans')
        for char in self.source:
            cp=ord(char)
            if char not in '\n\t' and not (32<=cp<=126 or 160<=cp<=255 and cp!=173):
                raise ValueError(f'Unsupported one-cell source character U+{cp:04X}; use LF line endings')
        object.__setattr__(self,'tokens',tuple(self.tokens))
        previous=0
        for span in sorted(self.tokens,key=lambda t:t.start):
            if span.start<previous or span.end>len(self.source): raise ValueError('Token spans overlap or exceed source')
            previous=span.end
        object.__setattr__(self,'emphasis_lines',tuple(self.emphasis_lines))
        object.__setattr__(self,'emphasis_ranges',tuple(tuple(r) for r in self.emphasis_ranges))
        if any(type(v) is not int or not 1<=v<=len(self.source.split('\n')) for v in self.emphasis_lines): raise ValueError('Emphasis line is outside source')
        if any(len(r)!=2 or any(type(v) is not int for v in r) or not 0<=r[0]<r[1]<=len(self.source) for r in self.emphasis_ranges): raise ValueError('Emphasis ranges must be within source')

    def _font_size(self, context):
        styles=getattr(context.skin,'resolved_styles',None)
        return self.font_size if self.font_size is not None else (styles['typography']['code']['size'] if styles else 16)

    def _title_height(self, context):
        styles=getattr(context.skin,'resolved_styles',None)
        return max(30,math.ceil(styles['typography']['title']['size']*styles['typography']['title']['line_height'])) if self.title and styles else (30 if self.title else 0)

    def _line_height(self, context):
        styles=getattr(context.skin,'resolved_styles',None)
        return styles['typography']['code']['line_height'] if styles else 1.6

    def _prefix_size(self, context):
        styles=getattr(context.skin,'resolved_styles',None)
        return styles['typography']['line_number']['size'] if styles else self._font_size(context)

    def _row_height(self, context):
        styles=getattr(context.skin,'resolved_styles',None)
        prefix=self._prefix_size(context)*(styles['typography']['line_number']['line_height'] if styles else 1.6) if self.line_numbers or self.wrap else 0
        return max(self._font_size(context)*self._line_height(context),prefix)

    def rows(self, context, width):
        cell=context.renderer.measure_text('M',self._font_size(context),'monospace')
        for char in set(self.source)-{'\n','\t'}:
            if abs(context.renderer.measure_text(char,self._font_size(context),'monospace')-cell)>.001:
                raise ValueError('Selected font does not provide a fixed-width cell for every source character')
        gutter=(len(str(len(self.source.split('\n'))))+2 if self.line_numbers else 2 if self.wrap else 0)*cell
        if self.line_numbers or self.wrap:
            prefix='9'*len(str(len(self.source.split('\n')))) if self.line_numbers else '>'
            gutter=context.renderer.measure_text(prefix,self._prefix_size(context),'monospace')+2*cell
        colwidth=(width-32-(self.columns-1)*32)/self.columns
        capacity=math.floor((colwidth-gutter)/cell)
        if capacity<1: raise ValueError('Code columns have no usable cells')
        roles=['text']*len(self.source)
        for span in self.tokens: roles[span.start:span.end]=[span.role]*(span.end-span.start)
        rows=[]; offset=0
        for number,line in enumerate(self.source.split('\n'),1):
            cells=[]
            for i,char in enumerate(line):
                expanded=' '*(self.tab_width-len(cells)%self.tab_width) if char=='\t' else char
                cells.extend((c,roles[offset+i],offset+i) for c in expanded)
            if len(cells)>capacity and not self.wrap: raise ValueError(f'Line {number} needs {len(cells)} cells; viewport fits {capacity}; enable wrap or widen')
            for start in range(0,max(1,len(cells)),capacity): rows.append((number,start>0,tuple(cells[start:start+capacity])))
            offset+=len(line)+1
        return tuple(rows),cell,gutter,colwidth

    def preferred_height(self, context, width):
        rows,*_=self.rows(context,width)
        return math.ceil(32+self._title_height(context)+math.ceil(len(rows)/self.columns)*self._row_height(context))

    def arrange(self, context, width, height):
        rows,cell,gutter,colwidth=self.rows(context,width)
        needed=self.preferred_height(context,width)
        if height<needed: raise ValueError(f'Code figure needs height {needed}; source is never clipped')
        skin=context.skin.chart_skin(); bg=skin.background
        colours=dict(zip(ROLES,(skin.text,skin.grid,skin.colors[0],skin.colors[2%len(skin.colors)],skin.colors[3%len(skin.colors)],skin.colors[1%len(skin.colors)],skin.text)))
        styles=getattr(context.skin,'resolved_styles',None)
        if styles:
            from .skin_styles import ALIASES
            syntax=styles['syntax'];bg=syntax['background']
            colours={r:syntax['roles'][ALIASES.get(r,r)] for r in ROLES}
        else:
            colours.update(operator=skin.text,name=skin.colors[1%len(skin.colors)],constant=skin.colors[1%len(skin.colors)],error=skin.colors[0])
            colours={k:readable(v,bg) for k,v in colours.items()}
        items=[Rectangle(0,0,width,height,bg)]
        if self.title:
            heading=styles['typography']['title'] if styles else dict(family='sans-serif',size=16,weight=400,style='normal')
            if context.renderer.text_layout.shape(self.title,heading['size'],heading['family'],weight=heading['weight'],style=heading['style']).width>width-32: raise ValueError('Code heading does not fit')
            items.append(Text(16,10,self.title,colours['text'],heading['size'],family=heading['family'],weight=heading['weight'],style=heading['style']))
        per_column=math.ceil(len(rows)/self.columns); top=16+self._title_height(context)
        shaper=context.renderer.text_layout
        font_path=getattr(getattr(context.renderer,'options',None),'font_path',None)
        metrics=shaper.shape('Mg',self._font_size(context),'monospace',font_path=font_path)
        for index,(number,continued,cells) in enumerate(rows):
            column,row=divmod(index,per_column); x=16+column*(colwidth+32); y=top+row*self._row_height(context)
            prefix='>' if continued else str(number) if self.line_numbers else ''
            if number in self.emphasis_lines:
                if styles:items.append(Rectangle(x,y,colwidth,self._row_height(context),syntax['emphasis_background']))
                items.append(Rectangle(x-7,y,3,self._font_size(context)*1.3,syntax['emphasis_marker'] if styles else colours['keyword']))
            if prefix:
                name='continuation' if continued else 'line_number'
                if styles and number in self.emphasis_lines:name='emphasis_'+name
                items.append(Text(x,y,prefix,syntax[name] if styles else colours['comment'],self._prefix_size(context),family='monospace'))
            for i,(char,role,offset) in enumerate(cells):
                run=shaper.shape(char,self._font_size(context),'monospace',font_path=font_path)
                items.append(Text(x+gutter+i*cell,y-metrics.top+run.top,char,(syntax['emphasis_roles'][ALIASES.get(role,role)] if styles and number in self.emphasis_lines else colours[role]),self._font_size(context),family='monospace'))
                if any(a<=offset<b for a,b in self.emphasis_ranges):
                    items.append(Polyline(((x+gutter+i*cell,y+self._font_size(context)*1.25),(x+gutter+(i+1)*cell,y+self._font_size(context)*1.25)),(syntax['emphasis_roles']['keyword'] if styles and number in self.emphasis_lines else colours['keyword']),1))
        return tuple(items)
