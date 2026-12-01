"""Compare Pillow against exported SVG rasterised by resvg with no system fonts."""
from io import BytesIO
from pathlib import Path
import resvg_py
from PIL import Image, ImageDraw, ImageFont
from pyiv import get_injector
from unchartable import ChartConfig, PillowChartConfig, ChartService
from unchartable.font_provider import FontProvider
from unchartable.scene import Scene, Rectangle, Text
from render_windows import main as render_windows


def comparison(left, right, output):
    width, height = left.size
    canvas = Image.new('RGB', (width * 2 + 24, height + 64), '#eef1f6')
    canvas.paste(left, (0, 64))
    canvas.paste(right, (width + 24, 64))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(str(FontProvider().path()), 24)
    draw.text((20, 18), 'Pillow / shared glyph outlines', font=font, fill='#202638')
    draw.text((width + 44, 18), 'SVG paths / resvg / no system fonts', font=font, fill='#202638')
    canvas.save(output)


def main():
    render_windows()
    out = Path('build/comparison')
    out.mkdir(parents=True, exist_ok=True)
    svg = Path('build/windows/aqua.svg').read_text()
    png = resvg_py.svg_to_bytes(svg_string=svg, skip_system_fonts=True)
    (out / 'svg-rasterised.png').write_bytes(png)
    comparison(Image.open('build/windows/aqua.png'), Image.open(BytesIO(png)), out / 'renderers.png')
    scene = Scene(760, 280, (
        Rectangle(0, 0, 760, 280, '#ffffff'),
        Text(24, 24, 'Inter: AVATAR / office / Café Ångström', '#202638', 28),
        Text(24, 90, 'Roboto Mono: 0123456789  ffi  ->', '#202638', 26, family='monospace'),
        Text(380, 156, 'Centred: kerning, accents & ligatures', '#202638', 25, 'middle'),
        Text(736, 218, 'Right aligned: 123.45', '#202638', 24, 'end'),
    ))
    svg_renderer = get_injector(ChartConfig).inject(ChartService).renderer
    pillow_renderer = get_injector(PillowChartConfig).inject(ChartService).renderer
    svg = svg_renderer.render(scene).data
    (out / 'typography.svg').write_bytes(svg)
    left = Image.open(BytesIO(pillow_renderer.render(scene).data))
    right = Image.open(BytesIO(resvg_py.svg_to_bytes(svg_string=svg.decode(), skip_system_fonts=True)))
    comparison(left, right, out / 'typography.png')


if __name__ == '__main__':
    main()
