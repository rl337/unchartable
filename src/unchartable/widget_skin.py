"""Presentation policies shared by static widgets and their embedded charts."""
from dataclasses import dataclass
from .scene import Rectangle, Circle, Text, Skin


@dataclass(frozen=True)
class WidgetSkin:
    """Shared presentation policy for charts, widgets and diagrams.

    Parameters
    ----------
    surface, ink, accent : str
        Six-digit hex colours for widget surfaces, text and accent geometry.
    title_height : int, default 44
        Window title-bar height, at least 30 scene units.
    padding : int, default 16
        Nonnegative content inset within widget chrome.
    terminal_background, terminal_text : str
        Six-digit hex colours for TerminalView.

    Extension hooks
    ---------------
    chart_skin() returns the Cartesian/radial Skin; override it to change chart
    colours (surface alone does not change chart background). schematic_style()
    derives diagram colours and line settings. window_chrome() and button() return
    scene geometry. Provide your instance through ChartConfig.get_widget_skin().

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

    def button(self, text, width, height, enabled):
        fill = self.accent if enabled else self.surface
        ink = '#ffffff' if enabled else self.ink
        return (Rectangle(0, 0, width, height, fill, radius=6),
                Text(width/2, (height-14)/2, text, ink, 14, 'middle'))

    def window_chrome(self, title, width, height):
        return (
            Rectangle(0, 0, width, height, self.surface, radius=10),
            Rectangle(1, 1, width-2, self.title_height, '#dce3ef', radius=9),
            Text(18, 13, title, self.ink, 16),
            Circle(width-22, 22, 5, '#8994aa'),
        )


@dataclass(frozen=True)
class PaletteSkin(WidgetSkin):
    """A WidgetSkin carrying an explicit chart palette.

    Parameters and behaviour
    ------------------------
    palette is a Skin returned by chart_skin(). All other fields are inherited
    from WidgetSkin, including surface, ink, accent, padding and terminal colours.
    Supply via ChartConfig.get_widget_skin(). palette_skin(name) coordinates the
    widget tokens automatically for built-in palettes.

    Examples
    --------
    >>> from unchartable import PaletteSkin, Skin
    >>> PaletteSkin(palette=Skin(background='#123456')).chart_skin().background
    '#123456'
    """
    palette: Skin = Skin()

    def chart_skin(self):
        return self.palette


@dataclass(frozen=True)
class AquaSkin(WidgetSkin):
    """A WidgetSkin with silver window chrome and a blue-led chart palette.

    Inherits WidgetSkin constructor parameters and overrides chart_skin() and
    window_chrome(). Appearance is inspired by classic desktop chrome, not an
    interactive OS implementation. Select it through ChartConfig.get_widget_skin().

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

    def window_chrome(self, title, width, height):
        items = [Rectangle(0, 0, width, height, '#8b8b8b', radius=10), Rectangle(1, 1, width-2, height-2, self.surface, radius=9)]
        for y in range(2, self.title_height):
            v = round(244-61*(y-2)/(self.title_height-2))
            items.append(Rectangle(2, y, width-4, 1, f'#{v:02x}{v:02x}{v:02x}'))
        for x, color in ((22, '#dd625c'), (44, '#e6b743'), (66, '#65b65c')):
            items += [Circle(x, 21, 7, '#858585'), Circle(x, 20.5, 6, color), Circle(x-1.5, 18, 2, '#fff3df')]
        items += [Rectangle(1, self.title_height, width-2, 1, '#969696'), Text(width/2, 12, title, self.ink, 16, 'middle')]
        return tuple(items)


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
