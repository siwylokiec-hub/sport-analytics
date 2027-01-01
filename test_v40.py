import unittest,io,zipfile
from datetime import date,timedelta
from tempfile import TemporaryDirectory
from pathlib import Path
from studio40 import elo,test_models,rest_history,Metrics,build
from world40 import parse_txt,parse_zip
from match_calendar import calendar_build,save,load
from trend_lab import build as trends
from test_v38 import row,TODAY
from build_site import inject,navigation

class V40Tests(unittest.TestCase):
    def records(self):
        rs=[]
        for i in range(220,0,-1):
            r=row(TODAY-timedelta(days=i),sp="football",score="2:1" if i%3 else "0:1")
            r["info"]={"stats_home":{"corners":7 if i%2 else 3},"stats_away":{"corners":2 if i%3 else 8}}
            rs.append(r)
        return rs
    def test_elo_day_leak_and_minimum(self):
        rs=self.records()
        a=elo(rs,TODAY)
        self.assertEqual(len(a["football"]),2)
        self.assertGreater(a["football"][0]["rating"],1500)
        self.assertFalse(elo(rs[:14],TODAY))
        r=row(TODAY,sp="football",score="99:0")
        self.assertEqual(elo(rs+[r],TODAY),a)
    def test_chronological_model_support(self):
        rs=self.records()
        report=test_models(rs,TODAY,{})
        self.assertTrue(report)
        group=[x for x in report if x["scope"]=="mecz" and x["field"]=="f_o25"]
        self.assertEqual(len(group),3)
        self.assertEqual({x["n"] for x in group},{90})
        self.assertTrue(all(0<=x["brier"]<=1 for x in report))
        self.assertEqual(report,test_models(rs+[row(TODAY,sp="football",score="99:0")],TODAY,{}))
    def test_rest_only_prior_days(self):
        rs=list(reversed(self.records()[-20:]))
        self.assertEqual(len(rest_history(rs,str(TODAY),lambda x:1)),19)
        self.assertEqual(rest_history(rs,rs[0]["date"],lambda x:1),[])
    def test_world_source_exact_dates_and_awarded(self):
        blob=b"= Costa Rica\n\n\xe2\x96\xaa Apertura, Matchday 1\n Fri Jul 19 2024\n A v B 2-1 (0-1)\n C v D 0-3 [awarded]\n Sat Jul 20\n A v C 0-0\n\xe2\x96\xaa Playoffs, Matchday 1\n Fri Jul 26\n A v B 2-0\n"
        rows,fixtures=parse_txt(blob,"cr.1",2024,True,TODAY,"src")
        self.assertEqual(len(rows),2);self.assertEqual(rows[1]["half_time"],"0:0")
        self.assertTrue(all(r["license"]=="CC0" for r in rows));self.assertFalse(fixtures)
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            z.writestr("world-master/central-america/costa-rica/2024-25_cr1.txt",blob)
            z.writestr("world-master/wrong/folder/2024-25_cr1.txt",blob)
        self.assertEqual(len(parse_zip(buf.getvalue(),TODAY)[0]),2)
    def test_full_studio_pipeline(self):
        with TemporaryDirectory() as t:
            root=Path(t);out=root/"_site"
            rs=self.records();game_rows=[{**r["info"],**{k:r[k] for k in ("date","league","home","away","score","status")}} for r in rs]
            save(root/"match_details.json",{"matches":{"football":game_rows}})
            idx=calendar_build(root,out,TODAY)
            trends(root,out,TODAY,idx)
            build(root,out,idx,TODAY)
            index=load(out/"studio_data/index.json")
            self.assertEqual(index["profiles"],2)
            self.assertEqual(len(index["leagues"]),1)
            self.assertGreater(index["models"],0)
            p=load(out/"trend_data/football-000.json")["entities"][0]
            self.assertEqual(len(p["games"]),220)
            self.assertIn("corners",p["games"][0]["v"])
    def test_injected_page_and_assets(self):
        self.assertIn('href="./studio40.html"',navigation("index.html"))
        result=inject(Path("studio40.html").read_text(),"studio40.html")
        self.assertIn('aria-current="page"',result)
        self.assertIn('studio40.js?v=410',result)
