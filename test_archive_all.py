import json
import unittest
from datetime import date
import archive_all as a
import history_stats as h
import player_match_logs as p
import match_details as m

D=date(2026,12,29)

class Tests(unittest.TestCase):
    def test_goal_timeline(self):
        blob=json.dumps([{"matchIsFinished":True,"matchDateTime":"2026-12-26","matchID":1,
                          "team1":{"teamName":"A"},"team2":{"teamName":"B"},
                          "matchResults":[{"resultTypeKind":"After90Minutes","pointsTeam1":2,"pointsTeam2":1}],
                          "goals":[{"scoreTeam1":1,"scoreTeam2":0,"matchMinute":12,"goalGetterName":"Player"},
                                   {"scoreTeam1":2,"scoreTeam2":0,"matchMinute":30},
                                   {"scoreTeam1":2,"scoreTeam2":1,"matchMinute":85}],
                          "location":{"locationStadium":"Example"},"numberOfViewers":100}]).encode()
        r=h.ol_rows(blob,"source","Bundesliga",D)[0]
        self.assertTrue(r["goals_complete"])
        self.assertEqual(len(r["goal_events"]),3)
        self.assertEqual(m.detail(r)["venue"],"Example")
        self.assertEqual(m.detail(r)["attendance"],100)
    def test_tennis_dedup(self):
        r=dict(date="2025-01-01",tour="ATP",tournament_id="t",round="F",match_num="1",id="a",name="A",opponent_id="b",opponent="B",won=True,score="6-2 6-2",aces=6)
        l={**r,"id":"b","name":"B","opponent_id":"a","opponent":"A","won":False,"aces":2}
        matches=a.tennis_rows({"players":[{"history":[r]},{"history":[l]}]},D)
        self.assertEqual(len(matches),1)
        self.assertEqual(matches[0]["stats_away"]["aces"],2)
        self.assertIn("not exact",matches[0]["date_basis"])
    def test_fixture_duplicate(self):
        r=h.base.record("football",D,"A","B","2:1","FT","source","CC0",league="Premier League")
        raw={"football":[{**r,"status":"NS","score":""}]}
        self.assertEqual(a.fixtures(raw,{"football":[r]},D)["football"],[])
        raw={"football":[{**r,"status":"NS","score":"","date":"2026-12-25"}]}
        self.assertEqual(a.fixtures(raw,{},D)["football"][0]["status"],"UNKNOWN")
    def test_player_box_join(self):
        from test_match_details import parquet
        rows=[]
        for home,team,opp,pts in [(True,"ATL","BOS",20),(False,"BOS","ATL",19)]:
            for i in range(5):
                row=dict(game_id="1",game_date=D,player_id=i+(0 if home else 5),player_name=f"{team}{i}",team=team,opponent=opp,home=home,minutes=48,pts=pts)
                row.update({f:2 for f in m.NBA_FIELDS})
                row.update(plus_minus=-3)
                rows.append(row)
        game=dict(date=str(D),league="NBA",home="Atlanta Hawks",away="Boston Celtics",score="100:95")
        found=p.nba_player_games(parquet(rows),D,{m.key(game):game})
        self.assertEqual(len(found[p.compact_key(game)]),10)
        self.assertEqual(found[p.compact_key(game)][0][-1],-3)
    def test_hockey_player_join(self):
        from test_match_details import parquet
        row=dict(game_id="1",game_date=D,player_id=1,player_name="Example",team="BOS",position="C",toi="19:30")
        row.update({f:2 for f in p.NHL_FIELDS if f!="toi"})
        game=dict(date=str(D),league="NHL",home="Boston Bruins",away="Buffalo Sabres",score="3:2")
        found=p.nhl_player_games(parquet([row]),{"1":game})
        self.assertEqual(found[p.compact_key(game)][0][3],"19:30")
    def test_compact_key_and_signed_stats(self):
        self.assertEqual(p.stat_value("plus_minus",-4),-4)
        self.assertIsNone(p.stat_value("reb",-4))
        r=dict(date=str(D),league="NBA",home="A",away="B",score="2:1")
        self.assertEqual(json.loads(p.compact_key(r)),[str(D),"NBA","A","B","2:1"])

if __name__=="__main__":unittest.main()
