# Publishing Unchartable

Publishing is manual. Pushes and tags alone do not upload packages.
Both trusted publishers use `rl337/unchartable`, workflow `publish.yml` and
GitHub environment `pypi`. OIDC supplies credentials; no API token is stored.

## Prepare a candidate

1. Review and commit the release changes. Set the intended version in
   `pyproject.toml` and update `CHANGELOG.md`.
2. Run `python scripts/run_checks.py`, then build into an empty release directory:
   `python -m build --outdir build/dist`.
3. Run `python scripts/check_distribution.py --dist build/dist`. It verifies
   archive contents, installs the wheel in an isolated environment, checks SVG
   and PNG independently, runs the extracted source's tests/docs against the
   installed wheel, rebuilds the wheel from the sdist, compares package payloads,
   and validates distribution metadata.
4. Push the release commit and confirm the Linux/macOS/Windows CI matrix passes.
   The workflow must also exist on the default branch for manual dispatch.
5. Create and push a tag matching the version exactly, e.g. `v0.1.0`.
   A branch ref or mismatched version tag is rejected by the release workflow.

## TestPyPI rehearsal

Run **Actions → Publish → Run workflow**, select the version tag, choose
`testpypi`, and leave `test_run_id` empty. The workflow validates the tag, tests,
builds once, checks installed artifacts, and uploads to TestPyPI. It saves a
`release-candidate` artifact containing both distributions and a manifest with
version, tag, commit and SHA-256 hashes. Retention is 30 days.

Verify the package page and upload logs. To verify installation from the registry,
download just this project's wheel from TestPyPI, then install that local wheel
with dependencies resolved from the normal PyPI index:

```sh
python -m pip download --no-deps --only-binary=:all: \
  --index-url https://test.pypi.org/simple/ \
  --dest build/testpypi unchartable==0.1.0
# Substitute the exact downloaded filename if the version changes.
python -m pip install 'build/testpypi/unchartable-0.1.0-py3-none-any.whl[pillow]'
```

Use a fresh virtual environment and run `scripts/smoke_installed.py --png` with
that environment's Python. Record the successful TestPyPI workflow run ID.
Each registry requires new distribution filenames; failed or partial uploads may
require investigation or a new version. The workflow does not silently skip files.

## Promote the exact candidate to PyPI

Run **Publish** again on the **same version tag**, select `pypi`, and provide
that successful TestPyPI run ID as `test_run_id`. The workflow verifies:

- The source run is this repository's successful manual Publish workflow.
- Its TestPyPI job completed successfully, and its commit matches this run.
- The downloaded artifact's version/tag/commit and every distribution hash match.

It then uploads those same bytes to PyPI. No rebuild occurs during promotion.
An expired or missing artifact blocks promotion; do not substitute newly built
files under the same version. Both targets use the existing `pypi` environment,
so its protection rules apply to both.

Verify the PyPI project/version and install it into a fresh environment. Then
record the release date and update public installation instructions from source
URLs to the published package. Do not claim publication before verification.

## Project homepage

The configured homepage is `https://rl337.org/unchartable/`, with the public API at
`https://rl337.org/unchartable/api.html`. The Pages workflow builds on pull requests
and deploys `master` using the `github-pages` environment. Repository Pages source
should be **GitHub Actions**; the deployment reports its actual URL.

Run `python scripts/build_site.py` locally. It regenerates `build/site/` from
source templates, docstrings and tested recipes, removing obsolete generated
files. Do not store hand-authored files under that output directory. Package
publication and Pages deployment remain separate operations.
