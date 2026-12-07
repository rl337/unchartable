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
    """Shaped outlines and metrics in scene units, relative to a baseline.

    ink_bounds is (left,top,right,bottom), with positive Y down, or None for no
    visible ink. width/advance_width includes whitespace. ascent/descent are
    positive font metrics; line_height includes line_gap. draw() places ink top.

    >>> from unchartable import TextLayout, FontProvider
    >>> TextLayout(FontProvider()).shape(' ', 20).ink_bounds is None
    True
    """
    width: float
    top: float
    commands: tuple
    ink_bounds: tuple | None = None
    ascent: float = 0
    descent: float = 0
    line_gap: float = 0

    @property
    def advance_width(self):
        return self.width

    @property
    def line_height(self):
        return self.ascent + self.descent + self.line_gap

    def draw(self, pen, x=0, y=0):
        target = TransformPen(pen, (1, 0, 0, 1, x, y - self.top))
        for operation, points in self.commands:
            getattr(target, operation)(*points)


class TextLayout:
    """Shared single-line HarfBuzz shaping and measured vector outlines.

    Supply a FontProvider; shape() accepts family, weight and style. Empty text
    has zero advance and no ink but retains font line metrics. Newlines fail;
    a caller places separate line baselines using line_height or explicit leading.

    >>> from unchartable import TextLayout, FontProvider
    >>> TextLayout(FontProvider()).shape('Hello', 20).advance_width > 0
    True
    """
    def __init__(self, fonts: FontProvider):
        from collections import OrderedDict
        self.selections = OrderedDict()
        self.fonts = fonts
        self._shape_cached = lru_cache(maxsize=512)(self._shape)

    @staticmethod
    def file_identity(path):
        resolved = Path(path).resolve()
        stat = resolved.stat()
        return (str(resolved), stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino)

    def clear_cache(self):
        """Discard shaped runs and shared face data, including replaced font files."""
        self._shape_cached.cache_clear()
        self._cached_face.cache_clear()

    def cache_info(self):
        """Return bounded shape/face cache counters; shared faces hold at most 16."""
        return {'shapes': self._shape_cached.cache_info()._asdict(),
                'faces': self._cached_face.cache_info()._asdict()}

    def shape(self, text, size, family='sans-serif', font_path=None, weight=400, style='normal'):
        """Shape with file-identity invalidation and a bounded per-service cache.

        Font path, size, mtime/ctime/inode, weight/style, text and fallback
        identities participate in keys. Explicit clear_cache() handles external
        provider changes; no host-font search or unbounded frame cache occurs.
        """
        selection=(family,weight,style,font_path)
        self.selections[selection]=None;self.selections.move_to_end(selection)
        while len(self.selections)>512: self.selections.popitem(last=False)
        path = font_path or self.fonts.resolve(family,weight,style)
        paths = (path,) if font_path else (path,*self.fonts.fallback_paths(family))
        identity = tuple(self.file_identity(p) for p in paths)
        return self._shape_cached(text,size,family,font_path,weight,style,identity)

    @staticmethod
    def _face(path, weight=400):
        return TextLayout._cached_face(TextLayout.file_identity(path),weight)

    @staticmethod
    @lru_cache(maxsize=16)
    def _cached_face(identity, weight=400):
        path = identity[0]
        data = Path(path).read_bytes()
        font = TTFont(path)
        if 'fvar' in font and any(a.axisTag == 'wght' for a in font['fvar'].axes):
            from fontTools.varLib.instancer import instantiateVariableFont
            from io import BytesIO
            axis = next(a for a in font['fvar'].axes if a.axisTag == 'wght')
            if not axis.minValue <= weight <= axis.maxValue:
                raise ValueError(f'Font does not provide requested weight {weight}')
            font = instantiateVariableFont(font, {'wght': weight}, inplace=False)
            stream = BytesIO(); font.save(stream); data = stream.getvalue()
        elif weight != 400 and font['OS/2'].usWeightClass != weight:
            raise ValueError(f'Font does not provide requested weight {weight}')
        face = hb.Face(data)
        shaped_font = hb.Font(face)
        hb.ot_font_set_funcs(shaped_font)
        return font, shaped_font, face.upem

    def _shape(self, text, size, family='sans-serif', font_path=None, weight=400, style='normal', identity=()):
        """Shape one line; ink bounds use baseline origin, positive Y downward.

        Empty/space-only text has no ink (None); spaces retain advance width.
        ascent/descent are positive font distances; line_height includes line gap.
        Newlines are rejected: callers split lines and place baselines explicitly.
        draw() retains the historical ink-top positioning contract.
        """
        from .chart_model import finite_number
        finite_number(size)
        if type(weight) is not int or not 100 <= weight <= 900 or style not in ('normal','italic'):
            raise ValueError('Font weight must be 100–900; style normal or italic')
        if size <= 0 or not isinstance(text, str) or '\n' in text or '\r' in text:
            raise ValueError('Shape requires a single line and positive font size')
        path = font_path or self.fonts.resolve(family, weight, style)
        font, shaped_font, upem = self._face(str(path), weight)
        # Some upstream static Noto faces omit the legacy macStyle bit.
        # Their authored post-table angle still identifies a real italic face.
        italic=bool(font['head'].macStyle & 2 or font['OS/2'].fsSelection & 1 or font['post'].italicAngle)
        if italic != (style == 'italic'):
            raise ValueError('Selected font does not provide requested style')
        metrics = (font['hhea'].ascent*size/upem, -font['hhea'].descent*size/upem, font['hhea'].lineGap*size/upem)
        if not text:
            return TextRun(0, 0, (), None, *metrics)
        if font_path is None and any(ord(char) not in font.getBestCmap() for char in text):
            paths = (path, *self.fonts.fallback_paths(family))
            primary=str(path)
            # Fallback symbols use their real regular face, never synthetic bold/italic.
            faces = [(str(p), self._face(str(p), weight if i==0 else 400)[0].getBestCmap()) for i,p in enumerate(paths)]
            runs = []
            for char in text:
                path = next((path for path, cmap in faces if ord(char) in cmap), None)
                if path is None:
                    raise ValueError(f'Text contains an unsupported character: U+{ord(char):04X}')
                if runs and runs[-1][0] == path:
                    runs[-1] = (path, runs[-1][1]+char)
                else:
                    runs.append((path, char))
            recording = RecordingPen(); x = 0; top = 0
            for path, value in runs:
                run = self.shape(value, size, family, font_path=path,
                                 weight=weight if path==primary else 400,
                                 style=style if path==primary else 'normal')
                # Preserve a common baseline across fonts rather than aligning tops.
                run.draw(recording, x, run.top)
                top = min(top, run.top)
                metrics = tuple(max(a,b) for a,b in zip(metrics,(run.ascent,run.descent,run.line_gap)))
                x += run.width
            bounds = BoundsPen(None)
            recording.replay(bounds)
            return TextRun(x, bounds.bounds[1] if bounds.bounds else 0, tuple(recording.value), bounds.bounds, *metrics)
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
        return TextRun(x * scale, bounds.bounds[1] if bounds.bounds else 0, tuple(recording.value), bounds.bounds, *metrics)
