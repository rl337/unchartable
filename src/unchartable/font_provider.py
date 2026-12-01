"""Resolve packaged fonts without modifying the operating system's font registry."""
from pathlib import Path
import fontpkg


class FontProvider:
    def path(self, family: str = 'sans-serif') -> Path:
        name = 'Roboto Mono' if family == 'monospace' else 'Inter'
        return Path(fontpkg.path(name))
