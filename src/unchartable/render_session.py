"""Reusable rendering services with bounded layout caching and explicit identities."""
from collections import OrderedDict
from dataclasses import dataclass, asdict, fields, is_dataclass
from functools import lru_cache
import hashlib
import importlib.metadata
import math
from pathlib import Path
from .chart_model import Chart
from .components import Figure, LayoutContext
from .scene import Scene
from .chart_service import ChartService
from .figure_service import FigureService
from .scene_service import SceneService
from .resolved_scene import ResolvedSceneService
from .text_layout import TextLayout


@lru_cache(maxsize=32)
def font_digest(identity):
    return hashlib.sha256(Path(identity[0]).read_bytes()).hexdigest()


@dataclass(frozen=True)
class RenderCacheOptions:
    """Bound resolved-layout reuse for a RenderSession.

    max_layouts defaults to 32 and must be an integer from 0 through 256.
    Zero disables layout caching; shaping and face caches remain independently
    bounded. Supply through ChartConfig.get_render_cache_options().

    >>> from unchartable import RenderCacheOptions
    >>> RenderCacheOptions(max_layouts=0).max_layouts
    0
    """
    max_layouts: int = 32

    def __post_init__(self):
        if type(self.max_layouts) is not int or not 0<=self.max_layouts<=256:
            raise ValueError('max_layouts must be an integer from 0 to 256')


def object_identity(value):
    return {'class':f'{type(value).__module__}.{type(value).__qualname__}',
            'configuration':asdict(value) if is_dataclass(value) else dict(vars(value))}


def immutable(value):
    from enum import Enum
    if value is None or isinstance(value,(str,bytes,int,float,bool,Enum)): return True
    if isinstance(value,tuple): return all(immutable(v) for v in value)
    if is_dataclass(value) and value.__dataclass_params__.frozen:
        return all(immutable(getattr(value,f.name)) for f in fields(value))
    return False


class RenderSession:
    """Reuse injected chart, figure, scene and snapshot services across frames.

    Obtain with create_render_session(config). layout/render accept the same
    values as render(); render_rgba needs Pillow. snapshot renders a resolved
    document with overrides, always against base. Layout caching is a bounded LRU
    for hashable immutable inputs; mutable documents bypass it. metadata() supplies
    backend/options/font digests for external cache keys. invalidate() clears
    layouts and typography caches. Instances are caller-owned, not thread-safe.

    >>> from unchartable import create_render_session, Scene
    >>> create_render_session().render(Scene(64,64,())).media_type
    'image/svg+xml'
    """
    def __init__(self, charts: ChartService, figures: FigureService, scenes: SceneService,
                 snapshots: ResolvedSceneService, text: TextLayout, options: RenderCacheOptions):
        self.charts=charts;self.figures=figures;self.scenes=scenes
        self.snapshots=snapshots;self.text=text;self.options=options
        self._layouts=OrderedDict();self._identity=None;self.hits=0;self.misses=0

    def metadata(self, font_selections=()):
        """Report stable identities; predeclare custom (family,weight,style) tuples.

        Previously shaped selections are included automatically (bounded at 512).
        For an external key before first rendering a custom role, supply its
        selections explicitly. Provider identity() describes selection policy.
        """
        renderer=self.scenes.renderer
        versions={}
        for name in ('unchartable','fonttools','uharfbuzz','fontpkg','Pillow','aggdraw'):
            try: versions[name]=importlib.metadata.version(name)
            except importlib.metadata.PackageNotFoundError: pass
        fonts={}
        # Include every packaged style and fallback. Custom providers can support
        # fewer styles; unsupported selections still fail when actually requested.
        for family in ('sans-serif','monospace'):
            for weight,style in ((400,'normal'),(700,'normal'),(400,'italic')):
                try: paths=(self.text.fonts.resolve(family,weight,style),*self.text.fonts.fallback_paths(family))
                except ValueError: continue
                fonts[f'{family}/{weight}/{style}']=[{'path':str(p),'sha256':font_digest(self.text.file_identity(p))} for p in paths]
        for family,weight,style,path in (*self.text.selections, *((f,w,s,None) for f,w,s in font_selections)):
            paths=(path,) if path else (self.text.fonts.resolve(family,weight,style),*self.text.fonts.fallback_paths(family))
            fonts[f'{family}/{weight}/{style}/{path or "provider"}']=[{'path':str(p),'sha256':font_digest(self.text.file_identity(p))} for p in paths]
        opts=getattr(renderer,'options',None)
        if opts and getattr(opts,'font_path',None):
            fonts['renderer_override']=[{'path':opts.font_path,'sha256':font_digest(self.text.file_identity(opts.font_path))}]
        return {'backend':f'{type(renderer).__module__}.{type(renderer).__qualname__}',
                'versions':versions,'renderer_options':asdict(opts) if opts else {},
                'font_provider':self.text.fonts.identity(),
                'fonts':fonts,'skin':object_identity(self.figures.skin), 'chart_skin':object_identity(self.charts.chart_layout.skin), 'figure_chart_skin':object_identity(self.figures.chart_layout.skin),'limits':asdict(self.scenes.limits),
                'layout_types':[type(self.charts).__qualname__,type(self.figures.chart_layout).__qualname__,type(self.figures.graphs).__qualname__],
                'graph_options':object_identity(self.figures.graphs.options),'connection_skin':object_identity(self.figures.graphs.connections)}

    def invalidate(self):
        """Clear all session layouts and shared typography/file digest caches."""
        self._layouts.clear();self._identity=None;self.text.clear_cache();font_digest.cache_clear()

    def cache_info(self):
        return {'layouts':len(self._layouts),'max_layouts':self.options.max_layouts,
                'hits':self.hits,'misses':self.misses,**self.text.cache_info()}

    def layout(self, value):
        import json
        identity=json.dumps(self.metadata(),sort_keys=True)
        if identity!=self._identity: self._layouts.clear();self._identity=identity
        try: hash(value); key=(identity,value) if immutable(value) else None
        except TypeError: key=None
        if key is not None and key in self._layouts:
            self.hits+=1;self._layouts.move_to_end(key);return self._layouts[key]
        self.misses+=1
        if isinstance(value,Scene): scene=self.scenes.layout(value)
        elif isinstance(value,Chart): scene=self.charts.layout(value)
        else:
            if not isinstance(value,Figure):
                if not callable(getattr(value,'arrange',None)): raise TypeError('Expected Chart, Figure, Scene or Component')
                context=LayoutContext(self.figures.renderer,self.figures.chart_layout,self.figures.skin,self.figures.graphs)
                height=max(64,math.ceil(value.preferred_height(context,1232))+48) if callable(getattr(value,'preferred_height',None)) else 800
                value=Figure(value,height=height)
            scene=self.figures.layout(value)
        if key is not None and self.options.max_layouts:
            try: hash(scene)
            except TypeError: pass
            else:
                self._layouts[key]=scene
                while len(self._layouts)>self.options.max_layouts: self._layouts.popitem(last=False)
        return scene

    def render(self, value):
        # layout validates caller-supplied Scenes. High-level models use the same
        # model/layout limits as render(), rather than imposing a second, smaller
        # raw-scene node budget on their generated geometry.
        return self.scenes.renderer.render(self.layout(value))

    def render_rgba(self, value):
        draw=getattr(self.scenes.renderer,'render_rgba',None)
        if draw is None: raise ValueError('Raw raster output requires a raster backend')
        return draw(self.layout(value))

    def snapshot(self, document, *, state=None, raw=False):
        scene=self.snapshots.layout(document,state=state)
        return self.render_rgba(scene) if raw else self.render(scene)
