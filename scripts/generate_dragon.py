"""Original animated contribution dragon. Standard-library only."""
import calendar
import json
import os
from datetime import date, timedelta
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount } }
      }
    }
  }
}
"""

def fetch():
    request = Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {
            "login": os.environ["GITHUB_REPOSITORY_OWNER"]}}).encode(),
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Content-Type": "application/json",
                 "User-Agent": "profile-contribution-dragon"},
    )
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError("GitHub GraphQL reported an error: " + str(result["errors"]))
    return result["data"]["user"]["contributionsCollection"]["contributionCalendar"]

def render(data, dark=True, demo=False):
    weeks = data["weeks"]
    if not 1 <= len(weeks) <= 54:
        raise ValueError("Unexpected number of contribution weeks")
    all_days = [d for week in weeks for d in week["contributionDays"]]
    if not all_days:
        raise ValueError("Contribution calendar is empty")
    peak = max((d["contributionCount"] for d in all_days), default=0)
    width, height = 1100, 330
    left, top, step, cell = 115, 174, 17, 13
    xfirst = left + cell/2
    xlast = left + (len(weeks)-1)*step + cell/2
    start, end = xfirst-42, xlast-42
    ydragon = 103
    bg = "#071120" if dark else "#f1f7ff"
    border = "#263b57" if dark else "#b9d1ec"
    text = "#e2e8f0" if dark else "#172f51"
    muted = "#94a3b8" if dark else "#48617f"
    colors = ["#182841","#173862","#1d4ed8","#38bdf8","#a5f3fc"] if dark else ["#dfe9f6","#c0defa","#7bb8f3","#2c72d8","#173f9e"]
    accent = "#38bdf8" if dark else "#2563eb"
    title = "Contribution dragon" + (" — sample data" if demo else "")
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{title}</title>',
        '<desc id="desc">An original blue dragon flies over the GitHub contribution calendar, breathing fire as occupied days glow. Each base cell reflects the number of daily contributions.</desc>',
        '<defs>',
        '<linearGradient id="body" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#a5f3fc"/><stop offset=".45" stop-color="#38bdf8"/><stop offset="1" stop-color="#1d4ed8"/></linearGradient>',
        '<linearGradient id="wing" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#2563eb"/><stop offset="1" stop-color="#142a63"/></linearGradient>',
        '<linearGradient id="fire" x1="0" y1="0" x2="0.8" y2="1"><stop stop-color="#fff3ad"/><stop offset=".36" stop-color="#fbbf24"/><stop offset=".7" stop-color="#f97316"/><stop offset="1" stop-color="#ef4444" stop-opacity=".15"/></linearGradient>',
        '<radialGradient id="glow"><stop stop-color="#fbbf24" stop-opacity=".85"/><stop offset="1" stop-color="#f97316" stop-opacity="0"/></radialGradient>',
        '<style>@media(prefers-reduced-motion:reduce){.motion{display:none}}</style>',
        '</defs>',
        f'<rect width="{width-2}" height="{height-2}" x="1" y="1" rx="16" fill="{bg}" stroke="{border}"/>',
        f'<g font-family="Segoe UI,Arial,sans-serif"><text x="26" y="35" fill="{text}" font-size="22" font-weight="700">Contribution activity</text>',
        f'<text x="26" y="56" fill="{muted}" font-size="12">{"SAMPLE DATA / PREVIEW" if demo else "GitHub contribution calendar · past year"}</text>',
        f'<text x="1072" y="33" text-anchor="end" font-size="24" font-weight="700" fill="{accent}">{data["totalContributions"]:,}</text>',
        f'<text x="1072" y="53" text-anchor="end" font-size="11" fill="{muted}">contributions</text></g>',
    ]
    # Month and weekday labels reflect the actual calendar.
    months = set()
    for i, w in enumerate(weeks):
        for d in w["contributionDays"]:
            dt = date.fromisoformat(d["date"])
            key = (dt.year, dt.month)
            if key not in months:
                months.add(key)
                if i != 0 or dt.day <= 7:
                    out.append(f'<text x="{left+i*step}" y="162" fill="{muted}" font-family="Arial" font-size="10">{calendar.month_abbr[dt.month]}</text>')
    for row, label in [(1,"Mon"),(3,"Wed"),(5,"Fri")]:
        out.append(f'<text x="{left-12}" y="{top+row*step+10}" fill="{muted}" font-family="Arial" font-size="11" text-anchor="end">{label}</text>')
    for i, w in enumerate(weeks):
        for d in w["contributionDays"]:
            count = d["contributionCount"]
            level = 0 if count == 0 else min(4, max(1, (count*4+max(1,peak)-1)//max(1,peak)))
            x, y = left+i*step, top+d["weekday"]*step
            label = escape(f'{d["date"]}: {count} contributions')
            out.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{colors[level]}"><title>{label}</title></rect>')
            if count:
                # The same timing drives the dragon's approach and each occupied column's heat.
                t = .04 + .87*i/max(1,len(weeks)-1)
                a, b, c = max(.001,t-.012), t, min(.975,t+.028)
                out.append(f'<rect class="motion" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="#fb923c" opacity="0">'
                           f'<animate attributeName="opacity" dur="20s" repeatCount="indefinite" values="0;0;.95;.3;.3;0" keyTimes="0;{a:.5f};{b:.5f};{c:.5f};.985;1"/></rect>')
    # Original vector dragon; all drawing coordinates relative to a traveling origin.
    out.append(f'<g class="motion" transform="translate({start} {ydragon})">')
    out.append(f'<animateTransform attributeName="transform" type="translate" values="{start} {ydragon};{start} {ydragon};{end} {ydragon};{end} {ydragon};{start} {ydragon}" keyTimes="0;.04;.91;.985;1" dur="20s" repeatCount="indefinite"/>')
    out.append('<animate attributeName="opacity" values="1;1;1;0;0;1" keyTimes="0;.04;.91;.985;.995;1" dur="20s" repeatCount="indefinite"/>')
    # Fire from the tilted snout, with a flickering core and falling embers.
    out += [
        '<g transform="translate(43 14)"><ellipse cx="0" cy="69" rx="22" ry="85" fill="url(#glow)" opacity=".7"/>',
        '<g><animateTransform attributeName="transform" type="scale" values="1 .86;1.08 1.05;.92 .92;1 .86" dur=".45s" repeatCount="indefinite"/>',
        '<path d="M-3 -4 Q-13 5 -9 22 Q7 44 -7 69 Q-15 92 1 124 Q8 96 16 84 Q23 67 10 48 Q3 28 8 17 Q14 5 -3 -4Z" fill="url(#fire)"/>',
        '<path d="M-1 1 Q-6 16 3 30 Q9 50 1 79 Q18 58 9 37 Q3 22 6 15Z" fill="#fff7bc" opacity=".92"/></g>',
        '<circle cx="-9" cy="45" r="2.2" fill="#fbbf24"><animate attributeName="cy" values="20;133" dur=".7s" repeatCount="indefinite"/><animate attributeName="opacity" values="1;0" dur=".7s" repeatCount="indefinite"/></circle>',
        '<circle cx="12" cy="50" r="2" fill="#fb923c"><animate attributeName="cy" values="24;145" begin=".25s" dur=".9s" repeatCount="indefinite"/><animate attributeName="opacity" values="1;0" begin=".25s" dur=".9s" repeatCount="indefinite"/></circle></g>',
        # Far wing, tail, silhouette, then near wing.
        '<path d="M-15 2 C-33 -13 -42 -26 -39 -43 Q-19 -30 -8 -15 L10 -27 8 2Z" fill="#172d68" stroke="#60a5fa" stroke-width="1.2"/>',
        '<path d="M-20 9 Q-44 15 -63 3 Q-80 -9 -72 -22 Q-68 -9 -59 -7 L-62 -14 -49 -7 -54 -2 Q-37 7 -21 -1Z" fill="url(#body)" stroke="#174d9f" stroke-width="1.3"/>',
        '<path d="M-32 5 Q-34 -8 -18 -12 C-3 -16 5 -6 15 -6 Q22 -6 24 -17 Q28 -25 35 -20 Q43 -15 46 -1 L51 9 44 16 33 11 27 4 Q16 20 0 18 Q-12 18 -22 13Z" fill="url(#body)" stroke="#1d4ed8" stroke-width="1.5"/>',
        '<path d="M27 -16 L22 -29 34 -22 41 -26 41 -16Z" fill="#c7efff" stroke="#2563eb" stroke-width="1"/>',
        '<path d="M37 -5 L41 -4" stroke="#fff" stroke-width="3" stroke-linecap="round"/><circle cx="40" cy="-4" r="1.2" fill="#071120"/>',
        '<path d="M43 5 L49 8" stroke="#10274e" stroke-width="1.4" stroke-linecap="round"/>',
        '<path d="M-14 14 L-19 23 -11 22 -7 16 M5 17 L9 25 15 23 12 15" fill="none" stroke="#60a5fa" stroke-width="2.8" stroke-linecap="round"/>',
        '<g><animateTransform attributeName="transform" type="rotate" values="-12 -5 -7;18 -5 -7;-12 -5 -7" dur=".7s" repeatCount="indefinite"/>',
        '<path d="M-4 -8 C-18 -27 -28 -48 -22 -55 Q-4 -42 7 -30 Q20 -37 39 -37 Q19 -19 11 -9 L1 -1 -8 -4Z" fill="url(#wing)" stroke="#38bdf8" stroke-width="1.5" stroke-linejoin="round"/>',
        '<path d="M-4 -8 L-22 -55 M-4 -8 L7 -30 M-4 -8 L39 -37" stroke="#60a5fa" stroke-opacity=".75" stroke-width="1" fill="none"/></g>',
        '<path d="M-24 -10 L-20 -18 -14 -12 -10 -18 -4 -12" fill="#93c5fd" stroke="#2563eb" stroke-width=".8"/>',
        '</g>'
    ]
    out.append(f'<g font-family="Arial" font-size="11" fill="{muted}"><text x="26" y="309">Less</text>')
    for i, color in enumerate(colors):
        out.append(f'<rect x="{62+i*18}" y="298" width="13" height="13" rx="3" fill="{color}"/>')
    out.append(f'<text x="158" y="309">More</text><text x="1073" y="309" text-anchor="end">{"Preview only" if demo else "Daily contribution data"}</text></g></svg>')
    return "\n".join(out)

if __name__ == "__main__":
    data = fetch()
    Path("dist").mkdir(exist_ok=True)
    for filename, dark in [("dragon.svg", False), ("dragon-dark.svg", True)]:
        Path("dist",filename).write_text(render(data,dark), encoding="utf-8")
