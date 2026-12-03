"""Resolved screen geometry and base-relative snapshots; no event simulation."""
import base64
import math
import re
from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path

from .chart_model import finite_number
from .radial_charts import arc
from .renderers.base import Renderer
from .scene import Scene, Group, Rectangle, Polyline, Path, Image, Text
from .text_layout import TextLayout
from .widget_skin import WidgetSkin
from .scene_service import SceneService, validate_png


def _number(node, key, default=0):
    value = node.get(key, default)
    finite_number(value)
    return value


def _path(commands, fill=None, stroke=None, width=1):
    return Path(tuple(commands), fill, stroke, width)


def _recorded_path(recording):
    result = []
    for op, points in recording:
        if op == 'endPath':
            continue
        if op not in ('moveTo', 'lineTo', 'curveTo', 'qCurveTo', 'closePath'):
            raise ValueError(f'Unsupported path operation: {op}')
        result.append(({'moveTo': 'M', 'lineTo': 'L', 'curveTo': 'C', 'qCurveTo': 'Q', 'closePath': 'Z'}[op],
                       *(v for point in points for v in point)))
    return result


class ResolvedSceneService:
    """Validate and render resolved canvas/node snapshots without application events.

    Documents contain canvas width/height and nodes. Snapshot properties override
    base values independently on every call. capabilities() lists supported node
    types and properties, including anchored pointers/carets. ui/mono font roles
    use the injected provider; unsupported text compression raises an error.

    >>> from unchartable import create_render_session
    >>> create_render_session().snapshots.layout({'canvas':{'width':100,'height':80},'nodes':[]}).width
    100
    """
    def __init__(self, renderer: Renderer, text: TextLayout, scenes: SceneService, skin: WidgetSkin):
        self.renderer, self.text, self.scenes = renderer, text, scenes
        self.skin = skin

    @staticmethod
    def capabilities():
        """Resolved adapter v1 supports these properties; events remain external."""
        common = ('id','type','x','y','width','height','visible','opacity')
        result = {kind: common+properties for kind,properties in {
            'group': ('children','clip','viewport','scroll_y','viewport_content_height'),
            'rect': ('fill','stroke','stroke_width','radius'),
            'circle': ('fill','stroke','stroke_width'),
            'line': ('stroke','stroke_width'),
            'path': ('data','fill','stroke','stroke_width'),
            'image': ('src',),
            'pointer': ('size','scale'),
            'caret': ('thickness','scale'),
            'text': ('text','color','font','font_size','font_weight','font_style','line_height','wrap_width','max_width','align','baseline','viewport','capabilities'),
        }.items()}
        result['pointer'] = tuple(k for k in result['pointer'] if k not in ('width','height'))
        result['caret'] = tuple(k for k in result['caret'] if k != 'width')
        return result

    def layout(self, document, *, state=None):
        if not isinstance(document,dict) or set(document)-{'canvas','nodes'}:
            raise ValueError('document: expected canvas and nodes only')
        if not isinstance(document.get('canvas'),dict) or set(document['canvas']) != {'width','height'} or not isinstance(document.get('nodes'),(tuple,list)):
            raise ValueError('document: canvas width/height and node sequence required')
        width, height = document['canvas']['width'], document['canvas']['height']
        if any(type(v) is not int or not 64 <= v <= 4096 for v in (width, height)):
            raise ValueError('Screen dimensions must be integers from 64 to 4096')
        state = {} if state is None else state
        if not isinstance(state,dict): raise ValueError('snapshot: expected node-property mapping')
        seen = set(); count = 0

        def visit(node, depth=0, alpha=1):
            identifier = node.get('id','<missing>') if isinstance(node,dict) else '<invalid>'
            try: return visit_node(node,depth,alpha)
            except (ValueError,TypeError,KeyError) as exc:
                raise ValueError(f'node {identifier}: {exc}') from exc

        def visit_node(node, depth=0, alpha=1):
            nonlocal count
            count += 1
            if depth > 32 or count > 2000:
                raise ValueError('Screen exceeds 2000 nodes or 32 nesting levels')
            identifier = node.get('id')
            if not isinstance(identifier, str) or not identifier or identifier in seen:
                raise ValueError('Screen nodes require unique nonempty IDs')
            seen.add(identifier)
            allowed = self.capabilities().get(node.get('type'))
            if allowed is None: raise ValueError(f"type: unsupported {node.get('type')}")
            unknown = set(node)-set(allowed)
            if unknown: raise ValueError(f'unsupported properties: {sorted(unknown)}')
            if 'visible' in node and type(node['visible']) is not bool: raise ValueError('visible: expected boolean')
            p = dict(node)
            overrides = state.get(identifier, {})
            if set(overrides) - {'visible', 'x', 'y', 'width', 'height', 'opacity', 'fill', 'stroke', 'color', 'text', 'font_size', 'font_weight', 'font_style', 'scroll_y', 'viewport_content_height', 'size', 'scale', 'thickness', 'max_width'}:
                raise ValueError(f'Unsupported snapshot property for {identifier}')
            if set(overrides)-set(allowed): raise ValueError(f'unsupported snapshot properties: {sorted(set(overrides)-set(allowed))}')
            p.update(overrides)
            if 'viewport' in p:
                viewport = p['viewport']
                keys = {'width','height','content_height','scroll_y','scrollbar'} if p['type']=='group' else {'width','height','auto_scroll','top_offset'}
                if not isinstance(viewport,dict) or set(viewport)-keys:
                    raise ValueError('viewport: unsupported properties')
                bar = viewport.get('scrollbar')
                if bar is not None and (not isinstance(bar,dict) or set(bar)-{'inset','width','min_thumb','track_color','thumb_color'}):
                    raise ValueError('viewport.scrollbar: unsupported properties')
            if 'visible' in p and type(p['visible']) is not bool: raise ValueError('visible: expected boolean')
            x, y, w, h = (_number(p, key) for key in ('x', 'y', 'width', 'height'))
            if p['type'] != 'line' and (w < 0 or h < 0):
                raise ValueError('Node dimensions cannot be negative')
            opacity = _number(p, 'opacity', 1)
            if not 0 <= opacity <= 1:
                raise ValueError('Node opacity must be from zero to one')
            alpha *= opacity
            kind = p['type']
            fill, stroke = p.get('fill'), p.get('stroke')
            sw = _number(p, 'stroke_width', 1)
            items = []
            if kind == 'group':
                children = tuple(item for child in p.get('children', ()) for item in visit(child, depth+1, alpha))
                viewport = p.get('viewport')
                if viewport:
                    vw, vh = _number(viewport, 'width'), _number(viewport, 'height')
                    content = _number(p, 'viewport_content_height', viewport.get('content_height', vh))
                    if min(vw, vh) <= 0 or content < 0:
                        raise ValueError('Invalid viewport dimensions')
                    maximum = max(0, content-vh)
                    scroll = max(0, min(maximum, _number(p, 'scroll_y', viewport.get('scroll_y', 0))))
                    items.append(Group((Group(children, y=-scroll),), clip=(0, 0, vw, vh)))
                    bar = viewport.get('scrollbar')
                    if bar and maximum:
                        inset = _number(bar, 'inset'); bw = _number(bar, 'width', 10)
                        track = vh-2*inset
                        if track <= 0 or bw <= 0 or bw > vw or inset < 0:
                            raise ValueError('Invalid scrollbar dimensions')
                        thumb = min(track, max(_number(bar, 'min_thumb', 24), track*vh/content))
                        ty = inset+scroll/maximum*(track-thumb)
                        items.append(Group((Rectangle(vw-bw, inset, bw, track, bar.get('track_color', '#e8edf3'), radius=bw/2),
                                  Rectangle(vw-bw, ty, bw, thumb, bar.get('thumb_color', '#9aa7b5'), radius=bw/2)), opacity=alpha))
                else:
                    items.append(Group(children, clip=(0, 0, w, h) if p.get('clip') else None))
            elif kind == 'pointer':
                from .screen_indicators import ScreenPointer
                items.extend(ScreenPointer(_number(p,'size',32), _number(p,'scale',1)).geometry(self.skin))
            elif kind == 'caret':
                from .screen_indicators import ScreenCaret
                items.extend(ScreenCaret(_number(p,'height',24), _number(p,'thickness',2), _number(p,'scale',1)).geometry(self.skin))
            elif kind == 'rect':
                r = max(0, min(_number(p, 'radius'), w/2, h/2))
                commands = [('M', r, 0), ('L', w-r, 0)]
                commands += arc(w-r, r, r, -math.pi/2, 0) if r else []
                commands += [('L', w, h-r)]
                commands += arc(w-r, h-r, r, 0, math.pi/2) if r else []
                commands += [('L', r, h)]
                commands += arc(r, h-r, r, math.pi/2, math.pi) if r else []
                commands += [('L', 0, r)]
                commands += arc(r, r, r, math.pi, 3*math.pi/2) if r else []
                commands += [('Z',)]
                items.append(_path(commands, fill, stroke, sw))
            elif kind == 'circle':
                r = min(w, h)/2
                items.append(_path([('M', w/2+r, h/2), *arc(w/2, h/2, r, 0, math.tau), ('Z',)], fill, stroke, sw))
            elif kind == 'line':
                items.append(Polyline(((0, 0), (w, h)), stroke or '#ffffff', sw))
            elif kind == 'path':
                pen = RecordingPen()
                parse_path(p['data'], pen)
                items.append(_path(_recorded_path(pen.value), fill, stroke, sw))
            elif kind == 'image':
                src = p['src']
                prefix = 'data:image/png;base64,'
                if not isinstance(src, str) or not src.startswith(prefix) or len(src) > 16_000_000:
                    raise ValueError('Screen images must be embedded PNG data URLs below 16 MB')
                data = base64.b64decode(src[len(prefix):], validate=True)
                validate_png(data,self.scenes.limits)
                items.append(Image(0, 0, w, h, data))
            elif kind == 'text':
                items.extend(self._text(p))
            else:
                raise ValueError(f'Unsupported screen node type: {kind}')
            if kind != 'group':
                self.scenes.layout(Scene(width,height,tuple(items)))
            if p.get('visible', True) is False:
                return ()
            # Canvas inherits alpha per drawing operation, not per whole group.
            return (Group(tuple(items), x, y, opacity=1 if kind == 'group' else alpha),)

        items = tuple(item for node in document['nodes'] for item in visit(node))
        if set(state)-seen:
            raise ValueError(f'Snapshot targets unknown node IDs: {sorted(set(state)-seen)}')
        return self.scenes.layout(Scene(width, height, items))

    def _text(self, node):
        weight = node.get('font_weight', 400)
        weight = {'normal': 400, 'bold': 700}.get(str(weight), weight)
        if isinstance(weight, str) and weight.isdigit(): weight = int(weight)
        style = node.get('font_style', 'normal')
        fit=node.get('max_width')
        if fit is not None:
            finite_number(fit)
            if fit <= 0: raise ValueError('max_width must be positive')
            if node.get('wrap_width') is not None: raise ValueError('Choose max_width or wrap_width, not both')
        role = node.get('font', 'ui')
        if role not in ('ui', 'mono'):
            raise ValueError(f'Unknown screen font role: {role}')
        family = 'monospace' if role == 'mono' else 'sans-serif'
        size = _number(node, 'font_size', 16)
        leading = _number(node, 'line_height', size*1.35)
        if size <= 0 or leading <= 0:
            raise ValueError('Font size and line height must be positive')
        value = node.get('text', '')
        if not isinstance(value, str) or len(value) > 100_000:
            raise ValueError('Text nodes require bounded strings')
        font_path = getattr(getattr(self.renderer,'options',None),'font_path',None)
        measure = lambda value: self.text.shape(value, size, family, font_path, weight=weight, style=style).width
        lines = []
        wrap = node.get('wrap_width')
        if wrap is not None:
            finite_number(wrap)
            if wrap <= 0:
                raise ValueError('Text wrap width must be positive')
        for line in value.split('\n'):
            if wrap is None:
                lines.append(line)
            else:
                current = ''; wrapped = []
                for chunk in re.findall(r'\s+|[^\s]+', line):
                    if measure(current+chunk) <= wrap:
                        current += chunk
                        continue
                    if current:
                        wrapped.append(current.rstrip()); current = ''
                    if chunk.isspace():
                        continue
                    for char in chunk:
                        if measure(char) > wrap:
                            raise ValueError('Text viewport cannot fit a glyph')
                        if current and measure(current+char) > wrap:
                            wrapped.append(current); current = ''
                        current += char
                if current or not wrapped:
                    wrapped.append(current.rstrip())
                lines.extend(wrapped)
        align = {'left': 'start', 'center': 'middle', 'right': 'end'}.get(node.get('align', 'left'))
        baseline = node.get('baseline', 'alphabetic')
        if align is None or baseline not in ('alphabetic', 'top'):
            raise ValueError('Supported text alignments: left/center/right; baselines: alphabetic/top')
        viewport = node.get('viewport')
        if viewport:
            vw, vh = _number(viewport, 'width'), _number(viewport, 'height')
            if min(vw, vh) <= 0:
                raise ValueError('Invalid text viewport')
            if viewport.get('auto_scroll'):
                lines = lines[-max(1, int(vh//leading)):]
        for line in lines: measure(line)  # validate fonts even for top-baseline/invisible text
        items = tuple(Text(0, i*leading+(self.text.shape(line, size, family, font_path, weight=weight, style=style).top if baseline == 'alphabetic' else 0),
                           line, node.get('color', '#ffffff'), size, align, family, weight, style,fit) for i, line in enumerate(lines))
        if viewport:
            return (Group(items, clip=(0, -_number(viewport, 'top_offset'), vw, vh)),)
        return items

    def render(self, document, *, state=None):
        return self.renderer.render(self.layout(document, state=state))
