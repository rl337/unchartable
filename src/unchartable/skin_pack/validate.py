"""Official SVG Skin Pack v1 conformance validation (fail fast/hard)."""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from .model import (
    CHROME_BASIC_SYMBOLS,
    FIT_MODES,
    PROFILE_CHROME_BASIC,
    REQUIRED_TOKENS,
    SCHEMA,
    NineSliceSpec,
    PackManifest,
    PackSymbol,
    SkinPackError,
)

_HEX = re.compile(r'#[0-9a-fA-F]{6}\Z')
_SAFE_RELATIVE = re.compile(r'^[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*\Z')


def validate_skin_pack(root: str | Path) -> PackManifest:
    """Validate a pack directory and return its typed manifest.

    Unchartable owns this conformance check (SKIN-06). Failure is decisive:
    raise ``SkinPackError`` and do not use the pack. Checks schema, tokens,
    families, fit modes, defs presence, symbol ids, nine-slice pieces, and
    basic SVG safety (no script / external http hrefs).

    Parameters
    ----------
    root :
        Filesystem directory containing ``manifest.json`` and defs.

    Returns
    -------
    PackManifest
        Typed manifest when the pack is conformant.

    Raises
    ------
    SkinPackError
        When the pack is missing, malformed, or non-conformant.

    Examples
    --------
    >>> from unchartable import bake_svg_skin_pack, validate_skin_pack, SkinPackConfig
    >>> from pathlib import Path
    >>> import tempfile
    >>> with tempfile.TemporaryDirectory() as tmp:
    ...     out = Path(tmp) / 'demo'
    ...     _ = bake_svg_skin_pack(
    ...         SkinPackConfig(id='demo', surface='#edf1f7', ink='#253048', accent='#4459b8'),
    ...         out,
    ...     )
    ...     validate_skin_pack(out).id
    'demo'
    """
    path = Path(root)
    if not path.is_dir():
        raise SkinPackError(f'Skin pack root must be a directory: {path}')
    manifest_path = path / 'manifest.json'
    if not manifest_path.is_file():
        raise SkinPackError('Skin pack missing manifest.json')
    try:
        raw = json.loads(manifest_path.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SkinPackError(f'Skin pack manifest is not valid UTF-8 JSON: {exc}') from exc
    if not isinstance(raw, dict):
        raise SkinPackError('Skin pack manifest must be a JSON object')
    manifest = _parse_manifest(raw)
    _check_path(manifest.defs_href, 'defs_href')
    defs_path = path / manifest.defs_href
    if not defs_path.is_file():
        raise SkinPackError(f'Skin pack missing defs file: {manifest.defs_href}')
    symbol_ids = _symbol_ids(defs_path)
    _check_family_symbols(manifest, symbol_ids)
    _check_svg_safety(defs_path)
    return manifest


def _parse_manifest(raw: dict[str, Any]) -> PackManifest:
    schema = raw.get('schema')
    if schema != SCHEMA:
        raise SkinPackError(f'Skin pack schema must be {SCHEMA!r}, got {schema!r}')
    pack_id = raw.get('id')
    if not isinstance(pack_id, str) or not pack_id.strip():
        raise SkinPackError('Skin pack id must be a nonempty string')
    version = raw.get('version')
    if type(version) is not int or isinstance(version, bool) or version < 1:
        raise SkinPackError('Skin pack version must be a positive integer')
    baker = raw.get('baker')
    if not isinstance(baker, str) or not baker.strip():
        raise SkinPackError('Skin pack baker must be a nonempty string')
    tokens = raw.get('tokens')
    if not isinstance(tokens, dict):
        raise SkinPackError('Skin pack tokens must be an object')
    for key in REQUIRED_TOKENS:
        value = tokens.get(key)
        if not isinstance(value, str) or not _HEX.fullmatch(value):
            raise SkinPackError(f'Skin pack token {key!r} must be a six-digit hex colour')
    defs_href = raw.get('defs_href')
    if not isinstance(defs_href, str) or not defs_href:
        raise SkinPackError('Skin pack defs_href must be a nonempty string')
    families_raw = raw.get('families')
    if not isinstance(families_raw, dict) or not families_raw:
        raise SkinPackError('Skin pack families must be a nonempty object')
    profile = raw.get('profile')
    if profile is not None and (not isinstance(profile, str) or not profile.strip()):
        raise SkinPackError('Skin pack profile must be a nonempty string when present')
    families: dict[str, dict[str, PackSymbol]] = {}
    for family_name, family in families_raw.items():
        if not isinstance(family_name, str) or not family_name:
            raise SkinPackError('Skin pack family names must be nonempty strings')
        if not isinstance(family, dict) or not family:
            raise SkinPackError(f'Skin pack family {family_name!r} must be a nonempty object')
        symbols: dict[str, PackSymbol] = {}
        for symbol_name, entry in family.items():
            symbols[symbol_name] = _parse_symbol(family_name, symbol_name, entry)
        families[family_name] = symbols
    if profile == PROFILE_CHROME_BASIC or 'chrome' in families:
        chrome = families.get('chrome')
        if chrome is None:
            raise SkinPackError('chrome-basic profile requires families.chrome')
        for name in CHROME_BASIC_SYMBOLS:
            if name not in chrome:
                raise SkinPackError(f'chrome-basic profile requires families.chrome.{name}')
    return PackManifest(
        schema=schema,
        id=pack_id.strip(),
        version=version,
        baker=baker.strip(),
        tokens={key: tokens[key] for key in REQUIRED_TOKENS},
        defs_href=defs_href,
        families=families,
        profile=profile.strip() if isinstance(profile, str) else None,
    )


def _parse_symbol(family: str, name: str, entry: Any) -> PackSymbol:
    label = f'families.{family}.{name}'
    if not isinstance(entry, dict):
        raise SkinPackError(f'{label} must be an object')
    symbol = entry.get('symbol')
    if not isinstance(symbol, str) or not symbol.strip():
        raise SkinPackError(f'{label}.symbol must be a nonempty string')
    fit = entry.get('fit')
    if fit not in FIT_MODES:
        raise SkinPackError(f'{label}.fit must be one of {sorted(FIT_MODES)}; got {fit!r}')
    nine = None
    if fit == 'nine_slice':
        raw_nine = entry.get('nine_slice')
        if not isinstance(raw_nine, dict):
            raise SkinPackError(f'{label}.nine_slice is required when fit is nine_slice')
        corner = raw_nine.get('corner')
        edge = raw_nine.get('edge')
        if type(corner) is not int or isinstance(corner, bool) or corner < 1:
            raise SkinPackError(f'{label}.nine_slice.corner must be a positive integer')
        if type(edge) is not int or isinstance(edge, bool) or edge < 1:
            raise SkinPackError(f'{label}.nine_slice.edge must be a positive integer')
        prefix = raw_nine.get('symbol_prefix', symbol)
        if not isinstance(prefix, str) or not prefix.strip():
            raise SkinPackError(f'{label}.nine_slice.symbol_prefix must be a nonempty string')
        nine = NineSliceSpec(corner=corner, edge=edge, symbol_prefix=prefix.strip())
    inset = entry.get('content_inset')
    if inset is not None:
        if not isinstance(inset, dict) or any(type(inset.get(k)) is not int for k in ('top', 'right', 'bottom', 'left')):
            raise SkinPackError(f'{label}.content_inset must map top/right/bottom/left to ints')
        if any(isinstance(inset[k], bool) or inset[k] < 0 for k in ('top', 'right', 'bottom', 'left')):
            raise SkinPackError(f'{label}.content_inset values must be nonnegative ints')
    def dim(key: str) -> int | None:
        value = entry.get(key)
        if value is None:
            return None
        if type(value) is not int or isinstance(value, bool) or value < 1:
            raise SkinPackError(f'{label}.{key} must be a positive integer')
        return value
    intrinsic = entry.get('intrinsic')
    iw = ih = None
    if intrinsic is not None:
        if not isinstance(intrinsic, dict):
            raise SkinPackError(f'{label}.intrinsic must be an object')
        iw, ih = intrinsic.get('width'), intrinsic.get('height')
        if type(iw) is not int or type(ih) is not int or isinstance(iw, bool) or isinstance(ih, bool) or iw < 1 or ih < 1:
            raise SkinPackError(f'{label}.intrinsic width/height must be positive integers')
    return PackSymbol(
        name=name,
        symbol=symbol.strip(),
        fit=fit,
        nine_slice=nine,
        content_inset=None if inset is None else {k: inset[k] for k in ('top', 'right', 'bottom', 'left')},
        min_width=dim('min_width'),
        min_height=dim('min_height'),
        intrinsic_width=iw,
        intrinsic_height=ih,
    )


def _check_path(value: str, field: str) -> None:
    if value.startswith('/') or value.startswith('\\') or '..' in Path(value).parts:
        raise SkinPackError(f'Skin pack {field} must be a pack-relative path without traversal')
    if not _SAFE_RELATIVE.fullmatch(value):
        raise SkinPackError(f'Skin pack {field} contains unsafe path characters: {value!r}')


def _symbol_ids(defs_path: Path) -> set[str]:
    try:
        root = ET.fromstring(defs_path.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, ET.ParseError) as exc:
        raise SkinPackError(f'Skin pack defs SVG is not parseable: {exc}') from exc
    ids: set[str] = set()
    for node in root.iter():
        tag = node.tag.rsplit('}', 1)[-1]
        if tag == 'symbol' and node.get('id'):
            ids.add(node.get('id'))
    if not ids:
        raise SkinPackError('Skin pack defs SVG must define at least one symbol id')
    return ids


def _check_family_symbols(manifest: PackManifest, symbol_ids: set[str]) -> None:
    for family_name, family in manifest.families.items():
        for name, symbol in family.items():
            if symbol.symbol not in symbol_ids:
                raise SkinPackError(
                    f'families.{family_name}.{name} references missing symbol id {symbol.symbol!r}'
                )
            if symbol.nine_slice is not None:
                prefix = symbol.nine_slice.symbol_prefix
                for piece in ('nw', 'ne', 'sw', 'se', 'n', 's', 'e', 'w', 'c'):
                    piece_id = f'{prefix}-{piece}'
                    if piece_id not in symbol_ids:
                        raise SkinPackError(
                            f'nine_slice for families.{family_name}.{name} missing symbol {piece_id!r}'
                        )


def _check_svg_safety(defs_path: Path) -> None:
    text = defs_path.read_text(encoding='utf-8')
    lowered = text.lower()
    if '<script' in lowered or 'onload=' in lowered or 'javascript:' in lowered:
        raise SkinPackError('Skin pack defs SVG must not include script or event handlers')
    if re.search(r'\bhref\s*=\s*["\']https?://', lowered) or re.search(r'\bxlink:href\s*=\s*["\']https?://', lowered):
        raise SkinPackError('Skin pack defs SVG must not fetch unexpected external resources')
