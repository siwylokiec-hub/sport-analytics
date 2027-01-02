import re, subprocess, shutil, unittest
from pathlib import Path
from build_site import inject, navigation, sport_profile
class V43Tests(unittest.TestCase):
    def test_shell_and_home_regions(self):
        html=inject(Path("matches_home.html").read_text(),"index.html")
        for id in ("cal43-month","cal43-month-prev","cal43-month-next","cal-date","cal-prev","cal-next","cal-days","cal-results","cal-dialog","dash42-kpis","dash42-week","dash42-favorites","dash42-data"):
            self.assertEqual(html.count(f'id="{id}"'),1,id)
        self.assertIn("dashboard43-grid",html)
        self.assertIn("top43",html)
        self.assertIn("rail43-icon",html)
        self.assertIn("layout43.css?v=430",html)
        self.assertIn("match_calendar.js?v=460",html)
        self.assertIn('aria-current="page" title="Mecze"',navigation("index.html"))
        self.assertEqual(navigation("index.html").count('aria-current="page"'),1)
        self.assertIn('href="./rules42.html"',html)
    def test_profile_dashboard(self):
        for sport in ("football","nba","nhl","dart","tennis"):
            src=Path("tennis.html" if sport=="tennis" else "profiles.html").read_text()
            html=inject(sport_profile(src,sport),sport+".html")
            self.assertIn("layout43.css?v=430",html)
            self.assertIn('id="dashboard-profile"',html)
            if sport=="tennis":self.assertIn("tennis43-overview",html)
            if sport!="tennis":
                self.assertIn("profile43-overview",html)
                self.assertIn("profile43-numbers",html)
                self.assertIn("profile43-trend",html)
                self.assertIn("profile43-form",html)
    @unittest.skipUnless(shutil.which("node"),"Node unavailable")
    def test_javascript_syntax(self):
        for js in ("match_calendar.js","profile_tools.js"):
            subprocess.run(["node","--check",js],check=True)
        for template in ("profiles.html","daily_picks.html","tennis.html"):
            sources=re.findall(r'<script(?:\s[^>]*)?>(.*?)</script>',Path(template).read_text(),re.S|re.I)
            for source in sources:
                subprocess.run(["node","--check","-"],input=source.encode(),check=True)
