"""Bind release artifacts to a version tag, commit and SHA-256 digest set."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tomllib


def validate_tag(ref, version):
    if ref != f'refs/tags/v{version}':
        raise ValueError(f'Release requires refs/tags/v{version}; received {ref!r}')


def artifact_hashes(directory):
    files = sorted((directory / 'dist').iterdir())
    if len(files) != 2 or sum(p.suffix == '.whl' for p in files) != 1 or sum(p.name.endswith('.tar.gz') for p in files) != 1:
        raise ValueError('Expected exactly one wheel and one source archive')
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def check_manifest(directory, *, version, commit, ref):
    validate_tag(ref, version)
    expected = {'version': version, 'commit': commit, 'ref': ref, 'sha256': artifact_hashes(directory)}
    if json.loads((directory / 'provenance.json').read_text(encoding='utf-8')) != expected:
        raise ValueError('Artifact provenance or hashes do not match this release')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('tag', 'create', 'verify'))
    parser.add_argument('--directory', type=Path, default=Path('build/release'))
    args = parser.parse_args()
    version = tomllib.loads(Path('pyproject.toml').read_text(encoding='utf-8'))['project']['version']
    ref = os.environ.get('GITHUB_REF', '')
    validate_tag(ref, version)
    if args.command == 'tag':
        return
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    if args.command == 'create':
        metadata = {'version': version, 'commit': commit, 'ref': ref, 'sha256': artifact_hashes(args.directory)}
        (args.directory / 'provenance.json').write_text(json.dumps(metadata, indent=2)+'\n', encoding='utf-8')
    else:
        check_manifest(args.directory, version=version, commit=commit, ref=ref)


if __name__ == '__main__':
    main()
