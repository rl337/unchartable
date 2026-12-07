"""SVG Skin Pack v1: model, validate, load, bake, and instantiate."""
from .bake import bake_svg_skin_pack, skin_pack_config_from_widget_skin
from .builtin import load_packaged_skin_pack, packaged_skin_pack_root
from .instantiate import (
    chrome_content_inset,
    chrome_min_size,
    instantiate_chrome_button,
    instantiate_chrome_window,
    pack_resource_identity,
    plan_nine_slice,
)
from .load import load_skin_pack
from .model import (
    PROFILE_CHROME_BASIC,
    SCHEMA,
    NineSliceSpec,
    PackManifest,
    PackSymbol,
    SkinPack,
    SkinPackConfig,
    SkinPackError,
)
from .validate import validate_skin_pack

__all__ = [
    'bake_desktop_skin_pack',
    'SCHEMA',
    'PROFILE_CHROME_BASIC',
    'SkinPackError',
    'NineSliceSpec',
    'PackSymbol',
    'PackManifest',
    'SkinPack',
    'SkinPackConfig',
    'validate_skin_pack',
    'load_skin_pack',
    'bake_svg_skin_pack',
    'skin_pack_config_from_widget_skin',
    'load_packaged_skin_pack',
    'packaged_skin_pack_root',
    'plan_nine_slice',
    'chrome_content_inset',
    'chrome_min_size',
    'pack_resource_identity',
    'instantiate_chrome_window',
    'instantiate_chrome_button',
]

from .full_bake import bake_desktop_skin_pack

from .distribution import browser_loader_root, export_skin_pack

from .registry import SkinRegistry, SkinSource
from .distribution import export_skin_library, skin_pack_palette

__all__ += ['SkinRegistry', 'SkinSource', 'export_skin_library', 'skin_pack_palette']
