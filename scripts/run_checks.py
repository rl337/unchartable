"""Cross-platform checkout or extracted-source validation entry point."""
from pathlib import Path
import subprocess
import sys
import os
import shutil

ROOT = Path(__file__).resolve().parents[1]


def main():
    for args in (['scripts/check_builtin_skins.py'],
                 ['-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                 ['scripts/check_project_metadata.py']):
        subprocess.run([sys.executable, *args], cwd=ROOT, check=True)
    if os.environ.get('UNCHARTABLE_BROWSER_TESTS') == '1':
        npm = shutil.which('npm')
        if not npm:
            raise RuntimeError('Browser qualification requires Node and npm')
        subprocess.run([npm, 'ci', '--ignore-scripts', '--no-audit', '--no-fund'], cwd=ROOT / 'js/svg-skin-pack', check=True)
        subprocess.run([npm, 'test'], cwd=ROOT / 'js/svg-skin-pack', check=True)
    # An sdist is intentionally usable without Git or an enclosing checkout.
    if (ROOT / '.git').exists():
        subprocess.run(['git', 'diff', '--check'], cwd=ROOT, check=True)


if __name__ == '__main__':
    main()
