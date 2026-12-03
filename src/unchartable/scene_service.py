"""Public scene validation and encoding, independent of application timelines."""
from dataclasses import dataclass
import math
import re
import struct
import zlib
from .scene import Scene, Group, Rectangle, Circle, Polyline, Text, Path, Image
from .renderers.base import Renderer
from .text_layout import TextLayout


@dataclass(frozen=True)
class SceneLimits:
    """Per-scene resource budgets supplied by ChartConfig.get_scene_limits().

    All limits are positive integers. Budgets cover canvas and image dimensions,
    total node/text/image/path counts and nesting depth. Defaults permit a
    4096-square canvas and bounded embedded noninterlaced PNG images.

    >>> from unchartable import SceneLimits
    >>> SceneLimits().max_depth
    32
    """
    max_dimension: int = 4096
    max_pixels: int = 16_777_216
    max_nodes: int = 10000
    max_depth: int = 32
    max_text: int = 100000
    max_image_bytes: int = 16_000_000
    max_path_commands: int = 100000

    def __post_init__(self):
        if any(type(v) is not int or v <= 0 for v in self.__dict__.values()):
            raise ValueError('Scene limits must be positive integers')


def validate_png(data, limits):
    """Check bounded embedded PNG framing, CRC and compressed scanlines."""
    if not isinstance(data, bytes) or len(data) > limits.max_image_bytes or data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('image data: expected bounded PNG bytes')
    offset = 8; compressed = bytearray(); header = None; ended = False; palette = None
    while offset < len(data):
        if offset+12 > len(data): raise ValueError('image data: truncated PNG chunk')
        length = int.from_bytes(data[offset:offset+4], 'big')
        kind = data[offset+4:offset+8]; body = data[offset+8:offset+8+length]
        end = offset+12+length
        if end > len(data) or zlib.crc32(kind+body) != int.from_bytes(data[end-4:end], 'big'):
            raise ValueError('image data: invalid PNG chunk or CRC')
        if header is None:
            if kind != b'IHDR' or length != 13: raise ValueError('image data: missing PNG header')
            header = struct.unpack('>IIBBBBB', body)
        elif kind == b'IHDR': raise ValueError('image data: duplicate PNG header')
        if kind == b'PLTE':
            if compressed or palette is not None or not length or length%3 or length>768:
                raise ValueError('image data: invalid palette')
            palette = body
        if kind == b'IDAT': compressed.extend(body)
        if kind not in (b'IHDR',b'IDAT',b'IEND',b'PLTE') and not kind[0]&32:
            raise ValueError('image data: unsupported critical PNG chunk')
        offset = end
        if kind == b'IEND':
            if length or offset != len(data): raise ValueError('image data: invalid PNG end')
            ended = True; break
    if not header or not ended or not compressed: raise ValueError('image data: incomplete PNG')
    w,h,bits,colour,compression,filtering,interlace = header
    channels = {0:1,2:3,3:1,4:2,6:4}.get(colour)
    valid_bits = {0:(1,2,4,8,16),2:(8,16),3:(1,2,4,8),4:(8,16),6:(8,16)}
    if not channels or bits not in valid_bits[colour] or compression or filtering or interlace:
        raise ValueError('image data: unsupported PNG encoding (noninterlaced required)')
    if min(w,h) <= 0 or max(w,h) > limits.max_dimension or w*h > limits.max_pixels:
        raise ValueError('image data: pixel budget exceeded')
    if colour == 3 and palette is None: raise ValueError('image data: indexed PNG requires palette')
    row = (w*channels*bits+7)//8; expected = (row+1)*h
    decoder = zlib.decompressobj()
    try: raw = decoder.decompress(bytes(compressed), expected+1)
    except zlib.error as exc: raise ValueError('image data: invalid compressed pixels') from exc
    if len(raw) != expected or not decoder.eof or decoder.unused_data or any(raw[i] > 4 for i in range(0, expected, row+1)):
        raise ValueError('image data: invalid PNG scanlines')
    return w*h


class SceneService:
    """Validate existing geometry before SVG/PNG encoding or raw raster output.

    layout(scene) returns the validated Scene without encoding or writing files.
    Geometry uses scene units; fonts use the injected TextLayout. Errors identify
    the scene item path and property. Scene models are experimental 0.x APIs;
    unknown primitive types fail rather than silently disappearing.

    >>> from unchartable import Scene, Text, create_scene_service
    >>> service = create_scene_service()
    >>> scene = Scene(160, 80, (Text(10, 10, 'Hello', '#112233'),))
    >>> service.layout(scene) is scene
    True
    >>> service.render(scene).media_type
    'image/svg+xml'
    """
    def __init__(self, renderer: Renderer, text: TextLayout, limits: SceneLimits):
        self.renderer, self.text, self.limits = renderer, text, limits

    def layout(self, scene):
        if not isinstance(scene, Scene): raise TypeError('Expected Scene geometry')
        limits = self.limits
        if any(type(v) is not int or not 1 <= v <= limits.max_dimension for v in (scene.width, scene.height)) or scene.width*scene.height > limits.max_pixels:
            raise ValueError('scene dimensions: pixel/dimension budget exceeded')
        count = 0; chars = 0; commands = 0; image_bytes = 0; image_pixels = 0
        def number(v, prop, minimum=None):
            if isinstance(v, bool) or not isinstance(v, (float,int)) or not math.isfinite(v) or minimum is not None and v < minimum:
                raise ValueError(f'{prop}: invalid finite geometry')
        def colour(v, prop):
            names = {'black','white','red','green','blue','yellow','gray','grey','silver','maroon','purple','fuchsia','lime','olive','navy','teal','aqua','orange'}
            if isinstance(v,str) and not v.startswith('#') and v.lower() not in names:
                raise ValueError(f'{prop}: use hex RGB/RGBA or a basic named colour')
            if v is not None and (not isinstance(v,str) or not re.fullmatch(r'#[0-9a-fA-F]{3,4}|#[0-9a-fA-F]{6}|#[0-9a-fA-F]{8}|[a-zA-Z]+', v)):
                raise ValueError(f'{prop}: invalid colour')
        def visit(nodes, path='items', depth=0):
            nonlocal count,chars,commands,image_bytes,image_pixels
            if depth > limits.max_depth: raise ValueError(f'{path}: nesting budget exceeded')
            for i,n in enumerate(nodes):
                at=f'{path}[{i}]';count+=1
                if count > limits.max_nodes: raise ValueError(f'{at}: node budget exceeded')
                if not isinstance(n,(Group,Rectangle,Circle,Polyline,Text,Path,Image)):
                    raise ValueError(f'{at}: unsupported primitive {type(n).__name__}')
                for key in ('x','y','width','height','radius','size'):
                    if hasattr(n,key): number(getattr(n,key),f'{at}.{key}',0 if key in ('width','height','radius','size') else None)
                for key in ('fill','stroke'):
                    if hasattr(n,key): colour(getattr(n,key),f'{at}.{key}')
                if isinstance(n,(Rectangle,Circle,Text)) and n.fill is None:
                    raise ValueError(f'{at}.fill: colour required')
                if isinstance(n,Polyline) and (n.stroke is None or n.width<=0):
                    raise ValueError(f'{at}.stroke: colour and positive width required')
                if isinstance(n,Group):
                    number(n.opacity,f'{at}.opacity',0)
                    if n.opacity>1: raise ValueError(f'{at}.opacity: must be <= 1')
                    if n.clip is not None:
                        if len(n.clip)!=4: raise ValueError(f'{at}.clip: expected x,y,width,height')
                        for j,v in enumerate(n.clip): number(v,f'{at}.clip',0 if j>1 else None)
                    visit(n.children,at+'.children',depth+1)
                elif isinstance(n,Text):
                    if not isinstance(n.text,str): raise ValueError(f'{at}.text: expected string')
                    chars+=len(n.text)
                    if chars>limits.max_text: raise ValueError(f'{at}.text: text budget exceeded')
                    if n.anchor not in ('start','middle','end'): raise ValueError(f'{at}.anchor: unsupported')
                    try:
                        font_path = getattr(getattr(self.renderer,'options',None),'font_path',None)
                        self.text.shape(n.text,n.size,n.family,font_path,weight=n.weight,style=n.style)
                    except (ValueError,KeyError,FileNotFoundError) as exc: raise ValueError(f'{at}.text: {exc}') from exc
                elif isinstance(n,Polyline):
                    for point in n.points:
                        if len(point)!=2: raise ValueError(f'{at}.points: expected pairs')
                        for v in point: number(v,f'{at}.points')
                elif isinstance(n,Path):
                    commands+=len(n.commands)
                    if commands>limits.max_path_commands: raise ValueError(f'{at}: path budget exceeded')
                elif isinstance(n,Image):
                    image_bytes+=len(n.data)
                    if image_bytes>limits.max_image_bytes: raise ValueError(f'{at}: image byte budget exceeded')
                    try:
                        image_pixels += validate_png(n.data,limits)
                        if image_pixels>limits.max_pixels: raise ValueError('image data: total pixel budget exceeded')
                    except ValueError as exc: raise ValueError(f'{at}: {exc}') from exc
        visit(scene.items)
        return scene

    def render(self, scene):
        """Encode validated geometry with the configured backend."""
        return self.renderer.render(self.layout(scene))

    def render_rgba(self, scene):
        """Return caller-owned Pillow RGBA pixels; SVG configurations reject this."""
        scene = self.layout(scene)
        method = getattr(self.renderer,'render_rgba',None)
        if method is None: raise ValueError('Configured backend does not support raster output')
        return method(scene)
