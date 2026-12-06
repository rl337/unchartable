"""Bake conformant SVG Skin Pack v1 artifacts from SkinPackConfig."""
from __future__ import annotations

import json
from pathlib import Path

from ..widget_skin import AquaSkin, WidgetSkin
from .model import (
    BISCUITBOX_MIN_SYMBOLS,
    FLOWCHART_SYMBOLS,
    GLYPH_SYMBOLS,
    FRONTIER_STATES,
    PROFILE_BISCUITBOX_DESKTOP_V1,
    PROFILE_CHROME_BASIC,
    PROFILE_JUNE_BUBBLE_TROUBLE,
    SCHEMA,
    NineSliceSpec,
    PackManifest,
    PackSymbol,
    SkinPackConfig,
    SkinPackError,
)
from .validate import validate_skin_pack

_KNOWN_FAMILIES = frozenset({'chrome', 'flowchart', 'glyph'})


def skin_pack_config_from_widget_skin(skin: WidgetSkin, *, pack_id: str) -> SkinPackConfig:
    """Derive bake configuration from chart/widget token fields (not chrome methods)."""
    return SkinPackConfig(
        id=pack_id,
        surface=skin.surface,
        ink=skin.ink,
        accent=skin.accent,
        selected='#5b8def' if not isinstance(skin, AquaSkin) else '#2279dc',
        edge_idle='#8994aa' if not isinstance(skin, AquaSkin) else '#858585',
        edge_live=skin.accent,
        title_height=skin.title_height,
        padding=skin.padding,
        window_radius=10,
        button_radius=6,
        nine_slice_corner=10 if not isinstance(skin, AquaSkin) else 10,
        nine_slice_edge=16,
    )


def bake_svg_skin_pack(
    config: SkinPackConfig | WidgetSkin,
    out_dir: str | Path,
    *,
    families: tuple[str, ...] = ('chrome',),
    profile: str | None = None,
    pack_id: str | None = None,
) -> PackManifest:
    """Bake a pack directory from authoring configuration.

    Writes ``manifest.json`` and ``skin-defs.svg`` with ``schema:
    svg-skin-pack/v1`` and ``baker`` from the config (default ``unchartable``).
    Supported families: ``chrome``, ``flowchart``, ``glyph``. Profiles:
    ``chrome-basic`` (default when chrome-only), ``biscuitbox-desktop-v1``
    (chrome with launcher), ``june-bubble-trouble`` (chrome + glyph +
    frontier states). Output is validated before return.

    Parameters
    ----------
    config :
        ``SkinPackConfig``, or ``WidgetSkin``/``AquaSkin`` token source.
    out_dir :
        Destination directory (created as needed).
    families :
        Which families to emit (default ``('chrome',)``).
    profile :
        Capability profile; inferred when omitted.
    pack_id :
        Required when ``config`` is a ``WidgetSkin``; ignored for ``SkinPackConfig``.

    Returns
    -------
    PackManifest
        The validated manifest written to ``out_dir``.

    Examples
    --------
    >>> from unchartable import bake_svg_skin_pack, SkinPackConfig
    >>> from pathlib import Path
    >>> import tempfile
    >>> with tempfile.TemporaryDirectory() as tmp:
    ...     manifest = bake_svg_skin_pack(
    ...         SkinPackConfig(id='neutral', surface='#edf1f7', ink='#253048', accent='#4459b8'),
    ...         Path(tmp) / 'neutral',
    ...     )
    ...     manifest.profile == 'chrome-basic' and (Path(tmp) / 'neutral' / 'skin-defs.svg').is_file()
    True
    """
    if isinstance(config, WidgetSkin):
        if not pack_id:
            raise SkinPackError('pack_id is required when baking from WidgetSkin tokens')
        config = skin_pack_config_from_widget_skin(config, pack_id=pack_id)
    if not isinstance(config, SkinPackConfig):
        raise SkinPackError('bake_svg_skin_pack requires SkinPackConfig or WidgetSkin')
    if not families:
        raise SkinPackError('bake_svg_skin_pack requires at least one family')
    unknown = [name for name in families if name not in _KNOWN_FAMILIES]
    if unknown:
        raise SkinPackError(
            f'Unsupported bake families: {unknown}; known: {sorted(_KNOWN_FAMILIES)}'
        )
    resolved_profile = _resolve_profile(families, profile)
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    defs_href = 'skin-defs.svg'
    family_map: dict[str, dict[str, PackSymbol]] = {}
    svg_parts: list[str] = []
    states = None
    if 'chrome' in families:
        include_launcher = resolved_profile == PROFILE_BISCUITBOX_DESKTOP_V1
        chrome, chrome_svg = _chrome_family(config, include_launcher=include_launcher)
        family_map['chrome'] = chrome
        svg_parts.append(chrome_svg)
    if 'flowchart' in families:
        flowchart, flowchart_svg = _flowchart_family(config)
        family_map['flowchart'] = flowchart
        svg_parts.append(flowchart_svg)
    if 'glyph' in families:
        glyph, glyph_svg, states = _glyph_family(config)
        family_map['glyph'] = glyph
        svg_parts.append(glyph_svg)
    manifest = PackManifest(
        schema=SCHEMA,
        id=config.id,
        version=config.version,
        baker=config.baker,
        tokens=config.tokens(),
        defs_href=defs_href,
        families=family_map,
        profile=resolved_profile,
        states=states,
    )
    (root / defs_href).write_text(_wrap_defs(config, svg_parts), encoding='utf-8')
    (root / 'manifest.json').write_text(json.dumps(manifest.as_dict(), indent=2) + '\n', encoding='utf-8')
    return validate_skin_pack(root)


def _resolve_profile(families: tuple[str, ...], profile: str | None) -> str | None:
    if profile is not None:
        return profile
    if 'glyph' in families:
        return PROFILE_JUNE_BUBBLE_TROUBLE
    if 'chrome' in families and set(families) == {'chrome'}:
        return PROFILE_CHROME_BASIC
    if 'chrome' in families:
        return PROFILE_CHROME_BASIC
    return None


def _chrome_family(
    config: SkinPackConfig, *, include_launcher: bool
) -> tuple[dict[str, PackSymbol], str]:
    prefix = 'chrome-window'
    nine = NineSliceSpec(corner=config.nine_slice_corner, edge=config.nine_slice_edge, symbol_prefix=prefix)
    chrome = {
        'window': PackSymbol(
            name='window',
            symbol=prefix,
            fit='nine_slice',
            nine_slice=nine,
            content_inset={
                'top': config.title_height + config.padding,
                'right': config.padding,
                'bottom': config.padding,
                'left': config.padding,
            },
            min_width=220,
            min_height=100,
            intrinsic_width=320,
            intrinsic_height=200,
        ),
        'button': PackSymbol(
            name='button',
            symbol='chrome-button',
            fit='stretch',
            min_height=32,
            intrinsic_width=120,
            intrinsic_height=32,
        ),
    }
    if include_launcher:
        chrome['launcher'] = PackSymbol(
            name='launcher',
            symbol='chrome-launcher',
            fit='stretch',
            min_width=48,
            min_height=48,
            intrinsic_width=64,
            intrinsic_height=64,
        )
        assert set(BISCUITBOX_MIN_SYMBOLS) <= set(chrome)
    return chrome, _chrome_defs_svg(config, nine, include_launcher=include_launcher)


def _flowchart_family(config: SkinPackConfig) -> tuple[dict[str, PackSymbol], str]:
    flowchart = {
        name: PackSymbol(
            name=name,
            symbol=f'flowchart-{name}',
            fit='stretch',
            intrinsic_width=160,
            intrinsic_height=80,
        )
        for name in FLOWCHART_SYMBOLS
    }
    return flowchart, _flowchart_defs_svg(config)


def _glyph_family(
    config: SkinPackConfig,
) -> tuple[dict[str, PackSymbol], str, dict[str, dict[str, dict[str, str]]]]:
    """Stub Bubble Trouble glyph + frontier bake path.

    Full Bubble Trouble chamber geometry / interaction is larger than this
    slice; symbols are geometric stand-ins so hosts can wire loaders and
    frontier paints without blocking the pack format. Tradeoff: visual
    fidelity is deferred; symbol names and frontier states match the planned
    June mapping so a later port can replace defs without renaming keys.
    """
    glyph = {
        name: PackSymbol(
            name=name,
            symbol=f'glyph-{name}',
            fit='none',
            intrinsic_width=64,
            intrinsic_height=64,
        )
        for name in GLYPH_SYMBOLS
    }
    frontier = {
        'idle': {'fill': config.surface, 'stroke': config.edge_idle},
        'recent': {'fill': '#e8eef8', 'stroke': config.selected},
        'occupied': {'fill': config.selected, 'stroke': config.accent},
        'running': {'fill': config.accent, 'stroke': config.edge_live},
        'failed': {'fill': '#f4d6d6', 'stroke': '#b34444'},
    }
    assert tuple(frontier) == FRONTIER_STATES
    states = {'frontier': frontier}
    return glyph, _glyph_defs_svg(config), states


def _chrome_defs_svg(config: SkinPackConfig, nine: NineSliceSpec, *, include_launcher: bool) -> str:
    c, e = nine.corner, nine.edge
    prefix = nine.symbol_prefix
    surface, accent, edge = config.surface, config.accent, config.edge_idle
    title = max(config.title_height, c)
    r = min(config.window_radius, c)
    # Corner caps round only the outer corner; edges stroke only the outer side
    # so nine-slice assembly does not notch or draw an internal grid.
    pieces = [
        _corner_symbol(f'{prefix}-nw', c, c, surface, edge, r, 'nw'),
        _corner_symbol(f'{prefix}-ne', c, c, surface, edge, r, 'ne'),
        _corner_symbol(f'{prefix}-sw', c, c, surface, edge, r, 'sw'),
        _corner_symbol(f'{prefix}-se', c, c, surface, edge, r, 'se'),
        _edge_symbol(f'{prefix}-n', e, c, surface, edge, 'n'),
        _edge_symbol(f'{prefix}-s', e, c, surface, edge, 's'),
        _edge_symbol(f'{prefix}-w', c, e, surface, edge, 'w'),
        _edge_symbol(f'{prefix}-e', c, e, surface, edge, 'e'),
        _rect_symbol(f'{prefix}-c', e, e, surface, None, 0),
    ]
    window = f'''  <symbol id="{prefix}" viewBox="0 0 320 200" preserveAspectRatio="none">
    <rect x="0" y="0" width="320" height="200" rx="{config.window_radius}" fill="{surface}" stroke="{edge}" stroke-width="1"/>
    <rect x="1" y="1" width="318" height="{title}" rx="{max(config.window_radius - 1, 0)}" fill="{_title_fill(config)}"/>
    <circle cx="298" cy="{title / 2:.1f}" r="5" fill="{edge}"/>
  </symbol>'''
    # Host draws button labels; keep chrome-button chrome-only.
    button = f'''  <symbol id="chrome-button" viewBox="0 0 120 32" preserveAspectRatio="none">
    <rect x="0" y="0" width="120" height="32" rx="{config.button_radius}" fill="{accent}"/>
  </symbol>'''
    parts = pieces + [window, button]
    if include_launcher:
        parts.append(
            f'''  <symbol id="chrome-launcher" viewBox="0 0 64 64" preserveAspectRatio="none">
    <rect x="4" y="4" width="56" height="56" rx="12" fill="{accent}" stroke="{edge}" stroke-width="1"/>
    <circle cx="22" cy="24" r="6" fill="#ffffff"/>
    <circle cx="42" cy="24" r="6" fill="#ffffff"/>
    <circle cx="22" cy="42" r="6" fill="#ffffff"/>
    <circle cx="42" cy="42" r="6" fill="#ffffff"/>
  </symbol>'''
        )
    return '\n'.join(parts)


def _flowchart_defs_svg(config: SkinPackConfig) -> str:
    fill, stroke = config.surface, config.edge_idle
    return '\n'.join(
        [
            f'''  <symbol id="flowchart-process" viewBox="0 0 160 80" preserveAspectRatio="none">
    <rect x="4" y="8" width="152" height="64" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="2"/>
  </symbol>''',
            f'''  <symbol id="flowchart-decision" viewBox="0 0 160 80" preserveAspectRatio="none">
    <path d="M80 6 L154 40 L80 74 L6 40 Z" fill="{fill}" stroke="{stroke}" stroke-width="2"/>
  </symbol>''',
            f'''  <symbol id="flowchart-terminator" viewBox="0 0 160 80" preserveAspectRatio="none">
    <rect x="8" y="16" width="144" height="48" rx="24" fill="{fill}" stroke="{stroke}" stroke-width="2"/>
  </symbol>''',
            f'''  <symbol id="flowchart-input" viewBox="0 0 160 80" preserveAspectRatio="none">
    <path d="M28 12 L152 12 L132 68 L8 68 Z" fill="{fill}" stroke="{stroke}" stroke-width="2"/>
  </symbol>''',
            f'''  <symbol id="flowchart-subroutine" viewBox="0 0 160 80" preserveAspectRatio="none">
    <rect x="4" y="8" width="152" height="64" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="2"/>
    <line x1="16" y1="8" x2="16" y2="72" stroke="{stroke}" stroke-width="2"/>
    <line x1="144" y1="8" x2="144" y2="72" stroke="{stroke}" stroke-width="2"/>
  </symbol>''',
        ]
    )


def _glyph_defs_svg(config: SkinPackConfig) -> str:
    # Geometric stubs; replace with full Bubble Trouble art in a later port.
    fill, stroke, accent = config.surface, config.edge_idle, config.accent
    return '\n'.join(
        [
            f'''  <symbol id="glyph-chamber" viewBox="0 0 64 64">
    <rect x="6" y="10" width="52" height="44" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="2"/>
    <rect x="18" y="22" width="28" height="20" rx="4" fill="{accent}" opacity="0.35"/>
  </symbol>''',
            f'''  <symbol id="glyph-door" viewBox="0 0 64 64">
    <rect x="18" y="8" width="28" height="48" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="2"/>
    <circle cx="38" cy="34" r="3" fill="{accent}"/>
  </symbol>''',
            f'''  <symbol id="glyph-dive" viewBox="0 0 64 64">
    <path d="M32 8 L52 48 L12 48 Z" fill="{fill}" stroke="{stroke}" stroke-width="2"/>
  </symbol>''',
            f'''  <symbol id="glyph-bead" viewBox="0 0 64 64">
    <circle cx="32" cy="32" r="16" fill="{accent}" stroke="{stroke}" stroke-width="2"/>
  </symbol>''',
            f'''  <symbol id="glyph-plaque" viewBox="0 0 64 64">
    <rect x="8" y="20" width="48" height="24" rx="3" fill="{fill}" stroke="{stroke}" stroke-width="2"/>
  </symbol>''',
            f'''  <symbol id="glyph-badge" viewBox="0 0 64 64">
    <circle cx="32" cy="32" r="18" fill="{fill}" stroke="{accent}" stroke-width="3"/>
    <circle cx="32" cy="32" r="6" fill="{accent}"/>
  </symbol>''',
        ]
    )


def _wrap_defs(config: SkinPackConfig, parts: list[str]) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0" aria-hidden="true" data-ink="{config.ink}">\n'
        '  <defs>\n'
        + '\n'.join(parts)
        + '\n'
        '  </defs>\n'
        '</svg>\n'
    )


def _title_fill(config: SkinPackConfig) -> str:
    if config.id == 'aqua':
        return '#d8d8d8'
    return '#dce3ef'


def _rect_symbol(symbol_id: str, width: int, height: int, fill: str, stroke: str | None, radius: int) -> str:
    stroke_attr = f' stroke="{stroke}" stroke-width="1"' if stroke else ''
    radius_attr = f' rx="{radius}"' if radius else ''
    return (
        f'  <symbol id="{symbol_id}" viewBox="0 0 {width} {height}" preserveAspectRatio="none">\n'
        f'    <rect x="0" y="0" width="{width}" height="{height}"{radius_attr} fill="{fill}"{stroke_attr}/>\n'
        f'  </symbol>'
    )


def _corner_symbol(
    symbol_id: str, width: int, height: int, fill: str, stroke: str, radius: int, corner: str
) -> str:
    r = max(0, min(radius, width, height))
    if corner == 'nw':
        path = f'M {r} 0 H {width} V {height} H 0 V {r} Q 0 0 {r} 0 Z'
        rim = f'M 0 {height} V {r} Q 0 0 {r} 0 H {width}'
    elif corner == 'ne':
        path = f'M 0 0 H {width - r} Q {width} 0 {width} {r} V {height} H 0 Z'
        rim = f'M 0 0 H {width - r} Q {width} 0 {width} {r} V {height}'
    elif corner == 'sw':
        path = f'M 0 0 H {width} V {height} H {r} Q 0 {height} 0 {height - r} Z'
        rim = f'M {width} {height} H {r} Q 0 {height} 0 {height - r} V 0'
    else:  # se
        path = f'M 0 0 H {width} V {height - r} Q {width} {height} {width - r} {height} H 0 Z'
        rim = f'M {width} 0 V {height - r} Q {width} {height} {width - r} {height} H 0'
    return (
        f'  <symbol id="{symbol_id}" viewBox="0 0 {width} {height}" preserveAspectRatio="none">\n'
        f'    <path d="{path}" fill="{fill}"/>\n'
        f'    <path d="{rim}" fill="none" stroke="{stroke}" stroke-width="1"/>\n'
        f'  </symbol>'
    )


def _edge_symbol(symbol_id: str, width: int, height: int, fill: str, stroke: str, side: str) -> str:
    if side == 'n':
        rim = f'M 0 0 H {width}'
    elif side == 's':
        rim = f'M 0 {height} H {width}'
    elif side == 'w':
        rim = f'M 0 0 V {height}'
    else:  # e
        rim = f'M {width} 0 V {height}'
    return (
        f'  <symbol id="{symbol_id}" viewBox="0 0 {width} {height}" preserveAspectRatio="none">\n'
        f'    <rect x="0" y="0" width="{width}" height="{height}" fill="{fill}"/>\n'
        f'    <path d="{rim}" fill="none" stroke="{stroke}" stroke-width="1"/>\n'
        f'  </symbol>'
    )
