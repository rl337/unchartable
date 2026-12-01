# Support and compatibility

Unchartable 0.1 is an initial development release. The recommended public API is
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

Application-specific converters live behind `unchartable.compat`. Existing
root imports are retained as compatibility aliases. New applications should use
core models and services, whose contract does not depend on another project's
schemas. Compatibility formats follow their own documented limits.

Report reproducible failures through the repository issue tracker, including
Python/platform versions, backend, package version and a minimal synthetic input.
Do not include private datasets or credentials in reports.
