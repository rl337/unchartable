"""Load packaged skin packs shipped with Unchartable."""
from __future__ import annotations

from importlib import resources
from pathlib import Path

from .load import load_skin_pack
from .model import SkinPack, SkinPackError

def _packaged_ids():
    base = resources.files('unchartable').joinpath('data', 'skins')
    return frozenset(p.name for p in base.iterdir() if p.is_dir() and p.joinpath('manifest.json').is_file())


PACKAGED_IDS = _packaged_ids()


def packaged_skin_pack_root(pack_id: str) -> Path:
    """Return the filesystem path of a packaged skin pack directory."""
    if pack_id not in PACKAGED_IDS:
        raise SkinPackError(f'Unknown packaged skin pack id: {pack_id!r}')
    base = resources.files('unchartable').joinpath('data', 'skins', pack_id)
    if not base.is_dir():
        raise SkinPackError(f'Packaged skin pack missing: {pack_id}')
    # importlib.resources may return a Traversable; resolve to Path when possible.
    return Path(str(base))


def load_packaged_skin_pack(pack_id: str) -> SkinPack:
    """Load and validate a packaged skin pack by id."""
    return load_skin_pack(packaged_skin_pack_root(pack_id))
