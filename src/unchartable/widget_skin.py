"""Presentation policies shared by static widgets and their embedded charts."""
from dataclasses import dataclass
from .scene import Rectangle, Circle, Text, Skin


@dataclass(frozen=True)
class WidgetSkin:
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
        return SchematicStyle(foreground=self.ink, background=chart.background, border=chart.grid)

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
class AquaSkin(WidgetSkin):
    """Tiger-era-inspired silver chrome; deliberately not exact OS emulation."""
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
