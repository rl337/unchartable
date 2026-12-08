# Discover bundled and project-owned skins

Unchartable ships 14 named packs, all with the complete `desktop-instruments-v1` vocabulary:

| Source appearance | Bundled IDs |
|---|---|
| NeoStudio mock macOS desktop | `neostudio-macos` |
| NeoStudio Linux terminal desktop | `neostudio-linux` |
| NeoStudio application chrome | `neostudio-vscode`, `neostudio-lm-studio` |
| Socials chart palettes | `benthic`, `skittles`, `watercolor`, `dusk` |
| Bubble-biome desktop and instruments | `bubble-trouble` |
| General desktop and flowchart | `neutral`, `aqua`, `flowchart-basic` |
| General instruments | `studio-digital`, `studio-analogue` |

`neutral`, `aqua` and `flowchart-basic` retain their original window/button artwork
and insets while adding the complete desktop/instrument vocabulary. The optional
flowchart symbols remain in `flowchart-basic`.
OS colours, pointer geometry, title treatments and application surfaces were
recreated from NeoStudio's simulator resources. Commands, motion, actual
application content and scene layout remain with the host. Portable fonts ship
with the exported library; hosts load them before measuring browser text. These packs do not
claim pixel-identical reproduction of a running OS. Socials palettes preserve
all six series colours, canvas, text and grid colours.

## Python

```python
from unchartable import SkinRegistry, ChartConfig, skin_pack_palette

skins = SkinRegistry(search_urls=[
    'file:///srv/submediant/skins/',
    'https://assets.example.org/submediant/skins/',
])
choices = skins.discover()  # each entry exposes id, location and source
pack = skins.load('my-amplifier')
# skins.load('builtin:skittles') explicitly selects the bundled pack.

class Config(ChartConfig):
    def get_skin_pack(self):
        return pack
    def get_widget_skin(self):
        return skin_pack_palette(pack)
```

Bare paths and local `file://` URLs may identify a pack directory, a ZIP, or a
parent directory containing packs. HTTP(S) sources expose `skins.json` (or the
search URL may point directly to that catalogue). Python fetches only manifest
and declared SVG defs and PNG resources for directory packs; ZIPs retain all archive resources.
`load_skin_pack('skittles')` also resolves bundled names. Supply `search_urls=`
to that convenience loader to resolve project-owned names.

`ChartConfig.get_skin_registry()` is the DI provider hook for project-owned search URLs; the injected registry is a singleton.

Additional sources win in the order supplied, followed by bundled packs.
Discovery returns each ID once and retains the winning source. Duplicate IDs
inside one catalogue are errors. An invalid source or selected pack raises an
error; it never silently falls back to unrelated artwork. Loading
`builtin:ID` bypasses external search sources. Registry construction does no I/O;
`discover()` and `load()` perform reads. HTTP fetches have bounded size/time.

## Browser

Export the complete library, retaining this layout:

```sh
python -m unchartable.skin_pack --library build/skin-library
# skin-library/js/{loader,widgets,registry,fonts}.js
# skin-library/fonts/ contains portable fonts and their licences
# skin-library/skins/skins.json and bundled pack directories
```

Serve it over HTTP, then:

```javascript
import { SkinRegistry, loadPortableFonts } from './skin-library/js/loader.js';
await loadPortableFonts();
const skins = new SkinRegistry({
  searchUrls: ['https://assets.example.org/submediant/skins/'],
});
const choices = await skins.discover();
// loadPack('skittles') also resolves bundled names directly.
const nativePack = await skins.load('builtin:skittles');
const customPack = await skins.load('my-amplifier');
```

The bundled catalogue is automatically located beside the packaged runtime at
`../skins/skins.json`. `bundledUrl` can relocate it; `null` disables it.
Remote hosts must allow browser CORS requests. Browsers do not fetch arbitrary
`file://` paths: use `await skins.addPack(file, {unzip})` for a user-selected ZIP,
or `await skins.addPack(directoryHandle)` for an explicitly granted directory.
The host supplies unzip; no ZIP library or application framework is bundled.
Locally registered packs take precedence over URL sources. Programmatic updates
remain silent, and host-owned state/commands remain outside skin resources.

## Publish your own catalogue

```json
{
  "schema": "svg-skin-catalog/v1",
  "skins": [
    {"id": "my-amplifier", "href": "amplifier/"},
    {"id": "my-mixer", "href": "mixer.zip"}
  ]
}
```

Paths are relative to the catalogue, without parent traversal or remote redirects
encoded in hrefs. Each entry ID must equal the validated manifest ID. A project
can publish this small catalogue and its own packs independently of Unchartable.
No change to Unchartable's Python or JavaScript source is needed.

`python -m unchartable.skin_pack --list --search-url file:///srv/submediant/skins/`
lists available IDs. The pack baker is reproducible with
`python scripts/bake_bundled_skins.py`; it does not import downstream projects.

`biscuitbox-desktop` is excluded from the bundled release and discovery catalogue.
BiscuitBox may supply its own external pack once its requirements are established.
