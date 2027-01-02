"""Atlantis contribution city. Python 3.11+, requests for live queries only."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from getpass import getpass
import math
from html import escape
import json
import logging
import os
from pathlib import Path
import random
import re
import sys
from tempfile import NamedTemporaryFile
import time
from xml.etree import ElementTree as ET

LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
SCENARIOS = ("balanced", "sparse", "dense", "empty", "single")
FILES = ("atlantis.svg", "atlantis-dark.svg")
PERIOD = 16
QUERY = """query Atlantis($login:String!, $start:DateTime!, $end:DateTime!) {
  user(login:$login) {
    contributionsCollection(from:$start, to:$end) {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount contributionLevel color } }
      }
    }
  }
}"""


@dataclass(frozen=True)
class Day:
    date: date
    count: int
    level: int
    week: int
    row: int


@dataclass(frozen=True)
class Tower:
    week: int
    start: date
    total: int
    x: float
    height: float
    width: float
    peak: bool
    at: float
    level: int


@dataclass
class Plan:
    days: list[Day]
    towers: list[Tower]
    total: int
    active: int
    peak: int
    seed: int


def parse_calendar(raw: dict, start: date, end: date) -> list[Day]:
    """Use Sunday columns, even when the 364 dates occupy 53 calendar columns."""
    try:
        by_date = {}
        origin = start - timedelta(days=(start.weekday()+1) % 7)
        for week in raw["weeks"]:
            for item in week["contributionDays"]:
                day = date.fromisoformat(item["date"])
                if not start <= day <= end:  # padded edges
                    continue
                w, r = divmod((day-origin).days, 7)
                n = item["contributionCount"]
                level = LEVELS.index(item["contributionLevel"])
                if (type(n) is not int or n < 0 or bool(level) != bool(n)
                        or item["weekday"] != r or day in by_date):
                    raise ValueError("Inconsistent day")
                by_date[day] = Day(day, n, level, w, r)
        days = [by_date[start + timedelta(days=i)] for i in range((end-start).days+1)]
        if len(days) != 364 or sum(d.count for d in days) != raw["totalContributions"]:
            raise ValueError("Incomplete contribution total")
        return days
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise ValueError("Invalid or incomplete GitHub calendar. Previous SVGs retained.") from exc


def fetch(username: str, token: str, now: datetime | None = None) -> list[Day]:
    if not token:
        raise ValueError("Set GITHUB_TOKEN, use --prompt-token or choose --mock.")
    import requests
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    start = (now-timedelta(days=363)).replace(hour=0, minute=0, second=0, microsecond=0)
    payload = {"query": QUERY, "variables": {"login": username,
               "start": start.isoformat(), "end": now.isoformat()}}
    for attempt in range(3):
        try:
            response = requests.post("https://api.github.com/graphql", json=payload,
                                     headers={"Authorization": f"Bearer {token}"},
                                     timeout=(6, 25), allow_redirects=False)
        except requests.RequestException:
            if attempt == 2:
                raise ValueError("GitHub network failure after three attempts.") from None
        else:
            status = response.status_code
            if status == 200:
                try:
                    result = response.json()
                    if result.get("errors"):
                        kind = result["errors"][0].get("type", "")
                        reason = kind if kind in {"RATE_LIMITED", "FORBIDDEN", "NOT_FOUND"} else "query rejected"
                        raise ValueError(f"GitHub GraphQL error ({reason}). Check login, token and quota.")
                    raw = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
                except (KeyError, TypeError, IndexError, AttributeError, requests.JSONDecodeError):
                    raise ValueError("Unexpected GraphQL response or unknown user.") from None
                return parse_calendar(raw, start.date(), now.date())
            if status == 429 or response.headers.get("X-RateLimit-Remaining") == "0":
                raise ValueError("GitHub rate limit reached. Retry after quota reset.")
            if status not in (408, 500, 502, 503, 504) or attempt == 2:
                raise ValueError(f"GitHub HTTP {status}. Verify access and try again.")
        time.sleep(2**attempt)
    raise ValueError("GitHub unavailable.")



def from_counts(start: date, counts: list[int]) -> list[Day]:
    """Reproduce the existing city's relative palette for snapshots lacking API levels."""
    if (not 1 <= len(counts) <= 371 or
            any(type(n) is not int or n < 0 for n in counts)):
        raise ValueError("Invalid daily counts")
    peak = max(counts) or 1
    offset = (start.weekday()+1)%7
    days = []
    for i,n in enumerate(counts):
        week,row=divmod(i+offset,7)
        days.append(Day(start+timedelta(days=i),n,math.ceil(4*n/peak),week,row))
    if days[-1].week >= 53:
        raise ValueError("The chart accepts at most 53 Sunday columns.")
    return days


def mock_days(scenario: str="balanced", seed: int=42) -> list[Day]:
    rng=random.Random(seed)
    counts=[]
    for i in range(364):
        w,r=divmod(i,7)
        n=0
        if scenario=="dense":
            n=rng.randint(1,22)
        if scenario=="sparse" and i in (14,266,315,317,318,319,320):
            n=rng.randint(1,8)
        if scenario=="single" and i==212:
            n=17
        if scenario=="balanced" and w in (1,6,10,11,18,21,23,24,27,32,34,36,41,42,45,47,49):
            n=rng.randint(0,2+w%14) if r in (1,3,4,5) else 0
        counts.append(n)
    return from_counts(date(2026,1,4),counts)


def plan(days: list[Day], seed: int=42) -> Plan:
    """One tower per active week, ordered oldest to newest, including partial weeks."""
    totals=Counter()
    origin=days[0].date-timedelta(days=days[0].row)
    for d in days:
        if d.count:
            totals[d.week]+=d.count
    peak=max(totals.values(),default=0)
    n=len(totals)
    stride=min(154.,922/max(1,n-1))
    towers=[]
    for i,(w,total) in enumerate(sorted(totals.items())):
        k=math.sqrt(total/peak)
        x=600+(i-(n-1)/2)*stride
        width=min(102,stride*.94)*(0.68+0.32*k)
        height=46+144*k
        # Match the scanning lamp's projected axis at the top of the raised tower.
        # In a dense skyline, limit how far roof height can shift a scan.
        # This preserves chronological order even between extreme neighbours.
        correction=max(-.18*stride,min(.18*stride,.39*(height-118)))
        at=(x+190-53-.39*86+correction)/100
        level=max(d.level for d in days if d.week==w)
        towers.append(Tower(w,origin+timedelta(days=w*7),total,x,height,width,total==peak,at,level))
    return Plan(days,towers,sum(totals.values()),sum(d.count>0 for d in days),peak,seed)


def validate(data: bytes, live: bool = False) -> None:
    if len(data) >= 500_000:
        raise ValueError("SVG reaches 500 KB limit.")
    source = data.decode("utf-8")
    if re.search(r"<!|<\?|@import|@font-face|javascript:|data:|\\|/\*|var\(", source, re.I):
        raise ValueError("Unsafe SVG content")
    root = ET.fromstring(data)
    ns = "{http://www.w3.org/2000/svg}"
    if root.tag != ns+"svg" or (live and root.get("data-source") != "github"):
        raise ValueError("Expected a generated SVG with the correct provenance.")
    allowed = set(("svg title desc defs linearGradient radialGradient stop style path "
                   "circle ellipse g rect use text clipPath filter feGaussianBlur feComponentTransfer feFuncA feOffset feMerge feMergeNode").split())
    ids, refs = set(), set()
    for node in root.iter():
        if not node.tag.startswith(ns) or node.tag[len(ns):] not in allowed:
            raise ValueError("Unexpected SVG element")
        if "id" in node.attrib:
            key = node.get("id")
            if key in ids:
                raise ValueError("Duplicate SVG ID")
            ids.add(key)
        for attr, value in node.attrib.items():
            name = attr.split("}")[-1].lower()
            if name.startswith("on") or name in ("src", "base") or "://" in value:
                raise ValueError("External asset or event attribute")
            if name == "href":
                if not re.fullmatch(r"#[a-zA-Z0-9_-]+", value):
                    raise ValueError("External reference")
                refs.add(value[1:])
    for ref in re.findall(r"url\s*\(([^)]*)\)", source, re.I):
        if not re.fullmatch(r"#[a-zA-Z0-9_-]+", ref):
            raise ValueError("External paint reference")
        refs.add(ref[1:])
    if refs-ids or "@keyframes" not in source or "prefers-reduced-motion" not in source:
        raise ValueError("Incomplete SVG or broken reference")


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        stage = Path(tmp.name)
        try:
            tmp.write(data)
        except BaseException:
            tmp.close()
            stage.unlink(missing_ok=True)
            raise
    try:
        stage.replace(path)
    finally:
        stage.unlink(missing_ok=True)


def preview(p: Plan, label: str, images: list[bytes], folder: Path, page: Path) -> bytes:
    from urllib.parse import quote
    cards = ""
    for i, name in enumerate(FILES):
        try:
            url = quote(Path(os.path.relpath((folder/name).resolve(), page.resolve().parent)).as_posix())
        except ValueError:  # Windows drives differ
            url = (folder/name).resolve().as_uri()
        theme = ("Light", "Dark")[i]
        cards += (f'<figure class="{theme}"><figcaption>{theme} &nbsp; / &nbsp; '
                  f'{len(images[i]):,} bytes</figcaption><img src="{escape(url)}" '
                  f'alt="{theme} contribution calendar with the submerged city of Atlantis"></figure>')
    return preview_page(p, label, cards)



def preview_page(p: Plan, label: str, cards: str) -> bytes:
    body = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Atlantis · TNMY</title>
<style>
body{background:#041321;color:#f0fbff;font:16px/1.55 system-ui,sans-serif;margin:0}
main{max-width:1160px;padding:3vw;margin:auto}h1{font-size:clamp(30px,4vw,42px);margin:4px 0;letter-spacing:-.04em}
small{color:#59ebd7}small,figcaption{font:600 13px monospace;letter-spacing:.05em}
p{color:#a6c9d5;margin:8px 0 20px}
figure{border-radius:12px;margin:18px 0;padding:14px;border:1px solid #254256}
.Dark{background:#0d1117}.Light{background:#fff;color:#334155}img{display:block;width:100%;margin-top:12px}
</style><main><small>TNMY &nbsp; / &nbsp; """ + escape(label)
    return (body + f"""</small><h1>Atlantis</h1><p>{p.days[0].date:%d %b %Y} to {p.days[-1].date:%d %b %Y}
 &nbsp;·&nbsp; {p.total:,} contributions &nbsp;·&nbsp; {len(p.towers)} active weeks &nbsp;·&nbsp; 16-second loop</p>
<p>Each active week raises one tower. Its height follows the square root of the weekly count.
Follow the gold submarine to see the dates light up below. The trident marks the busiest week. Each tower sends out one to four sonar rings according to its highest daily level.</p>
{cards}<p>Both themes use regular HTML images. Reduced motion shows a still city.</p></main></html>""").encode()


def main(argv: list[str] | None = None) -> int:
    from ocean import render
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--username", default=os.getenv("GITHUB_ACTOR") or "tn-cera")
    cli.add_argument("--output-dir", type=Path, default=Path("dist"))
    cli.add_argument("--preview", type=Path, default=Path("preview.html"))
    cli.add_argument("--no-preview", action="store_true")
    cli.add_argument("--seed", type=int, default=42)
    cli.add_argument("--scenario", choices=SCENARIOS)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--snapshot",type=Path)
    for opt in ("mock", "validate", "prompt-token"):
        mode.add_argument("--"+opt, action="store_true")
    cli.add_argument("--require-live", action="store_true")
    args = cli.parse_args(argv)
    if args.scenario and not args.mock:
        cli.error("--scenario requires --mock")
    if (args.mock or args.snapshot) and args.require_live:
        cli.error("Publishing requires the GitHub API.")
    if not re.fullmatch(r"[a-zA-Z0-9-]{1,39}", args.username):
        cli.error("Invalid GitHub username")
    paths = [args.output_dir/n for n in FILES]
    if args.validate:
        for path in paths:
            data = path.read_bytes()
            validate(data, args.require_live)
            logging.info("Validated %s (%d bytes)", path, len(data))
        return 0
    if args.snapshot:
        raw=json.loads(args.snapshot.read_text(encoding="utf-8"))
        days=from_counts(date.fromisoformat(raw["start"]),raw["counts"])
        label="SNAPSHOT / "+args.username
    elif args.mock:
        label = "MOCK / " + (args.scenario or "balanced")
        days = mock_days(args.scenario or "balanced", args.seed)
    else:
        label = "GITHUB / " + args.username
        if args.prompt_token and not sys.stdin.isatty():
            raise ValueError("Use an interactive terminal for --prompt-token.")
        token = getpass("GitHub read token (hidden): ") if args.prompt_token else os.getenv("GITHUB_TOKEN", "")
        days = fetch(args.username, token)
    p = plan(days,args.seed)
    origin = "mock" if args.mock else "snapshot" if args.snapshot else "github"
    images = [render(p, dark, origin).encode() for dark in (False, True)]
    for data in images:
        validate(data, live=origin=="github")
    artifacts = dict(zip(paths, images))
    if not args.no_preview:
        if args.preview.suffix.lower() != ".html":
            cli.error("Use an .html preview path")
        artifacts[args.preview] = preview(p, label, images, args.output_dir, args.preview)
    before = {path: path.read_bytes() if path.exists() else None for path in artifacts}
    written = []
    try:
        for path, data in artifacts.items():
            atomic_write(path, data)
            written.append(path)
    except OSError:
        for path in reversed(written):
            if before[path] is None:
                path.unlink(missing_ok=True)
            else:
                atomic_write(path, before[path])
        raise
    logging.info("%s | contributions %d | towers %d", label, p.total, len(p.towers))
    for path, img in zip(paths, images):
        logging.info("%s (%d bytes)", path, len(img))
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        sys.exit(main())
    except (ValueError, OSError, ImportError, KeyError, TypeError, ET.ParseError) as error:
        logging.error("%s", error)
        sys.exit(1)
