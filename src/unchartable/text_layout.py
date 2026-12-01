"""Shared HarfBuzz shaping and cubic glyph outlines in scene coordinates."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen, DecomposingRecordingPen
from fontTools.pens.qu2cuPen import Qu2CuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from .font_provider import FontProvider


@dataclass(frozen=True)
class TextRun:
    width: float
    top: float
    commands: tuple

    def draw(self, pen, x=0, y=0):
        target = TransformPen(pen, (1, 0, 0, 1, x, y - self.top))
        for operation, points in self.commands:
            getattr(target, operation)(*points)


class TextLayout:
    def __init__(self, fonts: FontProvider):
        self.fonts = fonts

    @lru_cache(maxsize=16)
    def _face(self, path):
        data = Path(path).read_bytes()
        font = TTFont(path)
        face = hb.Face(data)
        shaped_font = hb.Font(face)
        hb.ot_font_set_funcs(shaped_font)
        return font, shaped_font, face.upem

    @lru_cache(maxsize=512)
    def shape(self, text, size, family='sans-serif', font_path=None):
        if not text:
            return TextRun(0, 0, ())
        font, shaped_font, upem = self._face(str(font_path or self.fonts.path(family)))
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(shaped_font, buffer)
        glyphs = font.getGlyphSet()
        order = font.getGlyphOrder()
        recording = RecordingPen()
        bounds = BoundsPen(glyphs)
        x = y = 0
        scale = size / upem
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
            if info.codepoint == 0:
                raise ValueError('Text contains a character unsupported by the selected font')
            transform = (scale, 0, 0, -scale,
                         (x + position.x_offset) * scale, -(y + position.y_offset) * scale)
            glyph = glyphs[order[info.codepoint]]
            outline = DecomposingRecordingPen(glyphs)
            glyph.draw(outline)
            outline.replay(TransformPen(Qu2CuPen(recording, max_err=.01, all_cubic=True), transform))
            glyph.draw(TransformPen(bounds, transform))
            x += position.x_advance
            y += position.y_advance
        return TextRun(x * scale, bounds.bounds[1] if bounds.bounds else 0, tuple(recording.value))
