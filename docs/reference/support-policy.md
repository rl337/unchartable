# Support and compatibility

Unchartable is a pre-1.0 development library. The recommended public API is
listed in [public-api.md](public-api.md). Patch releases aim to preserve those
signatures and data meanings. Changes that require callers to adapt are recorded
in the changelog and scheduled for a minor release; exact pixels are not a stable
contract. No 1.0 API-stability promise is made yet.

Python 3.11 is the minimum. CI is configured for Python 3.11 and 3.13 on Linux,
macOS and Windows. A configured job is not evidence of a successful platform run;
release readiness requires those checks to pass on the release commit. Newer
Python versions are usable when dependencies support them but are not covered by
this initial CI matrix.

SVG is the default backend; PNG requires the Pillow extra. Native font-shaping
and rasterisation dependencies must be available for the target interpreter and
platform. Rendered results may vary slightly with dependency versions. Packaged
fonts keep glyph selection explicit. Unsupported glyphs fail rather than silently
substitute fonts.

Known limits include finite chart/viewport sizes, explicit graph ports, no
interactive UI runtime, and no audio processing. Spectrum plots accept magnitudes;
they do not compute FFTs. Density plots are binned counts, not kernel estimates.
The legacy root-level SVG prototype is excluded from the installed package.

Application-specific converters and root aliases are removed from current source
for planned 0.4.0 after known consumer migration. Published 0.3.0 retains them.
See [native migration](../guides/native-api-migration.md) for replacements and
release qualification gates. No new registry release accompanies source cleanup.

Report reproducible failures through the repository issue tracker, including
Python/platform versions, backend, package version and a minimal synthetic input.
Do not include private datasets or credentials in reports.
