"""Instantiate pack chrome symbols as scene primitives (Python loader path)."""
from __future__ import annotations

from ..scene import Rectangle, Circle, Text, Path
from .model import SkinPack, SkinPackError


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


def instantiate_chrome_window(pack: SkinPack, title: str, width: float, height: float) -> tuple:
    """Build scene primitives for window chrome from pack configuration."""
    symbol = _chrome_symbol(pack, 'window')
    tokens = pack.manifest.tokens
    surface, ink, edge = tokens['surface'], tokens['ink'], tokens['edge_idle']
    inset = chrome_content_inset(pack)
    title_band = max(inset['top'] - inset['bottom'], 20)
    items: list = []
    if symbol.fit == 'nine_slice':
        if symbol.nine_slice is None:
            raise SkinPackError('window fit nine_slice requires nine_slice metadata')
        nine = symbol.nine_slice
        # Filled rounded body provides the actual rounded surface; edge/center
        # tiles cover the interior without square caps poking past the arc.
        items.append(_rounded_rect_fill(width, height, nine.corner, surface, edge))
        for piece in plan_nine_slice(width, height, nine.corner, nine.edge):
            if piece['piece'] in {'nw', 'ne', 'sw', 'se'}:
                continue
            items.append(Rectangle(
                piece['x'], piece['y'], piece['w'], piece['h'], surface,
                role=f"chrome-window-{piece['piece']}", radius=0,
            ))
        items.append(Rectangle(
            1, 1, max(width - 2, 0), title_band, _title_fill(pack),
            role='chrome-title-band', radius=max(nine.corner - 1, 0),
        ))
    elif symbol.fit in {'stretch', 'none'}:
        items.append(Rectangle(0, 0, width, height, surface, role='chrome-window', radius=10))
        items.append(Rectangle(
            1, 1, max(width - 2, 0), title_band, _title_fill(pack),
            role='chrome-title-band', radius=9,
        ))
    else:
        raise SkinPackError(f'Unsupported window fit for Python instantiate: {symbol.fit!r}')
    items.append(Text(18, 13, title, ink, 16))
    items.append(Circle(width - 22, 22, 5, edge))
    return tuple(items)


def instantiate_chrome_button(pack: SkinPack, text: str, width: float, height: float, *, enabled: bool = True) -> tuple:
    """Build scene primitives for a chrome button from pack configuration."""
    symbol = _chrome_symbol(pack, 'button')
    tokens = pack.manifest.tokens
    fill = tokens['accent'] if enabled else tokens['surface']
    ink = '#ffffff' if enabled else tokens['ink']
    if symbol.fit not in {'stretch', 'none', 'tile'}:
        raise SkinPackError(f'Unsupported button fit for Python instantiate: {symbol.fit!r}')
    return (
        Rectangle(0, 0, width, height, fill, role='chrome-button', radius=6),
        Text(width / 2, (height - 14) / 2, text, ink, 14, 'middle'),
    )


def _chrome_symbol(pack: SkinPack, name: str):
    try:
        return pack.manifest.families['chrome'][name]
    except KeyError as exc:
        raise SkinPackError(f'Skin pack missing families.chrome.{name}') from exc


def _title_fill(pack: SkinPack) -> str:
    if pack.manifest.id == 'aqua':
        return '#d8d8d8'
    return '#dce3ef'


def _rounded_rect_commands(width: float, height: float, radius: float) -> tuple:
    r = min(float(radius), width / 2, height / 2)
    return (
        ('M', r, 0),
        ('L', width - r, 0),
        ('Q', width, 0, width, r),
        ('L', width, height - r),
        ('Q', width, height, width - r, height),
        ('L', r, height),
        ('Q', 0, height, 0, height - r),
        ('L', 0, r),
        ('Q', 0, 0, r, 0),
        ('Z',),
    )


def _rounded_rect_fill(width: float, height: float, radius: int, fill: str, stroke: str) -> Path:
    return Path(
        _rounded_rect_commands(width, height, radius),
        fill=fill,
        stroke=stroke,
        width=1,
    )
