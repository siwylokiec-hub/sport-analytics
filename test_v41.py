import io,zipfile,unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
from build_site import inject,navigation
from world40 import parse_zip,parse_txt,preserve_groups
from league_catalog import country_for,league_for
from match_calendar import calendar_build,save,load
from trend_lab import build as trends
from tennis_stats import refresh_recent
from nhl_deep import archive
TODAY=date(2027,1,1)
class V41Tests(unittest.TestCase):
    def test_sidebar_and_calendar(self):
        n=navigation("index.html")
        self.assertIn("workspace-nav",n)
        for label in ("Przegląd","Dyscypliny","Prognozy i łamaki","Jakość danych"):self.assertIn(label,n)
        html=inject(Path("matches_home.html").read_text(),"index.html")
        self.assertIn('data-layout="41"',html)
        self.assertIn('layout41.css?v=410',html)
        self.assertIn("calendar-workspace",html)
        self.assertIn("calendar-results-pane",html)
        for id in ("cal-date","cal-country","cal-league","cal-results","cal-dialog"):
            self.assertEqual(html.count(f'id="{id}"'),1)
    def test_country_metadata(self):
        with TemporaryDirectory() as t:
            root=Path(t);out=root/"_site"
            base={"date":"2024-07-19","home":"A","away":"B","score":"2:1","status":"FT","stats_home":{"corners":3}}
            save(root/"match_details.json",{"matches":{"football":[dict(base,league="La Liga"),dict(base,league="Premier League")]}})
            idx=calendar_build(root,out,TODAY)
            trends(root,out,TODAY,idx)
            f=load(out/"trend_data/football.json")["files"]
            self.assertEqual({r["league"]:r["country"] for r in f},{"La Liga":"Spain","Premier League":"England"})
    def test_world_additional_countries_and_ambiguous_dates(self):
        countries={"africa/egypt":"eg","africa/morocco":"ma","africa/algeria":"dz","middle-east/israel":"il","africa/tunisia":"tn"}
        data="▪ Matchday 1\n Fri Jul 19 2024\n A v B 2-1 (0-1)\n 20.07.\n C v D 1-0\n"
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            for path,cc in countries.items():z.writestr(f"world-master/{path}/2024-25_{cc}1.txt",data)
        rows,_=parse_zip(buf.getvalue(),TODAY)
        self.assertEqual(len(rows),5)
        self.assertEqual({country_for(r["league"]) for r in rows},{"Egypt","Morocco","Algeria","Israel","Tunisia"})
        self.assertTrue(all(r["date"]=="2024-07-19" and r["half_time"]=="0:1" for r in rows))
    def test_preserve_partial_season(self):
        old=[{"league":"X","season":"2024","id":i} for i in range(10)]
        fresh=[{"league":"X","season":"2024","id":1},{"league":"Y","season":"2025","id":1}]
        rows,retained=preserve_groups(old,fresh)
        self.assertEqual(len(rows),11);self.assertEqual(retained,["X / 2024"])
    def test_tennis_year_rollover(self):
        calls=[]
        def fetch(tour,year):
            calls.append((tour,year));raise OSError("offline")
        out=refresh_recent({"players":[]},TODAY,fetch)
        self.assertEqual(set(calls),{("atp",2026),("wta",2026),("atp",2027),("wta",2027)})
        self.assertTrue(all(r["status"]=="unavailable" for r in out["recent_reports"]))
    def test_nhl_rotates_and_retries_bounded(self):
        with TemporaryDirectory() as t:
            root=Path(t);calls=[]
            class DL:
                def raw(self,url,**kw):
                    calls.append(url);raise OSError("offline")
            archive(root,TODAY,DL())
            self.assertEqual(len(calls),3)
            self.assertIn("2027.parquet",calls[0])
            first=calls[1:];calls.clear()
            archive(root,TODAY,DL())
            self.assertEqual(len(calls),3)
            self.assertFalse(set(first)&set(calls[1:]))
    def test_ccby_updated_season_and_goal_minutes(self):
        from football_expand import parse_csv
        from triangle_sources import ccby
        header="league,league_name,country,season,match_date,kickoff_utc,home_team,away_team,ft_result,ht_result,home_goals,away_goals,all_goal_times\n"
        match='premier,Premier League,England,2026-2027,2026-08-20,2026-08-20T19:00:00Z,A,B,2:1,1:0,2,1,"12,35,90"\n'
        self.assertEqual(len(parse_csv((header+match).encode(),TODAY)),1)
        m='egypt,Premier League,Egypt,2025-2026,2025-08-20,2025-08-20T22:30:00Z,A,B,2:1,1:0,2,1,"12,35,90"\n'
        r=ccby((header+m).encode(),TODAY)[0]
        self.assertEqual(r["date"],"2025-08-21")
        self.assertEqual(r["league"],league_for("eg.1"))
        self.assertEqual(r["goal_minutes"],[12,35,90])
        self.assertNotIn("scorer_list",r)
