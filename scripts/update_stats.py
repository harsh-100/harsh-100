#!/usr/bin/env python3
"""Render assets/stats-*.svg from the GitHub GraphQL API. Stdlib only.

Reads the token from the GITHUB_TOKEN environment variable.
Nothing is written unless the whole fetch and render succeeds.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

from generate_assets import ASSETS, THEMES, document, text

LOGIN = "harsh-100"
# Byte counts for these say more about notebook output and markup than about code written.
EXCLUDED = {"Jupyter Notebook", "HTML", "CSS", "SCSS", "Sass", "Less"}

QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
    repositories(first: 100, after: $after, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes { languages(first: 30) { edges { size node { name } } } }
    }
  }
}
"""

LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]


def graphql(token, variables):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors") or not (payload.get("data") or {}).get("user"):
        raise RuntimeError(f"GraphQL error: {payload.get('errors') or 'no user in response'}")
    return payload["data"]["user"]


def fetch(token):
    languages, after = {}, None
    while True:
        user = graphql(token, {"login": LOGIN, "after": after})
        repos = user["repositories"]
        for repo in repos["nodes"]:
            for edge in repo["languages"]["edges"]:
                name = edge["node"]["name"]
                if name not in EXCLUDED:
                    languages[name] = languages.get(name, 0) + edge["size"]
        if not repos["pageInfo"]["hasNextPage"]:
            break
        after = repos["pageInfo"]["endCursor"]
    calendar = user["contributionsCollection"]["contributionCalendar"]
    if not calendar["weeks"] or not languages:
        raise RuntimeError("API returned no contribution weeks or languages")
    total_bytes = sum(languages.values())
    top = sorted(languages.items(), key=lambda kv: -kv[1])[:5]
    shares = [(name, 100 * size / total_bytes) for name, size in top]
    if len(languages) > len(top):
        shares.append(("Other", 100 - sum(s for _, s in shares)))
    return dict(total=calendar["totalContributions"], repos=repos["totalCount"],
                weeks=[w["contributionDays"] for w in calendar["weeks"]], languages=shares)


def month(day):
    return dt.date.fromisoformat(day).strftime("%b %Y")


def stats_card(c, data, mobile):
    w, x = (360, 24) if mobile else (880, 36)
    weeks = data["weeks"]
    period = f"{month(weeks[0][0]['date'])} – {month(weeks[-1][-1]['date'])}"
    second = 196 if mobile else 340
    size = 36 if mobile else 40
    out = [text(x, 62, f"{data['total']:,}", size, c["text"], weight=700),
           text(x, 88, "contributions", 14, c["muted"], mono=True),
           text(x, 106, "in the last year", 14, c["muted"], mono=True),
           text(second, 62, data["repos"], size, c["text"], weight=700),
           text(second, 88, "public repos", 14, c["muted"], mono=True),
           text(second, 106, "(forks excluded)", 14, c["muted"], mono=True),
           f'<path d="M{x} 128H{w - x}" stroke="{c["line"]}"/>',
           text(x, 158, "WEEKLY RHYTHM" if mobile else "CONTRIBUTION RHYTHM", 14, c["cyan"],
                mono=True, spacing=1)]
    if mobile:  # one bar per week: day cells would be too small on a phone
        sums = [sum(d["contributionCount"] for d in week) for week in weeks]
        peak, step = max(sums) or 1, (w - 2 * x) / len(sums)
        for i, value in enumerate(sums):
            h = max(2, round(70 * value / peak))
            out.append(f'<rect x="{x + i * step:.1f}" y="{246 - h}" width="{step - 1.8:.1f}" height="{h}" '
                       f'rx="1" fill="{c["blue" if value else "line"]}"/>')
        out.append(text(x, 270, period, 14, c["muted"], mono=True))
        y = 290
    else:
        out.append(text(w - x, 158, period, 14, c["muted"], mono=True, anchor="end"))
        step = (w - 2 * x) / len(weeks)
        for i, week in enumerate(weeks):
            for day in week:
                weekday = (dt.date.fromisoformat(day["date"]).weekday() + 1) % 7  # Sunday first
                level = LEVELS.index(day["contributionLevel"])
                fill = (f'fill="{c["blue"]}" fill-opacity="{[0, .35, .55, .78, 1][level]}"' if level
                        else f'fill="{c["line"]}" fill-opacity=".7"')
                out.append(f'<rect x="{x + i * step:.1f}" y="{174 + weekday * 15}" '
                           f'width="{step - 3:.1f}" height="12" rx="2.5" {fill}/>')
        y = 296
    out.append(f'<path d="M{x} {y}H{w - x}" stroke="{c["line"]}"/>')
    out.append(text(x, y + 30, "LANGUAGES", 14, c["cyan"], mono=True, spacing=1))
    colours = [c["blue"], c["violet"], c["cyan"], c["text"], c["muted"], c["line"]]
    bx, by = x, y + 44
    for (_, share), colour in zip(data["languages"], colours):
        width = (w - 2 * x) * share / 100
        out.append(f'<rect x="{bx:.1f}" y="{by}" width="{max(width - 2, 1):.1f}" height="8" fill="{colour}"/>')
        bx += width
    columns = 1 if mobile else 3
    for i, ((name, share), colour) in enumerate(zip(data["languages"], colours)):
        lx = x + (i % columns) * 280
        ly = by + 36 + (i // columns) * 24
        out.append(f'<circle cx="{lx + 5}" cy="{ly - 5}" r="5" fill="{colour}"/>')
        out.append(text(lx + 18, ly, f"{name}  {share:.1f}%", 14, c["text"], mono=True))
    y = by + 36 + ((len(data["languages"]) - 1) // columns) * 24 + 32
    note = ["By code bytes in my own public repos.", "Forks, notebooks and HTML/CSS excluded."]
    if not mobile:
        note = [" ".join(note)]
    for line in note:
        out.append(text(x, y, line, 14, c["muted"]))
        y += 20
    title = (f"GitHub activity: {data['total']:,} contributions in the last year, {data['repos']} public "
             f"non-fork repositories. Top languages: "
             + ", ".join(f"{n} {s:.1f}%" for n, s in data["languages"]))
    return document(w, y + 8, c, title, "".join(out))


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    try:
        data = fetch(token)
        files = {f"stats-{theme}{'-mobile' if mobile else ''}.svg": stats_card(c, data, mobile)
                 for theme, c in THEMES.items() for mobile in (False, True)}
    except Exception as error:  # keep the last good cards
        sys.exit(f"update_stats failed, assets left untouched: {error}")
    ASSETS.mkdir(exist_ok=True)
    for name, svg in files.items():
        temp = ASSETS / f".{name}.tmp"
        temp.write_text(svg, encoding="utf-8")
        temp.replace(ASSETS / name)


if __name__ == "__main__":
    main()
