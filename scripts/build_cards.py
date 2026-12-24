#!/usr/bin/env python3
"""Render the profile's stats cards as SVG files in assets/.

Reads public data from the GitHub GraphQL API and writes three cards in the
README's black-and-white style:

  assets/stats.svg   totals and a rank badge
  assets/streak.svg  total contributions, current and longest streak
  assets/graph.svg   contributions per day over the last 31 days

Usage:
  GITHUB_TOKEN=... python scripts/build_cards.py RAZE0329
  python scripts/build_cards.py RAZE0329 --demo   # sample numbers, no network

Only the standard library is used, so the workflow needs no install step.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import random
import sys
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

FONT = "'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','SFMono-Regular',Menlo,Consolas,'Liberation Mono',monospace"
BG = "#111111"       # matte black
SURFACE = "#1c1c1c"
LINE = "#2a2a2a"
BORDER = "#262626"
MUTED = "#7a7a7a"
FG = "#ffffff"
ACCENT = "#ffffff"   # bright white

# ---------------------------------------------------------------- data


def gql(token: str, query: str, variables: dict) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if body.get("errors"):
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]


TOTALS = """
query($login:String!, $after:String) {
  user(login:$login) {
    name login createdAt
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,ISSUE,REPOSITORY]) { totalCount }
    contributionsCollection {
      totalCommitContributions restrictedContributionsCount
      totalPullRequestReviewContributions contributionYears
    }
    repositories(first:100, after:$after, ownerAffiliations:OWNER, isFork:false) {
      nodes { stargazerCount }
      pageInfo { hasNextPage endCursor }
    }
  }
}"""

CALENDAR = """
query($login:String!, $from:DateTime!, $to:DateTime!) {
  user(login:$login) {
    contributionsCollection(from:$from, to:$to) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}"""


def fetch(login: str, token: str) -> dict:
    stars, after, first = 0, None, None
    while True:
        u = gql(token, TOTALS, {"login": login, "after": after})["user"]
        if u is None:
            raise SystemExit(f"No GitHub user named {login}")
        first = first or u
        stars += sum(n["stargazerCount"] for n in u["repositories"]["nodes"])
        page = u["repositories"]["pageInfo"]
        if not page["hasNextPage"]:
            break
        after = page["endCursor"]

    cc = first["contributionsCollection"]
    days: dict[str, int] = {}
    today = dt.datetime.now(dt.timezone.utc)
    for year in sorted(cc["contributionYears"]):
        start = dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc)
        end = min(dt.datetime(year, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc), today)
        cal = gql(token, CALENDAR, {"login": login, "from": start.isoformat(), "to": end.isoformat()})
        for week in cal["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                days[d["date"]] = d["contributionCount"]

    return {
        "name": first["name"] or first["login"],
        "stars": stars,
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": first["pullRequests"]["totalCount"],
        "issues": first["issues"]["totalCount"],
        "reviews": cc["totalPullRequestReviewContributions"],
        "followers": first["followers"]["totalCount"],
        "contributed": first["repositoriesContributedTo"]["totalCount"],
        "days": days,
    }


def demo(login: str) -> dict:
    rng = random.Random(7)
    today = dt.date.today()
    days = {}
    for i in range(400):
        d = today - dt.timedelta(days=i)
        days[d.isoformat()] = 0 if (i > 9 and rng.random() < 0.45) else rng.randint(1, 9)
    return {"name": "Anshul Sharma", "stars": 6, "commits": 214, "prs": 18, "issues": 7,
            "reviews": 3, "followers": 12, "contributed": 4, "days": days}


# ---------------------------------------------------------------- maths


def rank(s: dict) -> tuple[str, float]:
    """Percentile rank, after the scheme github-readme-stats documents."""
    exp_cdf = lambda x: 1 - 2 ** -x
    log_cdf = lambda x: x / (1 + x)
    parts = [  # (weight, cdf value)
        (2, exp_cdf(s["commits"] / 250)),
        (3, exp_cdf(s["prs"] / 50)),
        (1, exp_cdf(s["issues"] / 25)),
        (1, exp_cdf(s["reviews"] / 2)),
        (4, log_cdf(s["stars"] / 50)),
        (1, log_cdf(s["followers"] / 10)),
    ]
    score = 1 - sum(w * v for w, v in parts) / sum(w for w, _ in parts)
    pct = score * 100
    for cut, level in zip([1, 12.5, 25, 37.5, 50, 62.5, 75, 87.5, 100],
                          ["S", "A+", "A", "A-", "B+", "B", "B-", "C+", "C"]):
        if pct <= cut:
            return level, pct
    return "C", pct


def streaks(days: dict[str, int]):
    dates = sorted(dt.date.fromisoformat(d) for d in days)
    if not dates:
        return 0, None, (0, None, None), (0, None, None)
    total = sum(days.values())
    first_active = next((d for d in dates if days[d.isoformat()] > 0), dates[0])

    longest = (0, None, None)
    run, run_start = 0, None
    for d in dates:
        if days[d.isoformat()] > 0:
            run_start = run_start or d
            run += 1
            if run > longest[0]:
                longest = (run, run_start, d)
        else:
            run, run_start = 0, None

    # Current streak: today may still be empty without breaking it.
    end = dates[-1]
    if days[end.isoformat()] == 0:
        end -= dt.timedelta(days=1)
    cur, d = 0, end
    while days.get(d.isoformat(), 0) > 0:
        cur += 1
        d -= dt.timedelta(days=1)
    current = (cur, d + dt.timedelta(days=1) if cur else None, end if cur else None)
    return total, first_active, current, longest


def fmt(d: dt.date | None) -> str:
    return d.strftime("%b %-d, %Y") if d else ""


def fmt_short(d: dt.date | None) -> str:
    return d.strftime("%b %-d") if d else ""


# ---------------------------------------------------------------- cards


def frame(w: int, h: int, body: str, label: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(label)}">'
        f"<style>text{{font-family:{FONT}}} .m{{font-family:{MONO}}}"
        "@keyframes in{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}"
        ".row{opacity:0;animation:in .5s ease-out forwards}"
        "@media (prefers-reduced-motion:reduce){.row{animation:none;opacity:1}}</style>"
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="6" fill="{BG}" stroke="{BORDER}"/>'
        f"{body}</svg>"
    )


ICONS = {  # 16px octicon-style outlines
    "star": "M8 .8l2.2 4.6 5 .7-3.6 3.5.9 5L8 12.2 3.5 14.6l.9-5L.8 6.1l5-.7z",
    "commit": "M8 5a3 3 0 110 6 3 3 0 010-6zM0 8h5m6 0h5",
    "pr": "M4 3a1.5 1.5 0 100 .1M4 4.5v7M4 13a1.5 1.5 0 100 .1M12 13a1.5 1.5 0 100 .1M12 11.5V6a2 2 0 00-2-2H7m1.5-2L7 4l1.5 2",
    "issue": "M8 1.5a6.5 6.5 0 110 13 6.5 6.5 0 010-13zM8 7.2a.8.8 0 110 1.6.8.8 0 010-1.6z",
    "repo": "M3 1.5h10v11H4.5A1.5 1.5 0 003 14V1.5zM3 14a1.5 1.5 0 001.5 1.5H13v-3",
}


def stats_card(s: dict, login: str) -> str:
    level, pct = rank(s)
    year = dt.date.today().year
    rows = [
        ("star", "Total Stars Earned", s["stars"]),
        ("commit", f"Total Commits ({year})", s["commits"]),
        ("pr", "Total PRs", s["prs"]),
        ("issue", "Total Issues", s["issues"]),
        ("repo", "Contributed to (last year)", s["contributed"]),
    ]
    body = [f'<text x="25" y="36" fill="{ACCENT}" font-size="17" font-weight="600">{escape(s["name"])}\'s GitHub Stats</text>']
    for i, (icon, label, value) in enumerate(rows):
        y = 74 + i * 26
        body.append(
            f'<g class="row" style="animation-delay:{150 + i * 120}ms">'
            f'<path transform="translate(25 {y - 12})" d="{ICONS[icon]}" fill="none" stroke="{ACCENT}" stroke-width="1.2" stroke-linejoin="round"/>'
            f'<text x="50" y="{y}" fill="{FG}" font-size="13" font-weight="600">{label}:</text>'
            f'<text x="250" y="{y}" fill="{FG}" font-size="13" font-weight="600" class="m">{value:,}</text></g>'
        )
    r, cx, cy = 40, 380, 118
    circ = 2 * math.pi * r
    done = circ * (1 - pct / 100)
    body.append(
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{SURFACE}" stroke-width="6"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{ACCENT}" stroke-width="6" stroke-linecap="round" '
        f'transform="rotate(-90 {cx} {cy})" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ:.1f}">'
        f'<animate attributeName="stroke-dashoffset" to="{circ - done:.1f}" dur="1.2s" fill="freeze" begin="0.2s"/></circle>'
        f'<text x="{cx}" y="{cy + 9}" text-anchor="middle" fill="{FG}" font-size="26" font-weight="700">{level}</text>'
    )
    return frame(467, 200, "".join(body), f"{s['name']}'s GitHub stats, rank {level}")


def streak_card(s: dict) -> str:
    total, first, (cur, cs, ce), (lng, ls, le) = streaks(s["days"])
    today = dt.date.today()
    cols = [(82, total, "Total Contributions", f"{fmt(first)} - Present"),
            (247, cur, "Current Streak", f"{fmt_short(cs)} - {fmt_short(ce)}" if cur else "Start one today"),
            (412, lng, "Longest Streak", f"{fmt_short(ls)} - {fmt_short(le)}" if lng else "")]
    body = [f'<line x1="165" y1="28" x2="165" y2="172" stroke="{LINE}"/>',
            f'<line x1="330" y1="28" x2="330" y2="172" stroke="{LINE}"/>']
    for i, (x, value, label, sub) in enumerate(cols):
        delay = 150 + i * 150
        if i == 1:
            body.append(
                f'<circle cx="{x}" cy="71" r="40" fill="none" stroke="{ACCENT}" stroke-opacity=".35" stroke-width="4"/>'
                f'<circle cx="{x}" cy="71" r="40" fill="none" stroke="{ACCENT}" stroke-width="4" stroke-dasharray="62 200" stroke-linecap="round" transform="rotate(-90 {x} 71)"/>'
                f'<text x="{x}" y="83" text-anchor="middle" fill="{FG}" font-size="30" font-weight="700" class="row" style="animation-delay:{delay}ms">{value:,}</text>'
                f'<text x="{x}" y="140" text-anchor="middle" fill="{ACCENT}" font-size="13" font-weight="600">{label}</text>'
                f'<text x="{x}" y="162" text-anchor="middle" fill="{MUTED}" font-size="11">{escape(sub)}</text>'
            )
        else:
            body.append(
                f'<text x="{x}" y="82" text-anchor="middle" fill="{FG}" font-size="30" font-weight="700" class="row" style="animation-delay:{delay}ms">{value:,}</text>'
                f'<text x="{x}" y="112" text-anchor="middle" fill="{FG}" font-size="14">{label}</text>'
                f'<text x="{x}" y="140" text-anchor="middle" fill="{MUTED}" font-size="11">{escape(sub)}</text>'
            )
    return frame(495, 200, "".join(body), f"{total} contributions, current streak {cur}, longest {lng}")


def graph_card(s: dict) -> str:
    today = dt.date.today()
    span = [today - dt.timedelta(days=30 - i) for i in range(31)]
    vals = [s["days"].get(d.isoformat(), 0) for d in span]
    W, H = 1000, 320
    left, right, top, bottom = 60, 30, 60, 60
    pw, ph = W - left - right, H - top - bottom
    peak = max(max(vals), 1)
    step = max(1, math.ceil(peak / 5))
    ymax = step * math.ceil(peak / step)
    X = lambda i: left + pw * i / (len(vals) - 1)
    Y = lambda v: top + ph * (1 - v / ymax)

    pts = [(X(i), Y(v)) for i, v in enumerate(vals)]
    line = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    area = line + f" L{pts[-1][0]:.1f} {top + ph} L{pts[0][0]:.1f} {top + ph}Z"
    length = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))

    body = [f'<text x="{W/2}" y="34" text-anchor="middle" fill="{FG}" font-size="16" font-weight="600">'
            f'{escape(s["name"])}\'s Contribution Graph</text>',
            ]
    for v in range(0, ymax + 1, step):
        y = Y(v)
        body.append(f'<line x1="{left}" y1="{y:.1f}" x2="{W - right}" y2="{y:.1f}" stroke="{SURFACE}"/>'
                    f'<text x="{left - 12}" y="{y + 4:.1f}" text-anchor="end" fill="{MUTED}" font-size="11" class="m">{v}</text>')
    for i, d in enumerate(span):
        body.append(f'<text x="{X(i):.1f}" y="{top + ph + 20}" text-anchor="middle" fill="{MUTED}" font-size="10" class="m">{d.day}</text>')
    body.append(f'<text x="{W/2}" y="{H - 14}" text-anchor="middle" fill="{FG}" font-size="12" font-weight="600">Days</text>'
                f'<text transform="translate(18 {top + ph/2}) rotate(-90)" text-anchor="middle" fill="{FG}" font-size="12" font-weight="600">Contributions</text>')
    body.append(f'<path d="{area}" fill="{ACCENT}" fill-opacity=".07" opacity="0"><animate attributeName="opacity" to="1" dur=".8s" begin="1.2s" fill="freeze"/></path>')
    body.append(f'<path d="{line}" fill="none" stroke="{ACCENT}" stroke-width="2" stroke-linejoin="round" '
                f'stroke-dasharray="{length:.0f}" stroke-dashoffset="{length:.0f}">'
                f'<animate attributeName="stroke-dashoffset" to="0" dur="1.6s" fill="freeze"/></path>')
    for i, (x, y) in enumerate(pts):
        body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="{FG}">'
                    f'<title>{span[i]:%b %-d}: {vals[i]}</title></circle>')
    return frame(W, H, "".join(body), f"Contributions per day, last 31 days")


# ---------------------------------------------------------------- main


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("login")
    ap.add_argument("--demo", action="store_true", help="sample numbers, no network")
    args = ap.parse_args()

    if args.demo:
        s = demo(args.login)
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            sys.exit("Set GITHUB_TOKEN (or use --demo).")
        s = fetch(args.login, token)

    ASSETS.mkdir(exist_ok=True)
    (ASSETS / "stats.svg").write_text(stats_card(s, args.login))
    (ASSETS / "streak.svg").write_text(streak_card(s))
    (ASSETS / "graph.svg").write_text(graph_card(s))
    print("wrote", *(f"assets/{n}" for n in ("stats.svg", "streak.svg", "graph.svg")))


if __name__ == "__main__":
    main()
