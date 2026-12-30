#!/usr/bin/env python3
"""Generate the static profile SVGs (hero, project cards, stack). Stdlib only.

Run from anywhere:  python3 scripts/generate_assets.py
Every asset has dark/light and desktop/mobile variants. Edit the content here,
never in assets/ by hand. Stats cards come from update_stats.py.
"""
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

ASSETS = Path(__file__).resolve().parent.parent / "assets"

THEMES = {
    "dark": dict(bg="#070b16", panel="#0c1224", line="#1d2742", text="#e9edf9",
                 muted="#909bba", blue="#6b95ff", violet="#a487ff", cyan="#52d6e6"),
    "light": dict(bg="#fbfcff", panel="#f1f4fc", line="#d9dfee", text="#0c1327",
                  muted="#4f5a77", blue="#2b5fd9", violet="#6a41d6", cyan="#087489"),
}

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'DejaVu Sans Mono', monospace"


def text(x, y, value, size, fill, mono=False, weight=400, anchor="start", spacing=0):
    return (f'<text x="{x}" y="{y}" font-family="{MONO if mono else SANS}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" '
            f'letter-spacing="{spacing}">{escape(str(value))}</text>')


def lines(x, y, value, width, size, fill, leading):
    """Wrapped paragraph. Returns (svg, y of the last baseline)."""
    wrapped = textwrap.wrap(value, width, break_on_hyphens=False)
    svg = "".join(text(x, y + i * leading, s, size, fill) for i, s in enumerate(wrapped))
    return svg, y + (len(wrapped) - 1) * leading


def chips(x, y, items, max_x, c, size=14):
    """Hairline monospace chips that wrap. Returns (svg, bottom y)."""
    out, cx, h = [], x, size + 14
    for item in items:
        w = round(len(item) * size * 0.61) + 20
        if cx + w > max_x and cx > x:
            cx, y = x, y + h + 8
        out.append(f'<rect x="{cx}" y="{y}" width="{w}" height="{h}" rx="6" fill="{c["panel"]}" '
                   f'stroke="{c["line"]}"/>')
        out.append(text(cx + w / 2, y + h / 2 + size * 0.35, item, size, c["text"],
                        mono=True, anchor="middle"))
        cx += w + 8
    return "".join(out), y + h


def document(w, h, c, title, body, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
            f'<title>{escape(title)}</title>{style}'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="{c["bg"]}" '
            f'stroke="{c["line"]}"/>{body}</svg>\n')


def accent(uid, c, x1, x2):
    return (f'<linearGradient id="{uid}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="0" x2="{x2}" y2="0">'
            f'<stop offset="0" stop-color="{c["blue"]}"/><stop offset=".55" stop-color="{c["violet"]}"/>'
            f'<stop offset="1" stop-color="{c["cyan"]}"/></linearGradient>')


# ---------------------------------------------------------------- hero

# The halos light up as the signal reaches each node. The signal starts at 45
# degrees, so it reaches "plan" after 1.5s of the 12s turn, then one node per 3s.
LOOP_STYLE = """<style>
.orbit{animation:orbit 12s linear infinite}
.halo{animation:halo 12s ease-in-out infinite}
.n-plan{animation-delay:-10.5s}.n-act{animation-delay:-7.5s}
.n-verify{animation-delay:-4.5s}.n-sense{animation-delay:-1.5s}
@keyframes orbit{to{transform:rotate(360deg)}}
@keyframes halo{0%,16%,84%,100%{stroke-width:2.5}30%,70%{stroke-width:1}}
@media (prefers-reduced-motion:reduce){.orbit,.halo{animation:none}}
</style>"""


def agent_loop(cx, cy, r, c):
    offset = f"{r * 0.707:.1f}"
    out = [f'<circle cx="{cx}" cy="{cy}" r="{r + 26}" fill="none" stroke="{c["line"]}" stroke-dasharray="2 7"/>',
           f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{c["line"]}" stroke-width="1.5"/>',
           text(cx, cy - 4, "agent", 14, c["muted"], mono=True, anchor="middle"),
           text(cx, cy + 16, "loop", 14, c["muted"], mono=True, anchor="middle"),
           # travelling signal: resting position (first frame) is between sense and plan
           f'<g transform="translate({cx} {cy})"><g class="orbit">'
           f'<circle cx="{offset}" cy="-{offset}" r="9" fill="{c["cyan"]}" fill-opacity=".18"/>'
           f'<circle cx="{offset}" cy="-{offset}" r="4" fill="{c["cyan"]}"/></g></g>']
    nodes = [("sense", 0, -r, "blue"), ("plan", r, 0, "violet"),
             ("act", 0, r, "cyan"), ("verify", -r, 0, "blue")]
    for name, dx, dy, colour in nodes:
        x, y = cx + dx - 38, cy + dy - 15
        out.append(f'<rect x="{x}" y="{y}" width="76" height="30" rx="15" fill="{c["bg"]}"/>')
        out.append(f'<rect class="halo n-{name}" x="{x}" y="{y}" width="76" height="30" rx="15" '
                   f'fill="none" stroke="{c[colour]}"/>')
        out.append(text(cx + dx, cy + dy + 5, name, 14, c["text"], mono=True, anchor="middle"))
    return "".join(out)


def grid(w, h, c):
    return "".join(f'<circle cx="{x}" cy="{y}" r="1" fill="{c["line"]}"/>'
                   for x in range(28, w - 10, 28) for y in range(28, h - 10, 28))


def hero(c, mobile):
    title = ("Harsh Agarwal, AI Automation Engineer and Full-Stack Developer. "
             "Agent loop: sense, plan, act, verify.")
    if mobile:
        w, h = 360, 560
        body = (grid(w, h, c) + f'<defs>{accent("a", c, 24, 80)}</defs>'
                + text(24, 48, "CONTROL PLANE", 14, c["cyan"], mono=True, spacing=2)
                + text(22, 104, "Harsh Agarwal", 40, c["text"], weight=700, spacing=-1)
                + '<rect x="24" y="124" width="56" height="3" rx="1.5" fill="url(#a)"/>'
                + text(24, 162, "AI Automation Engineer", 19, c["text"], weight=500)
                + text(24, 188, "& Full-Stack Developer", 19, c["text"], weight=500)
                + text(24, 224, "I build systems that act", 16, c["muted"])
                + text(24, 247, "on their own.", 16, c["muted"])
                + agent_loop(180, 398, 90, c)
                + text(24, 540, "Dortmund, Germany", 14, c["muted"], mono=True))
    else:
        w, h = 880, 360
        body = (grid(w, h, c) + f'<defs>{accent("a", c, 48, 120)}</defs>'
                + text(48, 68, "CONTROL PLANE  /  DORTMUND, DE", 14, c["cyan"], mono=True, spacing=2)
                + text(45, 158, "Harsh Agarwal", 62, c["text"], weight=700, spacing=-2)
                + '<rect x="48" y="184" width="72" height="3" rx="1.5" fill="url(#a)"/>'
                + text(48, 226, "AI Automation Engineer & Full-Stack Developer", 19, c["text"], weight=500)
                + text(48, 260, "I build systems that act on their own.", 17, c["muted"])
                + text(48, 314, "agents · automation · full-stack · cloud", 14, c["muted"], mono=True)
                + agent_loop(720, 180, 100, c))
    return document(w, h, c, title, body, LOOP_STYLE)


# ---------------------------------------------------------------- projects

PROJECTS = [
    dict(slug="github-repo-doctor", kind=("FEATURED", "PYTHON CLI"),
         desc="AI-assisted codebase health analysis. Static tools run first, then code, security and testing "
              "agents, then a reviewer. Findings carry evidence and verification levels.",
         note="Runs on your machine. fix only applies changes you explicitly approve.",
         tags=["Python", "Typer", "Pydantic", "pytest", "Ruff", "Bandit", "MIT", "CI"]),
    dict(slug="zero_to_scalable", kind=("BACKEND", "CONCURRENCY"),
         desc="High-concurrency coupon claiming: Redis rate limiter, PM2 cluster, worker threads and "
              "PostgreSQL SKIP LOCKED.",
         tags=["Node.js", "Express", "PostgreSQL", "Redis", "Docker Compose"]),
    dict(slug="rootCareAi", kind=("AI", "WEB APP"),
         desc="Helps you understand symptoms through AI follow-up questions and wellness guidance. "
              "Not a diagnostic tool.",
         tags=["Next.js", "TypeScript", "Gemini", "MongoDB"]),
    dict(slug="ai-research-agent", kind=("AGENT", "SCHEDULED"),
         desc="A Python job where Gemini researches new AI tools and files the report into Notion, "
              "on a GitHub Actions schedule.",
         tags=["Python", "Gemini", "Notion API", "GitHub Actions"]),
    dict(slug="gamify-resume", kind=("PLAYABLE", "GAME.HARSHAGARWAL.DEV"),
         desc="My career as a playable pixel-art platformer: each level is a chapter of the journey.",
         tags=["Next.js", "Phaser 3"]),
]


def pipeline(x, y, c):
    """Repo Doctor flow, drawn vertically. x is the column centre."""
    def box(bx, by, bw, label, colour):
        return (f'<rect x="{bx}" y="{by}" width="{bw}" height="34" rx="8" fill="{c["panel"]}" '
                f'stroke="{c[colour]}" stroke-opacity=".7"/>'
                + text(bx + bw / 2, by + 22, label, 14, c["text"], mono=True, anchor="middle"))
    wire = f'fill="none" stroke="{c["muted"]}" stroke-opacity=".5"'
    out = [f'<path d="M{x} {y+34}V{y+74}M{x-100} {y+74}V{y+54}H{x+100}V{y+74}'
           f'M{x-100} {y+108}V{y+128}H{x+100}V{y+108}M{x} {y+108}V{y+148}" {wire}/>',
           box(x - 70, y, 140, "static tools", "blue")]
    for i, label in enumerate(["code", "security", "testing"]):
        out.append(box(x - 146 + i * 100, y + 74, 92, label, "violet"))
    out.append(box(x - 70, y + 148, 140, "reviewer", "cyan"))
    return "".join(out)


def card(c, project, number, mobile):
    featured = number == 1
    name = project["slug"]
    w = 360 if mobile else 880
    x = 24 if mobile else 36
    title_size = (25 if mobile else 30) if featured else (22 if mobile else 24)
    kind, detail = project["kind"]
    body = [text(x, 40, f"{number:02d}  {kind}" if mobile else f"{number:02d}  /  {kind}  /  {detail}",
                 14, c["cyan"], mono=True, spacing=1),
            text(w - x, 40, "↗", 18, c["muted"], anchor="end"),
            text(x, 80, name, title_size, c["text"], weight=700)]
    wrap = 36 if mobile else (52 if featured else 92)
    para, y = lines(x, 114, project["desc"], wrap, 16, c["muted"], 24)
    body.append(para)
    if "note" in project:
        para, y = lines(x, y + 36, project["note"], 36 if mobile else 58, 14, c["text"], 21)
        body.append(para)
    tag_svg, bottom = chips(x, y + 22, project["tags"], 500 if featured and not mobile else w - x, c)
    body.append(tag_svg)
    h = bottom + 28
    if featured:
        if mobile:
            body.append(pipeline(180, h - 4, c))
            h += 204
        else:
            h = max(h, 300)
            body.append(pipeline(690, (h - 182) // 2 + 12, c))
        body.insert(0, f'<defs>{accent("a", c, 0, w)}</defs>'
                       f'<rect x="14" y="0" width="{w - 28}" height="2" fill="url(#a)"/>')
    return document(w, h, c, f"{name}: {project['desc']}", "".join(body))


# ---------------------------------------------------------------- stack

STACK = [
    ("Languages", ["TypeScript", "JavaScript", "Python"]),
    ("AI & Agents", ["Gemini API", "Claude Code agents", "multi-agent pipelines"]),
    ("Automation", ["GitHub Actions", "Playwright", "Power Automate", "Power Apps", "Notion API"]),
    ("Frontend", ["React", "Next.js", "Tailwind CSS", "Phaser"]),
    ("Backend", ["Node.js", "Express", "NestJS"]),
    ("Data", ["PostgreSQL", "Redis", "MongoDB", "Supabase", "SQLite", "Prisma"]),
    ("Infra", ["Docker", "Docker Compose", "PM2", "Vercel"]),
]


def stack(c, mobile):
    w = 360 if mobile else 880
    out, y = [], 24
    for i, (name, items) in enumerate(STACK):
        if i:
            out.append(f'<path d="M24 {y}H{w - 24}" stroke="{c["line"]}"/>')
            y += 16
        if mobile:
            out.append(text(24, y + 14, name.upper(), 14, c["cyan"], mono=True, spacing=1))
            svg, bottom = chips(24, y + 28, items, w - 20, c)
        else:
            out.append(text(36, y + 19, name.upper(), 14, c["cyan"], mono=True, spacing=1))
            svg, bottom = chips(216, y, items, w - 24, c)
        out.append(svg)
        y = bottom + 16
    title = "Tech stack. " + " ".join(f"{n}: {', '.join(v)}." for n, v in STACK)
    return document(w, y + 8, c, title, "".join(out))


def main():
    ASSETS.mkdir(exist_ok=True)
    for theme, c in THEMES.items():
        for mobile in (False, True):
            suffix = f"{theme}{'-mobile' if mobile else ''}.svg"
            files = {"hero": hero(c, mobile), "stack": stack(c, mobile)}
            for n, project in enumerate(PROJECTS, 1):
                files[f"project-{project['slug']}"] = card(c, project, n, mobile)
            for stem, svg in files.items():
                (ASSETS / f"{stem}-{suffix}").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
