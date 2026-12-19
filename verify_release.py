"""Verify a desktop release and its matching web archive."""

import argparse
import io
from pathlib import Path
from zipfile import ZipFile

from web import verify_web, web_path
from japanese import combined
from patch import TTFont, check, download, icons, source, source_face, verify


def verify_release(path):
    gv, nv = path.stem.removeprefix("GeistMonoNF-").split("-nf-")
    _, geist = source("vercel/geist-font", "geist-font-{}.zip", gv)
    _, nerd = source("ryanoasis/nerd-fonts", "NerdFontsSymbolsOnly.zip", nv)
    donor = TTFont(io.BytesIO(nerd.read("SymbolsNerdFontMono-Regular.ttf")))
    extra = None
    with ZipFile(path) as archive:
        check(archive.testzip() is None, "ZIP CRC")
        check("BIZUDGothic-OFL.txt" in archive.namelist(), "Japanese license")
        files = [n for n in archive.namelist() if n.endswith(".ttf")]
        check(len(files) == 18, "styles")
        for name in files:
            original = name.replace("NF", "")
            raw = source_face(geist, next(n for n in geist.namelist() if n.endswith("/GeistMono/ttf/" + original)))
            if extra is None:
                extra = icons(TTFont(io.BytesIO(raw)), donor)
            expected = combined(TTFont(io.BytesIO(raw)), extra, download)
            check(verify(raw, archive.read(name), expected) + ".ttf" == name, name)
            print("PASS", name)

    verify_web(path, web_path(path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("desktop", type=Path, help="Path to the desktop ZIP archive")
    verify_release(parser.parse_args().desktop)
