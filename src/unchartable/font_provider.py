"""Resolve packaged fonts without modifying the operating system's font registry."""
from pathlib import Path
import fontpkg


class FontProvider:
    def fallback_paths(self, family: str = 'sans-serif') -> tuple[Path, ...]:
        """Explicit, ordered fallback fonts; never search viewer/system fonts."""
        return ()

    def path(self, family: str = 'sans-serif') -> Path:
        name = 'Roboto Mono' if family == 'monospace' else 'Inter'
        return Path(fontpkg.path(name))
