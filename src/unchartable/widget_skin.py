"""Presentation policies shared by static widgets and their embedded charts."""
from dataclasses import dataclass
from .scene import Skin


@dataclass(frozen=True)
class WidgetSkin:
    """Shared presentation policy for charts, widgets and diagrams.

    Parameters
    ----------
    surface, ink, accent : str
        Six-digit hex colours for widget surfaces, text and accent geometry.
    title_height : int, default 44
        Preferred title-bar height hint for hosts; chrome insets come from the
        active SVG Skin Pack when rendering Window chrome.
    padding : int, default 16
        Nonnegative content inset hint; pack ``content_inset`` wins for Window.
    terminal_background, terminal_text : str
        Six-digit hex colours for TerminalView.

    Extension hooks
    ---------------
    chart_skin() returns the Cartesian/radial Skin; override it to change chart
    colours (surface alone does not change chart background). schematic_style()
    derives diagram colours and line settings. Window/Button chrome comes from
    the configured SVG Skin Pack via ChartConfig.get_skin_pack(), not from
    methods on this class. Provide your instance through ChartConfig.get_widget_skin().

    >>> from unchartable import WidgetSkin
    >>> WidgetSkin().chart_skin().background
    '#ffffff'
    """
    surface: str = '#edf1f7'
    ink: str = '#253048'
    accent: str = '#4459b8'
    title_height: int = 44
    padding: int = 16
    terminal_background: str = '#17212e'
    terminal_text: str = '#d4e6de'

    def __post_init__(self):
        Skin(background=self.surface, text=self.ink, colors=(self.accent, self.terminal_background, self.terminal_text))
        if type(self.title_height) is not int or self.title_height < 30 or type(self.padding) is not int or self.padding < 0:
            raise ValueError('Widget chrome requires title_height >= 30 and nonnegative padding')

    def schematic_style(self):
        from .schematic_style import SchematicStyle
        chart = self.chart_skin()
        return SchematicStyle(foreground=self.ink, background=chart.background, border=chart.grid,accent=self.accent)

    def chart_skin(self):
        return Skin()


@dataclass(frozen=True)
class PaletteSkin(WidgetSkin):
    """A WidgetSkin carrying an explicit chart palette.

    Parameters and behaviour
    ------------------------
    palette is a Skin returned by chart_skin(). All other fields are inherited
    from WidgetSkin, including surface, ink, accent, padding and terminal colours.
    Supply via ChartConfig.get_widget_skin(). palette_skin(name) coordinates the
    widget tokens automatically for built-in palettes. Chrome packs remain
    selected through ChartConfig.get_skin_pack().

    Examples
    --------
    >>> from unchartable import PaletteSkin, Skin
    >>> PaletteSkin(palette=Skin(background='#123456')).chart_skin().background
    '#123456'
    """
    palette: Skin = Skin()
    resolved_styles: dict | None = None

    def schematic_style(self):
        if self.resolved_styles:
            from .schematic_style import SchematicStyle
            d=self.resolved_styles['diagram']
            return SchematicStyle(**{k:d[k] for k in ('foreground','background','border','accent','stroke_width','border_width','edge_width')},typography=self.resolved_styles['typography'],edge_colour=d['edge_colour'],role_fills=d['fills'],corner_radius=d['radius'],separator=d['separator'],label_background=d['label_background'],selection=d['selection'])
        return super().schematic_style()

    def chart_skin(self):
        from dataclasses import replace
        return replace(self.palette,resolved_styles=self.resolved_styles) if self.resolved_styles else self.palette


@dataclass(frozen=True)
class AquaSkin(WidgetSkin):
    """A WidgetSkin with aqua chart colours; chrome comes from the aqua skin pack.

    Inherits WidgetSkin constructor parameters and overrides chart_skin().
    Appearance is inspired by classic desktop chrome, not an interactive OS
    implementation. Select tokens through ChartConfig.get_widget_skin() and the
    packaged ``aqua`` pack through the default get_skin_pack() mapping.

    >>> from unchartable import AquaSkin
    >>> AquaSkin().chart_skin().colors[0]
    '#237dd4'
    """
    surface: str = '#ececec'
    ink: str = '#252525'
    accent: str = '#2279dc'
    title_height: int = 42

    def chart_skin(self):
        return Skin(background='#ffffff', text='#252525', grid='#e1e6ed', colors=('#237dd4', '#8b65ba', '#399779', '#d57a36'))


NAMED_PALETTES = {
    'benthic': ('#05070d', '#c5cbd6', '#202632', ('#b1b9c7', '#8e99ac', '#768298', '#606d84', '#4f5b72', '#404b60')),
    'skittles': ('#ffffff', '#202033', '#e6e7ef', ('#ff243e', '#2455ff', '#ffdc00', '#00c853', '#ff7900', '#a62dff')),
    'watercolor': ('#fcfbf8', '#46525a', '#e4e8e4', ('#aacdd4', '#dab8cd', '#c3d6b0', '#e7cbaa', '#c9c0e1', '#bfd8e5')),
    'dusk': ('#15172e', '#e5e3f4', '#333354', ('#7d9de3', '#8790d4', '#9183cc', '#aa8bd3', '#ffbf4a', '#ff833d')),
}


def palette_skin(value='skittles'):
    """Build a coordinated widget/chart skin from named or explicit colours.

    Parameters
    ----------
    value : str or mapping, default 'skittles'
        A name from NAMED_PALETTES (benthic, skittles, watercolor, dusk), or a
        mapping with canvas, text, grid and six series colours. Colours use
        six-digit hex notation. Unknown names or invalid colours raise ValueError.

    Returns
    -------
    PaletteSkin
        Use through ChartConfig.get_widget_skin() for consistent chart/figure
        styling. Fonts are selected by FontProvider, independently of colours.

    >>> from unchartable import palette_skin
    >>> palette_skin('dusk').chart_skin().background
    '#15172e'
    """
    if isinstance(value, str):
        if value not in NAMED_PALETTES:
            raise ValueError(f'Unknown palette: {value}')
        palette = Skin(*NAMED_PALETTES[value])
    else:
        if len(value['series']) != 6:
            raise ValueError('Resolved palettes require six series colors')
        palette = Skin(value['canvas'], value['text'], value['grid'], tuple(value['series']))
    return PaletteSkin(surface=palette.background, ink=palette.text,
                       accent=palette.colors[0], palette=palette)
