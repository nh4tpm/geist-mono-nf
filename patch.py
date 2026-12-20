"""Build and verify Geist Mono NF desktop and web releases."""

import argparse
import hashlib
import io
import json
import re
import subprocess
from pathlib import Path
from zipfile import ZipFile

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen

from japanese import asset, combined
from web import build as build_web

# Shared baseline across weights. The tallest Vietnamese capitals reach 1088.
ASCENT = 1160


def download(url, path):
    subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", path, url], check=True)


def source(repo, pattern, tag):
    cache = Path(".cache")
    cache.mkdir(exist_ok=True)
    if not tag:
        meta = cache / (repo.split("/")[-1] + ".json")
        download(f"https://api.github.com/repos/{repo}/releases/latest", meta)
        tag = json.loads(meta.read_bytes())["tag_name"]
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise ValueError(tag)
    path = cache / (repo.split("/")[-1] + "-" + tag + ".zip")
    if not path.exists():
        tmp = path.with_suffix(".part")
        download(f"https://github.com/{repo}/releases/download/{tag}/" + pattern.format(tag), tmp)
        with ZipFile(tmp) as archive:
            if archive.testzip():
                raise ValueError("Corrupt download")
        tmp.replace(path)
    return tag, ZipFile(path)


def icons(font, donor):
    cell = font["hmtx"][font.getBestCmap()[65]][0]
    top, bottom = font["hhea"].ascent, font["hhea"].descent
    shapes = donor.getGlyphSet()
    result = {}
    original = font.getBestCmap()
    for cp, name in donor.getBestCmap().items():
        if cp in original or cp < 0x20:
            continue
        glyph = donor["glyf"][name]
        if not glyph.numberOfContours:
            continue
        # Kitty can use the space after a private-use icon. Keep separators
        # and standard Unicode symbols on the original single-cell grid.
        private = 0xE000 <= cp <= 0xF8FF or 0xF0000 <= cp <= 0x10FFFD
        wide = private and not 0xE0B0 <= cp <= 0xE0D7
        width = cell * 3 // 2 if wide else cell
        glyph.recalcBounds(donor["glyf"])
        w = glyph.xMax - glyph.xMin
        h = glyph.yMax - glyph.yMin
        sx = sy = min(width / max(w, donor["hmtx"][name][0]), (top-bottom) / max(h, 1))
        # Powerline separators must reach both edges of the terminal row.
        separator = 0xE0B0 <= cp <= 0xE0BF
        if separator:
            sx, sy = width / w, (ASCENT-bottom) / h
        dx = (width - sx * (glyph.xMax + glyph.xMin)) / 2
        dy = ((ASCENT if separator else top) + bottom - sy * (glyph.yMax + glyph.yMin)) / 2
        pen = TTGlyphPen(None)
        shapes[name].draw(TransformPen(pen, (sx, 0, 0, sy, dx, dy)))
        shape = pen.glyph()
        shape.recalcBounds(None)
        result[cp] = (f"nf{cp:X}", shape, (width, shape.xMin))
    return result


def patch(font, extra, version):
    font["hhea"].ascent = ASCENT
    font["OS/2"].sTypoAscender = ASCENT
    font["OS/2"].usWinAscent = max(ASCENT, font["OS/2"].usWinAscent)
    cmap = dict(font.getBestCmap())
    for cp, (name, shape, metrics) in extra.items():
        if cp in cmap or name in font["glyf"]:
            raise ValueError(hex(cp))
        font["glyf"][name] = shape
        font["hmtx"][name] = metrics
        cmap[cp] = name
    for table in font["cmap"].tables:
        if table.isUnicode() and table.format == 4:
            table.cmap = {c: g for c, g in cmap.items() if c < 65535}
    for platform, encoding in [(0, 4), (3, 10)]:
        table = CmapSubtable.newSubtable(12)
        table.platformID, table.platEncID, table.language = platform, encoding, 0
        table.cmap = cmap
        font["cmap"].tables.append(table)
    for record in font["name"].names:
        if record.nameID in (1, 3, 4, 6, 16, 21):
            value = record.toUnicode().replace("Geist Mono", "Geist Mono NF").replace("GeistMono", "GeistMonoNF")
            if record.nameID == 3:
                value += "-" + version
            record.string = value.encode(record.getEncoding())
    buf = io.BytesIO()
    font.save(buf)
    return buf.getvalue()


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def verify(raw, data, extra):
    base = TTFont(io.BytesIO(raw))
    out = TTFont(io.BytesIO(data), checkChecksums=2)
    cmap = out.getBestCmap()
    check(out["name"].getBestFamilyName() == "Geist Mono NF", "font family")
    check(len(cmap) == len(base.getBestCmap()) + len(extra), "coverage")
    check(base.getBestCmap().items() <= cmap.items(), "original cmap")
    check(out.getGlyphOrder()[:len(base.getGlyphOrder())] == base.getGlyphOrder(), "glyph IDs")
    for name in base.getGlyphOrder():
        check(base["hmtx"][name] == out["hmtx"][name], name)
        check(base["glyf"][name].compile(base["glyf"]) == out["glyf"][name].compile(out["glyf"]), name)
    for tag in ("GSUB", "GPOS", "GDEF", "prep", "fpgm", "cvt "):
        if tag in base:
            check(base.getTableData(tag) == out.getTableData(tag), tag)
    check(out["hhea"].ascent == out["OS/2"].sTypoAscender == ASCENT, "baseline")
    check(out["OS/2"].usWinAscent >= ASCENT, "Windows ascent")
    for cp in range(0x1EA0, 0x1EFA, 2):
        check(ASCENT - out["glyf"][cmap[cp]].yMax >= 70, chr(cp))
    for cp in (0xe0b0, 0xe0b2):
        divider = out["glyf"][cmap[cp]]
        check(divider.yMax == ASCENT and divider.yMin == out["hhea"].descent, "Powerline")
    for tag, attrs in [("hhea", "descent lineGap"), ("OS/2", "usWeightClass fsSelection sTypoDescender usWinDescent"), ("post", "isFixedPitch italicAngle")]:
        for attr in attrs.split():
            check(getattr(base[tag], attr) == getattr(out[tag], attr), attr)
    for cp in (0xF120, 0xF07B, 0xF09B, 0xF013):
        icon = out["glyf"][cmap[cp]]
        check(icon.xMax - icon.xMin >= 800 and icon.yMax - icon.yMin >= 650,
              f"Undersized icon U+{cp:04X}")
    for cp in [0xe0b0, 0xf120, 0xf0001, *map(ord, "Tiếng Việt Ắệđ")]:
        check(cp in cmap, hex(cp))
    for c in "　日本語漢字あいうがアイウ。、Ａ１ｱｲｳ":
        width = 600 if 0xff61 <= ord(c) <= 0xff9f else 1200
        check(out["hmtx"][cmap[ord(c)]][0] == width, c)
    for cp, (name, _, metrics) in extra.items():
        check(cmap.get(cp) == name and out["hmtx"][name] == metrics, hex(cp))
        g = out["glyf"][name]
        if name.startswith("nf"):
            pua = 0xE000 <= cp <= 0xF8FF or 0xF0000 <= cp <= 0x10FFFD
            expected = 900 if pua and not 0xE0B0 <= cp <= 0xE0D7 else 600
            check(metrics[0] == expected, f"Icon advance U+{cp:04X}")
        if cp == 0x3000:
            check(g.numberOfContours == 0, "ideographic space")
            continue
        left = -1200 if cp in (0x3099, 0x309a) else 0
        check(g.numberOfContours > 0 and left <= g.xMin < g.xMax <= metrics[0] and out["hhea"].descent <= g.yMin < g.yMax <= out["hhea"].ascent, hex(cp))
    return out["name"].getDebugName(6)


def source_face(archive, entry):
    raw = archive.read(entry)
    static = TTFont(io.BytesIO(raw))
    weight = static["OS/2"].usWeightClass
    if weight == 900:
        return raw

    italic = entry.endswith("Italic.ttf")
    suffix = "-Italic" if italic else ""
    variable = entry.rsplit("/ttf/", 1)[0] + f"/variable/GeistMono{suffix}[wght].ttf"
    face = TTFont(io.BytesIO(archive.read(variable)), recalcTimestamp=False)
    target = min(weight + 50, 900)
    instantiateVariableFont(face, {"wght": target}, inplace=True)
    check("fvar" not in face and face["OS/2"].usWeightClass == target, entry)
    check(face.getBestCmap().keys() == static.getBestCmap().keys(), entry)
    face["OS/2"].fsSelection = static["OS/2"].fsSelection
    face["head"].macStyle = static["head"].macStyle
    for cp, glyph in face.getBestCmap().items():
        original = static.getBestCmap()[cp]
        check(face["hmtx"][glyph][0] == static["hmtx"][original][0], hex(cp))
    face["name"] = static["name"]
    if "STAT" in face:
        del face["STAT"]
    buf = io.BytesIO()
    face.save(buf)
    return buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geist", metavar="TAG", help="Geist release tag (default: latest stable)")
    parser.add_argument("--nerd", metavar="TAG", help="Nerd Fonts release tag (default: latest stable)")
    args = parser.parse_args()
    gv, geist = source("vercel/geist-font", "geist-font-{}.zip", args.geist)
    nv, nerd = source("ryanoasis/nerd-fonts", "NerdFontsSymbolsOnly.zip", args.nerd)
    donor = TTFont(io.BytesIO(nerd.read("SymbolsNerdFontMono-Regular.ttf")))
    version = gv + "-nf-" + nv
    path = Path("dist") / ("GeistMonoNF-" + version + ".zip")
    path.parent.mkdir(exist_ok=True)
    names = set()
    symbols = None
    with ZipFile(path.with_suffix(".part"), "w", compression=8) as release:
        release.write(asset("OFL.txt", download), "BIZUDGothic-OFL.txt")
        release.writestr("OFL.txt", geist.read(next(n for n in geist.namelist() if n.endswith("/OFL.txt"))))
        release.writestr("NerdFonts-LICENSE", nerd.read("LICENSE"))
        for entry in sorted(geist.namelist()):
            if "/GeistMono/ttf/" not in entry or not entry.endswith(".ttf"):
                continue
            raw = source_face(geist, entry)
            font = TTFont(io.BytesIO(raw), recalcTimestamp=False)
            if symbols is None:
                symbols = icons(font, donor)
                check(len(symbols) > 10000, "missing icons")
            extra = combined(font, symbols, download)
            data = patch(font, extra, version)
            name = verify(raw, data, extra)
            check(name not in names and "NF" in name, name)
            names.add(name)
            release.writestr(name + ".ttf", data)
            print("PASS", name, len(extra), flush=True)
        check(len(names) == 18, "expected 18 styles")
    path.with_suffix(".part").replace(path)
    path.with_suffix(".sha256").write_text(hashlib.sha256(path.read_bytes()).hexdigest() + "  " + path.name + "\n")
    print(path)
    build_web(path)


if __name__ == "__main__":
    main()
