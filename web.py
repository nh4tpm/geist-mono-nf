"""Package static web fonts, sharing the icon and Japanese outlines across styles."""
import argparse
import hashlib
import io
import re
from pathlib import Path
from zipfile import ZipFile

from fontTools import subset
from fontTools.ttLib import TTFont


def groups(font):
    parts = {"latin": set(), "icons": set(), "jp": set()}
    for cp, name in font.getBestCmap().items():
        part = "jp" if name == f"jp{cp:X}" else "icons" if name == f"nf{cp:X}" else "latin"
        parts[part].add(cp)
    return parts


def ranges(points, parts):
    spans = []
    # Bridge small unmapped gaps without claiming a character from another file.
    previous = None
    for cp in sorted(set().union(*parts.values())):
        if cp not in points:
            previous = None
            continue
        if previous is not None and cp - previous <= 256:
            spans[-1][1] = cp
        else:
            spans.append([cp, cp])
        previous = cp
    return ", ".join(f"U+{a:X}-{b:X}" if a != b else f"U+{a:X}" for a, b in spans)


def encode(raw, points):
    font = TTFont(io.BytesIO(raw), recalcTimestamp=False)
    options = subset.Options()
    options.drop_tables.append("meta")
    options.layout_features = ["*"]
    options.glyph_names = True
    cutter = subset.Subsetter(options=options)
    cutter.populate(unicodes=points)
    cutter.subset(font)
    font.flavor = "woff2"
    buf = io.BytesIO()
    font.save(buf)
    return buf.getvalue()


def rule(filename, weight, style, coverage):
    return f"""@font-face {{
  font-family: "Geist Mono NF";
  src: url("./{filename}") format("woff2");
  font-weight: {weight};
  font-style: {style};
  font-display: swap;
  unicode-range: {coverage};
}}
"""


def web_path(path):
    return path.with_name(path.stem + "-web.zip")


def build(path):
    target = web_path(path)
    temp = target.with_suffix(".part")
    with ZipFile(path) as src, ZipFile(temp, "w") as out:
        css = []
        for name in src.namelist():
            raw = src.read(name)
            if not name.endswith(".ttf"):
                out.writestr(name, raw)
                continue
            font = TTFont(io.BytesIO(raw))
            parts = groups(font)
            weight = font["OS/2"].usWeightClass // 100 * 100
            style = "italic" if font["head"].macStyle & 2 else "normal"
            filename = Path(name).stem + ".woff2"
            out.writestr(filename, encode(raw, parts["latin"]))
            css.append(rule(filename, weight, style, ranges(parts["latin"], parts)))
            if name.endswith("-Regular.ttf") or name.endswith("-Bold.ttf"):
                for part in (["icons", "jp"] if weight == 400 else ["jp"]):
                    filename = "icons.woff2" if part == "icons" else f"jp-{weight}.woff2"
                    out.writestr(filename, encode(raw, parts[part]))
                    weights = "100 900" if part == "icons" else "100 599" if weight == 400 else "600 900"
                    for slant in ("normal", "italic"):
                        css.append(rule(filename, weights, slant, ranges(parts[part], parts)))
            print("WOFF2", name, flush=True)
        out.writestr("geist-mono-nf.css", "\n".join(css), compress_type=8)
    verify_web(path, temp)
    temp.replace(target)
    target.with_suffix(".sha256").write_text(hashlib.sha256(target.read_bytes()).hexdigest() + "  " + target.name + "\n")
    print(target)


def verify_web(path, target):
    with ZipFile(path) as src, ZipFile(target) as out:
        css = out.read("geist-mono-nf.css").decode()
        refs = re.findall(r'url\("\./([^"]+)"\)', css)
        if out.testzip() or len(refs) != 24 or len(set(refs)) != 21:
            raise ValueError("Invalid web archive or CSS")
        fonts = {name: TTFont(io.BytesIO(out.read(name))) for name in set(refs)}
        for name in src.namelist():
            if not name.endswith(".ttf"):
                if src.read(name) != out.read(name):
                    raise ValueError(name)
                continue
            base = TTFont(io.BytesIO(src.read(name)))
            weight = base["OS/2"].usWeightClass
            files = {"latin": Path(name).stem + ".woff2", "icons": "icons.woff2",
                     "jp": "jp-400.woff2" if weight < 600 else "jp-700.woff2"}
            parts = groups(base)
            style = "italic" if base["head"].macStyle & 2 else "normal"
            for part, points in parts.items():
                css_weight = {"latin": weight // 100 * 100, "icons": "100 900",
                              "jp": "100 599" if weight < 600 else "600 900"}[part]
                if rule(files[part], css_weight, style, ranges(points, parts)) not in css:
                    raise ValueError((name, part, "CSS"))
                face = fonts[files[part]]
                cmap = face.getBestCmap()
                if face.flavor != "woff2" or cmap.keys() != points or face["hhea"].ascent != base["hhea"].ascent:
                    raise ValueError((name, part))
                if part == "latin" and face["OS/2"].usWeightClass != weight:
                    raise ValueError(name)
                for cp in points:
                    if face["hmtx"][cmap[cp]] != base["hmtx"][base.getBestCmap()[cp]]:
                        raise ValueError((name, hex(cp)))
    print("PASS web", target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("desktop", type=Path, help="Path to the desktop ZIP archive")
    build(parser.parse_args().desktop)
