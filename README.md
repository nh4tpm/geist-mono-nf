# Geist Mono NF

A patched Geist Mono family for terminals, editors, and the web. All 18 styles include Vietnamese, Japanese, and Nerd Fonts icons.

**[⬇️ Releases](https://github.com/nh4tpm/geist-mono-nf/releases/latest)** · [Desktop](#desktop) · [Web](#web) · [Build](#build) · [Verify](#verify)

## 📦 Install

Choose an archive from Releases or build both locally.

| Archive | Contents |
| --- | --- |
| `GeistMonoNF-<version>.zip` | 9 weights in upright and italic TTF |
| `GeistMonoNF-<version>-web.zip` | WOFF2 files and a ready-to-use stylesheet |

### Desktop

Extract the desktop ZIP, install the TTF files, and select **Geist Mono NF** in your terminal or editor. On macOS, use Font Book to replace any older copies.

To check alignment, paste this line into your terminal. Each section should span six cells.

```text
|ABCDEF|Tiếng!|日本語|ｱｲｳｴｵｶ|ẮẴẤẪẾỄ|
```

### Web

Extract the web ZIP into `/fonts/geist-mono-nf/` under your site's public directory. Keep the stylesheet and WOFF2 files together.

```html
<link rel="stylesheet" href="/fonts/geist-mono-nf/geist-mono-nf.css">
<style>
  pre, code, kbd {
    font-family: "Geist Mono NF", monospace;
  }
</style>
```

Use standard CSS weights from 100 to 900. The stylesheet uses `unicode-range` so browsers can load Japanese and icon files only when needed.

<a id="build"></a>

## 🛠️ Build

Requires Python 3.10+, `venv`, and `curl`. Run from the repository root.

```sh
./build.sh
```

The script checks GitHub for the latest stable Geist and Nerd Fonts releases, caches downloads in `.cache/`, and writes both ZIPs and their SHA-256 checksums to `dist/`.

To pin versions, pass either or both tags.

```sh
./build.sh --geist v1.10.0 --nerd v3.5.1
```

[GitHub Actions](.github/workflows/release.yml) runs every Monday at 03:17 UTC or on demand. It verifies both archives before publishing a release for a new version pair.

### Verify

The verifier finds the matching web ZIP beside the desktop ZIP. Replace the example filename with your build.

```sh
(cd dist && shasum -a 256 -c *.sha256)
.venv/bin/python verify_release.py dist/GeistMonoNF-v1.10.0-nf-v3.5.1.zip
```

Checks cover glyph outlines, character widths, Vietnamese accent clearance, Powerline separators, and WOFF2 coverage against the desktop fonts.

## 🔤 Font details

- **Weight** — Geist outlines use the original weight plus 50, capped at 900. Regular uses 450 and Bold uses 750. CSS still selects them at 400 and 700.
- **Vietnamese** — Extra space above uppercase accents makes lines about 12% taller than upstream Geist Mono.
- **Japanese** — Half-width kana occupy one cell. Full-width kana and kanji occupy two. Japanese glyphs stay upright and switch to Bold at SemiBold. Coverage targets horizontal text and excludes some rare kanji.
- **Icons** — Most private-use icons have a 1.5-cell advance. Leave a space after an icon in terminal prompts so Kitty can show it at full size. Adjacent text can cause the terminal to scale it down. Powerline separators and standard Unicode symbols keep a one-cell advance. Original Geist characters take priority when code points overlap.

## 📄 Sources and licenses

[Geist Mono](https://github.com/vercel/geist-font) · [Nerd Fonts Symbols Only](https://github.com/ryanoasis/nerd-fonts) · [BIZ UDGothic at the pinned revision](https://github.com/google/fonts/tree/6ce172f74aa355ea43eb964fa4a91570a4d3064d/ofl/bizudgothic)

Both archives include the upstream license files. Keep them with the fonts when redistributing.
