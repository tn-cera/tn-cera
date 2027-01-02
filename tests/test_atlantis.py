"""Offline contract tests, including mocked GitHub responses. No credentials needed."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch, Mock
from xml.etree import ElementTree as ET

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"/"atlantis"))
import generate_atlantis as dg
import ocean as scene


def fixture(start=date(2024, 1, 1)):
    weeks = []
    total = 0
    for index in range(364):
        day = start + timedelta(days=index)
        r = (day.weekday()+1) % 7
        if r == 0 or not weeks:
            weeks.append({"contributionDays": []})
        level = index % 5
        weeks[-1]["contributionDays"].append(
            {"date": day.isoformat(), "weekday": r, "contributionCount": level,
             "contributionLevel": dg.LEVELS[level], "color": "#008822"})
        total += level
    return {"weeks": weeks, "totalContributions": total}


def response(status, data):
    r = Mock(status_code=status, headers={})
    r.json.return_value = data
    return r


class CalendarTests(unittest.TestCase):
    start = date(2024, 1, 1)
    end = start + timedelta(days=363)

    def test_partial_weeks_leap_day_and_quartiles(self):
        days = dg.parse_calendar(fixture(), self.start, self.end)
        self.assertEqual((days[0].row, days[-1].week, days[-1].row), (1, 52, 0))
        self.assertEqual(days[59].date, date(2024, 2, 29))
        self.assertEqual([d.level for d in days[:5]], [0,1,2,3,4])

    def test_reject_missing_duplicate_and_bad_level(self):
        for problem in ["missing", "duplicate", "quartile", "weekday", "count", "total"]:
            f = fixture()
            week = f["weeks"][0]["contributionDays"]
            if problem == "missing":
                week.pop()
            elif problem == "duplicate":
                week.append(week[0])
            elif problem == "quartile":
                week[0]["contributionLevel"] = "unknown"
            elif problem == "weekday":
                week[0]["weekday"] = 6
            elif problem == "count":
                week[0]["contributionCount"] = -1
            else:
                f["totalContributions"] = 1
            with self.assertRaises(ValueError):
                dg.parse_calendar(f, self.start, self.end)

    @patch("requests.post")
    def test_graphql_request(self, post):
        raw = {"data": {"user": {"contributionsCollection": {"contributionCalendar": fixture()}}}}
        post.return_value = response(200, raw)
        now = datetime.combine(self.end, datetime.min.time(), timezone.utc)
        self.assertEqual(len(dg.fetch("tn-cera", "dummy", now)), 364)
        opts = post.call_args.kwargs
        self.assertFalse(opts["allow_redirects"])
        self.assertEqual(opts["json"]["variables"]["start"], "2024-01-01T00:00:00+00:00")
        self.assertIn("contributionLevel", opts["json"]["query"])

    @patch("requests.post")
    def test_api_failure_does_not_echo_response(self, post):
        for status, body in [(200, {"errors":[{"message":"do-not-repeat"}]}),
                             (200, {"data":{"user":None}}), (401,{}), (403,{}), (429,{})]:
            post.return_value = response(status,body)
            with self.assertRaises(ValueError) as ctx:
                dg.fetch("tn-cera", "do-not-repeat")
            self.assertNotIn("do-not-repeat", str(ctx.exception))

    @patch("time.sleep")
    @patch("requests.post")
    def test_bounded_retry(self, post, sleep):
        post.side_effect = [requests.Timeout(), response(503, {}), response(502,{})]
        with self.assertRaises(ValueError):
            dg.fetch("tn-cera","dummy")
        self.assertEqual((post.call_count, sleep.call_count), (3,2))

    @patch("requests.post")
    def test_missing_token(self, post):
        with self.assertRaises(ValueError):
            dg.fetch("tn-cera","")
        post.assert_not_called()


class PlanTests(unittest.TestCase):
    def test_reproducible_mock(self):
        self.assertEqual(dg.mock_days(), dg.mock_days())
        self.assertNotEqual(dg.mock_days(), dg.mock_days(seed=17))

    def test_empty_and_single(self):
        empty = dg.plan(dg.mock_days("empty"))
        self.assertEqual((empty.total, empty.towers, empty.peak), (0, [], 0))
        p = dg.plan(dg.mock_days("single"))
        self.assertEqual((p.active, p.peak, p.towers[0].x), (1, 17, 600))
        self.assertTrue(p.towers[0].peak)

    def test_aggregation_height_and_ties(self):
        counts = [0]*364
        counts[1], counts[6], counts[7], counts[32] = 2, 5, 1, 7
        p = dg.plan(dg.from_counts(date(2026,1,4), counts))
        self.assertEqual((p.total, p.active, p.peak), (15, 4, 7))
        self.assertEqual([t.total for t in p.towers], [7,1,7])
        self.assertEqual([t.peak for t in p.towers], [True,False,True])
        self.assertLess(p.towers[1].height, p.towers[0].height)

    def test_tower_levels_follow_github(self):
        for level in range(1,5):
            days = dg.mock_days("empty")
            d = days[-1]
            days[-1] = dg.Day(d.date, 20, level, d.week, d.row)
            p = dg.plan(days)
            self.assertEqual(p.towers[0].level, level)
            tower = scene.tower(scene.Tracks(), p.towers[0], 3)
            self.assertEqual(tower.count('r="25"'), level)

    def test_alternating_extremes_keep_chronological_order(self):
        p = dg.plan(dg.from_counts(date(2024,1,1), [1 if (i+1)//7%2 else 1000 for i in range(364)]))
        self.assertEqual(len(p.towers), 53)
        for a,b in zip(p.towers,p.towers[1:]):
            self.assertGreater(b.at-a.at, .1)
            self.assertGreater(b.x-b.width/2, a.x+a.width/2)

    def test_maximum_density_all_peaks(self):
        days = dg.from_counts(date(2024,1,1), [15]*364)
        p = dg.plan(days)
        for mode in (True, False):
            svg = scene.render(p, mode, "snapshot").encode()
            dg.validate(svg)
            self.assertEqual(svg.count(b'data-week="'), 53)
            with self.assertRaises(ValueError):
                dg.validate(svg, live=True)

    def test_snapshot_levels_and_rejections(self):
        days = dg.from_counts(date(2026,1,4), [0,1,2,3,4])
        self.assertEqual([d.level for d in days], [0,1,2,3,4])
        for counts in ([], [-1], [True], [2.7], [1]*372):
            with self.assertRaises(ValueError):
                dg.from_counts(date(2026,1,4),counts)

    def test_timeline(self):
        for s in dg.SCENARIOS:
            p=dg.plan(dg.mock_days(s))
            self.assertEqual(sum(t.total for t in p.towers),p.total)
            svg=scene.render(p,True,"mock")
            for body in re.findall(r'@keyframes k\d+\{(.*?)\}\.k',svg):
                stops=[float(v) for v in re.findall(r'([\d.]+)%\{',body)]
                self.assertEqual((min(stops),max(stops)),(0,100))
                self.assertEqual(stops,sorted(set(stops)))


class ImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = dg.plan(dg.mock_days())
        cls.svg = scene.render(cls.p, False, "mock").encode()

    def test_all_themes_and_sizes(self):
        for s in dg.SCENARIOS:
            p = dg.plan(dg.mock_days(s))
            light,dark = [scene.render(p, mode, "mock").encode() for mode in [False,True]]
            self.assertNotEqual(light,dark)
            for data in [light,dark]:
                dg.validate(data)
                self.assertLess(len(data),500_000)
                self.assertEqual(data.count(b'href="#day'),364)
                self.assertNotIn(b'http',data.split(b'2000/svg"')[1])

    def test_deterministic_and_live_guard(self):
        self.assertEqual(self.svg,scene.render(self.p, False, "mock").encode())
        with self.assertRaises(ValueError):
            dg.validate(self.svg,live=True)
        with self.assertRaises(ValueError):
            dg.validate(b"x"*500000)

    def test_css_bindings(self):
        root = ET.fromstring(self.svg)
        classes = {n.get("class") for n in root.iter() if n.get("class")}
        self.assertEqual(classes, set(re.findall(r"@keyframes (k\d+)",self.svg.decode())))
        for duration in re.findall(r"animation:k\d+ ([\d.]+)s",self.svg.decode()):
            cycles = 16/float(duration)
            self.assertAlmostEqual(cycles,round(cycles),places=6)

    def test_invalid_xml_and_references(self):
        for tag in [b"<script/>",b"<foreignObject/>",b"<image/>",b'<use href="file:///etc"/>',
                    b'<g onclick="go()"/>', b'<style>@import "foo"</style>',b'<g id="glass"/>',
                    b'<use href="#missing"/>', b'<g fill="url(https://example.com)"/>',
                    b'<g fill="url(#missing)"/>', b'<use href="data:image/png,abc"/>']:
            with self.assertRaises(ValueError):
                dg.validate(self.svg.replace(b"</svg>",tag+b"</svg>"))
        with self.assertRaises(ET.ParseError):
            dg.validate(self.svg[:-1])

    @patch("requests.post")
    def test_offline_cli(self, post):
        with TemporaryDirectory() as tmp:
            page = Path(tmp)/"preview.html"
            common = ["--output-dir",tmp,"--preview",str(page),"--username","tn-cera"]
            self.assertEqual(dg.main(common+["--mock"]),0)
            self.assertEqual(dg.main(common+["--validate"]),0)
            self.assertEqual(page.read_bytes().count(b"<img "),2)
            self.assertEqual((Path(tmp)/dg.FILES[0]).read_bytes(), self.svg)
            post.assert_not_called()

    @patch.object(dg,"fetch",side_effect=ValueError("Unavailable"))
    def test_failed_fetch_keeps_existing_images(self, _):
        with TemporaryDirectory() as tmp:
            for name in dg.FILES:
                (Path(tmp)/name).write_bytes(self.svg)
            with self.assertRaises(ValueError):
                dg.main(["--output-dir",tmp,"--no-preview","--username","tn-cera"])
            for name in dg.FILES:
                self.assertEqual((Path(tmp)/name).read_bytes(),self.svg)

    def test_second_write_rollback(self):
        with TemporaryDirectory() as tmp:
            paths = [Path(tmp)/n for n in dg.FILES]
            for f in paths:
                f.write_bytes(b"previous")
            write = dg.atomic_write

            def fail_second(file, data):
                if file == paths[1]:
                    raise OSError("injected error")
                write(file,data)
            with patch.object(dg, "atomic_write",side_effect=fail_second), self.assertRaises(OSError):
                dg.main(["--mock","--no-preview","--output-dir",tmp,"--username","tn-cera"])
            self.assertTrue(all(f.read_bytes() == b"previous" for f in paths))


class PublicationTests(unittest.TestCase):
    def test_mock_rejected_before_git(self):
        import publish
        with TemporaryDirectory() as tmp, patch("publish.subprocess.run") as run:
            from contextlib import chdir
            with chdir(tmp):
                dg.main(["--mock", "--no-preview", "--username", "tn-cera"])
                with self.assertRaises(ValueError):
                    publish.publish()
                run.assert_not_called()

    def simulate(self, existing, unchanged):
        """Trace Git arguments without making a commit or contacting a remote."""
        import publish
        from contextlib import chdir, redirect_stdout
        import io
        calls = []

        def reply(argv, **kwargs):
            args = argv[1:]
            calls.append(args)
            self.assertIn("GIT_INDEX_FILE", kwargs["env"])
            self.assertTrue(kwargs["check"])
            if args[0] == "ls-remote":
                return Mock(stdout="existing" if existing else "")
            if args[0] == "rev-parse":
                return Mock(stdout="original" if args[1] == "FETCH_HEAD" else "old-tree")
            if args[0] == "write-tree":
                return Mock(stdout="old-tree" if unchanged else "new-tree")
            return Mock(stdout="object")

        with TemporaryDirectory() as tmp, chdir(tmp), patch("publish.subprocess.run",side_effect=reply):
            with patch.object(dg,"fetch",return_value=dg.mock_days()):
                dg.main(["--no-preview","--username","tn-cera"])
            with redirect_stdout(io.StringIO()):
                self.assertEqual(publish.publish(), not unchanged)
        return calls

    def test_first_publication_only_two_files(self):
        cmds = self.simulate(False, False)
        self.assertIn(["read-tree","--empty"],cmds)
        staged = [c[-1].split(",")[-1] for c in cmds if c[0]=="update-index"]
        self.assertEqual(staged,list(dg.FILES))
        self.assertEqual(cmds[-1],["push","origin","object:refs/heads/atlantis-output"])

    def test_preserve_branch_and_parent(self):
        cmds = self.simulate(True,False)
        self.assertIn(["read-tree","original"],cmds)
        commit = next(c for c in cmds if "commit-tree" in c)
        self.assertEqual(commit[commit.index("-p")+1],"original")
        self.assertEqual(cmds[-1],["push","origin","object:refs/heads/atlantis-output"])

    def test_unchanged_no_commit_or_push(self):
        cmds = self.simulate(True, True)
        self.assertFalse(any("push" in c or "commit-tree" in c for c in cmds))



if __name__ == "__main__":
    unittest.main()
