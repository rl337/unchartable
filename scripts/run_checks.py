"""Cross-platform checkout or extracted-source validation entry point."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    for args in (['-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                 ['scripts/check_project_metadata.py']):
        subprocess.run([sys.executable, *args], cwd=ROOT, check=True)
    # An sdist is intentionally usable without Git or an enclosing checkout.
    if (ROOT / '.git').exists():
        subprocess.run(['git', 'diff', '--check'], cwd=ROOT, check=True)


if __name__ == '__main__':
    main()
