"""Python loader entry for SVG Skin Pack v1 (directory form)."""
from __future__ import annotations

from pathlib import Path

from .model import SkinPack, SkinPackError
from .validate import validate_skin_pack


def load_skin_pack(root: str | Path) -> SkinPack:
    """Load a pack directory after hard conformance validation.

    Hosts should obtain packs only through this loader (or the JS loader).
    Non-conformant packs cannot be used: raises ``SkinPackError`` instead of
    returning a partial pack. Directory form is supported now; ZIP/``.skinpack``
    archive loading is a follow-on slice.

    Parameters
    ----------
    root :
        Pack directory path.

    Returns
    -------
    SkinPack
        Validated pack with absolute ``root`` and typed ``manifest``.

    Raises
    ------
    SkinPackError
        On non-conformance or unsupported archive paths.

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
        suffix = path.suffix.lower()
        if suffix in {'.zip', '.skinpack'}:
            raise SkinPackError(
                'Archive skin packs are not loaded yet; unpack to a directory or wait for archive support'
            )
        raise SkinPackError(f'Skin pack root must be a directory: {path}')
    manifest = validate_skin_pack(path)
    return SkinPack(root=path.resolve(), manifest=manifest)
