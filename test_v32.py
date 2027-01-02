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
class Calendar33Tests(unittest.TestCase):
    def test_calendar_date_accuracy_and_past_future(self):
        from match_calendar import calendar_build,save,load,league_id
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/"_site"
            liga="Premier League";l="example"
            save(out/"triangle_data/index.json",{"leagues":[{"id":l,"league":liga,"country":"England"}],"fixtures":[{"fixture":{"date":"2027-01-02","league":liga,"home":"A","away":"C","status":"NS"},"models":{"HTFT":{"probability":0.07}}}]})
            save(out/f"triangle_data/{l}.json",{"match_files":{"2010":"s.json"}})
            save(out/"triangle_data/s.json",{"matches":[{"date":"2010-09-10","home":"A","away":"B","score":"2:1","half_time":"0:1","stats_home":{"corners":4}}]})
            save(root/"match_details.json",{"matches":{"football":[{"date":"2010-09-10","league":liga,"home":"A","away":"B","score":"2:1","status":"FT","stats_home":{"shots":10}}],"nba":[{"date":"2026-12-30","league":"NBA","home":"X","away":"Y","score":"100:90","status":"FT"}]}})
            save(root/"archive_extra.json",{"matches":{"tennis":[{"date":"2026-12-31","league":"ATP","home":"X","away":"Y","score":"6-2 6-4","status":"FT","date_basis":"tournament start, not exact match date"}]}})
            idx=calendar_build(root,out,date(2026,12,31))
            self.assertEqual(idx["first"],"2010-09-10");self.assertEqual(idx["last"],"2027-01-02")
            self.assertEqual(idx["counts"],{"football":2,"nba":1});self.assertEqual(idx["undated"]["tennis"],1)
            r=load(out/"calendar_data"/idx["months"]["2010-09"]["parts"][10])[0]
            self.assertEqual(r[6],"2010");self.assertEqual(r[-1]["stats_home"]["shots"],10);self.assertTrue(r[-1]["triangle"])
            f=load(out/"calendar_data"/idx["months"]["2027-01"]["parts"][2])[0]
            self.assertEqual(f[5],"NS");self.assertEqual(f[-1]["analysis"]["models"]["HTFT"]["probability"],0.07)
            self.assertTrue((out/"calendar_data/history"/(league_id("nba","NBA")+".json")).is_file())
    def test_calendar_score_conflict_and_stale_fixture(self):
        from match_calendar import entry,merged
        a={"date":"2026-12-30","league":"NBA","home":"X","away":"Y","score":"100:90","status":"FT"}
        x=entry("nba",a,"2026-12-31");y=entry("nba",dict(a,score="101:90"),"2026-12-31")
        self.assertEqual(merged(x,y)[5],"CONFLICT")
        f=entry("nba",dict(a,status="NS",score=""),"2026-12-31")
        self.assertEqual(f[5],"UNKNOWN");self.assertEqual(merged(x,f)[5],"FT")
    def test_calendar_navigation_first(self):
        from build_site import navigation,PAGES
        self.assertEqual(PAGES[0][1],"index.html")
        self.assertLess(navigation("index.html").index("Mecze"),navigation("index.html").index("Piłka nożna"))
class V34Tests(unittest.TestCase):
    def test_sport_split_and_coverage(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from sport_views import split,write,read,coverage_block
        with TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/"out"
            write(root/"match_details.json",{"matches":{"nba":[{"home":"A"}],"nhl":[{"home":"B"}]}})
            write(root/"advanced_stats.json",{"football":[1],"teams":{"nba":[2],"nhl":[3]},"players":{"nba":[4],"nhl_skaters":[5],"nhl_goalies":[6]},"date":"2026-12-31","backtest":{}})
            split(root,out)
            self.assertEqual(read(out/"sport_data/nba/match_details.json")["matches"],{"nba":[{"home":"A"}]})
            self.assertEqual(read(out/"sport_data/nhl/advanced_stats.json")["players"],{"nhl_skaters":[5],"nhl_goalies":[6]})
            self.assertEqual(read(out/"sport_data/nba/advanced_stats.json")["football"],[])
            db={"sports":{"nba":{"total":10,"boxes":8,"player_games":3,"seasons":{"2024":{"matches":10}}},"nhl":{"total":100}}}
            block=coverage_block(db,"nba")
            self.assertIn("Baza danych NBA",block);self.assertNotIn("Baza danych NHL",block);self.assertIn("2024/25",block)
    def test_nav_no_redundant_tabs(self):
        from build_site import navigation,sport_tools
        n=navigation("index.html")
        self.assertNotIn("Baza NBA / NHL",n);self.assertNotIn("Centrum meczowe",n)
        self.assertIn("Łamaki dnia",n)
        self.assertIn("nba.html#baza",sport_tools("nba","nba.html"))
        self.assertIn("nhl.html#baza",sport_tools("nhl","nhl.html"))
    def test_day_shards(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from match_calendar import calendar_build,save,load
        with TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/"out"
            base={"league":"NBA","home":"A","away":"B","score":"1:2","status":"FT"}
            save(root/"match_details.json",{"matches":{"nba":[dict(base,date=d) for d in ("2018-01-02","2018-01-07","2018-01-08","2026-12-29","2026-12-30")]}})
            index=calendar_build(root,out,date(2026,12,31))
            self.assertEqual(index["version"],2)
            old=index["months"]["2018-01"]["parts"];new=index["months"]["2026-12"]["parts"]
            self.assertEqual(old[2],old[7]);self.assertNotEqual(old[2],old[8]);self.assertNotEqual(new[29],new[30])
            self.assertEqual(len(load(out/"calendar_data"/new[29])),1)
class Flag342Tests(unittest.TestCase):
    def test_local_png_flags(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from build_site import publish_flags
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            publish_flags(Path(__file__).resolve().parent,out)
            for code in ("es","pl","gbeng","gbsct","gbwls","de","us","ca","br"):
                self.assertTrue((out/"flags"/(code+".png")).read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertGreaterEqual(len(list((out/"flags").glob("*.png"))),85)
class V35Tests(unittest.TestCase):
    def test_calendar_snapshot_conflicts(self):
        from match_calendar import entry,merged
        a={"date":"2026-07-10","league":"Premier League","home":"A","away":"B","home_id":"archive-a","away_id":"archive-b","score":"2:1","status":"FT","half_time":"0:1","stats_home":{"corners":4,"shots":10},"labels":{"HTFT":"2/1"}}
        x=entry("football",a,"2026-12-31","2026")
        self.assertEqual(x[-1]["stats_home"]["corners"],4)
        self.assertEqual(x[-1]["archive_ids"],["archive-a","archive-b"])
        y=entry("football",dict(a,half_time="1:0",stats_home={"corners":5}),"2026-12-31")
        z=merged(merged(x,y),x)
        self.assertEqual(z[-1]["stats_home"],{"shots":10})
        self.assertNotIn("half_time",z[-1]);self.assertIsNone(z[-1]["labels"]["HTFT"])
    def test_dashboard_markup(self):
        from build_site import sport_profile,inject,navigation
        from pathlib import Path
        root=Path(__file__).parent
        for sport in ("football","nba","nhl","dart","tennis"):
            template=(root/("tennis.html" if sport=="tennis" else "profiles.html")).read_text()
            html=inject(sport_profile(template,sport),sport+".html")
            self.assertIn('id="dashboard-profile"',html)
            self.assertIn('class="dashboard-select"',html)
            self.assertIn('class="dashboard-content"',html)
            self.assertIn('sport_dashboard.css?v=380',html)
            self.assertIn('analysis.html?sport='+sport,html)
            self.assertIn('id="player"' if sport=="tennis" else 'id="profile"',html)
        self.assertIn('aria-current="page" title="Analizy"',navigation("analysis.html"))
    def test_embedded_lab(self):
        from build_site import inject
        from pathlib import Path
        root=Path(__file__).parent
        html=inject((root/"lamaki.html").read_text(),"lamaki.html")
        self.assertIn('src="./triangles.html?embed=1&amp;tab=scan"',html)
        self.assertIn('id="triangle-frame"',html)
        self.assertIn('id="matches"',html)
        self.assertIn('triangle_embed.js',html)

class Research36Tests(unittest.TestCase):
    def row(self,d,h="A",a="B",score="3:1",status="FT",info=None):
        return {"date":d,"lid":"l","league":"League","sport":"football","country":"England","home":h,"away":a,"hid":h,"aid":a,"score":score,"status":status,"info":info or {}}
    def test_minimum_and_unique(self):
        from research36 import choose,team_choose
        from datetime import timedelta
        today=date(2026,12,31)
        a=[self.row(str(today-timedelta(days=i+1)),"A","B") for i in range(20)]
        f={**self.row(str(today),status="NS",score=""),"as_of":str(today)}
        self.assertIsNone(choose(f,a[:14],a))
        p=choose(f,a,a)
        self.assertEqual(p["sample"],20)
        self.assertTrue(team_choose(f,a,a))
    def test_settle_and_missing_stats(self):
        from research36 import settle,identity,team_value
        row=self.row("2026-12-30",info={"stats_home":{"corners":6},"stats_home_conflicts":["corners"]})
        self.assertIsNone(team_value(row,"A","corners"))
        pick={**row,"status":"pending","market_code":"f_o25"}
        settle({"x":[pick]},{identity(row):row},date(2026,12,31))
        self.assertEqual(pick["status"],"hit")
        missing={**row,"status":"pending","scope":"team","side":"home","field":"corners","line":5,"direction":"over"}
        settle({"x":[missing]},{identity(row):row},date(2026,12,31))
        self.assertEqual(missing["status"],"pending")
        settle({"x":[missing]},{identity(row):{**row,"status":"POST"}},date(2026,12,31))
        self.assertEqual(missing["status"],"void")
    def test_no_same_date_training(self):
        from research36 import chronological
        hist,_=chronological([self.row("2026-12-31")],date(2026,12,31))
        self.assertEqual(len(hist),0)
    def test_tennis_and_volley_require_real_scores(self):
        from research36 import match_event
        from volleyball_stats import explicit_date
        self.assertIsNone(match_event("t_o25",self.row("2026-12-30",score="3:2",info={"best_of":3})))
        self.assertTrue(match_event("t_o25",self.row("2026-12-30",score="2:1",info={"best_of":3})))
        self.assertEqual(explicit_date("30 December 2026"),date(2026,12,30))
        with self.assertRaises(ValueError):explicit_date("30 December")
    def test_observed_requires_twenty(self):
        from trend_lab import observed
        rows=[{"name":"Player","league":"Team","games":[{"date":"2026-12-30","v":{"pts":20 if i<5 else 10}} for i in range(20)]}]
        self.assertEqual(observed(rows,date(2026,12,31))[0]["change"],100)
        rows[0]["games"].pop()
        self.assertEqual(observed(rows,date(2026,12,31)),[])

class Recent361Tests(unittest.TestCase):
    def event(self,d,h="A",a="B",ft="2:1",ht="0:1",**kw):
        from triangle_model import labels
        x=dict(date=d,league="Premier League",home=h,away=a,home_id=h.lower(),away_id=a.lower(),season="2026",score=ft,half_time=ht,source="https://example.test/score",**kw)
        x["labels"]=labels(x);return x
    def test_recent_unique_filtered_and_sorted(self):
        from triangle_model import recent_reversals
        a=self.event("2026-12-30")
        b=self.event("2026-12-31","C","D",ft="1:2",ht="1:0")
        c=self.event("2027-01-01","E","F")
        old=self.event("2025-01-01","G","H")
        non=self.event("2026-12-29","I","J",ft="1:0",ht="1:0")
        res=recent_reversals([a,{**a,"season":"2025"},b,c,old,non],date(2026,12,31))
        self.assertEqual(res["recent_count"],2);self.assertEqual(res["last_event"],"2026-12-31")
        self.assertEqual([x["date"] for x in res["events"]],["2026-12-31","2026-12-30","2025-01-01"])
        self.assertEqual(res["events"][0]["labels"],{"HTFT":"1/2","WFB":"1/2"})
    def test_conflicts_and_unknown(self):
        from triangle_model import recent_reversals
        a=self.event("2026-12-30");b=self.event("2026-12-30",ft="3:1")
        self.assertEqual(recent_reversals([a,b],date(2026,12,31))["events"],[])
        wfb=self.event("2026-12-31",ht="1:1",goals_complete=True,goal_events=[{"score":"0:1"},{"score":"1:1"},{"score":"2:1"}])
        self.assertEqual(recent_reversals([wfb],date(2026,12,31))["events"][0]["labels"],{"WFB":"2/1"})
    def test_collect_adds_fresh_secondary_no_duplicates(self):
        from triangle_sources import collect,save
        from football_deep import cache_write
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/"out";out.mkdir();(root/"football_deep").mkdir()
            main=[self.event(f"2026-12-{i:02}",h=f"A{i}") for i in range(1,6)]
            fresh=self.event("2026-12-31",h="NEW")
            save(out/"htft_data.json",{"checked_at":"2026-12-31","matches":{"football":[{**fresh,"status":"FT"}]}})
            cache_write(root/"football_deep/openfootball.json.gz",{"checked":"2026-12-31","rows":main})
            rows,_,_=collect(root,out,date(2026,12,31))
            self.assertEqual(len(rows),6);self.assertEqual(rows[-1]["home"],"NEW")
    def test_current_full_enriches_current_season(self):
        from match_details import football_full
        row=dict(league="Premier League",date="2026-12-30",home="A",away="B",score="2:1",stats_home={},stats_away={})
        class DL:
            urls=[]
            def raw(self,url):
                self.urls.append(url)
                return json.dumps({"matches":[{"team1":"A","team2":"B","date":"2026-12-30","score":{"ft":[2,1],"ht":[0,1]},"bookings":[[],[]]}]}).encode()
        dl=DL();football_full([row],{},dl,[],date(2026,12,31))
        self.assertEqual(row["half_time"],"0:1")
        self.assertIn("2026-27/en.1-full.json",row["detail_source"])
    def test_future_and_unfinished_rejected(self):
        from update_stats import football_rows
        matches=[{"date":"2027-01-01","team1":"A","team2":"B","score":{"ft":[2,1]}},{"date":"2026-12-31","team1":"C","team2":"D","score":{"ft":[1,0]},"status":"live"}]
        self.assertEqual(football_rows(json.dumps({"matches":matches}),"test","League",date(2026,12,31)),[])
    def test_current_txt_can_add_missing_league(self):
        from football_expand import current_txt
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from history_stats import save,load
        from unittest.mock import patch
        class DL:
            def raw(self,url):return b"Wed Dec 30 2026\nA v B 2-1 (0-1)\nFri Jan 1 2027\nC v D"
        with TemporaryDirectory() as t:
            root=Path(t);save(root/"data.json",{"football":[]})
            with patch("football_expand.TXT_SOURCES",{"en.1":("england","1-premierleague.txt")}):
                current_txt(root,date(2026,12,31),DL())
            rs=load(root/"data.json")["football"];self.assertEqual(len(rs),2)
            self.assertEqual(rs[0]["status"],"FT");self.assertEqual(rs[1]["status"],"NS")


class Research362Tests(unittest.TestCase):
    def row(self,d="2027-01-01",status="FT",score="110:100",info=None):
        return dict(date=d,lid="l",hid="a",aid="b",home="A",away="B",league="NBA",
                    sport="nba",country="USA / Canada",status=status,score=score,info=info or {})
    def pick(self,r,**kw):
        return {**r,"market_code":"b_u239","status":"pending",**kw}
    def test_same_day_final_settles_without_touching_future(self):
        from research36 import settle,identity
        r=self.row();future=self.row("2027-01-02");p=self.pick(r);q=self.pick(future)
        settle({"x":[p,q]},{identity(r):r,identity(future):future},date(2027,1,1))
        self.assertEqual(p["status"],"hit")
        self.assertEqual(p["result"],"110:100")
        self.assertEqual(q["status"],"pending")
        self.assertNotIn("last_checked",q)
    def test_missing_stat_explained_and_retried(self):
        from research36 import settle,identity
        r=self.row()
        p=self.pick(r,scope="team",side="home",field="ast",line=20,direction="over")
        settle({"x":[p]},{identity(r):r},date(2027,1,1))
        self.assertEqual(p["status"],"pending")
        self.assertIn("Asysty",p["pending_reason"])
        self.assertEqual(p["result"],"110:100")
        r["info"]["stats_home"]={"ast":22}
        settle({"x":[p]},{identity(r):r},date(2027,1,2))
        self.assertEqual(p["status"],"hit")
        self.assertEqual(p["observed_value"],22)
        self.assertNotIn("pending_reason",p)
        r["info"]["stats_home"]={"ast":10}
        settle({"x":[p]},{identity(r):r},date(2027,1,3))
        self.assertEqual(p["observed_value"],22)
    def test_no_result_conflict_or_missing_fixture(self):
        from research36 import settle,identity
        r=self.row(status="CONFLICT",score="")
        p=self.pick(r);q=self.pick({**r,"hid":"another"})
        settle({"x":[p,q]},{identity(r):r},date(2027,1,1))
        self.assertIn("Sprzeczne",p["pending_reason"])
        self.assertIn("Nie znaleziono",q["pending_reason"])
        self.assertNotIn("result",p)
        self.assertEqual(p["status"],"pending")
    def test_verified_player_totals_and_conflicts(self):
        from match_calendar import nba_player_totals
        columns=["player","team","minutes","pts","fg3m","ast"]
        rows=[[str(i),team,48,pts,2,4] for team,pts in (("A",22),("B",20)) for i in range(5)]
        def match(info):return [1,"l","A","B","110:100","FT","","a","b","",info]
        a=match({"stats_home":{"ast":21},"stats_away_conflicts":["fg3m"]})
        nba_player_totals(a,columns,rows,"verified")
        self.assertEqual(a[-1]["stats_home"],{"ast":21,"fg3m":10})
        self.assertEqual(a[-1]["stats_away"],{"ast":20})
        b=match({})
        nba_player_totals(b,columns,rows[:-1],"verified")
        self.assertEqual(b[-1],{})
        c=match({})
        rows[0][3]=21
        nba_player_totals(c,columns,rows,"verified")
        self.assertEqual(c[-1],{})
    def test_rerun_does_not_replace_journal(self):
        from research36 import build
        from match_calendar import save
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        r=self.row();p=self.pick(r)
        fixture={**r,"status":"NS","score":"","home":"C","hid":"c"}
        new=self.pick(fixture,rank_score=75,rate=80,sample=20)
        with TemporaryDirectory() as t:
            root=Path(t);out=root/"out";out.mkdir()
            save(root/"insights.json",{"research36_journal":{r["date"]:[p]}})
            with patch("research36.read_rows",return_value=[r,fixture]),patch("research36.chronological",return_value=({},[])),patch("research36.choose",return_value=new),patch("research36.team_choose",return_value=[]):
                db=build(root,out,{"checked":r["date"],"leagues":{}},date(2027,1,1))
            self.assertEqual(db["today_picks"][0]["home"],"A")
            self.assertEqual(db["today_picks"][0]["status"],"hit")
            self.assertNotIn("current_preview",db)
            self.assertEqual(set(db["upcoming_rankings"]),{r["date"]})
            self.assertEqual(db["upcoming_rankings"][r["date"]]["match"][0]["home"],"A")

class Research37Tests(unittest.TestCase):
    def test_static_nhl_boxes_exact_match(self):
        from match_details import nhl_static_boxes,key
        d="2026-12-30"
        g=dict(event_id="2026020001",date=d,league="NHL",home="Boston Bruins",away="Toronto Maple Leafs",score="3:1",status="FT")
        rs=[dict(game_id=2026020001,game_date=d,home_away="home",team_abbrev="BOS",goals=3,shots_on_goal=31,hits=21),
            dict(game_id=2026020001,game_date=d,home_away="away",team_abbrev="TOR",goals=1,shots_on_goal=28,hits=17)]
        result=nhl_static_boxes(parquet(rs),{g["event_id"]:g},date(2027,1,1))
        self.assertEqual(result[key(g)][0],{"shots":31,"hits":21})
        self.assertFalse(nhl_static_boxes(parquet([rs[0],dict(rs[1],goals=2)]),{g["event_id"]:g},date(2027,1,1)))
        self.assertFalse(nhl_static_boxes(parquet([rs[0],dict(rs[1],game_date="2026-12-29")]),{g["event_id"]:g},date(2027,1,1)))
    def nba(self):
        return dict(event_id="0022600001",date="2026-12-30",league="NBA",home="Los Angeles Lakers",away="Boston Celtics",score="110:100",status="FT")
    def test_static_nba_boxes_exact_id_and_score(self):
        from match_details import nba_static_boxes,nba_known,key
        g=self.nba()
        rs=[dict(game_id=g["event_id"],season=2027,side="home",team_tricode="LAL",points=110,assists=25,three_pointers_made=11),
            dict(game_id=g["event_id"],season=2027,side="away",team_tricode="BOS",points=100,assists=22,three_pointers_made=8)]
        r=nba_static_boxes(parquet(rs),nba_known([g]),date(2027,1,1))
        self.assertEqual(r[key(g)][0],{"ast":25,"fg3m":11})
        self.assertFalse(nba_static_boxes(parquet([rs[0],dict(rs[1],season=2026)]),nba_known([g]),date(2027,1,1)))
        self.assertFalse(nba_static_boxes(parquet([rs[0],dict(rs[1],points=99)]),nba_known([g]),date(2027,1,1)))
    def test_static_nba_players_validate_minutes_points_and_duplicate(self):
        from player_match_logs import nba_static_players,NBA_FIELDS
        from match_details import nba_known
        g=self.nba();rs=[]
        for i in range(10):
            home=i<5
            rs.append(dict(game_id=g["event_id"],season=2027,side="home" if home else "away",
                team_tricode="LAL" if home else "BOS",person_id=i+1,first_name="Player",family_name=str(i),
                minutes="48:00",points=22 if home else 20,assists=4))
        out=nba_static_players(parquet(rs),nba_known([g]),date(2027,1,1))
        self.assertEqual(len(next(iter(out.values()))),10)
        self.assertEqual(next(iter(out.values()))[0][2+NBA_FIELDS.index("ast")],4)
        self.assertFalse(nba_static_players(parquet(rs[:-1]),nba_known([g]),date(2027,1,1)))
        self.assertFalse(nba_static_players(parquet(rs+[rs[0]]),nba_known([g]),date(2027,1,1)))
    def test_static_conflicts_are_not_published_as_stats(self):
        from match_details import add_static_stats
        from match_calendar import entry
        g={**self.nba(),"stats_home":{"ast":19}}
        add_static_stats(g,[{"ast":20,"fg3m":12},{}],"source","credit")
        self.assertEqual(g["stats_home_conflicts"],["ast"])
        self.assertEqual(g["stats_home"]["ast"],19)
        a=entry("nba",g,"2027-01-01")
        self.assertNotIn("ast",a[-1]["stats_home"])
        self.assertEqual(a[-1]["stats_home"]["fg3m"],12)
        add_static_stats(g,[{"ast":19},{}],"source","credit")
        self.assertNotIn("stats_home_conflicts",g)
    def test_calibration_weight_cold_start(self):
        from research37 import weight,calibration_losses,blend
        self.assertEqual(weight(99,[100,80,40,20,0]),0.)
        self.assertEqual(weight(100,[100,80,40,20,0]),1.)
        self.assertEqual(weight(100,[1,1,1,1,1]),0.)
        self.assertAlmostEqual(blend(.8,.4,.5),.6)
        self.assertLess(calibration_losses(.8,.4,1)[-1],calibration_losses(.8,.4,1)[0])
    def test_quality_missing_stats_not_zero(self):
        from research37 import quality
        r={"date":"2026-12-30","lid":"x","status":"FT","sport":"nba","info":{"stats_home":{"ast":0},"stats_away":{"ast":0},"stats_away_conflicts":["ast"]}}
        idx={"leagues":{"x":{"name":"NBA","sport":"nba","coverage":{"last_result":"2026-12-30","year_counts":{"2010":12,"2012":7}}}}}
        js=quality([r],idx,{"x":[{"date":"2026-12-31","status":"pending","pending_reason":"test"}]},date(2027,1,1),{"nba":["ast"]})
        self.assertEqual(js["leagues"][0]["fields"]["ast"],0)
        self.assertEqual(js["leagues"][0]["year_gaps"],["2011"])
        self.assertEqual(js["overdue"],1)
    def test_history_report_90_days_and_yesterday(self):
        from research36 import report
        data=[dict(date="2026-12-31",sport="nba",league="NBA",market_code="b_o219",status="hit",method="3.6"),
              dict(date="2026-12-01",sport="nba",league="NBA",market_code="team_ast_over_20",status="miss",scope="team",method="3.7")]
        x=report({"x":data},date(2027,1,1))
        self.assertEqual(x["periods"]["90"]["n"],2)
        self.assertEqual(x["yesterday"]["hit"],1)
        self.assertEqual(x["periods"]["all"]["rate"],50)
    def test_historical_gap_import(self):
        from triangle_sources import collect,save
        from football_deep import cache_write
        from tempfile import TemporaryDirectory
        from pathlib import Path
        def row(day,h,a):
            return dict(date=day,league="Premier League",home=h,away=a,home_id=h.lower(),away_id=a.lower(),season="2026",score="2:1",half_time="0:1",source="test",status="FT")
        with TemporaryDirectory() as t:
            root=Path(t);out=root/"out";out.mkdir();(root/"football_deep").mkdir()
            main=[row("2026-12-01","A","B"),row("2026-12-08","C","D"),row("2026-12-15","B","A")]
            secondary=[row("2026-12-10","A","C"),row("2026-12-02","A","B")]
            save(out/"htft_data.json",{"matches":{"football":main}})
            cache_write(root/"football_deep/openfootball.json.gz",{"checked":"2026-12-31","rows":secondary})
            rs,_,_=collect(root,out,date(2027,1,1))
            self.assertIn("2026-12-10",[r["date"] for r in rs])
            self.assertNotIn("2026-12-02",[r["date"] for r in rs])
    def test_wfb_earliest_tie_between_teams_is_unknown(self):
        from triangle_model import labels
        r={"score":"2:1","scorer_list":[[{"minute":"4"},{"minute":"4"}],[{"minute":"4"}]]}
        self.assertIsNone(labels(r)["WFB"])
    def test_static_retry_no_retry_on_forbidden(self):
        from update_stats import Downloader
        from unittest.mock import patch
        from urllib.error import HTTPError,URLError
        d=Downloader()
        with patch.object(d,"_raw_once",side_effect=[URLError("temporary"),b"ok"]) as call,patch("update_stats.time.sleep"):
            self.assertEqual(d.raw("https://huggingface.co/test"),b"ok")
            self.assertEqual(call.call_count,2)
        with patch.object(d,"_raw_once",side_effect=HTTPError("https://huggingface.co",403,"forbidden",{},None)) as call:
            with self.assertRaises(HTTPError):d.raw("https://huggingface.co/test")
            self.assertEqual(call.call_count,1)

from test_v38 import V38Tests
from test_v39 import V39Tests
from test_v40 import V40Tests
from test_v41 import V41Tests
from test_v42 import V42Tests
from test_v43 import V43Tests
from test_v44 import V44Tests
from test_v45 import V45Tests
from test_v46 import V46Tests
if __name__=="__main__":unittest.main()
