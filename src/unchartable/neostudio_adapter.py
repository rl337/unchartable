"""Translate NeoStudio's resolved generic screen nodes into portable geometry.

Timeline evaluation, commands, pointer choreography and video remain in NeoStudio.
Pass its node-property snapshot separately; this module never interprets events.
"""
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


class NeoStudioSceneService:
    """Render a resolved ``{canvas: {width,height}, nodes: [...]}`` snapshot.

    ui/mono font roles use the injected FontProvider, not browser font CSS.
    Non-regular font weights and text compression fail explicitly.
    """
    def __init__(self, renderer: Renderer, text: TextLayout):
        self.renderer, self.text = renderer, text

    def layout(self, document, *, state=None):
        width, height = document['canvas']['width'], document['canvas']['height']
        if any(type(v) is not int or not 64 <= v <= 4096 for v in (width, height)):
            raise ValueError('Screen dimensions must be integers from 64 to 4096')
        state = {} if state is None else state
        seen = set(); count = 0

        def visit(node, depth=0, alpha=1):
            nonlocal count
            count += 1
            if depth > 32 or count > 2000:
                raise ValueError('Screen exceeds 2000 nodes or 32 nesting levels')
            identifier = node.get('id')
            if not isinstance(identifier, str) or not identifier or identifier in seen:
                raise ValueError('Screen nodes require unique nonempty IDs')
            seen.add(identifier)
            p = dict(node)
            overrides = state.get(identifier, {})
            if set(overrides) - {'visible', 'x', 'y', 'width', 'height', 'opacity', 'fill', 'stroke', 'color', 'text', 'font_size', 'scroll_y', 'viewport_content_height'}:
                raise ValueError(f'Unsupported snapshot property for {identifier}')
            p.update(overrides)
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
                        items += [Rectangle(vw-bw, inset, bw, track, bar.get('track_color', '#e8edf3'), radius=bw/2),
                                  Rectangle(vw-bw, ty, bw, thumb, bar.get('thumb_color', '#9aa7b5'), radius=bw/2)]
                else:
                    items.append(Group(children, clip=(0, 0, w, h) if p.get('clip') else None))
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
                items.append(Image(0, 0, w, h, base64.b64decode(src[len(prefix):], validate=True)))
            elif kind == 'text':
                items.extend(self._text(p))
            else:
                raise ValueError(f'Unsupported screen node type: {kind}')
            if p.get('visible', True) is False:
                return ()
            # Canvas inherits alpha per drawing operation, not per whole group.
            return (Group(tuple(items), x, y, opacity=1 if kind == 'group' else alpha),)

        items = tuple(item for node in document['nodes'] for item in visit(node))
        if set(state)-seen:
            raise ValueError(f'Snapshot targets unknown node IDs: {sorted(set(state)-seen)}')
        return Scene(width, height, items)

    def _text(self, node):
        if str(node.get('font_weight', 400)) not in ('400', 'normal'):
            raise ValueError(f"{node['id']}: non-regular font weights need a compatible font adapter")
        if node.get('max_width'):
            raise ValueError('Compressed max_width text is not supported; use wrap_width')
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
                    if self.renderer.measure_text(current+chunk, size, family) <= wrap:
                        current += chunk
                        continue
                    if current:
                        wrapped.append(current.rstrip()); current = ''
                    if chunk.isspace():
                        continue
                    for char in chunk:
                        if self.renderer.measure_text(char, size, family) > wrap:
                            raise ValueError('Text viewport cannot fit a glyph')
                        if current and self.renderer.measure_text(current+char, size, family) > wrap:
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
        items = tuple(Text(0, i*leading+(self.text.shape(line, size, family).top if baseline == 'alphabetic' else 0),
                           line, node.get('color', '#ffffff'), size, align, family) for i, line in enumerate(lines))
        if viewport:
            return (Group(items, clip=(0, -_number(viewport, 'top_offset'), vw, vh)),)
        return items

    def render(self, document, *, state=None):
        return self.renderer.render(self.layout(document, state=state))
