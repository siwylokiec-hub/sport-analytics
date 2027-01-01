import unittest, subprocess, shutil
from datetime import date
from pathlib import Path
from trend_lab import team_groups
from build_site import navigation,inject
class V42Tests(unittest.TestCase):
    def test_halves_and_missing(self):
        r={"league":"Premier League","date":"2026-01-01","home":"A","away":"B","score":"1:2","half_time":"1:0","status":"FT"}
        groups=team_groups("football",[r],date(2026,1,2))
        a=next(p["games"][0]["v"] for p in groups.values() if p["name"]=="A")
        self.assertEqual((a["home_ht_win"],a["away_ft_win"],a["half_won"],a["second_won"],a["htft_reversal"]),(1,1,1,0,1))
        r.pop("half_time")
        a=next(iter(team_groups("football",[r],date(2026,1,2)).values()))["games"][0]["v"]
        self.assertNotIn("home_ht_win",a);self.assertNotIn("half_against",a)
    def test_navigation(self):
        self.assertIn('href="./rules42.html"',navigation("index.html"))
        html=inject(Path("rules42.html").read_text(),"rules42.html")
        self.assertIn('layout42.css?v=420',html)
        self.assertIn('rules42_core.js',html)
    @unittest.skipUnless(shutil.which("node"),"Node unavailable")
    def test_rules(self):
        subprocess.run(["node","test_rules42.js"],check=True)
        subprocess.run(["node","test_rules42_dom.js"],check=True)
