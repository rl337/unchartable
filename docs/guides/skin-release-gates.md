# Skin replacement release gates

The current candidate provides portable resource packs, discovery, a complete
appearance catalogue, chart palettes and shared control adapters. It does not
yet certify full replacement of downstream painters.

The candidate implements the shared definitions below. Consumer production acceptance remains open:

| Area | Shared contract and remaining acceptance |
| --- | --- |
| Diagram styling | Node/region fills, border widths/dashes, labels, selection, connector/marker appearance; preserve geometry and topology |
| Typography | Named body/title/caption/code roles, portable families, sizes, weights/styles and line spacing; a font fallback is only glyph coverage |
| Syntax colours | Semantic comment/keyword/string/number/operator/name/constant/error roles, independent of host tokenisation |
| Browser visuals | Real browser font-loading and rendering checks, followed by screenshot review across skins, states and text sizes |

Both loaders validate these definitions and defaults. Shared Python/browser fixtures exercise them; each consumer must still verify its production output. Palette
or catalogue presence alone does not satisfy these gates. Keep downstream
styling/painters until production fixtures pass.

[Portable font verification](portable-ui-fonts.md) closes a separate glyph
coverage gap. The `linkedom` DOM suite runs with its dependency installed, but
does not substitute for an actual browser. Local Chromium currently fails at
macOS Mach-port registration under the sandbox; CI must produce real-browser
evidence before claiming browser verification.

Track the shared checklist in [issue 17](https://github.com/rl337/unchartable/issues/17).
The three contributing consumers (Socials, NeoStudio and Submediant) still need to qualify the same immutable candidate before
release, then recheck and pin the published wheel.

BiscuitBox is exploratory and does not block release. See the [consolidated consumer contract](../requirements/consumer-skin-contract.md).

The [consumer implementation guide](consumer-skin-contract.md) maps the new candidate APIs and tests. Requirements and APIs now exist for these areas; consumer acceptance is still open.
