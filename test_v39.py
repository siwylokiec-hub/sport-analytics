import unittest
from datetime import date,timedelta
from tempfile import TemporaryDirectory
from pathlib import Path
import risk39
from research36 import make_pick,team_choose,settle,identity,market_candidates,build
from match_calendar import save
from test_v38 import row,TODAY
from build_site import navigation,inject

class V39Tests(unittest.TestCase):
    def p(self,h,n,i=0):
        r=row(TODAY,sp="football",home=f"A{i}",away=f"B{i}",status="NS",score="")
        return make_pick(r,"f_o25","min. 3",h,n,.3,n,n)
    def test_exact_bands(self):
        for o,k in ((1.99,None),(2,"raised"),(2.99,"raised"),(3,"high"),(4.99,"high"),(5,"very_high")):
            self.assertEqual(risk39.band(o),k)
        self.assertIsNone(risk39.enrich(self.p(1,20)))
        self.assertIsNone(risk39.enrich(self.p(3,14)))
        self.assertIsNone(risk39.enrich(self.p(18,20)))
        self.assertIsNone(risk39.enrich(self.p(8,20))["bookmaker_odds"])
    def test_maximum_three_per_band(self):
        picks=[self.p(h,20,i) for h in (8,5,2) for i in range(10)]
        groups=risk39.select(picks+picks)
        for k,ps in groups.items():
            self.assertEqual(len(ps),3)
            self.assertEqual(len({identity(p) for p in ps}),3)
            self.assertTrue(all(p["risk_band"]==k for p in ps))
        self.assertEqual(risk39.select([]),{k:[] for k in risk39.BANDS})
    def test_risk_total_settlement(self):
        r=row(TODAY,sp="football",score="2:3")
        p=make_pick(r,"risk_total_over_5","min. 5",3,20,.05,20,20)
        p=risk39.enrich(p)
        settle({"x":[p]},{identity(r):r},TODAY)
        self.assertEqual(p["status"],"hit")
        self.assertEqual(risk39.summary({"x":[p]})["very_high"]["hit"],1)
    def test_rare_team_candidate(self):
        rr=row(TODAY,sp="football",status="NS",score="")
        rs=[]
        for i in range(20):
            r=row(TODAY-timedelta(days=i+1),sp="football",score="2:1")
            r["info"]["stats_home"]={"corners":8 if i<4 else 3}
            rs.append(r)
        p=[p for p in team_choose(rr,rs,rs,risk=True) if p["market_code"]=="team_corners_over_7" and p["side"]=="home"][0]
        self.assertEqual(risk39.enrich(p)["risk_band"],"high")
        self.assertFalse(any(p["market_code"]=="team_corners_over_7" for p in team_choose(rr,rs,rs,all_fields=True)))
    def test_nav_and_injection(self):
        self.assertIn('href="./risk_picks.html"',navigation("index.html"))
        html=Path("risk_picks.html").read_text()
        result=inject(html,"risk_picks.html")
        self.assertIn('aria-current="page"',result)
        self.assertIn("risk39.js",result)
    def test_frozen_journal_in_empty_build(self):
        with TemporaryDirectory() as t:
            root=Path(t);out=root/"out"
            p=risk39.enrich(self.p(8,20));p["issued"]=str(TODAY)
            save(root/"insights.json",{"risk39_journal":{str(TODAY):[p]}})
            idx={"checked":str(TODAY),"months":{},"leagues":{}}
            build(root,out,idx,TODAY)
            from match_calendar import load
            db=load(out/"risk39.json")
            self.assertEqual(len(db["days"][str(TODAY)]["raised"]),1)
            self.assertEqual(db["journal"][str(TODAY)][0]["status"],"pending")
            self.assertEqual(load(root/"insights.json")["risk39_journal"][str(TODAY)][0]["market_code"],p["market_code"])
