import unittest, tempfile, json, io
from datetime import date
from pathlib import Path
from league_catalog import league_for, country_for
from football_deep import parse_json, parse_goal_csv, parse_results, parse_south_txt
from triangle_model import labels, evaluate, FEATURES
from nba_deep import totals, player_rows
from history_stats import archive_merge
from update_stats import record
class DeepTests(unittest.TestCase):
    def test_country(self):
        self.assertEqual(country_for(league_for("es.1")),"Spain")
        self.assertEqual(country_for(league_for("nl.3")),"Netherlands")
        self.assertIn("Tweede Divisie",league_for("nl.3"))
    def test_openfootball(self):
        today=date(2026,1,1)
        blob=json.dumps({"matches":[{"date":"2025-12-20","team1":"A","team2":"B","score":{"ht":[0,1],"ft":[2,1]}},{"date":"2026-01-03","team1":"C","team2":"D","score":{"ft":None}},{"date":"2026-01-26","team1":"A","team2":"D"}]}).encode()
        r,f=parse_json(blob,"en.1","2025",today,"static")
        self.assertEqual(len(r),1);self.assertEqual(labels(r[0])["HTFT"],"2/1")
        self.assertEqual(len(f),1)
    def test_goal_progression(self):
        data=b"scoring_player,scoring_team,time,GH,GA,game,date,season\nZ,B,20,0,1,A vs. B 2:1,2024-08-21,2024-2025\nY,A,60,1,1,A vs. B 2:1,2024-08-21,2024-2025\nX,A,90+2,2,1,A vs. B 2:1,2024-08-21,2024-2025\n"
        rows=parse_goal_csv(data,"Premier League",date(2026,1,1),"test")
        self.assertEqual(len(rows),1);self.assertTrue(rows[0]["partial_goal_only"]);self.assertEqual(labels(rows[0]),{"HTFT":"2/1","WFB":"2/1"})
        self.assertFalse(parse_goal_csv(data.replace(b"1,1,A vs.",b"2,0,A vs."),"Premier League",date(2026,1,1),"test"))
    def test_static_ft(self):
        import pyarrow as pa,pyarrow.parquet as pq
        d=dict(home="A",away="B",date=date(2013,5,1),gh=2,ga=1,competition="Chile",full_time="F",level="national",home_country="Chile",away_country="Chile")
        buf=io.BytesIO();pq.write_table(pa.Table.from_pylist([d,{**d,"full_time":"P"}]),buf)
        r=parse_results(buf.getvalue(),date(2026,1,1))
        self.assertEqual(len(r),1);self.assertEqual(country_for(r[0]["league"]),"Chile");self.assertIsNone(labels(r[0])["HTFT"]);self.assertFalse(r[0]["season_known"])
    def test_nba_totals(self):
        data=b"TEAM_ABBREVIATION,TEAM_NAME,GAME_ID,GAME_DATE,MATCHUP,WL,PTS,FGM,FGA\nLAL,Los Angeles Lakers,0021000112,2010-11-10,LAL vs. BOS,W,100,40,80\nBOS,Boston Celtics,0021000112,2010-11-10,BOS @ LAL,L,90,35,80\n"
        r=totals(data,"static",date(2026,1,1))
        self.assertEqual(len(r),1);self.assertEqual(r[0]["score"],"100:90");self.assertEqual(r[0]["stats_home"]["fg_pct"],50)
        self.assertFalse(totals(data.replace(b"BOS @ LAL,L",b"BOS @ LAL,W"),"static",date(2026,1,1)))
    def test_old_nhl_retained(self):
        r=record("nhl",date(2013,10,1),"Boston Bruins","Toronto Maple Leafs","3:2","FT","static","MIT")
        self.assertEqual(len(archive_merge([], [r],date(2026,12,30))),1)
    def test_no_model_improvement(self):
        data=[(str(date(2020+i//1000,1,1+i//100%10)),{"x":[0.0]*len(FEATURES),"base":0.1},int(i%10==0)) for i in range(1600)]
        self.assertFalse(evaluate(data)["active"])
if __name__=="__main__":unittest.main()
