"""Fill the page templates with the shared pieces: the icon sprite, the mark, the figures, the hub."""

import math
import re
import subprocess
import sys
import tomllib
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[1] / "datasemver-web"  # el worktree de gh-pages, junto a este
REPO = HERE.parents[1] / "datasemver"


def released():
    """La última versión publicada y sus versiones de Python, leídas de su tag.

    La web describe lo que se instala con pip, no lo que hay en main: tras publicar una
    versión basta con volver a construir para que la página la diga.
    """
    git = ["git", "-C", str(REPO)]
    subprocess.run([*git, "fetch", "-q", "--tags"], check=False)
    tags = subprocess.run(
        [*git, "tag", "--list", "v*", "--sort=-v:refname"], capture_output=True, text=True, check=True
    ).stdout.split()
    tag = next(t for t in tags if re.fullmatch(r"v\d+\.\d+\.\d+", t))
    pyproject = subprocess.run(
        [*git, "show", f"{tag}:pyproject.toml"], capture_output=True, text=True, check=True
    ).stdout
    minors = sorted(
        int(c.rsplit(".", 1)[1])
        for c in tomllib.loads(pyproject)["project"]["classifiers"]
        if re.fullmatch(r"Programming Language :: Python :: 3\.\d+", c)
    )
    return tag[1:], (f"3.{minors[0]}", f"3.{minors[-1]}")

SPRITE = """<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">
  <symbol id="i-arrow" viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/></symbol>
  <symbol id="i-to" viewBox="0 0 16 16"><path d="M2.5 8h11M9.5 4l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></symbol>
  <symbol id="i-copy" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M15 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h3"/></g></symbol>
  <symbol id="i-check" viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></symbol>
  <symbol id="i-chev" viewBox="0 0 24 24"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></symbol>
  <symbol id="i-menu" viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round"/></symbol>
  <symbol id="i-close" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round"/></symbol>
  <symbol id="i-lock" viewBox="0 0 16 16"><g fill="none" stroke="currentColor" stroke-width="1.4"><rect x="3" y="7" width="10" height="7" rx="1.5"/><path d="M5.5 7V5a2.5 2.5 0 0 1 5 0v2"/></g></symbol>
  <symbol id="i-pause" viewBox="0 0 24 24"><rect x="6" y="4" width="4" height="16" rx="1" fill="currentColor"/><rect x="14" y="4" width="4" height="16" rx="1" fill="currentColor"/></symbol>
  <symbol id="i-play" viewBox="0 0 24 24"><path d="M7 4.5v15l12-7.5z" fill="currentColor"/></symbol>
  <symbol id="i-gh" viewBox="0 0 16 16"><path fill="currentColor" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8z"/></symbol>
</svg>"""

# A ring: every version, and the one step this comparison takes around it.
MARK = """<svg viewBox="0 0 32 32" aria-hidden="true" focusable="false"><circle cx="16" cy="16" r="11.5" fill="none" stroke="currentColor" stroke-width="3" opacity="0.28"/><path d="M16 4.5a11.5 11.5 0 0 1 9.96 17.25" fill="none" style="stroke: var(--accent)" stroke-width="3" stroke-linecap="round"/><circle cx="16" cy="16" r="3" fill="currentColor"/></svg>"""

STRINGS = {
    "en": {
        "shape": {"T": "Two distributions with the same mean: version one a narrow spike with a standard deviation of 0.998, version two spread wide with 39.96.",
                  "OLD": "v1", "NEW": "v2", "MEAN": "mean, unchanged"},
        "balance": {"T": "The share of the label ok goes from 50.3 per cent to 99.0 per cent, and ko from 49.7 to 1.0, with both labels still present.",
                    "OLD": "v1", "NEW": "v2"},
        "time": {"T": "Version one covers a thousand days from January 2021, version two the same thousand days from January 2027.",
                 "OLD": "v1", "NEW": "v2"},
        "rows": {"T": "Three hundred rows matched by id, one hundred of them rewritten.",
                 "CAP": "300 rows matched by id · 100 rewritten"},
        "hub": ["CLI", "Python", "Dashboard", "Action", "DVC", "SQL", "Binary"],
        "core": ("one report", "same function"),
    },
    "es": {
        "shape": {"T": "Dos distribuciones con la misma media: la versión uno, un pico estrecho con desviación típica 0,998; la dos, extendida con 39,96.",
                  "OLD": "v1", "NEW": "v2", "MEAN": "la media, igual"},
        "balance": {"T": "La proporción de la etiqueta ok pasa del 50,3 al 99,0 por ciento, y ko del 49,7 al 1,0, con las dos etiquetas aún presentes.",
                    "OLD": "v1", "NEW": "v2"},
        "time": {"T": "La versión uno cubre mil días desde enero de 2021; la dos, los mismos mil días desde enero de 2027.",
                 "OLD": "v1", "NEW": "v2"},
        "rows": {"T": "Trescientas filas emparejadas por id, cien de ellas reescritas.",
                 "CAP": "300 filas emparejadas por id · 100 reescritas"},
        "hub": ["CLI", "Python", "Dashboard", "Action", "DVC", "SQL", "Binario"],
        "core": ("un informe", "la misma función"),
    },
}

KEYS = ["cli", "python", "dashboard", "action", "dvc", "sql", "binary"]


def hub(labels, core):
    cx = cy = 260
    radius, core_r = 196, 74
    parts = [
        '<svg viewBox="0 0 520 520" aria-hidden="true">',
        '<defs><radialGradient id="core-fill"><stop offset="0" style="stop-color: var(--accent)" stop-opacity="0.22"/>'
        '<stop offset="1" style="stop-color: var(--surface)"/></radialGradient></defs>',
        f'<circle class="orbit" cx="{cx}" cy="{cy}" r="{radius}"/>',
    ]
    for i, (key, label) in enumerate(zip(KEYS, labels)):
        a = math.radians(-90 + i * 360 / 7)
        x, y = cx + radius * math.cos(a), cy + radius * math.sin(a)
        w, h = 30 + 8.6 * len(label), 40
        dx, dy = cx - x, cy - y
        d = math.hypot(dx, dy)
        ux, uy = dx / d, dy / d
        tx = (w / 2) / abs(ux) if abs(ux) > 1e-6 else 1e9
        ty = (h / 2) / abs(uy) if abs(uy) > 1e-6 else 1e9
        t = min(tx, ty) + 6
        x1, y1 = x + ux * t, y + uy * t
        x2, y2 = cx - ux * (core_r + 6), cy - uy * (core_r + 6)
        line = f'x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"'
        parts.append(
            f'<g data-way="{key}"><line class="spoke" {line}/><line class="spark" style="--i: {i}" {line}/>'
            f'<g class="hub__node"><rect x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h}" rx="6"/>'
            f'<text x="{x:.1f}" y="{y:.1f}">{label}</text></g></g>'
        )
    parts.append(
        f'<g class="hub__core"><circle cx="{cx}" cy="{cy}" r="{core_r}"/>'
        f'<text x="{cx}" y="{cy - 8}">{core[0]}</text><text class="sub" x="{cx}" y="{cy + 16}">{core[1]}</text></g>'
    )
    parts.append("</svg>")
    return "\n        ".join(parts)


def build(lang, template, target):
    page = template.read_text(encoding="utf-8")
    strings = STRINGS[lang]
    page = page.replace("@@sprite@@", SPRITE).replace("@@mark@@", MARK)
    for fig in ("shape", "balance", "time", "rows"):
        svg = (HERE / "figs" / f"{fig}.svg").read_text(encoding="utf-8")
        for key, value in strings[fig].items():
            svg = svg.replace("{" + key + "}", value)
        page = page.replace(f"@@{fig}@@", svg)
    page = page.replace("@@hub@@", hub(strings["hub"], strings["core"]))
    version, (oldest, newest) = RELEASED
    joiner = {"en": "to", "es": "a"}[lang]
    page = page.replace("@@version@@", version).replace("@@python@@", f"{oldest} {joiner} {newest}")
    page = page.replace("@@copyright@@", COPYRIGHT)
    assert "@@" not in page, [l for l in page.splitlines() if "@@" in l]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8")
    print(target, len(page))


FIRST_YEAR = 2026
THIS_YEAR = date.today().year
COPYRIGHT = f"{FIRST_YEAR}–{THIS_YEAR}" if THIS_YEAR > FIRST_YEAR else str(FIRST_YEAR)

BASE = "https://izanvil.github.io/datasemver/"
PAGES = {"en": BASE, "es": BASE + "es/"}


def not_found():
    """La página que GitHub Pages sirve en cualquier dirección que no existe bajo la web."""
    page = (HERE / "404.tpl.html").read_text(encoding="utf-8").replace("@@mark@@", MARK)
    page = page.replace("@@copyright@@", COPYRIGHT)
    assert "@@" not in page
    (SITE / "404.html").write_text(page, encoding="utf-8")
    print(SITE / "404.html", len(page))


def sitemap():
    """Las dos portadas, cada una con su traducción enlazada. La demo lleva noindex y no va."""
    alternates = "".join(
        f'\n    <xhtml:link rel="alternate" hreflang="{lang}" href="{url}"/>'
        for lang, url in (*PAGES.items(), ("x-default", BASE))
    )
    entries = "".join(f"\n  <url>\n    <loc>{url}</loc>{alternates}\n  </url>" for url in PAGES.values())
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">'
        f"{entries}\n</urlset>\n"
    )
    (SITE / "sitemap.xml").write_text(xml, encoding="utf-8")
    print(SITE / "sitemap.xml", len(xml))


if __name__ == "__main__":
    RELEASED = released()
    print("versión publicada:", RELEASED)
    langs = sys.argv[1:] or ["en", "es"]
    if "en" in langs:
        build("en", HERE / "en.tpl.html", SITE / "index.html")
    if "es" in langs and (HERE / "es.tpl.html").exists():
        build("es", HERE / "es.tpl.html", SITE / "es" / "index.html")
    not_found()
    sitemap()
