"""Fit BIZ UDGothic glyphs to the Geist Mono terminal grid."""

from functools import lru_cache
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen

REV = "6ce172f74aa355ea43eb964fa4a91570a4d3064d"


def asset(name, download):
    path = Path(".cache") / name
    if not path.exists():
        url = f"https://raw.githubusercontent.com/google/fonts/{REV}/ofl/bizudgothic/{name}"
        tmp = path.with_suffix(".part")
        download(url, tmp)
        tmp.replace(path)
    return path


@lru_cache(maxsize=2)
def japanese(bold, download):
    style = "Bold" if bold else "Regular"
    src = TTFont(asset(f"BIZUDGothic-{style}.ttf", download))
    shapes = src.getGlyphSet()
    result = {}
    for cp, name in src.getBestCmap().items():
        if not (0x2e80 <= cp <= 0x30ff or 0x3190 <= cp <= 0x9fff or
                0xf900 <= cp <= 0xfaff or 0xff01 <= cp <= 0xff9f or
                0xffe0 <= cp <= 0xffe6 or 0x20000 <= cp <= 0x2fa1f):
            continue
        width = 600 if 0xff61 <= cp <= 0xff9f else 1200
        g = src["glyf"][name]
        if not g.numberOfContours:
            if cp == 0x3000:
                result[cp] = ("jp3000", TTGlyphPen(None).glyph(), (1200, 0))
            continue
        # Preserve punctuation placement relative to the original em box.
        scale = min(1100 / 2048, width / (g.xMax-g.xMin), 1300 / (g.yMax-g.yMin))
        dx = (width - scale * src["hmtx"][name][0]) / 2
        dx = max(-scale*g.xMin, min(dx, width-scale*g.xMax))
        dy = max(-295-scale*g.yMin, min(355-778*scale, 1005-scale*g.yMax))
        if cp in (0x3099, 0x309a):
            width = 0
            dx -= 1200
        recording = DecomposingRecordingPen(shapes)
        shapes[name].draw(recording)
        pen = TTGlyphPen(None)
        recording.replay(TransformPen(pen, (scale, 0, 0, scale, dx, dy)))
        glyph = pen.glyph()
        glyph.recalcBounds(None)
        result[cp] = (f"jp{cp:X}", glyph, (width, glyph.xMin))
    return result


def combined(font, icons, download):
    lookup = japanese(font["OS/2"].usWeightClass >= 600, download)
    original = font.getBestCmap()
    return icons | {c: item for c, item in lookup.items() if c not in original and c not in icons}
