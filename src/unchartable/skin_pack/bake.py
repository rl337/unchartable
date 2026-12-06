"""Bake conformant SVG Skin Pack v1 artifacts from SkinPackConfig."""
from __future__ import annotations

import json
from pathlib import Path

from ..widget_skin import AquaSkin, WidgetSkin
from .model import (
    PROFILE_CHROME_BASIC,
    SCHEMA,
    NineSliceSpec,
    PackManifest,
    PackSymbol,
    SkinPackConfig,
    SkinPackError,
)
from .validate import validate_skin_pack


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
    profile: str = PROFILE_CHROME_BASIC,
    pack_id: str | None = None,
) -> PackManifest:
    """Bake a chrome-basic pack directory from authoring configuration.

    Writes ``manifest.json`` and ``skin-defs.svg`` with ``schema:
    svg-skin-pack/v1`` and ``baker`` from the config (default ``unchartable``).
    Output is validated before return; bake failure or non-conformance raises
    ``SkinPackError``. Prefer ``SkinPackConfig``; ``WidgetSkin`` token fields are
    accepted as a convenience and do not call chrome drawing methods.

    Parameters
    ----------
    config :
        ``SkinPackConfig``, or ``WidgetSkin``/``AquaSkin`` token source.
    out_dir :
        Destination directory (created as needed).
    families :
        Currently only ``chrome`` is implemented.
    profile :
        Capability profile on the manifest (default ``chrome-basic``).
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
    unknown = [name for name in families if name != 'chrome']
    if unknown:
        raise SkinPackError(f'Unsupported bake families: {unknown}; only chrome is implemented')
    if 'chrome' not in families:
        raise SkinPackError('bake_svg_skin_pack requires the chrome family in this slice')
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    defs_href = 'skin-defs.svg'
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
    manifest = PackManifest(
        schema=SCHEMA,
        id=config.id,
        version=config.version,
        baker=config.baker,
        tokens=config.tokens(),
        defs_href=defs_href,
        families={'chrome': chrome},
        profile=profile,
    )
    (root / defs_href).write_text(_chrome_defs_svg(config, nine), encoding='utf-8')
    (root / 'manifest.json').write_text(json.dumps(manifest.as_dict(), indent=2) + '\n', encoding='utf-8')
    return validate_skin_pack(root)


def _chrome_defs_svg(config: SkinPackConfig, nine: NineSliceSpec) -> str:
    c, e = nine.corner, nine.edge
    prefix = nine.symbol_prefix
    surface, ink, accent, edge = config.surface, config.ink, config.accent, config.edge_idle
    title = max(config.title_height, c)
    # Nine-slice pieces keep edge pitch; full window/button symbols support stretch hosts.
    pieces = [
        _rect_symbol(f'{prefix}-nw', c, c, surface, edge, config.window_radius),
        _rect_symbol(f'{prefix}-ne', c, c, surface, edge, config.window_radius),
        _rect_symbol(f'{prefix}-sw', c, c, surface, edge, config.window_radius),
        _rect_symbol(f'{prefix}-se', c, c, surface, edge, config.window_radius),
        _rect_symbol(f'{prefix}-n', e, c, surface, edge, 0),
        _rect_symbol(f'{prefix}-s', e, c, surface, edge, 0),
        _rect_symbol(f'{prefix}-w', c, e, surface, edge, 0),
        _rect_symbol(f'{prefix}-e', c, e, surface, edge, 0),
        _rect_symbol(f'{prefix}-c', e, e, surface, None, 0),
    ]
    window = f'''  <symbol id="{prefix}" viewBox="0 0 320 200" preserveAspectRatio="none">
    <rect x="0" y="0" width="320" height="200" rx="{config.window_radius}" fill="{surface}" stroke="{edge}" stroke-width="1"/>
    <rect x="1" y="1" width="318" height="{title}" rx="{max(config.window_radius - 1, 0)}" fill="{_title_fill(config)}"/>
    <circle cx="298" cy="{title / 2:.1f}" r="5" fill="{edge}"/>
  </symbol>'''
    button = f'''  <symbol id="chrome-button" viewBox="0 0 120 32" preserveAspectRatio="none">
    <rect x="0" y="0" width="120" height="32" rx="{config.button_radius}" fill="{accent}"/>
    <text x="60" y="21" text-anchor="middle" font-size="14" fill="#ffffff">Button</text>
  </symbol>'''
    # ink reserved for host-drawn labels; keep token present via data attribute on root.
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0" aria-hidden="true" data-ink="{ink}">\n'
        '  <defs>\n'
        + '\n'.join(pieces)
        + '\n'
        + window
        + '\n'
        + button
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
