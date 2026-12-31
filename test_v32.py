import io,json,unittest,zipfile
from datetime import date
import pyarrow as pa,pyarrow.parquet as pq
from football_deep import parse_open_zip,parse_south_zip,parse_stats_csv
from football_integrate import merge
from triangle_sources import merge_stats
from nba_deep import player_rows_many
from player_match_logs import NBA_FIELDS
from nhl_deep import schedule,player_boxes
from update_stats import record
def zips(entries):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for path,data in entries.items():z.writestr(path,data)
    return b.getvalue()
def parquet(rs):
    x=io.BytesIO();pq.write_table(pa.Table.from_pylist(rs),x);return x.getvalue()
class V32Tests(unittest.TestCase):
    def test_bad_json_member_does_not_abort(self):
        blob=zips({"root/2026-27/en.1.json":json.dumps({"matches":[{"date":"2026-08-21","team1":"A","team2":"B","score":{"ft":[2,1],"ht":[0,1]}},{"date":"2026-08-22","team1":"A","team2":"C","score":[1,2]}]}),"root/2026-27/de.1.json":"[]"})
        r,f=parse_open_zip(blob,date(2026,12,31));self.assertEqual(len(r),1)
    def test_south_actual_filename(self):
        blob=zips({"root/brazil/2026_br1.txt":"= Brasileiro Série A 2026\n▪ Matchday 1\n  Wed Jan 28 2026\n    19:00  CA Mineiro v SE Palmeiras 2-2 (1-1)\n","root/paraguay/2025_py1.txt":"▪ Matchday 1\n  Fri Jan 24\n    20:00  A v B 2-1 (0-1)"})
        r,f=parse_south_zip(blob,date(2026,12,31));self.assertEqual(len(r),2);self.assertEqual(r[0]["half_time"],"1:1")
    def test_stats_genuine_schema(self):
        blob=b"Date,HomeTeam,AwayTeam,FTHG,FTAG,FTR,HTHG,HTAG,HTR,Referee,HS,AS,HST,AST,HF,AF,HC,AC,HY,AY,HR,AR\n2026-08-21,Arsenal,Coventry,3,0,H,2,0,H,T Bramall,20,4,6,1,10,13,8,2,1,1,0,0"
        r=parse_stats_csv(blob,"en.1","2026",date(2026,12,31),"test")[0]
        self.assertEqual(r["stats_home"]["corners"],8);self.assertEqual(r["stats_away"]["red_cards"],0)
        self.assertEqual(merge_stats([r,{"stats_home":{"corners":7,"shots":20}}],"stats_home").get("corners"),None)
    def test_merge_conflicting_score(self):
        a=record("football",date(2026,8,1),"A","B","1:0","FT","old","CC0",league="Premier League")
        other=dict(a,score="2:0",stats_home={"shots":4})
        self.assertEqual(merge([a],[other]),0);self.assertEqual(a["score"],"1:0");self.assertNotIn("stats_home",a)
    def test_nba_parts(self):
        # Each file alone has only one team; combining both before validation recovers the game.
        head="gameId,game_date,teamTricode,teamCity,teamName,personId,personName,minutes,points\n"
        home="".join(f"21000112,2010-11-10,LAL,Los Angeles,Lakers,{i},Player {i},48:00,20\n" for i in range(1,6))
        away="".join(f"21000112,2010-11-10,BOS,Boston,Celtics,{i},Player {i},48:00,18\n" for i in range(6,11))
        g={"date":"2010-11-10","league":"NBA","home":"Los Angeles Lakers","away":"Boston Celtics","score":"100:90"}
        r=player_rows_many([(head+home).encode(),(head+away).encode()],{"0021000112":g})
        self.assertEqual(len(r),1);self.assertEqual(len(next(iter(r.values()))),10);self.assertFalse(player_rows_many([(head+home).encode()],{"0021000112":g}))
    def test_nhl_schedule(self):
        base=dict(game_id=2023020001,game_date="2023-10-10",home_team_abbr="BOS",away_team_abbr="TOR",home_score=3,away_score=1,game_state="OFF")
        r=schedule(parquet([base,dict(base,game_id=2023020002,game_state="LIVE")]),date(2026,12,31),"test")
        self.assertEqual(len(r),1);self.assertEqual(r[0]["score"],"3:1");self.assertEqual(r[0]["event_id"],"2023020001")
    def test_nhl_players(self):
        game=dict(date="2023-10-10",league="NHL",home="Boston Bruins",away="Toronto Maple Leafs",score="3:1")
        rs=[dict(game_id=2023020001,game_date="2023-10-10",team_abbrev="BOS" if j<10 else "TOR",player_name=f"P{j}",player_id=j+1,position="C",toi="12:30",shots_on_goal=2,faceoff_winning_pctg=.5) for j in range(20)]
        self.assertEqual(len(player_boxes(parquet(rs),{"2023020001":game})),1)
if __name__=="__main__":unittest.main()
