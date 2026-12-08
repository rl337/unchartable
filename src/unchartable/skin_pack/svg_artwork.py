"""Convert SVG Skin Pack symbol artwork into scene primitives.

Supported SVG subset (SKIN pack chrome/glyph defs for Python instantiate):

* Elements: ``symbol``, ``g``, ``rect``, ``circle``, ``ellipse``, ``path``,
  ``line``, ``polyline``, ``polygon``, ``use`` (same-document ``#id`` only).
* Presentation: ``fill``, ``stroke``, ``stroke-width``, ``opacity``, ``rx`` /
  ``ry`` on rects, ``viewBox`` on symbols. ``preserveAspectRatio="none"``
  (default for stretch/nine-slice targets).
* Transforms on ``g``/shapes: ``translate(...)`` and ``scale(...)`` only.
* Path data: commands that ``fontTools.svgLib.path.parse_path`` can record as
  M/L/C/Q/Z (arcs are converted to cubics).

Anything else in a referenced symbol tree MUST raise ``SkinPackError`` during
validation or instantiate — never silently redraw generic chrome.
"""
from __future__ import annotations

import re
import math
import copy
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path as FsPath

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path

from ..scene import Circle, Group, Path, Polyline, Rectangle
from .model import SkinPackError

SUPPORTED_ELEMENTS = frozenset({
    'svg', 'defs', 'symbol', 'g', 'rect', 'circle', 'ellipse', 'path',
    'line', 'polyline', 'polygon', 'use',
})
# Explicit subset: unsupported presentation must never silently disappear.
COMMON_ATTRIBUTES = {'id', 'fill', 'stroke', 'stroke-width', 'opacity', 'transform', 'vector-effect'}
ELEMENT_ATTRIBUTES = {
    'svg': {'width', 'height', 'viewBox', 'aria-hidden', 'data-ink'},
    'defs': set(), 'symbol': {'viewBox', 'preserveAspectRatio'}, 'g': set(),
    'rect': {'x', 'y', 'width', 'height', 'rx', 'ry'},
    'circle': {'cx', 'cy', 'r'}, 'ellipse': {'cx', 'cy', 'rx', 'ry'},
    'path': {'d'}, 'line': {'x1', 'y1', 'x2', 'y2'},
    'polyline': {'points'}, 'polygon': {'points'},
    'use': {'href', 'x', 'y', 'width', 'height'},
}

_UNSUPPORTED_HINT = frozenset({
    'text', 'tspan', 'image', 'foreignObject', 'script', 'style', 'filter',
    'mask', 'clipPath', 'linearGradient', 'radialGradient', 'pattern',
    'marker', 'animate', 'animateTransform', 'set', 'switch',
})
_HEX = re.compile(r'#[0-9a-fA-F]{6}\Z')
_TRANSLATE = re.compile(
    r'^translate\(\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*(?:[,\s]\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?))?\s*\)$'
)
_SCALE = re.compile(
    r'^scale\(\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*(?:[,\s]\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?))?\s*\)$'
)
_VIEWBOX = re.compile(
    r'^\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)'
    r'(?:[\s,]+([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)){3}\s*$'
)


def load_symbol_index(defs_path: FsPath) -> dict[str, ET.Element]:
    """Parse defs SVG and return symbol id → element map."""
    try:
        root = ET.fromstring(defs_path.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, ET.ParseError) as exc:
        raise SkinPackError(f'Skin pack defs SVG is not parseable: {exc}') from exc
    symbols: dict[str, ET.Element] = {}
    for node in root.iter():
        if _local(node.tag) == 'symbol' and node.get('id'):
            symbols[node.get('id')] = node
    if not symbols:
        raise SkinPackError('Skin pack defs SVG must define at least one symbol id')
    return symbols


def assert_supported_symbol_tree(symbol: ET.Element, *, symbol_id: str, index: dict[str, ET.Element]) -> None:
    """Fail hard when a symbol tree uses unsupported SVG features."""
    _walk_supported(symbol, symbol_id=symbol_id, index=index, seen=(symbol_id,))


def instantiate_symbol(
    index: dict[str, ET.Element],
    symbol_id: str,
    *,
    x: float,
    y: float,
    width: float,
    height: float,
    role: str = '',
) -> tuple:
    """Place authored symbol artwork into a target rectangle as scene primitives."""
    if width <= 0 or height <= 0:
        return ()
    symbol = index.get(symbol_id)
    if symbol is None:
        raise SkinPackError(f'Skin pack missing symbol id {symbol_id!r}')
    assert_supported_symbol_tree(symbol, symbol_id=symbol_id, index=index)
    vb = _view_box(symbol, symbol_id)
    sx = width / vb[2]
    sy = height / vb[3]
    symbol = copy.deepcopy(symbol)
    _inherit_paints(symbol)
    matrix = (sx, 0.0, 0.0, sy, x - vb[0] * sx, y - vb[1] * sy)
    if symbol.get('transform'):
        matrix = _multiply(matrix, _parse_transform(symbol.get('transform'), label=symbol_id))
    items = _emit_children(
        symbol,
        index=index,
        ox=matrix[4],
        oy=matrix[5],
        sx=matrix[0],
        sy=matrix[3],
        opacity=1.0,
        seen=(symbol_id,),
        role=role,
    )
    alpha = _number(symbol.attrib, 'opacity', 1)
    if not 0 <= alpha <= 1:
        raise SkinPackError('opacity must be between 0 and 1')
    return (Group(tuple(items), opacity=alpha),) if alpha != 1 else tuple(items)


def _inherit_paints(node, inherited=None):
    paints = dict(inherited if inherited is not None else {'fill':'#000000','stroke':'none','stroke-width':'1'})
    for name in ('fill', 'stroke', 'stroke-width'):
        if name in node.attrib:
            paints[name] = node.get(name)
        elif name in paints:
            node.set(name, paints[name])
    for child in node:
        _inherit_paints(child, paints)


@lru_cache(maxsize=64)
def cached_symbol_index(defs_path: str, digest: str) -> dict[str, ET.Element]:
    """Cache parsed symbols by absolute path + content digest."""
    return load_symbol_index(FsPath(defs_path))


def clear_symbol_index_cache() -> None:
    cached_symbol_index.cache_clear()


def _local(tag: str) -> str:
    return tag.rsplit('}', 1)[-1]


def _walk_supported(
    node: ET.Element,
    *,
    symbol_id: str,
    index: dict[str, ET.Element],
    seen: tuple[str, ...],
) -> None:
    tag = _local(node.tag)
    if tag in _UNSUPPORTED_HINT or tag not in SUPPORTED_ELEMENTS:
        raise SkinPackError(
            f'Skin pack symbol {symbol_id!r} uses unsupported SVG element {tag!r}'
        )
    for attr in node.attrib:
        if _local(attr) not in COMMON_ATTRIBUTES | ELEMENT_ATTRIBUTES[tag]:
            raise SkinPackError(f'Unsupported SVG attribute {attr!r} on {tag}')
    if node.get('vector-effect') not in (None, 'non-scaling-stroke'):
        raise SkinPackError('Unsupported vector-effect')
    if tag == 'symbol':
        _view_box(node, symbol_id)
        if node.get('preserveAspectRatio', 'none') != 'none':
            raise SkinPackError('Only preserveAspectRatio=none is supported')
    if tag == 'use':
        ref = _href(node)
        if ref in seen:
            raise SkinPackError(f'Skin pack symbol {symbol_id!r} has recursive use of {ref!r}')
        target = index.get(ref)
        if target is None:
            raise SkinPackError(f'Skin pack symbol {symbol_id!r} use references missing id {ref!r}')
        # Keep the full seen chain — do not restart via assert_supported_symbol_tree.
        _walk_supported(target, symbol_id=ref, index=index, seen=(*seen, ref))
        # Fall through: still validate transform/paint/children on the <use> itself.
    transform = node.get('transform')
    if transform:
        _parse_transform(transform, label=f'symbol {symbol_id!r}')
    for paint_attr in ('fill', 'stroke'):
        paint = node.get(paint_attr)
        if paint == 'currentColor':
            raise SkinPackError(
                f'Skin pack symbol {symbol_id!r} uses unsupported paint currentColor'
            )
        if paint not in (None, '', 'none') and not _HEX.fullmatch(paint):
            raise SkinPackError(
                f'Skin pack symbol {symbol_id!r} paint must be none or a six-digit hex colour, got {paint!r}'
            )
    for child in list(node):
        if isinstance(child.tag, str):
            _walk_supported(child, symbol_id=symbol_id, index=index, seen=seen)


def _view_box(symbol: ET.Element, symbol_id: str) -> tuple[float, float, float, float]:
    raw = symbol.get('viewBox')
    if not raw or not _VIEWBOX.match(raw):
        raise SkinPackError(f'Skin pack symbol {symbol_id!r} requires a numeric viewBox')
    parts = [float(p) for p in re.split(r'[\s,]+', raw.strip())]
    if not all(math.isfinite(v) for v in parts) or parts[2] <= 0 or parts[3] <= 0:
        raise SkinPackError(f'Skin pack symbol {symbol_id!r} viewBox width/height must be positive')
    return parts[0], parts[1], parts[2], parts[3]


def _href(node: ET.Element) -> str:
    ref = node.get('href') or node.get('{http://www.w3.org/1999/xlink}href') or ''
    if not ref.startswith('#') or len(ref) < 2 or '/' in ref or ref.startswith('#/'):
        raise SkinPackError(f'Skin pack use href must be a same-document #id, got {ref!r}')
    return ref[1:]


def _number(attrs: dict[str, str], key: str, default: float = 0.0) -> float:
    raw = attrs.get(key)
    if raw is None or raw == '':
        return default
    try:
        value = float(raw)
        if not math.isfinite(value):
            raise SkinPackError(f'Nonfinite SVG attribute {key}')
        return value
    except ValueError as exc:
        raise SkinPackError(f'Skin pack SVG attribute {key!r} must be numeric, got {raw!r}') from exc


def _paint(value: str | None, *, allow_none: bool = True) -> str | None:
    if value is None or value == '':
        return None
    if value == 'currentColor':
        raise SkinPackError(
            'Skin pack SVG paint currentColor is unsupported; use none or a six-digit hex colour'
        )
    if value == 'none':
        return None if allow_none else 'none'
    if not _HEX.fullmatch(value):
        raise SkinPackError(
            f'Skin pack SVG paint must be none or a six-digit hex colour, got {value!r}'
        )
    return value


def _parse_transform(value: str, *, label: str) -> tuple[float, float, float, float, float, float]:
    """Return SVG matrix (a,b,c,d,e,f) for supported translate/scale only."""
    value = value.strip()
    if any(not math.isfinite(float(n)) for n in re.findall(r'[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?', value)):
        raise SkinPackError('Transform values must be finite')
    m = _TRANSLATE.match(value)
    if m:
        tx = float(m.group(1))
        ty = float(m.group(2) or 0.0)
        return (1.0, 0.0, 0.0, 1.0, tx, ty)
    m = _SCALE.match(value)
    if m:
        sx = float(m.group(1))
        sy = float(m.group(2) or sx)
        return (sx, 0.0, 0.0, sy, 0.0, 0.0)
    raise SkinPackError(
        f'{label} uses unsupported transform {value!r}; only translate/scale are supported'
    )


def _multiply(
    left: tuple[float, float, float, float, float, float],
    right: tuple[float, float, float, float, float, float],
) -> tuple[float, float, float, float, float, float]:
    a1, b1, c1, d1, e1, f1 = left
    a2, b2, c2, d2, e2, f2 = right
    return (
        a1 * a2 + c1 * b2,
        b1 * a2 + d1 * b2,
        a1 * c2 + c1 * d2,
        b1 * c2 + d1 * d2,
        a1 * e2 + c1 * f2 + e1,
        b1 * e2 + d1 * f2 + f1,
    )


def _emit_children(
    parent: ET.Element,
    *,
    index: dict[str, ET.Element],
    ox: float,
    oy: float,
    sx: float,
    sy: float,
    opacity: float,
    seen: tuple[str, ...],
    role: str,
) -> list:
    items: list = []
    for child in list(parent):
        if not isinstance(child.tag, str):
            continue
        items.extend(
            _emit_node(
                child,
                index=index,
                ox=ox,
                oy=oy,
                sx=sx,
                sy=sy,
                opacity=opacity,
                seen=seen,
                role=role,
            )
        )
    return items


def _emit_node(
    node: ET.Element,
    *,
    index: dict[str, ET.Element],
    ox: float,
    oy: float,
    sx: float,
    sy: float,
    opacity: float,
    seen: tuple[str, ...],
    role: str,
) -> list:
    tag = _local(node.tag)
    if tag in _UNSUPPORTED_HINT or tag not in SUPPORTED_ELEMENTS:
        raise SkinPackError(f'Skin pack uses unsupported SVG element {tag!r}')
    local_opacity = opacity
    if node.get('opacity') is not None:
        try:
            local_opacity = opacity * float(node.get('opacity'))
        except ValueError as exc:
            raise SkinPackError(f'Skin pack opacity must be numeric, got {node.get("opacity")!r}') from exc
        if not 0 <= local_opacity <= 1:
            raise SkinPackError('Skin pack opacity must be between 0 and 1')
    matrix = (sx, 0.0, 0.0, sy, ox, oy)
    if node.get('transform'):
        matrix = _multiply(matrix, _parse_transform(node.get('transform'), label='Skin pack element'))
    if tag == 'g':
        # Apply accumulated opacity once via Group; children see opacity=1 relative to it.
        children = _emit_children(
            node,
            index=index,
            ox=matrix[4],
            oy=matrix[5],
            sx=matrix[0],
            sy=matrix[3],
            opacity=1.0,
            seen=seen,
            role=role,
        )
        if not children:
            return []
        if local_opacity != 1:
            return [Group(tuple(children), opacity=local_opacity)]
        return children
    if tag == 'use':
        ref = _href(node)
        if ref in seen:
            raise SkinPackError(f'Skin pack recursive use of symbol {ref!r}')
        target = index.get(ref)
        if target is None:
            raise SkinPackError(f'Skin pack use references missing symbol id {ref!r}')
        target = copy.deepcopy(target)
        _inherit_paints(target, {k: node.get(k) for k in ('fill', 'stroke', 'stroke-width') if node.get(k) is not None})
        local_opacity *= _number(target.attrib, 'opacity', 1)
        x = _number(node.attrib, 'x')
        y = _number(node.attrib, 'y')
        vb = _view_box(target, ref)
        width = _number(node.attrib, 'width', vb[2])
        height = _number(node.attrib, 'height', vb[3])
        # Apply use x/y/width/height in the current user space, then place.
        use_ox = matrix[4] + matrix[0] * x
        use_oy = matrix[5] + matrix[3] * y
        use_sx = matrix[0] * (width / vb[2])
        use_sy = matrix[3] * (height / vb[3])
        target_matrix = (use_sx, 0, 0, use_sy, use_ox - vb[0] * use_sx, use_oy - vb[1] * use_sy)
        if target.get('transform'):
            target_matrix = _multiply(target_matrix, _parse_transform(target.get('transform'), label=ref))
        placed = _emit_children(
            target,
            index=index,
            ox=target_matrix[4],
            oy=target_matrix[5],
            sx=target_matrix[0],
            sy=target_matrix[3],
            opacity=1.0,
            seen=(*seen, ref),
            role=role,
        )
        if local_opacity != 1 and placed:
            return [Group(tuple(placed), opacity=local_opacity)]
        return placed
    shaped = _shape_items(node, tag=tag, matrix=matrix, role=role)
    if local_opacity != 1 and shaped:
        return [Group(tuple(shaped), opacity=local_opacity)]
    return shaped


def _shape_items(
    node: ET.Element,
    *,
    tag: str,
    matrix: tuple[float, float, float, float, float, float],
    role: str,
) -> list:
    attrs = node.attrib
    fill = _paint(attrs.get('fill'))
    stroke = _paint(attrs.get('stroke'))
    stroke_scale = 1 if attrs.get('vector-effect') == 'non-scaling-stroke' else abs(matrix[0])
    stroke_width = stroke_scale * _number(attrs, 'stroke-width', 1.0 if stroke else 0.0)
    if fill is None and stroke is None:
        # SVG default fill is black; packs must be explicit. Treat missing as none
        # only when stroke is present; otherwise require an explicit paint.
        if 'fill' not in attrs and 'stroke' not in attrs:
            raise SkinPackError('Skin pack shapes require an explicit fill or stroke')
    if tag == 'rect':
        return _rect_items(attrs, matrix=matrix, fill=fill, stroke=stroke, stroke_width=stroke_width, role=role)
    if tag == 'circle':
        return _circle_items(attrs, matrix=matrix, fill=fill, stroke=stroke, stroke_width=stroke_width, role=role)
    if tag == 'ellipse':
        return _ellipse_items(attrs, matrix=matrix, fill=fill, stroke=stroke, stroke_width=stroke_width, role=role)
    if tag == 'line':
        x1, y1 = _map_point(matrix, _number(attrs, 'x1'), _number(attrs, 'y1'))
        x2, y2 = _map_point(matrix, _number(attrs, 'x2'), _number(attrs, 'y2'))
        if stroke is None:
            raise SkinPackError('Skin pack line elements require a stroke')
        return [Polyline(((x1, y1), (x2, y2)), stroke, max(stroke_width, 1e-6), role=role)]
    if tag in {'polyline', 'polygon'}:
        points = _parse_points(attrs.get('points', ''), matrix=matrix)
        if len(points) < 2:
            raise SkinPackError(f'Skin pack {tag} requires at least two points')
        closed = tag == 'polygon'
        return [Polyline(
            points,
            stroke or (fill or '#000000'),
            max(stroke_width, 1e-6) if stroke else 1e-6,
            fill=fill,
            closed=closed,
            role=role,
        )]
    if tag == 'path':
        d = attrs.get('d')
        if not d:
            raise SkinPackError('Skin pack path elements require a d attribute')
        commands = _path_commands(d, matrix=matrix)
        return [Path(
            commands,
            fill=fill,
            stroke=stroke,
            width=max(stroke_width, 1e-6) if stroke else 1.0,
        )]
    raise SkinPackError(f'Skin pack uses unsupported SVG element {tag!r}')


def _map_point(
    matrix: tuple[float, float, float, float, float, float], x: float, y: float
) -> tuple[float, float]:
    a, b, c, d, e, f = matrix
    return (a * x + c * y + e, b * x + d * y + f)


def _parse_points(raw: str, *, matrix: tuple[float, float, float, float, float, float]) -> tuple:
    if not raw or not raw.strip():
        return ()
    nums = [float(v) for v in re.split(r'[\s,]+', raw.strip()) if v]
    if not all(math.isfinite(n) for n in nums):
        raise SkinPackError("Point values must be finite")
    if len(nums) % 2:
        raise SkinPackError('Skin pack points lists must contain x/y pairs')
    return tuple(_map_point(matrix, nums[i], nums[i + 1]) for i in range(0, len(nums), 2))


def _path_commands(d: str, *, matrix: tuple[float, float, float, float, float, float]) -> tuple:
    pen = RecordingPen()
    target: RecordingPen | TransformPen = pen
    a, b, c, d_m, e, f = matrix
    if (a, b, c, d_m, e, f) != (1.0, 0.0, 0.0, 1.0, 0.0, 0.0):
        target = TransformPen(pen, (a, b, c, d_m, e, f))
    try:
        parse_path(d, target)
    except Exception as exc:  # fontTools raises assorted parse errors
        raise SkinPackError(f'Skin pack path data is not supported: {exc}') from exc
    commands = []
    for op, points in pen.value:
        if op == 'endPath':
            continue
        if op not in ('moveTo', 'lineTo', 'curveTo', 'qCurveTo', 'closePath'):
            raise SkinPackError(f'Skin pack path uses unsupported operation {op!r}')
        commands.append((
            {'moveTo': 'M', 'lineTo': 'L', 'curveTo': 'C', 'qCurveTo': 'Q', 'closePath': 'Z'}[op],
            *(v for point in points for v in point),
        ))
    if any(not math.isfinite(v) for cmd in commands for v in cmd[1:]):
        raise SkinPackError('Path values must be finite')
    if not commands or commands[0][0] != 'M':
        raise SkinPackError('Skin pack path data must produce a movable path')
    return tuple(commands)


def _rect_items(attrs, *, matrix, fill, stroke, stroke_width, role) -> list:
    x, y = _number(attrs, 'x'), _number(attrs, 'y')
    w, h = _number(attrs, 'width'), _number(attrs, 'height')
    if w < 0 or h < 0:
        raise SkinPackError('Skin pack rect width/height must be nonnegative')
    rx = attrs.get('rx')
    ry = attrs.get('ry')
    if rx is None and ry is None:
        radius = 0.0
    else:
        radius = _number(attrs, 'rx', _number(attrs, 'ry'))
        if ry is not None and abs(_number(attrs, 'ry') - radius) > 1e-9:
            # Unequal rx/ry → path (ellipse corners); equal → radius.
            return [_rounded_rect_path(x, y, w, h, _number(attrs, 'rx', 0), _number(attrs, 'ry', 0),
                                       matrix=matrix, fill=fill, stroke=stroke, stroke_width=stroke_width)]
    # Axis-aligned scale/translate only (our supported transforms).
    x0, y0 = _map_point(matrix, x, y)
    x1, y1 = _map_point(matrix, x + w, y + h)
    left, top = min(x0, x1), min(y0, y1)
    width, height = abs(x1 - x0), abs(y1 - y0)
    scaled_radius = abs(matrix[0]) * radius
    if stroke is None and fill is not None and abs(abs(matrix[0]) - abs(matrix[3])) < 1e-9:
        return [Rectangle(left, top, width, height, fill, role=role, radius=scaled_radius)]
    return [_rounded_rect_path(
        x, y, w, h, radius, radius,
        matrix=matrix, fill=fill, stroke=stroke, stroke_width=stroke_width or 1.0,
    )]


def _rounded_rect_path(x, y, w, h, rx, ry, *, matrix, fill, stroke, stroke_width) -> Path:
    rx = min(max(rx, 0.0), w / 2)
    ry = min(max(ry, 0.0), h / 2)
    if rx == 0 and ry == 0:
        d = f'M{x} {y} H{x + w} V{y + h} H{x} Z'
    else:
        d = (
            f'M{x + rx} {y} H{x + w - rx} Q{x + w} {y} {x + w} {y + ry} '
            f'V{y + h - ry} Q{x + w} {y + h} {x + w - rx} {y + h} '
            f'H{x + rx} Q{x} {y + h} {x} {y + h - ry} '
            f'V{y + ry} Q{x} {y} {x + rx} {y} Z'
        )
    return Path(
        _path_commands(d, matrix=matrix),
        fill=fill,
        stroke=stroke,
        width=max(stroke_width, 1e-6) if stroke else 1.0,
    )


def _circle_items(attrs, *, matrix, fill, stroke, stroke_width, role) -> list:
    cx, cy, r = _number(attrs, 'cx'), _number(attrs, 'cy'), _number(attrs, 'r')
    if r < 0:
        raise SkinPackError('Skin pack circle radius must be nonnegative')
    if stroke is None and fill is not None and abs(abs(matrix[0]) - abs(matrix[3])) < 1e-9 and matrix[1] == 0 and matrix[2] == 0:
        x, y = _map_point(matrix, cx, cy)
        return [Circle(x, y, abs(matrix[0]) * r, fill)]
    return _ellipse_items(
        {'cx': str(cx), 'cy': str(cy), 'rx': str(r), 'ry': str(r)},
        matrix=matrix, fill=fill, stroke=stroke, stroke_width=stroke_width, role=role,
    )


def _ellipse_items(attrs, *, matrix, fill, stroke, stroke_width, role) -> list:
    cx, cy = _number(attrs, 'cx'), _number(attrs, 'cy')
    rx, ry = _number(attrs, 'rx'), _number(attrs, 'ry')
    if rx < 0 or ry < 0:
        raise SkinPackError('Skin pack ellipse radii must be nonnegative')
    # Approximate with cubic path in local space, then transform.
    # kappa for circle approximation
    k = 0.5522847498307936
    d = (
        f'M{cx + rx} {cy} '
        f'C{cx + rx} {cy + k * ry} {cx + k * rx} {cy + ry} {cx} {cy + ry} '
        f'C{cx - k * rx} {cy + ry} {cx - rx} {cy + k * ry} {cx - rx} {cy} '
        f'C{cx - rx} {cy - k * ry} {cx - k * rx} {cy - ry} {cx} {cy - ry} '
        f'C{cx + k * rx} {cy - ry} {cx + rx} {cy - k * ry} {cx + rx} {cy} Z'
    )
    return [Path(
        _path_commands(d, matrix=matrix),
        fill=fill,
        stroke=stroke,
        width=max(stroke_width, 1e-6) if stroke else 1.0,
    )]
