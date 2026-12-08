"""Official SVG Skin Pack v1 conformance validation (fail fast/hard)."""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from .model import (
    BISCUITBOX_MIN_SYMBOLS,
    CHROME_BASIC_SYMBOLS,
    FIT_MODES,
    FLOWCHART_SYMBOLS,
    FRONTIER_STATES,
    GLYPH_SYMBOLS,
    PROFILE_BISCUITBOX_DESKTOP_V1,
    PROFILE_CHROME_BASIC,
    PROFILE_JUNE_BUBBLE_TROUBLE,
    REQUIRED_TOKENS,
    SCHEMA,
    NineSliceSpec,
    PackManifest,
    PackSymbol,
    SkinPackError,
)
from .svg_artwork import assert_supported_symbol_tree, load_symbol_index, instantiate_symbol

_HEX = re.compile(r'#[0-9a-fA-F]{6}\Z')
_SAFE_RELATIVE = re.compile(r'^[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*\Z')


def validate_skin_pack(root: str | Path) -> PackManifest:
    """Validate a pack directory and return its typed manifest.

    Unchartable owns this conformance check (SKIN-06). Failure is decisive:
    raise ``SkinPackError`` and do not use the pack. Checks schema, tokens,
    families, fit modes, defs presence, symbol ids, nine-slice pieces,
    supported SVG artwork subset for referenced symbols, tile intrinsic
    sizing, and basic SVG safety (no script / external http hrefs).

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
    if not defs_path.resolve().is_relative_to(path.resolve()):
        raise SkinPackError('defs_href escapes pack root')
    if not defs_path.is_file():
        raise SkinPackError(f'Skin pack missing defs file: {manifest.defs_href}')
    symbol_ids = _symbol_ids(defs_path)
    _check_family_symbols(manifest, symbol_ids)
    _check_svg_safety(defs_path)
    _check_supported_artwork(defs_path, manifest)
    from .materials import validate_resource_bytes
    total=0
    for spec in (manifest.resources or {}).values():
        resource=path/spec['href']
        if not resource.resolve().is_relative_to(path.resolve()) or not resource.is_file():raise SkinPackError('Missing or escaped image resource')
        data=resource.read_bytes();total+=len(data)
        if total>8*1024*1024:raise SkinPackError('Pack images exceed 8 MiB budget')
        validate_resource_bytes(spec,data)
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
    states = _parse_states(raw.get('states'))
    for entries in families.values():
        for entry in entries.values():
            if entry.state_group is not None and entry.state_group not in (states or {}):
                raise SkinPackError('Unknown symbol state_group')
    # Strip before profile checks so padded names cannot skip requirements.
    profile_name = profile.strip() if isinstance(profile, str) else None
    _check_profile_and_families(profile_name, families, states)
    palette = raw.get('palette')
    if palette is not None:
        if not isinstance(palette, dict) or set(palette) != {'canvas','text','grid','series'}:
            raise SkinPackError('palette requires canvas/text/grid/series')
        if not isinstance(palette['series'], list) or len(palette['series']) != 6:
            raise SkinPackError('palette requires six series colours')
        if any(not isinstance(c, str) or not _HEX.fullmatch(c) for c in [palette['canvas'],palette['text'],palette['grid'],*palette['series']]):
            raise SkinPackError('Invalid palette colour')
    from .materials import validate_resources
    validate_resources(raw.get('resources',{}))
    from ..skin_styles import resolve_skin_styles
    try: resolve_skin_styles(raw)
    except ValueError as exc: raise SkinPackError(str(exc)) from exc
    return PackManifest(
        schema=schema,
        id=pack_id.strip(),
        version=version,
        baker=baker.strip(),
        tokens={key: tokens[key] for key in REQUIRED_TOKENS},
        defs_href=defs_href,
        families=families,
        profile=profile_name,
        states=states,
        palette=palette,
        styles=raw.get("styles"),
        resources=raw.get("resources"),
    )


def _parse_states(raw: Any) -> dict[str, dict[str, dict[str, str]]] | None:
    if raw is None:
        return None
    if not isinstance(raw, dict) or not raw:
        raise SkinPackError('Skin pack states must be a nonempty object when present')
    states: dict[str, dict[str, dict[str, str]]] = {}
    for group_name, group in raw.items():
        if not isinstance(group_name, str) or not group_name.strip():
            raise SkinPackError('Skin pack state group names must be nonempty strings')
        if not isinstance(group, dict) or not group:
            raise SkinPackError(f'Skin pack states.{group_name} must be a nonempty object')
        entries: dict[str, dict[str, str]] = {}
        for state_name, paints in group.items():
            if not isinstance(state_name, str) or not state_name.strip():
                raise SkinPackError(f'Skin pack states.{group_name} keys must be nonempty strings')
            if not isinstance(paints, dict) or not paints:
                raise SkinPackError(f'Skin pack states.{group_name}.{state_name} must be a nonempty object')
            cleaned: dict[str, str] = {}
            for paint_key, paint_value in paints.items():
                if paint_key not in ('fill', 'stroke'):
                    raise SkinPackError(
                        f'Skin pack states.{group_name}.{state_name} paint keys must be nonempty strings'
                    )
                if not isinstance(paint_value, str) or not _HEX.fullmatch(paint_value):
                    raise SkinPackError(
                        f'Skin pack states.{group_name}.{state_name}.{paint_key} must be a six-digit hex colour'
                    )
                cleaned[paint_key] = paint_value
            entries[state_name] = cleaned
        states[group_name] = entries
    return states


def _require_symbols(family_name: str, family: dict[str, PackSymbol] | None, required: tuple[str, ...], label: str) -> None:
    if family is None:
        raise SkinPackError(f'{label} requires families.{family_name}')
    for name in required:
        if name not in family:
            raise SkinPackError(f'{label} requires families.{family_name}.{name}')


def _check_profile_and_families(
    profile: str | None,
    families: dict[str, dict[str, PackSymbol]],
    states: dict[str, dict[str, dict[str, str]]] | None,
) -> None:
    if profile == 'desktop-instruments-v1':
        from .catalogue import require_complete
        require_complete(families, states)
    if 'flowchart' in families:
        _require_symbols('flowchart', families.get('flowchart'), FLOWCHART_SYMBOLS, 'flowchart family')
    if 'glyph' in families:
        _require_symbols('glyph', families.get('glyph'), GLYPH_SYMBOLS, 'glyph family')
    if profile == PROFILE_BISCUITBOX_DESKTOP_V1:
        _require_symbols('chrome', families.get('chrome'), BISCUITBOX_MIN_SYMBOLS, profile)
        return
    if profile == PROFILE_JUNE_BUBBLE_TROUBLE:
        _require_symbols('chrome', families.get('chrome'), CHROME_BASIC_SYMBOLS, profile)
        _require_symbols('glyph', families.get('glyph'), GLYPH_SYMBOLS, profile)
        if states is None or 'frontier' not in states:
            raise SkinPackError(f'{profile} requires states.frontier')
        frontier = states['frontier']
        for name in FRONTIER_STATES:
            if name not in frontier:
                raise SkinPackError(f'{profile} requires states.frontier.{name}')
        return
    if profile == PROFILE_CHROME_BASIC or 'chrome' in families:
        _require_symbols('chrome', families.get('chrome'), CHROME_BASIC_SYMBOLS, profile or 'chrome family')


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
    variants = entry.get('state_symbols')
    if variants is not None and (not isinstance(variants, dict) or not variants or any(not isinstance(k,str) or not isinstance(v,str) or not v for k,v in variants.items())):
        raise SkinPackError(f'{label}.state_symbols must map state names to symbol IDs')
    group = entry.get('state_group')
    if group is not None and (not isinstance(group,str) or not group.strip()):
        raise SkinPackError(f'{label}.state_group must be a nonempty string')
    return PackSymbol(
        state_group=group,
        state_symbols=variants,        name=name,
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
            if node.get('id') in ids:
                raise SkinPackError('Duplicate SVG symbol id')
            ids.add(node.get('id'))
    if not ids:
        raise SkinPackError('Skin pack defs SVG must define at least one symbol id')
    return ids


def _check_family_symbols(manifest: PackManifest, symbol_ids: set[str]) -> None:
    for family_name, family in manifest.families.items():
        for name, symbol in family.items():
            if symbol.fit not in FIT_MODES:
                raise SkinPackError(
                    f'families.{family_name}.{name}.fit must be one of {sorted(FIT_MODES)}; got {symbol.fit!r}'
                )
            if symbol.state_symbols and set(symbol.state_symbols.values()) - symbol_ids:
                raise SkinPackError('Missing state artwork symbol')
            if symbol.symbol not in symbol_ids:
                raise SkinPackError(
                    f'families.{family_name}.{name} references missing symbol id {symbol.symbol!r}'
                )
            if symbol.fit == 'tile':
                if symbol.intrinsic_width is None or symbol.intrinsic_height is None:
                    raise SkinPackError(
                        f'families.{family_name}.{name} fit tile requires intrinsic width/height'
                    )
            if symbol.fit == 'nine_slice' and symbol.content_inset is not None:
                # Title overlay maps symbol title band onto content_inset.top; needs intrinsic.
                if symbol.intrinsic_height is None or symbol.intrinsic_height < 1:
                    raise SkinPackError(
                        f'families.{family_name}.{name} nine_slice with content_inset '
                        f'requires intrinsic height'
                    )
            if symbol.nine_slice is not None:
                prefix = symbol.nine_slice.symbol_prefix
                for piece in ('nw', 'ne', 'sw', 'se', 'n', 's', 'e', 'w', 'c'):
                    piece_id = f'{prefix}-{piece}'
                    if piece_id not in symbol_ids:
                        raise SkinPackError(
                            f'nine_slice for families.{family_name}.{name} missing symbol {piece_id!r}'
                        )


def _check_supported_artwork(defs_path: Path, manifest: PackManifest) -> None:
    index = load_symbol_index(defs_path)
    root = ET.fromstring(defs_path.read_text())
    assert_supported_symbol_tree(root, symbol_id='<document>', index=index)
    needed: set[str] = set()
    for family in manifest.families.values():
        for symbol in family.values():
            needed.add(symbol.symbol)
            needed.update((symbol.state_symbols or {}).values())
            if symbol.nine_slice is not None:
                prefix = symbol.nine_slice.symbol_prefix
                needed.update(f'{prefix}-{piece}' for piece in ('nw', 'ne', 'sw', 'se', 'n', 's', 'e', 'w', 'c'))
    for symbol_id in sorted(needed):
        node = index.get(symbol_id)
        if node is None:
            raise SkinPackError(f'Skin pack missing symbol id {symbol_id!r}')
        assert_supported_symbol_tree(node, symbol_id=symbol_id, index=index)
        instantiate_symbol(index, symbol_id, x=0, y=0, width=100, height=100)


_EVENT_HANDLER_ATTR = re.compile(r'\bon\s*[a-z]+\s*=', re.IGNORECASE)
_JS_PROTOCOL = re.compile(r'javascript\s*:', re.IGNORECASE)


def _check_svg_safety(defs_path: Path) -> None:
    text = defs_path.read_text(encoding='utf-8')
    lowered = text.lower()
    if '<script' in lowered or 'foreignobject' in lowered:
        raise SkinPackError('Skin pack defs SVG must not include script or foreignObject')
    if _EVENT_HANDLER_ATTR.search(text) or _JS_PROTOCOL.search(text):
        raise SkinPackError('Skin pack defs SVG must not include script or event handlers')
    if re.search(r'\bhref\s*=\s*["\']https?://', lowered) or re.search(r'\bxlink:href\s*=\s*["\']https?://', lowered):
        raise SkinPackError('Skin pack defs SVG must not fetch unexpected external resources')
