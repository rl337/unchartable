# Choosing a skin by visual identity

Every bundled skin implements the same desktop/instrument contract. Different
appearance must not change values, geometry rules, control semantics or units.

| Skin | Intended identity | Distinction |
| --- | --- | --- |
| neutral | General-purpose baseline | Quiet, conventional chrome |
| aqua | Classic light desktop | Retained rounded legacy chrome |
| flowchart-basic | Drafting workspace | Tiled drawing grid, ruler title bar, construction-line panels and dial |
| studio-digital | Technical instrument console | Chamfered panels, octagonal encoders, square lamps, cyan accents and monospace menus |
| studio-analogue | Physical instrument panel | Cream scales, fluted brown knobs, thin needles, warm rounded readouts and wood-coloured desktop |
| neostudio-macos | Desktop system | Conventional rounded windows and traffic-light controls |
| neostudio-linux | Dark Linux desktop | Right-side controls and green accents |
| neostudio-vscode | Code workspace | Square chrome, blue edge rails, underlined tabs, monospace menus and dark desktop |
| neostudio-lm-studio | Model workbench | Violet chrome, rounded panels, capsule tabs and purple desktop |
| bubble-trouble | Pixel biome | Specular bubble tiles, red-nucleus pointers, metal borders and translucent panes |
| benthic | Restrained dark palette | Neutral series on near-black surfaces |
| skittles | Bright categorical palette | Saturated categories on white surfaces |
| watercolor | Soft editorial palette | Pastel categories, warm paper and serif roles |
| dusk | Dark editorial palette | Muted violet/blue categories and serif roles |

The four Socials-derived packs are intentionally a palette family. Their shared
control silhouettes provide consistent chart comparisons; palette, typography
and syntax roles carry their distinction. They are not advertised as four
separate OS designs. Neutral and Flowchart Basic retain their original window
and button artwork, while the drafting environment now differentiates the latter.
VS Code and LM Studio retain their macOS-style control order; application styling
does not invent a different OS interaction convention.

The initial audit found identical colour-stripped base geometry in Neutral /
Flowchart Basic, the three macOS-style NeoStudio packs, and Studio Digital /
the Socials palette family. Dedicated authored shapes now separate these
identities. Colour-stripped comparisons are regression probes, not a substitute
for actual-size browser and Python SVG/PNG review. Shape similarity is acceptable
for a documented palette family, not sufficient evidence of a separate identity.

Reproduce resources with `python scripts/bake_bundled_skins.py`. Compare all packs
in the five-window `skin-playground.html` scene without changing host state.
