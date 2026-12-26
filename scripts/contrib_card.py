#!/usr/bin/env python3
"""Draws the README contribution card: area graph (left) + activity cross (right)."""
import datetime as dt, json, os, sys, urllib.request
from html import escape

USER = "PraveenBalajiP"
OUT = "docs/assets/svg/contributions.svg"
BG, BORDER, TEXT, MUTED = "#0d1117", "#30363d", "#e6edf3", "#8b949e"
RED, GREEN = "#E62429", "#3fb950"

QUERY = """query($login:String!){ user(login:$login){
  repositories(ownerAffiliations:OWNER, privacy:PUBLIC){ totalCount }
  contributionsCollection{
    totalCommitContributions totalPullRequestContributions
    totalIssueContributions totalPullRequestReviewContributions
    contributionCalendar{ totalContributions
      weeks{ contributionDays{ date contributionCount } } } } } }"""

def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        {"Authorization": f"bearer {os.environ['GH_TOKEN']}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]

def demo():
    start = dt.date.today() - dt.timedelta(days=364)
    days = [{"date": str(start + dt.timedelta(i)), "contributionCount": (i * 7) % 11 * (i // 90) // 2}
            for i in range(365)]
    return {"repositories": {"totalCount": 20}, "contributionsCollection": {
        "totalCommitContributions": 420, "totalPullRequestContributions": 48,
        "totalIssueContributions": 12, "totalPullRequestReviewContributions": 9,
        "contributionCalendar": {"totalContributions": sum(d["contributionCount"] for d in days),
                                 "weeks": [{"contributionDays": days}]}}}

def text(x, y, s, size=10, fill=MUTED, anchor="start", weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(str(s))}</text>')

def line(x1, y1, x2, y2, color=BORDER, width=1):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="round"/>')

def render(user):
    c = user["contributionsCollection"]
    cal = c["contributionCalendar"]
    months = {}
    for week in cal["weeks"]:
        for d in week["contributionDays"]:
            key = d["date"][:7]
            months[key] = months.get(key, 0) + d["contributionCount"]
    keys = sorted(months)[-12:]
    values = [months[k] for k in keys]

    s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 250" width="1000" height="250" '
         'font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif">',
         f'<rect x=".5" y=".5" width="999" height="249" rx="8" fill="{BG}" stroke="{BORDER}"/>']

    # Left: title, stats, monthly graph
    s.append(text(20, 28, f"{USER}'s contributions", 14, RED, weight=600))
    s.append(text(20, 50, f"{cal['totalContributions']} contributions in the last year", 10, TEXT))
    s.append(text(20, 67, f"{user['repositories']['totalCount']} public repos", 10, TEXT))

    x0, x1, top, base = 48, 640, 88, 212
    peak = max(max(values), 4)
    step = -(-peak // 4)
    peak = step * 4
    for i in range(5):
        y = base - (base - top) * i / 4
        s.append(line(x0, y, x1, y, "#21262d"))
        s.append(text(x0 - 8, y + 3, step * i, 9, anchor="end"))
    pts = [(round(x0 + (x1 - x0) * i / max(len(values) - 1, 1), 1),
            round(base - (base - top) * v / peak, 1)) for i, v in enumerate(values)]
    path = " L".join(f"{x},{y}" for x, y in pts)
    s.append(f'<path d="M{pts[0][0]},{base} L{path} L{pts[-1][0]},{base}Z" fill="{RED}" fill-opacity=".25"/>')
    s.append(f'<path d="M{path}" fill="none" stroke="{RED}" stroke-width="2" stroke-linejoin="round"/>')
    for (x, _), k in zip(pts, keys):
        label = dt.date(int(k[:4]), int(k[5:]), 1).strftime("%b")
        s.append(text(x, base + 16, label, 9, anchor="middle"))

    s.append(line(674, 20, 674, 230))

    # Right: activity cross, like the one on a GitHub profile
    parts = [  # name, count, direction x, direction y
        ("Code review", c["totalPullRequestReviewContributions"], 0, -1),
        ("Issues", c["totalIssueContributions"], 1, 0),
        ("Pull requests", c["totalPullRequestContributions"], 0, 1),
        ("Commits", c["totalCommitContributions"], -1, 0)]
    total = sum(p[1] for p in parts) or 1
    top_count = max(p[1] for p in parts) or 1
    cx, cy, r = 837, 125, 70
    s.append(line(cx - r, cy, cx + r, cy, GREEN, 2))
    s.append(line(cx, cy - r, cx, cy + r, GREEN, 2))
    verts = [(round(cx + dx * r * n / top_count, 1), round(cy + dy * r * n / top_count, 1))
             for _, n, dx, dy in parts]
    s.append(f'<polygon points="{" ".join(f"{x},{y}" for x, y in verts)}" fill="{GREEN}" '
             f'fill-opacity=".4" stroke="{GREEN}" stroke-width="2" stroke-linejoin="round"/>')
    for x, y in verts:
        s.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{BG}" stroke="{GREEN}" stroke-width="1.5"/>')
    for name, n, dx, dy in parts:
        pct = f"{round(100 * n / total)}%"
        if dx:  # left and right labels
            x, anchor = cx + dx * (r + 8), "start" if dx > 0 else "end"
            s.append(text(x, cy - 2, pct, 11, TEXT, anchor, 600))
            s.append(text(x, cy + 12, name, 9, anchor=anchor))
        else:   # top and bottom labels
            y = cy + dy * (r + 20)
            s.append(text(cx, y - 4, pct, 11, TEXT, "middle", 600))
            s.append(text(cx, y + 8, name, 9, anchor="middle"))
    s.append("</svg>")
    return "\n".join(s)

if __name__ == "__main__":
    is_demo = "--demo" in sys.argv
    out = "/home/claude/t/demo.svg" if is_demo else OUT
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        f.write(render(demo() if is_demo else fetch()))