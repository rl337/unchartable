"""Python loader entry for SVG Skin Pack v1 (directory and archive forms)."""
from __future__ import annotations

from pathlib import Path

from .archive import unpack_skin_pack_archive
from .model import SkinPack, SkinPackError
from .validate import validate_skin_pack


def load_skin_pack(root: str | Path) -> SkinPack:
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
    path = Path(root)
    if path.is_file():
        path = unpack_skin_pack_archive(path)
    elif not path.is_dir():
        raise SkinPackError(f'Skin pack root must be a directory or archive: {path}')
    manifest = validate_skin_pack(path)
    return SkinPack(root=path.resolve(), manifest=manifest)
