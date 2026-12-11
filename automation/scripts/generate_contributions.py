#!/usr/bin/env python3
"""Generate assets/contributions.svg (a themed contribution heatmap) from GitHub data.

Runs inside GitHub Actions (see .github/workflows/contributions.yml). Uses only the
Python standard library. For a local preview without a token:  python scripts/generate_contributions.py --sample
"""
import json, os, random, sys, urllib.request

USER = os.environ.get("GH_USER", "pv-verma")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "contributions.svg")

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionLevel contributionCount date } }
      }
    }
  }
}
"""
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
COLORS = ["#0b1a0f", "#0e5a1e", "#12801f", "#16a32a", "#22e83a"]
FONT = "font-family=\"'JetBrains Mono','SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace\""


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "profile-readme"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[LEVELS[d["contributionLevel"]] for d in w["contributionDays"]] for w in cal["weeks"]]
    return cal["totalContributions"], weeks


def sample():
    rnd = random.Random(7)
    weeks = []
    for c in range(53):
        col = []
        for r in range(7):
            if c < 36:
                col.append(1 if rnd.random() < 0.03 else 0)
            else:
                col.append(rnd.choice([0, 1, 2, 2, 3, 3, 4]) if rnd.random() < 0.8 else 0)
        weeks.append(col)
    return 368, weeks


def render(total, weeks):
    w, pitch, cell = 1000, 17, 13
    gx, gy = 46, 128
    h = gy + 7 * pitch + 40
    cells = []
    for c, col in enumerate(weeks):
        for r, lvl in enumerate(col):
            cells.append(f'<rect x="{gx + c * pitch}" y="{gy + r * pitch}" width="{cell}" height="{cell}" rx="3" fill="{COLORS[lvl]}"/>')
    legend_x = w - 250
    legend = (f'<text x="{legend_x}" y="64" font-size="12" fill="#4ade80">Less</text>' +
              "".join(f'<rect x="{legend_x + 40 + i * 20}" y="53" width="13" height="13" rx="3" fill="{COLORS[i]}"/>' for i in range(5)) +
              f'<text x="{legend_x + 150}" y="64" font-size="12" fill="#4ade80">More</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" {FONT}>
<defs><radialGradient id="g1" cx="12%" cy="0%" r="55%"><stop offset="0" stop-color="#0c8a1c" stop-opacity=".5"/><stop offset="1" stop-color="#0c8a1c" stop-opacity="0"/></radialGradient>
<clipPath id="c"><rect width="{w}" height="{h}" rx="22"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="#050a06"/><rect width="{w}" height="{h}" fill="url(#g1)"/></g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="22" fill="none" stroke="#14802f" stroke-width="1.2"/>
<text x="46" y="70" font-size="32" font-weight="800" fill="#22c55e">Contribution Activity</text>
<text x="48" y="98" font-size="13" font-weight="700" fill="#4ade80">{total} contributions in the last year</text>
{legend}
{"".join(cells)}
</svg>'''


def main():
    if "--sample" in sys.argv:
        total, weeks = sample()
    else:
        total, weeks = fetch()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(total, weeks))
    print(f"Wrote {OUT} ({total} contributions)")


if __name__ == "__main__":
    main()
