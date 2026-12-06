#!/usr/bin/env python3
"""Draws the tiles in ../assets and writes ../README.md for the Himanshu10299 GitHub profile.

GitHub shows README images through <img>, and an SVG loaded that way cannot use
web fonts or fetch files. So every word is turned into vector outlines with
fontTools, and the product screenshots (in _build/shots, captured from the live
sites) are embedded as JPEG data. The tiles look the same everywhere.

    pip install fonttools pillow
    PROFILE_EMAIL=you@example.com python _build/build.py   # every tile and the README
    python _build/build.py activity                         # only the activity tile (the daily refresh)

PROFILE_EMAIL is the address the Email me tile opens. Without it the README is not rewritten.
Fonts (OFL, from google/fonts) download once into _build/fonts.
"""

import base64
import datetime as dt
import html
import io
import os
import pathlib
import re
import sys
import urllib.request

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT / "assets"
FONT_DIR = HERE / "fonts"
SHOTS = HERE / "shots"
USER = "Himanshu10299"

GF = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FONTS = {
    "Manrope.ttf": GF + "manrope/Manrope%5Bwght%5D.ttf",
    "GeistMono.ttf": GF + "geistmono/GeistMono%5Bwght%5D.ttf",
}

# ── Palette ─────────────────────────────────────────────────────────────────
TILE, EDGE, INK, MUT = "#151618", "#26282c", "#ededee", "#9a9ca3"
ACC, ACC_INK = "#3ecf8e", "#06231a"
HEAT = [EDGE, "#174d36", "#1f7a53", "#2ca570", ACC]

# ── Facts (plain and true; edit these, then rebuild) ────────────────────────
NAME = "Himanshu Tomar"
ROLE = "Full-stack and AI developer"
INTRO = "I build SaaS products end to end, from the database schema to the deploy, with AI agents where they save real time."
CONTACT_NOTE = "For SaaS builds, AI agents and automation work."
PROPOST = dict(
    name="ProPost", url="https://propost.horizonfoundary.com",
    line="A social media scheduler priced by the post, not the channel.",
    desc="Upload once and publish to Facebook, Instagram, YouTube, TikTok, LinkedIn, Threads and X. AI writes the captions in English, Hindi or Hinglish.",
    stack="FastAPI, PostgreSQL, React, Playwright, Docker",
)
OUTREACHX = dict(
    name="OutreachX",
    line="A cold email engine built to land in the inbox.",
    desc="Finds YouTube creators, checks their public email, and sends one personal pitch and one follow-up, rotating across your own domain mailboxes.",
    warm="New mailboxes send nothing cold for 14 days, then 5 a day rising to 15, never above 20.",
)
WORK = [
    dict(name="ManageX", desc="Runs many Claude Code sessions from one place, with a live 3D view of who is busy.", url=None),
    dict(name="Automatrix", desc="Plain-English workflows on a schedule, with Claude driving the mouse and keyboard.", url=None),
    dict(name="The Manuscript", desc="An 11-step multi-agent pipeline that researches an audience, then writes long-form posts.",
         url=None, live=True, shot=("manuscript", (0, 0, 1440, 900))),
    dict(name="NoteForge AI", desc="Exam notes from a topic, a YouTube video or a recorded lecture, with PDF export.",
         url=None, live=True),
]
STACK = [
    ("Languages", "TypeScript, Python, JavaScript"),
    ("Frontend", "React, Next.js, Tailwind"),
    ("Backend", "FastAPI, Node.js, PostgreSQL"),
    ("AI", "Claude API, Claude Code, OpenAI"),
    ("Infra", "Docker, Caddy, BullMQ, Vercel"),
]
WARMUP = [0, 0, 0, 0] + list(range(5, 16)) + [15, 15, 15]  # OutreachX's real ramp: 14 quiet days, then 5 to 15
PP_SHOT = ("propost", (120, 0, 1320, 615))  # the ProPost landing page: logo, headline and buttons


# ── Type ────────────────────────────────────────────────────────────────────
def num(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def num1(v):
    s = f"{v:.1f}"
    s = s[:-2] if s.endswith(".0") else s
    return "0" if s == "-0" else s


def esc(s):
    return html.escape(s, quote=True)


class Face:
    def __init__(self, file, **axes):
        path = FONT_DIR / file
        if not path.exists():
            FONT_DIR.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(FONTS[file], path)
        font = TTFont(path)
        if "fvar" in font:
            pins = {a.axisTag: axes.get(a.axisTag, a.defaultValue) for a in font["fvar"].axes}
            font = instantiateVariableFont(font, pins)
        self.glyphs = font.getGlyphSet()
        self.cmap = font.getBestCmap()
        self.upm = font["head"].unitsPerEm
        self.hmtx = font["hmtx"]
        self.fallback = None

    def _src(self, ch):
        """The face and glyph that draw ch: this face, or its fallback for symbols it lacks."""
        if ord(ch) in self.cmap or self.fallback is None:
            return self, self.cmap.get(ord(ch)) or self.cmap.get(ord("?"))
        return self.fallback._src(ch)

    def width(self, s, size, tracking=0.0):
        total = 0.0
        for c in s:
            f, name = self._src(c)
            total += f.hmtx[name][0] * size / f.upm
        return total + tracking * max(len(s) - 1, 0)

    def fit(self, s, size, maxw, tracking=0.0):
        w = self.width(s, size, tracking)
        return size if w <= maxw else size * maxw / w

    def path(self, s, size, x, y, anchor="start", tracking=0.0):
        x -= {"start": 0, "middle": 0.5, "end": 1}[anchor] * self.width(s, size, tracking)
        out = []
        for c in s:
            f, name = self._src(c)
            k = size / f.upm
            pen = SVGPathPen(f.glyphs, ntos=num1)
            f.glyphs[name].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
            out.append(pen.getCommands())
            x += f.hmtx[name][0] * k + tracking
        return "".join(out)


def load_fonts():
    global X, S, R, M
    M = Face("GeistMono.ttf", wght=500)
    X, S, R = (Face("Manrope.ttf", wght=w) for w in (800, 650, 500))
    for f in (X, S, R):
        f.fallback = M


def T(face, s, size, x, y, fill, anchor="start", tracking=0.0):
    return f'<path d="{face.path(s, size, x, y, anchor, tracking)}" fill="{fill}"/>'


def wrap(face, s, size, maxw):
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if face.width(trial, size) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    return lines + ([cur] if cur else [])


def para(face, s, size, x, y, maxw, fill, lh):
    ls = wrap(face, s, size, maxw)
    return "".join(T(face, ln, size, x, y + i * lh, fill) for i, ln in enumerate(ls)), y + (len(ls) - 1) * lh


# ── SVG plumbing ────────────────────────────────────────────────────────────
def tile(w, h, inner, label, fill=TILE):
    stroke = EDGE if fill == TILE else fill
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{esc(label)}"><title>{esc(label)}</title>'
            f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="20" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>'
            f"{inner}</svg>")


def save(name, markup):
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / name).write_text(markup, encoding="utf-8", newline="\n")
    print(f"  assets/{name}  {len(markup) // 1024} KB")
    return f"assets/{name}"


def screenshot(spec, width):
    """A screenshot from _build/shots, cropped, scaled and embedded as JPEG data."""
    from PIL import Image

    name, box = spec
    im = Image.open(SHOTS / f"{name}.png").convert("RGB").crop(box)
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=84, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def image(uri, x, y, w, h, clip_id):
    """A picture with rounded top corners and a straight bottom edge."""
    return (f'<clipPath id="{clip_id}"><rect x="{x}" y="{y}" width="{w}" height="{h + 24}" rx="20"/></clipPath>'
            f'<image href="{uri}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMin slice" clip-path="url(#{clip_id})"/>')


def bars(x, y, w, h):
    """The OutreachX warm-up ramp, drawn from its real limits (cap 20)."""
    out, unit, bw = [], h / 20, w / len(WARMUP)
    for i, v in enumerate(WARMUP):
        bh = max(v * unit, 2)
        out.append(f'<rect x="{num(x + i * bw + 1.5)}" y="{num(y + h - bh)}" width="{num(bw - 3)}" height="{num(bh)}" rx="2" fill="{ACC if v else EDGE}"/>')
    return "".join(out)


# ── Contributions ───────────────────────────────────────────────────────────
def fetch_contributions(user):
    """Day-by-day counts from the public contributions calendar (exactly what the profile shows)."""
    req = urllib.request.Request(f"https://github.com/users/{user}/contributions", headers={"User-Agent": "Mozilla/5.0"})
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    day_of = {}
    for td in re.findall(r"<td[^>]*>", page):
        d = re.search(r'data-date="(\d{4}-\d\d-\d\d)"', td)
        i = re.search(r'id="(contribution-day-component-[\d-]+)"', td)
        if d and i:
            day_of[i.group(1)] = d.group(1)
    counts = {d: 0 for d in day_of.values()}
    for cid, tip in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', page):
        m = re.match(r"([\d,]+) contributions? on", tip)
        if m and cid in day_of:
            counts[day_of[cid]] = int(m.group(1).replace(",", ""))
    if len(counts) < 300:
        raise SystemExit("could not read the contributions calendar")
    return sorted((dt.date.fromisoformat(d), n) for d, n in counts.items())


# ── Tiles ───────────────────────────────────────────────────────────────────
def intro():
    b = [T(X, NAME, 50, 36, 96, INK, tracking=-1.6), T(S, ROLE, 20, 38, 134, ACC)]
    p, _ = para(R, INTRO, 17, 38, 180, 560, MUT, 26)
    return save("intro.svg", tile(650, 280, "".join(b) + p, f"{NAME}. {ROLE}. {INTRO}"))


def contact():
    b = [T(X, "Email me", 36, 30, 84, ACC_INK, tracking=-1), T(M, "↗", 30, 304, 84, ACC_INK, anchor="end")]
    p, _ = para(S, CONTACT_NOTE, 17, 30, 206, 270, ACC_INK, 25)
    return save("contact.svg", tile(334, 280, "".join(b) + p, f"Email me. {CONTACT_NOTE}", fill=ACC))


def propost():
    c = PROPOST
    b = [image(screenshot(PP_SHOT, 1200), 1, 1, 648, 332, "pp"),
         f'<line x1="1" y1="333" x2="649" y2="333" stroke="{EDGE}" stroke-width="1.2"/>',
         T(X, c["name"], 34, 30, 396, INK, tracking=-1),
         T(M, "LIVE ↗", 12.5, 620, 390, ACC, anchor="end", tracking=1.2)]
    p, _ = para(R, f'{c["line"]} {c["desc"]}', 15.5, 30, 428, 590, MUT, 23)
    b += [p, T(M, c["stack"], 12, 30, 508, INK)]
    return save("propost.svg", tile(650, 530, "".join(b), f'{c["name"]}, live at {c["url"]}. {c["line"]} {c["desc"]} Built with {c["stack"]}.'))


def outreachx():
    c = OUTREACHX
    b = [T(X, c["name"], 30, 28, 62, INK, tracking=-1), T(M, "PRIVATE", 12, 28, 90, MUT, tracking=1.2)]
    p, _ = para(R, f'{c["line"]} {c["desc"]}', 15, 28, 130, 280, MUT, 22)
    b += [p, T(M, "cold sends a day", 11.5, 28, 336, MUT), bars(28, 352, 278, 110),
          T(M, "14 days none, then 5 to 15", 11.5, 28, 490, INK)]
    return save("outreachx.svg", tile(334, 530, "".join(b), f'{c["name"]}, private. {c["line"]} {c["desc"]} {c["warm"]}'))


def work_tile(w):
    b = []
    ty = 66
    if w.get("shot"):
        b += [image(screenshot(w["shot"], 600), 1, 1, 243, 104, "shot"),
              f'<line x1="1" y1="105" x2="244" y2="105" stroke="{EDGE}" stroke-width="1.2"/>']
        ty = 146
    b.append(T(S, w["name"], S.fit(w["name"], 21, 200), 22, ty, INK))
    p, _ = para(R, w["desc"], 13.5, 22, ty + 30, 200, MUT, 19)
    if w["url"]:
        b.append(T(M, "LIVE ↗", 11, 22, 252, ACC, tracking=1))
    elif not w.get("live"):
        b.append(T(M, "PRIVATE", 11, 22, 252, MUT, tracking=1))
    b.append(p)
    state = "live" if w["url"] or w.get("live") else "private"
    return save(f'tile-{w["name"].lower().replace(" ", "")}.svg', tile(245, 278, "".join(b), f'{w["name"]}, {state}. {w["desc"]}'))


def stack():
    b = [T(S, "Stack", 21, 28, 54, INK)]
    for i, (k, v) in enumerate(STACK):
        y = 96 + i * 44
        b += [T(M, k, 11.5, 28, y, MUT), T(R, v, 15, 28, y + 20, INK)]
    return save("stack.svg", tile(334, 330, "".join(b), "Stack. " + " ".join(f"{k}: {v}." for k, v in STACK)))


def activity():
    days = fetch_contributions(USER)
    total = sum(n for _, n in days)
    active = sum(1 for _, n in days if n)
    longest = cur = 0
    for _, n in days:
        cur = cur + 1 if n else 0
        longest = max(longest, cur)

    b = [T(X, f"{total:,}", 40, 30, 72, INK, tracking=-1.2),
         T(R, "contributions in the last year", 15, 30 + X.width(f"{total:,}", 40, -1.2) + 12, 70, MUT)]
    # Shade by quartile of active days, so one huge day doesn't wash out the rest.
    nz = sorted(n for _, n in days if n) or [1]
    cuts = [nz[int(len(nz) * q)] for q in (0.25, 0.5, 0.75)]
    cell, pitch, gx, gy = 9.2, 11.1, 30, 150
    start = days[0][0]
    off = (start.weekday() + 1) % 7  # GitHub weeks start on Sunday
    seen = set()
    for day, n in days:
        idx = (day - start).days + off
        col, row = divmod(idx, 7)
        lv = 0 if n == 0 else 1 + sum(n > k for k in cuts)
        b.append(f'<rect x="{num(gx + col * pitch)}" y="{num(gy + row * pitch)}" width="{cell}" height="{cell}" rx="2" fill="{HEAT[lv]}"/>')
        if day.day <= 7 and row == 0 and idx >= 7 and col < 52 and (day.year, day.month) not in seen:
            seen.add((day.year, day.month))
            b.append(T(M, day.strftime("%b"), 10.5, gx + col * pitch, gy - 12, MUT))
    b += [T(M, f"{active} active days", 12, 30, 296, MUT),
          T(M, f"longest streak {longest} days", 12, 620, 296, MUT, anchor="end")]
    label = f"{total:,} contributions in the last year, {active} active days, longest streak {longest} days."
    return save("activity.svg", tile(650, 330, "".join(b), label))


# ── README ──────────────────────────────────────────────────────────────────
def img(src, alt, width, href=None):
    tag = f'<img src="{src}" width="{width}" alt="{esc(alt)}">'
    return f'<a href="{href}">{tag}</a>' if href else tag


def readme(email, files):
    mail = f"mailto:{email}"
    pp, ox = PROPOST, OUTREACHX
    tiles = "\n  ".join(img(f, f'{w["name"]}. {w["desc"]}', "24.3%", w["url"]) for f, w in files["work"])
    md = f"""<!-- The tiles in assets/ are generated. Edit the facts in _build/build.py, then rebuild (see the top of that file). -->

<p>
  {img(files["intro"], f"{NAME}. {ROLE}. {INTRO}", "65%")}
  {img(files["contact"], f"Email me. {CONTACT_NOTE}", "33.4%", mail)}
</p>

<p>
  {img(files["propost"], f'{pp["name"]}, live. {pp["line"]} {pp["desc"]}', "65%", pp["url"])}
  {img(files["outreachx"], f'{ox["name"]}, private. {ox["line"]} {ox["desc"]}', "33.4%")}
</p>

<p>
  {tiles}
</p>

<p>
  {img(files["stack"], "Stack. " + " ".join(f"{k}: {v}." for k, v in STACK), "33.4%")}
  {img(files["activity"], "My GitHub activity for the last year, refreshed daily.", "65%")}
</p>
"""
    (ROOT / "README.md").write_text(md, encoding="utf-8", newline="\n")
    print("  README.md")


def main():
    load_fonts()
    if sys.argv[1:] == ["activity"]:
        activity()
        return
    for old in ASSETS.glob("*.svg") if ASSETS.exists() else []:
        old.unlink()
    files = dict(intro=intro(), contact=contact(), propost=propost(), outreachx=outreachx(),
                 work=[(work_tile(w), w) for w in WORK], stack=stack(), activity=activity())
    email = os.environ.get("PROFILE_EMAIL", "").strip()
    if email:
        readme(email, files)
    else:
        print("  README.md skipped: set PROFILE_EMAIL to write it")


if __name__ == "__main__":
    main()
