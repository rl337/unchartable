"""Safe ZIP / .skinpack unpack for SVG Skin Pack v1."""
from __future__ import annotations

import tempfile
import zipfile
from pathlib import Path

from .model import SkinPackError

_MAX_ENTRIES = 256
_MAX_TOTAL_BYTES = 8 * 1024 * 1024
_MAX_ENTRY_BYTES = 2 * 1024 * 1024


def unpack_skin_pack_archive(archive: str | Path, dest: str | Path | None = None) -> Path:
    """Unpack a ZIP or .skinpack into dest (or a new temp dir) with hard safety checks.

    Rejects traversal, absolute paths, drive-relative names, symlinks, encrypted
    entries, duplicate normalized names, and oversized archives. After
    normalization, resolved targets MUST stay under the unpack root. Returns the
    directory that contains manifest.json (archive root).
    """
    path = Path(archive)
    if not path.is_file():
        raise SkinPackError(f'Skin pack archive not found: {path}')
    suffix = path.suffix.lower()
    if suffix not in {'.zip', '.skinpack'}:
        raise SkinPackError('Skin pack archive must use .zip or .skinpack')
    root = Path(dest) if dest is not None else Path(tempfile.mkdtemp(prefix='unchartable-skinpack-'))
    root.mkdir(parents=True, exist_ok=True)
    root_resolved = root.resolve()
    try:
        with zipfile.ZipFile(path) as zf:
            _validate_zip(zf)
            total = 0
            seen: set[str] = set()
            for info in zf.infolist():
                name = info.filename.replace('\\', '/')
                if name.endswith('/'):
                    continue
                normalized = _safe_member_name(name)
                if normalized in seen:
                    raise SkinPackError(f'Duplicate archive entry after normalization: {normalized}')
                seen.add(normalized)
                if info.file_size > _MAX_ENTRY_BYTES:
                    raise SkinPackError(f'Archive entry too large: {normalized}')
                total += info.file_size
                if total > _MAX_TOTAL_BYTES:
                    raise SkinPackError('Archive decompressed size exceeds limit')
                target = _resolved_under_root(root_resolved, normalized)
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as src, target.open('wb') as out:
                    out.write(src.read())
    except zipfile.BadZipFile as exc:
        raise SkinPackError(f'Skin pack archive is not a valid ZIP: {exc}') from exc
    if not (root / 'manifest.json').is_file():
        raise SkinPackError('Skin pack archive must contain manifest.json at archive root')
    return root


def _validate_zip(zf: zipfile.ZipFile) -> None:
    infos = zf.infolist()
    if len(infos) > _MAX_ENTRIES:
        raise SkinPackError('Skin pack archive has too many entries')
    for info in infos:
        if info.flag_bits & 0x1:
            raise SkinPackError('Encrypted archive entries are not allowed')
        # ZIP symlink bit (Unix) when external_attr is present.
        if (info.external_attr >> 16) & 0o170000 == 0o120000:
            raise SkinPackError('Symlink archive entries are not allowed')


def _safe_member_name(name: str) -> str:
    if not name or name.startswith('/') or name.startswith('\\'):
        raise SkinPackError(f'Absolute archive paths are not allowed: {name!r}')
    # Reject Windows drive / UNC forms before pathlib can drop the unpack root.
    if name.startswith('//') or name.startswith('\\\\'):
        raise SkinPackError(f'Absolute archive paths are not allowed: {name!r}')
    parts = [p for p in name.replace('\\', '/').split('/') if p not in ('', '.')]
    if any(p == '..' for p in parts) or not parts:
        raise SkinPackError(f'Archive path traversal is not allowed: {name!r}')
    for part in parts:
        if ':' in part:
            raise SkinPackError(f'Drive-relative archive paths are not allowed: {name!r}')
        if Path(part).is_absolute():
            raise SkinPackError(f'Absolute archive paths are not allowed: {name!r}')
    return '/'.join(parts)


def _resolved_under_root(root_resolved: Path, normalized: str) -> Path:
    target = (root_resolved / normalized).resolve()
    try:
        target.relative_to(root_resolved)
    except ValueError as exc:
        raise SkinPackError(f'Archive path escapes unpack root: {normalized!r}') from exc
    return target
