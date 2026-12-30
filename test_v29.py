import unittest, tempfile, json
from pathlib import Path
from datetime import date,timedelta
from trend_lab import team_groups,finalize,player_groups,tennis_groups,volleyball_groups,daily_scan,build

D=date(2026,12,30)
def match(day,score="3:1",home="A",away="B",**kwargs):
    return {"date":day.isoformat(),"league":"Premier League","home":home,"away":away,"score":score,"status":"FT","stats_home":{"corners":5},"stats_away":{},**kwargs}
class TrendLabTests(unittest.TestCase):
    def test_missing_and_halves(self):
        r=match(D,half_time="0:1")
        g=finalize(team_groups("football",[r],D)); a=g[0]["games"][0]["v"]
        self.assertEqual(a["comeback"],1)
        self.assertEqual(a["corners"],5)
        self.assertNotIn("total_corners",a)
        self.assertNotIn("corners",g[1]["games"][0]["v"])
        g=finalize(team_groups("football",[match(D)],D))
        self.assertNotIn("comeback",g[0]["games"][0]["v"])
    def test_conflict_future_nonfinal(self):
        r=match(D)
        self.assertFalse(team_groups("football",[r,{**r,"score":"0:0"},match(D+timedelta(days=1)),match(D-timedelta(days=1),status="NS")],D))
    def test_duplicate_and_zero(self):
        r=match(D,stats_home={"corners":0},stats_away={"corners":3})
        g=finalize(team_groups("football",[r,r],D))
        self.assertEqual(g[0]["total"],1)
        self.assertEqual(g[0]["games"][0]["v"]["total_corners"],3)
    def test_undated_volleyball(self):
        db={"seasons":{"2026-27":{"matches":[{"status":"FT","date":None,"home":"A","away":"B","score":"3:2"}]}}}
        self.assertFalse(volleyball_groups(db,D))
    def test_tennis_date_basis(self):
        db={"players":[{"name":"A","id":"1","tour":"ATP","history":[{"date":"2026-12-01","opponent":"B","aces":5,"best_of":3,"won":True}]}]}
        r=finalize(tennis_groups(db,D))[0]["games"][0]
        self.assertEqual(r["date_basis"],"tournament_start")
        self.assertEqual(r["format"],"3")
    def test_player_logs_skip_unknown_and_zero_minutes(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"player_logs";p.mkdir()
            k=json.dumps([str(D),"NBA","H","A","100:90"])
            db={"columns":["player","team","minutes","pts","reb","ast"],"games":{k:[["One","H",30,10,5,4],["DNP","A",0,0,0,0],["Other","X",30,10,2,2]]}}
            (p/"nba-2026.json").write_text(json.dumps(db))
            g=finalize(player_groups(Path(t),"nba_players",D,{tuple(json.loads(k))}))
            self.assertEqual(len(g),1)
            self.assertEqual(g[0]["games"][0]["v"]["pra"],19)
            self.assertEqual(player_groups(Path(t),"nba_players",D,set()),{})
    def test_daily_minimum_and_recent(self):
        rows=[match(D-timedelta(days=i+1),home="A",away=f"B{i}") for i in range(15)]
        g=finalize(team_groups("football",rows,D))
        f={"date":str(D),"status":"NS","league":"Premier League","home":"A","away":"C"}
        r=daily_scan({"football":g},{"football":[f]},D)
        self.assertEqual(len(r[str(D)]),1)
        self.assertEqual(r[str(D)][0]["n"],15)
        self.assertFalse(daily_scan({"football":finalize(team_groups("football",rows[:14],D))},{"football":[f]},D))
    def test_empty_build(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); build(root,root/"_site",D)
            self.assertTrue((root/"_site/trend_data/index.json").exists())
            self.assertEqual(json.loads((root/"_site/trend_data/football.json").read_text())["entities"],[])

    def test_phase_ids(self):
        from trend_lab import game_type
        self.assertEqual(game_type('nhl',{'event_id':'2026020431'}),'regular')
        self.assertEqual(game_type('nhl',{'event_id':'2026010001'}),'preseason')
        self.assertEqual(game_type('nba',{'event_id':'0022600123'}),'regular')
        self.assertEqual(game_type('nba',{}),'unknown')
