"""Export complete packs and the matching browser runtime from an installed wheel."""
from importlib import resources
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED
from .load import load_skin_pack
from .model import SkinPackError


def browser_loader_root() -> Path:
    """Locate the browser runtime shipped with this installed distribution.

    Copy both modules to the host's static directory. No network fetch or
    separate Git revision is needed, so artwork and loader versions agree.

    >>> (browser_loader_root() / 'loader.js').is_file()
    True
    """
    return Path(str(resources.files('unchartable').joinpath('data','js')))


def export_skin_pack(pack, destination: str | Path) -> Path:
    """Export a validated pack as a new directory or .zip/.skinpack archive.

    Refuse existing output; only manifest and referenced resources are exported.
    No executable authoring code is required by recipients.

    >>> import tempfile
    >>> from .builtin import load_packaged_skin_pack
    >>> with tempfile.TemporaryDirectory() as directory:
    ...     result = export_skin_pack(load_packaged_skin_pack('studio-digital'), Path(directory) / 'skin.zip')
    ...     print(result.is_file())
    True
    """
    load_skin_pack(pack.root)
    dest=Path(destination)
    if dest.exists():raise SkinPackError('Export destination already exists')
    files=('manifest.json',pack.manifest.defs_href)
    license_path=pack.root/'LICENSE'
    if license_path.is_file():files+=('LICENSE',)
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.suffix.lower() in ('.zip','.skinpack'):
        with ZipFile(dest,'x',ZIP_DEFLATED) as archive:
            for name in files:archive.write(pack.root/name,name)
    else:
        dest.mkdir()
        for name in files:
            target=dest/name;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(pack.root/name,target)
    return dest
