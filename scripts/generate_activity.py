"""Generate a locally hosted 30-day contribution chart from GitHub GraphQL."""
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
import json
import math
import os
import urllib.request

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""

def fetch_calendar():
    now = datetime.now(timezone.utc)
    start = (now - timedelta(days=29)).replace(hour=0, minute=0, second=0, microsecond=0)
    payload = json.dumps({
        "query": QUERY,
        "variables": {"login": os.environ["GITHUB_REPOSITORY_OWNER"],
                      "from": start.isoformat(), "to": now.isoformat()}
    }).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=payload, headers={
        "Authorization": "Bearer " + os.environ["GH_TOKEN"],
        "Content-Type": "application/json",
        "User-Agent": "tn-cera-profile-activity"
    })
    with urllib.request.urlopen(req, timeout=30) as response:
        data = json.load(response)
    if data.get("errors"):
        raise RuntimeError("GitHub GraphQL returned an error: " + str(data["errors"]))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}
    dates = [(start.date() + timedelta(days=i)).isoformat() for i in range(30)]
    if any(date not in days for date in dates):
        raise RuntimeError("GitHub did not return the full requested contribution period")
    return [(date, int(days[date])) for date in dates]

def render(days):
    if len(days) != 30:
        raise ValueError("Expected 30 daily values")
    max_value = max(v for _, v in days)
    step = max(1, math.ceil(max_value / 4))
    ymax = step * 4
    left, right, top, bottom = 76, 944, 80, 220
    points = [(left + i*(right-left)/29, bottom - v*(bottom-top)/ymax) for i, (_, v) in enumerate(days)]
    coords = " ".join(f"{x:.2f},{y:.2f}" for x,y in points)
    area = f"M{left},{bottom} L" + " L".join(f"{x:.2f},{y:.2f}" for x,y in points) + f" L{right},{bottom} Z"
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="980" height="292" viewBox="0 0 980 292" role="img" aria-labelledby="title desc">',
           '<title id="title">GitHub contribution activity over the last 30 days</title>',
           '<desc id="desc">Daily contributions available to the workflow token. Total: '+str(sum(v for _,v in days))+'.</desc>',
           '<defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2563eb" stop-opacity=".45"/><stop offset="1" stop-color="#2563eb" stop-opacity=".04"/></linearGradient></defs>',
           '<rect x="1" y="1" width="978" height="290" rx="16" fill="#071122" stroke="#253952"/>',
           '<g font-family="Segoe UI, Arial, sans-serif">',
           '<text x="30" y="32" fill="#22d3ee" font-size="12" letter-spacing="2">TN-CERA / CONTRIBUTION ACTIVITY</text>',
           '<text x="30" y="56" fill="#e2e8f0" font-size="17" font-weight="bold">Last 30 days</text>',
           f'<text x="944" y="40" text-anchor="end" fill="#38bdf8" font-size="24" font-weight="bold">{sum(v for _,v in days):,}</text>',
           '<text x="944" y="56" text-anchor="end" fill="#94a3b8" font-size="11">CONTRIBUTIONS</text>']
    for i in range(5):
        y = bottom - i*(bottom-top)/4
        out += [f'<path d="M{left} {y:.2f}H{right}" stroke="#233650" stroke-width="1"/>',
                f'<text x="{left-14}" y="{y+4:.2f}" text-anchor="end" fill="#94a3b8" font-size="11">{i*step}</text>']
    out += [f'<path d="{area}" fill="url(#area)"/>',
            f'<polyline points="{coords}" fill="none" stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>']
    for (date,value),(x,y) in zip(days,points):
        out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.8" fill="#22d3ee"><title>{escape(date)}: {value} contributions</title></circle>')
    for i in (0,6,12,18,24,29):
        date = datetime.strptime(days[i][0],"%Y-%m-%d")
        x = points[i][0]
        anchor = "start" if i == 0 else ("end" if i==29 else "middle")
        out.append(f'<text x="{x:.2f}" y="241" text-anchor="{anchor}" font-size="11" fill="#94a3b8">{date.strftime("%b %d")}</text>')
    out.append('<text x="30" y="272" font-size="11" fill="#94a3b8">Source: GitHub contribution calendar · Daily refresh</text></g></svg>')
    return "\n".join(out)

if __name__ == "__main__":
    path = Path("dist/activity.svg")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(fetch_calendar()), encoding="utf-8")
