"""SVG Skin Pack v1 domain types (injector-agnostic)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

SCHEMA = 'svg-skin-pack/v1'
FIT_MODES = frozenset({'stretch', 'nine_slice', 'tile', 'none'})
REQUIRED_TOKENS = ('surface', 'ink', 'accent', 'selected', 'edge_idle', 'edge_live')
CHROME_BASIC_SYMBOLS = ('window', 'button')
BISCUITBOX_MIN_SYMBOLS = ('window', 'button', 'launcher')
FLOWCHART_SYMBOLS = ('process', 'decision', 'terminator', 'input', 'subroutine')
GLYPH_SYMBOLS = ('chamber', 'door', 'dive', 'bead', 'plaque', 'badge')
FRONTIER_STATES = ('idle', 'recent', 'occupied', 'running', 'failed')
PROFILE_CHROME_BASIC = 'chrome-basic'
PROFILE_BISCUITBOX_DESKTOP_V1 = 'biscuitbox-desktop-v1'
PROFILE_JUNE_BUBBLE_TROUBLE = 'june-bubble-trouble'
# Remaining biscuitbox-desktop-v1 chrome symbols (not required in the minimum slice).
BISCUITBOX_REMAINING_SYMBOLS = (
    'title_close',
    'title_minimize',
    'title_maximize',
    'scrollbar_track',
    'scrollbar_thumb',
    'menu_bar',
    'menu_item',
    'text_field',
    'checkbox',
    'radio',
    'progress',
    'slider',
    'tooltip',
)


class SkinPackError(ValueError):
    """Raised when a pack is missing, malformed, or non-conformant.

    Non-compliance means the pack cannot be used. Validators and loaders raise
    this error instead of returning a partial pack. Soft-fail paths are not
    offered. Catch it to surface authoring or distribution problems.

    Parameters
    ----------
    args :
        Standard Exception arguments; the first is usually a diagnostic string.

    Examples
    --------
    >>> from unchartable import SkinPackError, validate_skin_pack
    >>> from pathlib import Path
    >>> try:
    ...     validate_skin_pack(Path('/tmp/does-not-exist-skin-pack'))
    ... except SkinPackError as exc:
    ...     'directory' in str(exc)
    True
    """


@dataclass(frozen=True)
class NineSliceSpec:
    """Corner and edge pitch for nine-slice chrome symbols."""

    corner: int
    edge: int
    symbol_prefix: str = 'chrome-window'

    def as_dict(self) -> dict[str, Any]:
        return {'corner': self.corner, 'edge': self.edge, 'symbol_prefix': self.symbol_prefix}


@dataclass(frozen=True)
class PackSymbol:
    """One named symbol entry inside a pack family."""

    name: str
    symbol: str
    fit: str
    nine_slice: NineSliceSpec | None = None
    content_inset: Mapping[str, int] | None = None
    min_width: int | None = None
    min_height: int | None = None
    intrinsic_width: int | None = None
    intrinsic_height: int | None = None
    state_symbols: Mapping[str, str] | None = None
    state_group: str | None = None

    def as_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {'symbol': self.symbol, 'fit': self.fit}
        if self.state_group is not None:
            data['state_group'] = self.state_group
        if self.state_symbols is not None:
            data['state_symbols'] = dict(self.state_symbols)
        if self.nine_slice is not None:
            data['nine_slice'] = self.nine_slice.as_dict()
        if self.content_inset is not None:
            data['content_inset'] = dict(self.content_inset)
        if self.min_width is not None:
            data['min_width'] = self.min_width
        if self.min_height is not None:
            data['min_height'] = self.min_height
        if self.intrinsic_width is not None or self.intrinsic_height is not None:
            data['intrinsic'] = {
                'width': self.intrinsic_width,
                'height': self.intrinsic_height,
            }
        return data


@dataclass(frozen=True)
class PackManifest:
    """Typed SVG Skin Pack v1 manifest after successful validation.

    Parameters
    ----------
    schema, id, version, baker :
        Required identity fields. ``schema`` is always ``svg-skin-pack/v1``.
    tokens :
        Required colour tokens (surface, ink, accent, selected, edge_idle,
        edge_live) as six-digit hex strings.
    defs_href, families :
        Pack-relative defs file and family/symbol map.
    profile :
        Optional capability profile such as ``chrome-basic``,
        ``biscuitbox-desktop-v1``, or ``june-bubble-trouble``.
    states :
        Optional named state tables (e.g. ``frontier`` paints for glyphs).

    Examples
    --------
    >>> from unchartable import bake_svg_skin_pack, SkinPackConfig
    >>> from pathlib import Path
    >>> import tempfile
    >>> with tempfile.TemporaryDirectory() as tmp:
    ...     manifest = bake_svg_skin_pack(
    ...         SkinPackConfig(id='demo', surface='#edf1f7', ink='#253048', accent='#4459b8'),
    ...         Path(tmp) / 'demo',
    ...     )
    ...     manifest.schema == 'svg-skin-pack/v1' and 'window' in manifest.families['chrome']
    True
    """

    schema: str
    id: str
    version: int
    baker: str
    tokens: Mapping[str, str]
    defs_href: str
    families: Mapping[str, Mapping[str, PackSymbol]]
    profile: str | None = None
    states: Mapping[str, Mapping[str, Mapping[str, str]]] | None = None

    palette: Mapping[str, Any] | None = None
    styles: Mapping[str, Any] | None = None
    resources: Mapping[str, Any] | None = None

    def as_dict(self) -> dict[str, Any]:
        families = {
            family: {name: symbol.as_dict() for name, symbol in symbols.items()}
            for family, symbols in self.families.items()
        }
        data: dict[str, Any] = {
            'schema': self.schema,
            'id': self.id,
            'version': self.version,
            'baker': self.baker,
            'tokens': dict(self.tokens),
            'defs_href': self.defs_href,
            'families': families,
        }
        if self.resources is not None:
            data['resources'] = dict(self.resources)
        if self.styles is not None:
            data['styles'] = dict(self.styles)
        if self.palette is not None:
            data['palette'] = dict(self.palette)
        if self.profile is not None:
            data['profile'] = self.profile
        if self.states is not None:
            data['states'] = {
                group: {name: dict(paints) for name, paints in entries.items()}
                for group, entries in self.states.items()
            }
        return data


@dataclass(frozen=True)
class SkinPack:
    """A loaded, validated pack rooted at a filesystem directory.

    Parameters
    ----------
    root :
        Absolute directory containing ``manifest.json`` and defs.
    manifest :
        Typed manifest produced by validation.

    Obtain instances only through ``load_skin_pack``. Non-conformant directories
    never become a SkinPack.

    Examples
    --------
    >>> from unchartable import bake_svg_skin_pack, load_skin_pack, SkinPackConfig
    >>> from pathlib import Path
    >>> import tempfile
    >>> with tempfile.TemporaryDirectory() as tmp:
    ...     out = Path(tmp) / 'demo'
    ...     _ = bake_svg_skin_pack(
    ...         SkinPackConfig(id='demo', surface='#edf1f7', ink='#253048', accent='#4459b8'),
    ...         out,
    ...     )
    ...     pack = load_skin_pack(out)
    ...     pack.manifest.id == 'demo' and pack.defs_path.name == 'skin-defs.svg'
    True
    """

    root: Path
    manifest: PackManifest

    @property
    def defs_path(self) -> Path:
        return self.root / self.manifest.defs_href


@dataclass(frozen=True)
class SkinPackConfig:
    """Authoring configuration for baking a conformant pack.

    This is bake-time configuration, not a host runtime drawing class. Tokens
    and geometry knobs become manifest fields and SVG symbols. Hosts consume
    the baked artifact through loaders rather than subclassing chrome methods.

    Parameters
    ----------
    id :
        Pack identifier written to the manifest.
    surface, ink, accent, selected, edge_idle, edge_live :
        Six-digit hex colour tokens required by svg-skin-pack/v1.
    title_height, padding :
        Window content inset inputs for chrome-basic.
    baker, version, profile :
        Manifest identity and capability profile (default ``chrome-basic``).
    window_radius, button_radius, nine_slice_corner, nine_slice_edge :
        Geometry used when emitting chrome symbols.

    Examples
    --------
    >>> from unchartable import SkinPackConfig
    >>> SkinPackConfig(id='neutral', surface='#edf1f7', ink='#253048', accent='#4459b8').tokens()['accent']
    '#4459b8'
    """

    id: str
    surface: str
    ink: str
    accent: str
    selected: str = '#5b8def'
    edge_idle: str = '#8994aa'
    edge_live: str = '#4459b8'
    title_height: int = 44
    padding: int = 16
    baker: str = 'unchartable'
    version: int = 1
    profile: str = PROFILE_CHROME_BASIC
    window_radius: int = 10
    button_radius: int = 6
    nine_slice_corner: int = 10
    nine_slice_edge: int = 16
    title_fill: str | None = None

    def tokens(self) -> dict[str, str]:
        return {
            'surface': self.surface,
            'ink': self.ink,
            'accent': self.accent,
            'selected': self.selected,
            'edge_idle': self.edge_idle,
            'edge_live': self.edge_live,
        }

    def resolved_title_fill(self) -> str:
        """Title-band fill baked into window artwork (not selected by pack id)."""
        if self.title_fill is not None:
            return self.title_fill
        return '#dce3ef'
