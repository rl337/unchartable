"""Validate release contents and install a wheel into an isolated environment.

Run: python scripts/check_distribution.py --dist build/dist
Optional --wheelhouse installs dependencies offline from a prepared wheelhouse.
"""
import argparse
import email
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import venv
import zipfile

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_SOURCE = ('scripts/check_builtin_skins.py', 'tests/fixtures/builtin-skin-profiles.json', 'LICENSE', 'README.md', 'run_checks.sh', 'scripts/run_checks.py',
                   'scripts/build_site.py', 'examples/site_gallery.py', 'site/index.html', 'site/skin-playground.html', 'site/skin-playground.js', 'js/svg-skin-pack/browser-playground-check.mjs',
                   'docs/reference/charts/heatmap.rst',
                   'tests/fixtures/consumers/socials-panels.json',
                   'tests/fixtures/skin_pack/chrome_basic_valid/manifest.json',
                   'tests/fixtures/skin_pack/chrome_basic_valid/skin-defs.svg',
                   'tests/fixtures/skin_pack/missing_manifest/skin-defs.svg',
                   'tests/fixtures/skin_pack/script_in_defs/skin-defs.svg',
                   'js/svg-skin-pack/loader.js',
                   '.cursor/skills/project-docs/SKILL.md', '.agents/skills/project-docs/SKILL.md')


def verify_archives(dist):
    wheels, sources = list(dist.glob('*.whl')), list(dist.glob('*.tar.gz'))
    if len(wheels) != 1 or len(sources) != 1:
        raise ValueError('Release directory must contain exactly one wheel and one sdist')
    with zipfile.ZipFile(wheels[0]) as archive:
        names = archive.namelist()
        assert not any('/skins/biscuitbox-desktop/' in n for n in names), 'Excluded BiscuitBox artwork in wheel'
        metadata = email.message_from_bytes(archive.read(next(n for n in names if n.endswith('/METADATA'))))
        assert metadata['Name'] == 'unchartable'
        assert metadata['License'] == 'MIT' or metadata['License-Expression'] == 'MIT'
        assert any(n.endswith('/LICENSE') for n in names)
        assert 'unchartable/data/schematic/symbols.json' in names
        assert 'unchartable/data/skins/neutral/manifest.json' in names
        assert 'unchartable/data/skins/neutral/skin-defs.svg' in names
        assert 'unchartable/data/skins/aqua/skin-defs.svg' in names
        assert 'unchartable/data/skins/skins.json' in names
        for pack in ('studio-digital', 'studio-analogue','benthic','skittles','watercolor','dusk','neostudio-macos','neostudio-linux','neostudio-vscode','neostudio-lm-studio'):
            for resource in ('manifest.json', 'skin-defs.svg', 'LICENSE'):
                assert f'unchartable/data/skins/{pack}/{resource}' in names
        for module in ('loader.js', 'widgets.js', 'registry.js', 'fonts.js', 'numeric.js', 'styles.js', 'materials.js', 'windows.js', 'polar.js'):
            assert archive.read(f'unchartable/data/js/{module}') == (ROOT / 'js/svg-skin-pack' / module).read_bytes()
        for face in ('Regular','Bold','Italic','BoldItalic'):
            assert f'unchartable/data/fonts/NotoSerif-{face}.ttf' in names
        assert 'unchartable/data/skins/styles.json' in names
    with tarfile.open(sources[0]) as archive:
        names = {name.split('/', 1)[1] for name in archive.getnames() if '/' in name}
        assert not any('/skins/biscuitbox-desktop/' in n for n in names), 'Excluded BiscuitBox artwork in source archive'
        missing = set(REQUIRED_SOURCE) - names
        if missing:
            raise ValueError(f'Source archive missing required files: {sorted(missing)}')
        assert not any('.env' in Path(n).parts or 'build' in Path(n).parts for n in names)
    return wheels[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dist', type=Path, default=ROOT / 'build/dist')
    parser.add_argument('--wheelhouse', type=Path)
    parser.add_argument('--archives-only', action='store_true')
    args = parser.parse_args()
    wheel = verify_archives(args.dist.resolve())
    print('Wheel and source archive contents verified', flush=True)
    if args.archives_only:
        return
    scratch = ROOT / 'build'
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='installed-release-', dir=scratch) as directory:
        work = Path(directory).resolve()
        env = work / 'venv'
        venv.EnvBuilder(with_pip=True).create(env)
        python = env / ('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
        options = ['--no-index', '--find-links', str(args.wheelhouse.resolve())] if args.wheelhouse else []
        # First prove the SVG-only dependency set, then install the PNG extra.
        for extra in ('', '[pillow]'):
            subprocess.run([str(python), '-m', 'pip', 'install', '--disable-pip-version-check',
                            *options, str(wheel)+extra], cwd=work, check=True)
            subprocess.run([str(python), '-m', 'pip', 'check'], cwd=work, check=True)
            subprocess.run([str(python), '-I', str(ROOT / 'scripts/smoke_installed.py'),
                            *(['--png'] if extra else [])], cwd=work, check=True)
        # Run the entire distributed test/doc suite using the installed wheel.
        subprocess.run([str(python), '-m', 'pip', 'install', *options,
                        str(wheel)+'[dev]', 'setuptools>=77.0.3', 'wheel', 'twine'], cwd=work, check=True)
        source = next(args.dist.resolve().glob('*.tar.gz'))
        extracted = work / 'source'
        extracted.mkdir()
        with tarfile.open(source) as archive:
            archive.extractall(extracted, filter='data')
        source_root = next(extracted.iterdir())
        subprocess.run([str(python), 'scripts/run_checks.py'], cwd=source_root, check=True)
        rebuilt = work / 'rebuilt'
        subprocess.run([str(python), '-m', 'build', '--wheel', '--no-isolation',
                        '--outdir', str(rebuilt)], cwd=source_root, check=True)
        def payload(path):
            with zipfile.ZipFile(path) as archive:
                return {name: archive.read(name) for name in archive.namelist()
                        if name.startswith('unchartable/')}
        assert payload(wheel) == payload(next(rebuilt.glob('*.whl'))), 'sdist rebuild differs from wheel'
        subprocess.run([str(python), '-m', 'twine', 'check', '--strict',
                        str(wheel), str(source)], cwd=work, check=True)
        print('Extracted source tests, wheel payload equivalence and metadata checks passed')



if __name__ == '__main__':
    main()
