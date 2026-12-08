"""Resolve packaged fonts without modifying the operating system's font registry."""
from pathlib import Path
import fontpkg
from importlib import resources


class FontProvider:
    """Explicit portable font selection with no operating-system lookup.

    Defaults use packaged Inter and Roboto Mono. Override resolve() to select
    supplied family/weight/style files; path() remains the legacy regular-face
    hook. fallback_paths() lists explicit glyph fallbacks, never silent host fonts.

    >>> from unchartable import FontProvider
    >>> FontProvider().resolve('monospace').is_file()
    True
    """
    def identity(self):
        """Return stable serialisable provider configuration for external cache keys.

        The default includes instance fields (including private configuration),
        supporting scalar, Path, sequence and string-keyed mapping values.
        Override for providers with runtime objects/caches to return only stable
        selection configuration; never use object addresses as identities.
        """
        def serialise(value):
            if value is None or isinstance(value,(str,int,float,bool)): return value
            if isinstance(value,Path): return str(value.resolve())
            if isinstance(value,(tuple,list)): return [serialise(v) for v in value]
            if isinstance(value,dict) and all(isinstance(k,str) for k in value): return {k:serialise(v) for k,v in value.items()}
            raise ValueError('Custom font provider must override identity() with serialisable selection configuration')
        return {'class':f'{type(self).__module__}.{type(self).__qualname__}',
                'configuration':serialise(vars(self))}

    def fallback_paths(self, family: str = 'sans-serif') -> tuple[Path, ...]:
        """Explicit, ordered fallback fonts; never search viewer/system fonts."""
        symbols=Path(str(resources.files('unchartable').joinpath('data/fonts/NotoSansSymbols2-Regular.ttf')))
        return ((self.path('sans-serif'), symbols) if family in ('monospace','serif') else (symbols,))

    def path(self, family: str = 'sans-serif') -> Path:
        if family=='serif':
            return Path(str(resources.files('unchartable').joinpath('data/fonts/NotoSerif-Regular.ttf')))
        if family not in ('sans-serif','monospace'):
            raise ValueError(f'Unknown font family/role: {family}; supply a FontProvider')
        name = 'Roboto Mono' if family in ('monospace','serif') else 'Inter'
        return Path(fontpkg.path(name))

    def resolve(self, family='sans-serif', weight=400, style='normal') -> Path:
        """Resolve an explicit real face; override for supplied fonts (e.g. IBM Plex).

        The legacy path hook remains authoritative for regular text. No nearest
        style or host-font substitution occurs. Variable weights are shaped at
        the requested coordinate, not simulated with strokes.
        """
        if type(weight) is not int or not 100 <= weight <= 900 or style not in ('normal', 'italic'):
            raise ValueError('Font weight must be 100–900; style normal or italic')
        if family=='serif':
            if weight not in (400,700):raise ValueError('Packaged serif supports weights 400 and 700')
            face=('BoldItalic' if style=='italic' else 'Bold') if weight==700 else ('Italic' if style=='italic' else 'Regular')
            return Path(str(resources.files('unchartable').joinpath('data/fonts/NotoSerif-'+face+'.ttf')))
        if weight == 400 and style == 'normal':
            return self.path(family)
        if type(self).path is not FontProvider.path:
            raise ValueError('Custom fonts must override resolve() for non-regular styles')
        if family not in ('sans-serif','monospace'):
            raise ValueError(f'Unknown font family/role: {family}; supply a FontProvider')
        name = 'Roboto Mono' if family in ('monospace','serif') else 'Inter'
        return Path(fontpkg.path(name, weight=weight, style=style))
