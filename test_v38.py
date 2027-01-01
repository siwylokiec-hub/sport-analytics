import unittest,json
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import date,timedelta
from match_calendar import save
from research36 import rankings,team_choose,make_pick,settle,identity
from player_rank38 import player_boxes,history,candidates
from poland38 import parse_incidents,parse_open,parse_ccby,parse_authorized,LEAGUE
from football_expand import clubkey
TODAY=date(2027,1,1)
def row(d,sp="nba",home="A",away="B",status="FT",score="100:90",**kw):
    return dict(date=str(d),sport=sp,league="NBA" if sp=="nba" else "Ekstraklasa",lid=sp,hid=home.lower(),aid=away.lower(),home=home,away=away,country="USA" if sp=="nba" else "Poland",status=status,score=score,info={},as_of=str(TODAY),**kw)
def pick(r,scope="match",field=None,rank=75,**kw):
    p=make_pick(r,"example","test",17,20,rank/100,20,20,scope=scope,field=field,**kw)
    return p
class V38Tests(unittest.TestCase):
    def test_sport_filter_before_limit(self):
        items=[pick(row(TODAY,home=f"A{i}",away=f"B{i}"),rank=90) for i in range(12)]
        foot=pick(row(TODAY,sp="football"),rank=70)
        ranks=rankings({"match":[*items,foot]})
        self.assertEqual(len(ranks["match"]),10);self.assertEqual(ranks["by_sport"]["football"]["match"],[foot])
    def test_field_specific_team_ranking(self):
        sample=[]
        for i in range(1,21):
            a=row(TODAY-timedelta(days=i),sp="football",score="2:0")
            a["info"]={"stats_home":{"corners":7},"stats_away":{"corners":2}}
            sample.append(a)
        rr=row(TODAY,sp="football",status="NS",score="")
        c=team_choose(rr,sample,sample,all_fields=True)
        rs=rankings({"team":c})
        self.assertTrue(rs["by_field"]["football"]["team"]["corners"])
    def test_player_exact_box_and_future_rank(self):
        with TemporaryDirectory() as t:
            root=Path(t);rs=[];games={}
            columns=["player","team","minutes","pts","reb","ast"]
            for i in range(1,21):
                r=row(TODAY-timedelta(days=i));rs.append(r)
                k=json.dumps([r["date"],"NBA","A","B","100:90"])
                games[k]=[[f"P{j}","A",48,20,8,7] for j in range(5)]+[[f"Q{j}","B",48,18,6,6] for j in range(5)]
            for year in (2026,):save(root/"player_logs"/f"nba-{year}.json",{"columns":columns,"games":games,"source":"verified"})
            bx=player_boxes(root,rs,TODAY)
            self.assertEqual(len(bx),20)
            f=row(TODAY+timedelta(days=2),status="NS",score="")
            cand=candidates(f,history(bx,TODAY),TODAY,make_pick)
            self.assertTrue(any(x["field"]=="reb" for x in cand))
            self.assertTrue(any(x["field"]=="pts" for x in cand))
            self.assertTrue(all(x["scope"]=="player" for x in cand))
            p=next(x for x in cand if x["player"]=="P0" and x["field"]=="pts")
            z=rs[0];p={**p,**{k:z[k] for k in ("date","lid","hid","aid")}}
            settle({"x":[p]},{identity(z):z},TODAY,bx)
            self.assertIn(p["status"],("hit","miss"));self.assertEqual(p["observed_value"],20)
            # A different final score cannot be joined to the same player box.
            bad={**z,"score":"101:90"};self.assertFalse(player_boxes(root,[bad],TODAY))
    def test_transfer_safety(self):
        data=[(str(TODAY-timedelta(days=i)),"A" if i>1 else "C",{"minutes":40,"name":"P","v":{"pts":25}}) for i in range(20,0,-1)]
        self.assertFalse(candidates(row(TODAY,status="NS",score=""),{"p":data},TODAY,make_pick))
    def test_incident_exact_progression(self):
        item={"league":"polen_ekstraklasa-2024-2025","home":"lech-posen","away":"ks-cracovia","GH":2,"GA":1,"date":"2024-09-10","incident":{"incidents":[{"team":"away","minute":"45+2'","incident_type":"Goal","home_score":"0","away_score":"1","player_name":"X"},{"team":"home","minute":"53'","incident_type":"Goal","home_score":"1","away_score":"1"},{"team":"home","minute":"60'","incident_type":"Goal","home_score":"2","away_score":"1"},{"team":"home","minute":"65'","incident_type":"Yellow Card"}],"metadata":[{"referee":"R","attendance":"12 345"}]}}
        r=parse_incidents(json.dumps([item]).encode(),"polen_ekstraklasa",2024,TODAY,"src")[0]
        self.assertEqual(r["half_time"],"0:1");self.assertTrue(r["goals_complete"])
        self.assertEqual(r["stats_home"]["reported_yellow_cards"],1);self.assertNotIn("yellow_cards",r["stats_home"]);self.assertEqual(r["attendance"],12345)
        item["incident"]["incidents"][1]["home_score"]="2"
        r=parse_incidents(json.dumps([item]).encode(),"polen_ekstraklasa",2024,TODAY,"src")[0]
        self.assertFalse(r.get("goals_complete"))
    def test_open_txt_exact_date(self):
        data="▪ Matchday 1\n Fri Jul 19 2024\n 18:00  Lech Poznań v KS Cracovia 2-1 (0-1)"
        rs,fs=parse_open(data.encode(),2024,TODAY,"src")
        self.assertEqual(rs[0]["league"],LEAGUE);self.assertEqual(rs[0]["half_time"],"0:1");self.assertFalse(fs)
    def test_polish_aliases(self):
        self.assertEqual(clubkey("Widzew Łódź"),clubkey("Widzew Lodz"));self.assertEqual(clubkey("KS Cracovia"),clubkey("Cracovia"))
    def test_ccby_local_day(self):
        s="league,league_name,country,season,kickoff_utc,home_team,away_team,home_goals,away_goals,ft_result,ht_result\npoland1,Ekstraklasa,Poland,2025-2026,2025-08-01T22:30:00Z,Lech,Cracovia,2,1,2:1,0:1"
        rs=parse_ccby(s.encode(),TODAY);self.assertEqual(rs[0]["date"],"2025-08-02")
    def test_authorized_csv_no_unlicensed_data(self):
        s="date,home,away,status,home_goals,away_goals,home_corners,source,license,attribution\n2026-12-01,Lech,Cracovia,FT,2,1,6,https://example.com,unknown,X"
        self.assertEqual(parse_authorized(s.encode(),TODAY),([],[]))
        r,f=parse_authorized(s.replace("unknown","CC0").encode(),TODAY)
        self.assertEqual(r[0]["stats_home"]["corners"],6);self.assertEqual(r[0]["stats_away"],{})
if __name__=="__main__":unittest.main()
