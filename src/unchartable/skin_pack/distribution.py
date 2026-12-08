"""Export complete packs and the matching browser runtime from an installed wheel."""
from importlib import resources
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED
from .load import load_skin_pack
from .model import SkinPackError


def browser_loader_root() -> Path:
    """Locate the browser runtime shipped with this installed distribution.

    Use export_skin_library() to copy the runtime, skins and portable fonts. No network fetch or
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
    files=('manifest.json',pack.manifest.defs_href)+tuple(dict.fromkeys(s['href'] for s in (pack.manifest.resources or {}).values()))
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


def export_skin_library(destination: str | Path) -> Path:
    """Export bundled skins and their matching runtime with automatic discovery.

    The new directory contains js/, fonts/ and skins/ including skins.json. Serve it
    over HTTP and import SkinRegistry from js/loader.js; no URLs are required.
    Existing output is refused to avoid overwriting host-owned resources.

    >>> import tempfile
    >>> with tempfile.TemporaryDirectory() as directory:
    ...     root = export_skin_library(Path(directory) / 'library')
    ...     print((root / 'skins' / 'skins.json').is_file())
    True
    """
    destination = Path(destination)
    if destination.exists():
        raise SkinPackError('Library export destination already exists')
    destination.mkdir(parents=True)
    shutil.copytree(browser_loader_root(), destination / 'js')
    from ..font_provider import FontProvider
    import fontpkg_inter, fontpkg_roboto_mono
    fonts=destination/'fonts';fonts.mkdir()
    provider=FontProvider()
    for family,stem in (('sans-serif','Inter'),('monospace','RobotoMono')):
        for style,suffix in (('normal','Regular'),('italic','Italic')):
            shutil.copyfile(provider.resolve(family,400,style),fonts/f'{stem}-{suffix}.ttf')
    for face in ('Regular','Bold','Italic','BoldItalic'):
        shutil.copyfile(provider.resolve('serif',700 if 'Bold' in face else 400,'italic' if 'Italic' in face else 'normal'),fonts/f'NotoSerif-{face}.ttf')
    shutil.copyfile(provider.fallback_paths()[-1],fonts/'NotoSansSymbols2-Regular.ttf')
    shutil.copyfile(provider.fallback_paths()[-1].with_name('OFL.txt'),fonts/'Noto-OFL.txt')
    for module,stem in ((fontpkg_inter,'Inter'),(fontpkg_roboto_mono,'RobotoMono')):
        shutil.copyfile(Path(module.__file__).parent/'LICENSE',fonts/f'{stem}-LICENSE.txt')
    shutil.copytree(Path(str(resources.files('unchartable').joinpath('data','skins'))), destination / 'skins')
    return destination


def skin_pack_palette(pack):
    """Create coordinated native chart/widget styling from a loaded resource pack.

    Explicit six-colour palettes retain all chart series colours. Packs without
    a palette use their declared surface, ink, edges and accent tokens.
    Appearance selection does not modify chart data or numeric domains.

    >>> from .load import load_skin_pack
    >>> skin_pack_palette(load_skin_pack('skittles')).chart_skin().colors[0]
    '#ff243e'
    """
    from ..widget_skin import palette_skin
    tokens = pack.manifest.tokens
    palette = pack.manifest.palette or dict(canvas=tokens['surface'],text=tokens['ink'],grid=tokens['edge_idle'],series=[tokens[k] for k in ('accent','selected','edge_live','ink','edge_idle','surface')])
    from dataclasses import replace
    from ..skin_styles import resolve_skin_styles
    from ..widget_skin import PaletteSkin
    from ..scene import Skin
    styles=resolve_skin_styles(pack.manifest);p=styles['palette']
    return PaletteSkin(surface=p['canvas'],ink=p['text'],accent=p['series'][0],palette=Skin(p['canvas'],p['text'],p['grid'],tuple(p['series'])),resolved_styles=styles)
