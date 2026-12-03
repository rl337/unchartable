# Release 0.3.0

- Compact waveform, spectrum and segmented mono/stereo meters.
- Horizontal text fitting, RGBA displays and bounded alpha reconstruction.
- Diverging/symmetric-log scales, ink-measured category labels and per-bar colours.
- Measured graph plans, four symbol anchors and catalogue identity.
- Cycles, groups within regions, four directions and bounded network layout.
- Correct divider orientation, paired dotted boundaries and deployment routing.
- 420 checks and 144 executable gallery examples; downstream source review approved.

All downstream projects approved source commit `96ef11d52ae70e5552de0a7ae526348a17c22864`. Compatibility APIs remain supported. See [migration mappings](adoption-followup.md). Registry publication and fresh installed-package checks are verified below.

## Publication verified

Published on December 2, 2026 (Pacific time), from tag `v0.3.0` at
`66e9e79b90ec15740af082590940b2e1da6c212f`.

- [TestPyPI 0.3.0](https://test.pypi.org/project/unchartable/0.3.0/) — [successful candidate run](https://github.com/rl337/unchartable/actions/runs/47042419542).
- [PyPI 0.3.0](https://pypi.org/project/unchartable/0.3.0/) — [successful promotion](https://github.com/rl337/unchartable/actions/runs/47043787315).
- All six Linux/macOS/Windows checks passed on Python 3.11 and 3.13.
- Fresh installs from both registries passed SVG and PNG smoke tests.
- Wheel and source archive SHA-256 hashes match across both registries; promotion reused the tested artifacts.

Install with `python -m pip install 'unchartable[pillow]==0.3.0'`.
