import unittest,sqlite3
from tempfile import TemporaryDirectory
from pathlib import Path
from datetime import date,timedelta
from journal45 import clean,public
from open45 import parse_txt
from eleven45 import parse_db,LICENSE
from football_integrate import merge
from league_catalog import league_for

class V45Tests(unittest.TestCase):
    def test_journal_quarantines_previous_future_publication(self):
        today=date(2027,1,2);future="2027-01-03";past="2026-12-29"
        valid,reject=clean({future:[{"date":future,"issued":str(today),"status":"pending"}]*89,past:[{"date":past,"issued":past,"status":"pending"}],str(today):[{"date":str(today),"issued":past,"status":"pending"}]},today)
        self.assertEqual(len(reject[future]),89)
        self.assertEqual(list(valid),[past])
        self.assertEqual(public(valid,today)[past][0]["status"],"unverified")
        self.assertEqual(valid[past][0]["status"],"pending")
        valid[past][0]["status"]="hit"
        self.assertEqual(public(valid,today)[past][0]["status"],"hit")
    def test_txt_fixture_and_result(self):
        today=date(2027,1,2)
        b="▪ Matchday 18\n[Fri Jan 1]\nA v B 2-1 (0-1)\n[Sun Jan 3]\n15:00 C v D\n[Mon Jan 5]\nE v F".encode()
        rs,fs=parse_txt(b,"es.1",2026,today,"test")
        self.assertEqual(rs[0]["half_time"],"0:1")
        self.assertEqual([x["date"] for x in fs],["2027-01-03"])
    def test_unconfirmed_match_recovered(self):
        r=dict(date="2027-01-01",league="Liga",home="A",away="B",status="UNKNOWN",score="")
        old=[r];merge(old,[dict(r,status="FT",score="2:1")])
        self.assertEqual(old[0]["status"],"FT")
        self.assertEqual(old[0]["score"],"2:1")
    def test_eleven_report_has_real_unknown_and_no_stale_future(self):
        with TemporaryDirectory() as t:
            p=Path(t)/"test.db";c=sqlite3.connect(p)
            c.executescript("""
              CREATE TABLE format_version(version,dataset,part,built_at,licence);
              INSERT INTO format_version VALUES('VDF 1','11footy','spain/la-liga','2026-11-10','CC BY-NC 4.0');
              CREATE TABLE teams(team_id,name); INSERT INTO teams VALUES(1,'A'),(2,'B');
              CREATE TABLE matches(match_id,local_date,home_team_id,away_team_id,status,extra_time_played,shootout_home_goals,shootout_away_goals,home_goals,away_goals,home_goals_half_time,away_goals_half_time,matchday,attendance,kickoff_precision,kickoff_utc);
              INSERT INTO matches VALUES(1,'2026-11-08',1,2,'played',0,NULL,NULL,2,1,1,0,10,500,'minute','2026-11-08T15:00:00Z');
              INSERT INTO matches VALUES(2,'2027-01-03',1,2,'scheduled',0,NULL,NULL,NULL,NULL,NULL,NULL,18,NULL,'minute','2027-01-03T15:00:00Z');
              CREATE TABLE match_team_statistics(match_id,team_id,layer,shots,shots_on_target,corners,fouls,yellow_cards,red_cards);
              INSERT INTO match_team_statistics VALUES(1,1,'report',10,3,5,NULL,1,0);
              INSERT INTO match_team_statistics VALUES(1,1,'feed',99,99,99,99,99,99);
            """)
            c.close();rs,fs,built=parse_db(p,"spain.la-liga",date(2027,1,2))
            self.assertEqual(len(rs),1)
            self.assertEqual(rs[0]["stats_home"]["corners"],5)
            self.assertNotIn("foul_events",rs[0]["stats_home"])
            self.assertEqual(rs[0]["license"],LICENSE)
            self.assertEqual(fs,[])
