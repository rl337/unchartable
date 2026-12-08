"""Instantiate pack chrome symbols as scene primitives (Python loader path)."""
from __future__ import annotations

import hashlib

from ..scene import Group, Text
from .model import SkinPack, SkinPackError
from .svg_artwork import cached_symbol_index, instantiate_symbol


def plan_nine_slice(width: float, height: float, corner: int, edge: int) -> list[dict]:
    """Plan nine-slice placements (same rules as the JS loader)."""
    if width <= 0 or height <= 0:
        return []
    if type(corner) is not int or isinstance(corner, bool) or corner < 1:
        raise SkinPackError('nine_slice.corner must be a positive integer')
    if type(edge) is not int or isinstance(edge, bool) or edge < 1:
        raise SkinPackError('nine_slice.edge must be a positive integer')
    c = corner
    if width < 2 * c or height < 2 * c:
        return [{'piece': 'c', 'x': 0, 'y': 0, 'w': width, 'h': height}]
    inner_w = width - 2 * c
    inner_h = height - 2 * c
    pieces = [
        {'piece': 'nw', 'x': 0, 'y': 0, 'w': c, 'h': c},
        {'piece': 'ne', 'x': width - c, 'y': 0, 'w': c, 'h': c},
        {'piece': 'sw', 'x': 0, 'y': height - c, 'w': c, 'h': c},
        {'piece': 'se', 'x': width - c, 'y': height - c, 'w': c, 'h': c},
    ]
    n_cols = max(1, -(-int(inner_w) // edge))
    col_w = inner_w / n_cols
    for i in range(n_cols):
        x = c + i * col_w
        pieces.append({'piece': 'n', 'x': x, 'y': 0, 'w': col_w, 'h': c})
        pieces.append({'piece': 's', 'x': x, 'y': height - c, 'w': col_w, 'h': c})
    n_rows = max(1, -(-int(inner_h) // edge))
    row_h = inner_h / n_rows
    for j in range(n_rows):
        y = c + j * row_h
        pieces.append({'piece': 'w', 'x': 0, 'y': y, 'w': c, 'h': row_h})
        pieces.append({'piece': 'e', 'x': width - c, 'y': y, 'w': c, 'h': row_h})
    for j in range(n_rows):
        for i in range(n_cols):
            pieces.append({
                'piece': 'c',
                'x': c + i * col_w,
                'y': c + j * row_h,
                'w': col_w,
                'h': row_h,
            })
    return pieces


def chrome_content_inset(pack: SkinPack) -> dict[str, int]:
    """Return window content inset from the pack (fail if chrome.window missing)."""
    window = _chrome_symbol(pack, 'window')
    inset = window.content_inset
    if inset is None:
        raise SkinPackError('families.chrome.window requires content_inset for host layout')
    return dict(inset)


def chrome_min_size(pack: SkinPack, name: str) -> tuple[int, int]:
    """Return manifest min_width/min_height for a chrome symbol (default 1)."""
    symbol = _chrome_symbol(pack, name)
    return (symbol.min_width or 1, symbol.min_height or 1)


def pack_resource_identity(pack: SkinPack) -> dict:
    """Path-independent identity: effective manifest + hashes of referenced resources."""
    resources = []
    href = pack.manifest.defs_href
    data = pack.defs_path.read_bytes()
    resources.append({'href': href, 'sha256': hashlib.sha256(data).hexdigest()})
    for spec in (pack.manifest.resources or {}).values():
        resources.append({'href':spec['href'],'sha256':hashlib.sha256((pack.root/spec['href']).read_bytes()).hexdigest()})
    return {
        'manifest': pack.manifest.as_dict(),
        'resources': resources,
    }


def instantiate_chrome_window(pack: SkinPack, title: str, width: float, height: float) -> tuple:
    """Build scene primitives for window chrome from authored pack SVG symbols."""
    symbol = _chrome_symbol(pack, 'window')
    ink = pack.manifest.tokens['ink']
    index = _symbol_index(pack)
    items: list = []
    if symbol.fit == 'nine_slice':
        if symbol.nine_slice is None:
            raise SkinPackError('window fit nine_slice requires nine_slice metadata')
        nine = symbol.nine_slice
        prefix = nine.symbol_prefix
        for piece in plan_nine_slice(width, height, nine.corner, nine.edge):
            items.extend(instantiate_symbol(
                index,
                f'{prefix}-{piece["piece"]}',
                x=piece['x'],
                y=piece['y'],
                width=piece['w'],
                height=piece['h'],
                role=f'chrome-window-{piece["piece"]}',
            ))
        # Consume chrome-window title/close artwork (baked into the main symbol,
        # not the slice pieces). Clip to the title strip so the stretched body
        # does not cover content.
        items.append(_title_chrome_overlay(pack, index, symbol, width, height, nine.corner))
    elif symbol.fit == 'tile':
        items.extend(_tile_symbol(index, symbol.symbol, width, height, role='chrome-window',
                                  intrinsic=_intrinsic(symbol)))
    elif symbol.fit in {'stretch', 'none'}:
        if symbol.fit == 'none':
            width, height = symbol.intrinsic_width or width, symbol.intrinsic_height or height
        items.extend(instantiate_symbol(
            index, symbol.symbol, x=0, y=0, width=width, height=height, role='chrome-window',
        ))
    else:
        raise SkinPackError(f'Unsupported window fit for Python instantiate: {symbol.fit!r}')
    # Host-owned title ink; close-control artwork belongs in the pack symbol when present.
    title_x, title_y = _title_baseline(pack)
    items.append(Text(title_x, title_y, title, ink, 16))
    return tuple(items)


def instantiate_chrome_button(
    pack: SkinPack, text: str, width: float, height: float, *, enabled: bool = True,
) -> tuple:
    """Build scene primitives for a chrome button from authored pack SVG symbols."""
    symbol = _chrome_symbol(pack, 'button')
    tokens = pack.manifest.tokens
    index = _symbol_index(pack)
    if symbol.fit == 'tile':
        chrome = _tile_symbol(index, symbol.symbol, width, height, role='chrome-button',
                              intrinsic=_intrinsic(symbol))
    elif symbol.fit in {'stretch', 'none'}:
        if symbol.fit == 'none':
            width, height = symbol.intrinsic_width or width, symbol.intrinsic_height or height
        chrome = list(instantiate_symbol(
            index, symbol.symbol, x=0, y=0, width=width, height=height, role='chrome-button',
        ))
    elif symbol.fit == 'nine_slice':
        if symbol.nine_slice is None:
            raise SkinPackError('button fit nine_slice requires nine_slice metadata')
        nine = symbol.nine_slice
        chrome = []
        for piece in plan_nine_slice(width, height, nine.corner, nine.edge):
            chrome.extend(instantiate_symbol(
                index,
                f'{nine.symbol_prefix}-{piece["piece"]}',
                x=piece['x'],
                y=piece['y'],
                width=piece['w'],
                height=piece['h'],
                role=f'chrome-button-{piece["piece"]}',
            ))
    else:
        raise SkinPackError(f'Unsupported button fit for Python instantiate: {symbol.fit!r}')
    ink = '#ffffff' if enabled else tokens['ink']
    label = Text(width / 2, (height - 14) / 2, text, ink, 14, 'middle')
    if enabled:
        return (*chrome, label)
    # Disabled: keep authored chrome, dim it, and use ink for the host label.
    return (Group(tuple(chrome), opacity=0.45), label)


def _chrome_symbol(pack: SkinPack, name: str):
    try:
        return pack.manifest.families['chrome'][name]
    except KeyError as exc:
        raise SkinPackError(f'Skin pack missing families.chrome.{name}') from exc


def _symbol_index(pack: SkinPack):
    digest = hashlib.sha256(pack.defs_path.read_bytes()).hexdigest()
    return cached_symbol_index(str(pack.defs_path.resolve()), digest)


def _intrinsic(symbol) -> tuple[float, float]:
    width = symbol.intrinsic_width
    height = symbol.intrinsic_height
    if width is None or height is None or width < 1 or height < 1:
        raise SkinPackError(
            f'Symbol {symbol.name!r} fit tile requires positive intrinsic width/height'
        )
    return float(width), float(height)


def _tile_symbol(index, symbol_id: str, width: float, height: float, *, role: str, intrinsic: tuple[float, float]):
    tile_w, tile_h = intrinsic
    if (width/tile_w + 1) * (height/tile_h + 1) > 10000:
        raise SkinPackError("Too many tiles")
    items: list = []
    y = 0.0
    row = 0
    while y < height - 1e-9:
        x = 0.0
        col = 0
        h = min(tile_h, height - y)
        while x < width - 1e-9:
            w = min(tile_w, width - x)
            items.extend(instantiate_symbol(
                index, symbol_id, x=x, y=y, width=tile_w, height=tile_h, role=f'{role}-tile-{row}-{col}',
            ))
            x += tile_w
            col += 1
        y += tile_h
        row += 1
    return [Group(tuple(items), clip=(0, 0, width, height))]


def _title_baseline(pack: SkinPack) -> tuple[float, float]:
    """Place host title text inside the content inset title band when present."""
    inset = chrome_content_inset(pack)
    # Mirror previous host padding defaults inside the authored inset.
    return (18.0, 13.0 if inset['top'] >= 20 else max(inset['top'] * 0.3, 4.0))


def _title_chrome_overlay(pack: SkinPack, index, symbol, width: float, height: float, corner: int) -> Group:
    """Place authored window title/close artwork clipped to content_inset.top.

    Clip height is the fixed layout inset (never scales into the content area).
    The symbol is scaled so its title band in viewBox maps onto that inset.
    """
    inset = chrome_content_inset(pack)
    intrinsic_h = float(symbol.intrinsic_height or 0)
    if intrinsic_h < 1:
        raise SkinPackError(
            'families.chrome.window nine_slice requires intrinsic height to place title artwork'
        )
    clip_h = float(max(inset['top'], 1))
    title_vb = float(max(inset['top'] - inset['bottom'], corner, 1))
    # Map title_vb / intrinsic_h of the symbol onto clip_h scene units.
    placed_h = clip_h * intrinsic_h / title_vb
    chrome = instantiate_symbol(
        index,
        symbol.symbol,
        x=0,
        y=0,
        width=width,
        height=placed_h,
        role='chrome-window-title',
    )
    return Group(tuple(chrome), clip=(0, 0, width, clip_h))
