import unittest, tempfile
from pathlib import Path
from datetime import date
from triangle_model import labels,cycles_and_graph,model_features,evaluate
from triangle_sources import ccby,wfd,make
def rec(d,h,a,score="2:1",ht="0:1",**kw):
    r=dict(date=d,league="Test",season="2025",home=h,away=a,home_id=h,away_id=a,score=score,half_time=ht,**kw)
    r["labels"]=labels(r);return r
class TriangleTests(unittest.TestCase):
    def test_definitions(self):
        self.assertEqual(rec("2025-08-01","a","b")["labels"],{"HTFT":"2/1","WFB":"2/1"})
        self.assertEqual(rec("2025-08-01","a","b","2:1","1:1")["labels"],{"HTFT":"","WFB":None})
        self.assertEqual(rec("2025-08-01","a","b","2:1","1:1",scorer_list=[[{"minute":20},{"minute":80}],[{"minute":10}]])["labels"],{"HTFT":"","WFB":"2/1"})
    def test_goal_progression(self):
        r=rec("2025-08-01","a","b","2:1","1:1",goal_events=[{"score":"0:1"},{"score":"1:1"},{"score":"2:1"}],goals_complete=True)
        self.assertEqual(r["labels"]["WFB"],"2/1")
    def test_fit_chronological(self):
        from datetime import timedelta
        from triangle_model import FEATURES
        data=[((date(2020,1,1)+timedelta(days=i//4)).isoformat(),{"x":[0.0]*(len(FEATURES)-1)+[float(i%5==0)],"base":0.1},int(i%5==0)) for i in range(1600)]
        result=evaluate(data);self.assertEqual(result["train"]+result["test"],1600)
        self.assertTrue(result["active"]);self.assertLess(result["brier"],result["baseline_brier"])
    def test_same_minute_unknown(self):
        r=rec("2025-08-01","a","b","2:1","1:1",scorer_list=[[{"minute":10},{"minute":80}],[{"minute":10}]])
        self.assertIsNone(r["labels"]["WFB"])
    def test_htft_not_necessarily_wfb(self):
        r=rec("2025-08-01","a","b","3:2","1:2",scorer_list=[[{"minute":5},{"minute":60},{"minute":80}],[{"minute":15},{"minute":25}]])
        self.assertEqual(r["labels"],{"HTFT":"2/1","WFB":""})
    def test_cycle(self):
        a,b,c=[rec("2025-08-0"+str(i+1),h,k) for i,(h,k) in enumerate([("a","b"),("b","c"),("c","a")])]
        x,_=cycles_and_graph([a,b,c]);self.assertEqual(len(x),1);self.assertEqual(x[0]["types"],["HTFT","WFB"])
        c["season"]="2026";self.assertFalse(cycles_and_graph([a,b,c])[0])
    def test_mixed(self):
        a=rec("2025-08-01","a","b","3:2","1:2",scorer_list=[[{"minute":5},{"minute":60},{"minute":80}],[{"minute":15},{"minute":25}]])
        b=rec("2025-08-02","b","c","2:1","1:1",scorer_list=[[{"minute":20},{"minute":80}],[{"minute":10}]])
        c=rec("2025-08-03","c","a");self.assertEqual(cycles_and_graph([a,b,c])[0][0]["types"],["MIXED"])
    def test_no_same_day_closure(self):
        rows=[rec("2025-08-01",h,a) for h,a in [("a","b"),("b","c"),("c","a")]]
        self.assertFalse(cycles_and_graph(rows)[0])
    def test_unknown_not_prediction(self):
        data,scan=model_features([], [dict(date="2025-08-01",league="Test",season="2025",home_id="a",away_id="b")])
        self.assertIsNone(scan[0]["features"]["HTFT"]);self.assertFalse(evaluate(data["HTFT"])["active"])
    def test_ccby_unmapped_league(self):
        csv=b"league,league_name,country,season,match_date,home_team,away_team,ft_result,ht_result,home_goals,away_goals\nx,Lower league,Country,2024,2024-02-01,A,B,2:1,0:1,2,1\n"
        rows=ccby(csv,date(2026,1,1));self.assertEqual(rows[0]["season"],"2024");self.assertIn("Lower league",rows[0]["league"])
    def test_wfd_licence_and_dates(self):
        csv=b"date,upstream_licence,pen_home,pen_away,country,competition_name,competition_id,home_goals,away_goals,ht_home_goals,ht_away_goals,season,home_team,away_team,round\n2010-08-01,CC0,,,England,English National League,nat,2,1,0,1,2010-11,A,B,1\n"
        rows=wfd(csv,date(2026,1,1));self.assertEqual(len(rows),1);self.assertEqual(rows[0]["round"],"1")
        self.assertFalse(wfd(csv.replace(b"CC0",b"unknown"),date(2026,1,1)))
if __name__=="__main__":unittest.main()
