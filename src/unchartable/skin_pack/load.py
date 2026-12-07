"""Python loader entry for SVG Skin Pack v1 (directory and archive forms)."""
from __future__ import annotations

from pathlib import Path

from .archive import unpack_skin_pack_archive
from .model import SkinPack, SkinPackError
from .validate import validate_skin_pack


def load_skin_pack(root: str | Path, *, search_urls=()) -> SkinPack:
    """Load a pack directory or ZIP/.skinpack after hard conformance validation.

    Hosts should obtain packs only through this loader (or the JS loader).
    Non-conformant packs cannot be used: raises ``SkinPackError`` instead of
    returning a partial pack. Archives are unpacked to a temporary directory
    with traversal and size safeguards before validation.

    Parameters
    ----------
    root :
        Pack directory path, or a ``.zip`` / ``.skinpack`` archive file.

    Returns
    -------
    SkinPack
        Validated pack with absolute ``root`` and typed ``manifest``.

    Raises
    ------
    SkinPackError
        On non-conformance or unsafe/malformed archives.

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
    ...     load_skin_pack(out).manifest.families['chrome']['button'].fit
    'stretch'
    """
    from urllib.parse import urlsplit
    from urllib.request import url2pathname
    source = str(root)
    if source.startswith(('http://', 'https://')):
        from .registry import SkinRegistry
        return SkinRegistry()._download(source)
    if source.startswith('file://'):
        parsed = urlsplit(source)
        if parsed.netloc not in ('', 'localhost') or parsed.query or parsed.fragment:
            raise SkinPackError('file URLs must identify local paths')
        root = url2pathname(parsed.path)
    elif isinstance(root, str) and not Path(root).exists():
        from .builtin import PACKAGED_IDS
        if search_urls or root in PACKAGED_IDS or root.startswith('builtin:'):
            from .registry import SkinRegistry
            return SkinRegistry(search_urls).load(root)
    path = Path(root)
    if path.is_file():
        path = unpack_skin_pack_archive(path)
    elif not path.is_dir():
        raise SkinPackError(f'Skin pack root must be a directory or archive: {path}')
    manifest = validate_skin_pack(path)
    return SkinPack(root=path.resolve(), manifest=manifest)
