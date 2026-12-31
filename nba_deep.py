"""Historical NBA team totals and validated player logs, from static CSV files."""
import csv, io, json, math, re, gzip
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import history_stats as h
import update_stats as b
from match_details import key
from player_match_logs import NBA_FIELDS, save
ROOT=Path(__file__).resolve().parent
BASE="https://raw.githubusercontent.com/NocturneBear/NBA-Data-2010-2024/main/"
CREDIT="Vitalii Korolyk / NocturneBear NBA-Data-2010-2024 — publisher MIT; league rights not relicensed; personal research"
TEAM_FIELDS="FGM FGA FG3M FG3A FTM FTA OREB DREB REB AST TOV STL BLK BLKA PF PFD PTS PLUS_MINUS".split()
PLAYER_MAP=dict(pts="points",reb="reboundsTotal",ast="assists",fgm="fieldGoalsMade",fga="fieldGoalsAttempted",fg3m="threePointersMade",fg3a="threePointersAttempted",ftm="freeThrowsMade",fta="freeThrowsAttempted",oreb="reboundsOffensive",dreb="reboundsDefensive",stl="steals",blk="blocks",tov="turnovers",pf="foulsPersonal",plus_minus="plusMinusPoints")
def num(x,negative=False):
    try:
        v=float(x)
        if math.isfinite(v) and (negative or v>=0):return int(v) if v.is_integer() else v
    except (ValueError,TypeError):pass
    return None
def gid(x):
    s=str(x or "")
    return s.zfill(10) if s.isdigit() and 8<=len(s)<=10 else ""
def read_csv(blob):return csv.DictReader(io.StringIO(blob.decode("utf-8-sig")))
def team_name(s,name=None,day=None):
    if name in ("Charlotte Bobcats","New Jersey Nets","New Orleans Hornets"):return name
    if day and s=="CHA" and str(day)[:10]<"2014-07-01":return "Charlotte Bobcats"
    return b.team_name(s,b.NBA_TEAMS)
def team_stats(row):
    d={k.lower():v for k in TEAM_FIELDS if (v:=num(row.get(k),k=="PLUS_MINUS")) is not None}
    for a,c,field in (("fgm","fga","fg_pct"),("fg3m","fg3a","fg3_pct"),("ftm","fta","ft_pct")):
        if d.get(c) and d.get(a) is not None and d[a]<=d[c]:d[field]=round(100*d[a]/d[c],2)
    return d
def totals(blob,url,today):
    groups=defaultdict(list)
    for r in read_csv(blob):
        if gid(r.get("GAME_ID")):groups[gid(r["GAME_ID"])].append(r)
    result=[]
    for game,rr in groups.items():
        try:
            if len(rr)!=2 or game[:3] not in ("002","004","005"):continue
            if len({r["GAME_DATE"][:10] for r in rr})!=1:continue
            day=date.fromisoformat(rr[0]["GAME_DATE"][:10])
            if not date(2010,1,1)<=day<today:continue
            home=[r for r in rr if r["MATCHUP"].split(" ") == [r["TEAM_ABBREVIATION"],"vs.",next(x["TEAM_ABBREVIATION"] for x in rr if x is not r)]]
            away=[r for r in rr if r["MATCHUP"].split(" ") == [r["TEAM_ABBREVIATION"],"@",next(x["TEAM_ABBREVIATION"] for x in rr if x is not r)]]
            if len(home)!=1 or len(away)!=1:continue
            a,c=home[0],away[0];hn,an=team_name(a["TEAM_ABBREVIATION"],a.get("TEAM_NAME"),day),team_name(c["TEAM_ABBREVIATION"],c.get("TEAM_NAME"),day)
            p,q=num(a["PTS"]),num(c["PTS"])
            if not hn or not an or hn==an or type(p) is not int or type(q) is not int or min(p,q)<20 or max(p,q)>250 or p==q:continue
            if (a["WL"],c["WL"])!=(("W","L") if p>q else ("L","W")):continue
            result.append(b.record("nba",day,hn,an,f"{p}:{q}","FT",url,"Publisher MIT; personal research; league rights reserved",event_id=game,stats_home=team_stats(a),stats_away=team_stats(c),detail_source=url,attribution=CREDIT,date_basis="league-local"))
        except (ValueError,TypeError,KeyError,StopIteration):continue
    return result
def load_cache(path):
    if not path.exists():return {}
    with gzip.open(path,"rt",encoding="utf-8") as f:return json.load(f)
def cache(path,data):
    tmp=path.with_suffix(".tmp")
    with gzip.open(tmp,"wt",encoding="utf-8") as f:json.dump(data,f,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    tmp.replace(path)
def archive(root=ROOT,today=None,dl=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date();dl=dl or b.Downloader()
    p=root/"nba_deep_totals.json.gz";db=load_cache(p);changed=False
    for name in ("regular_season_totals_2010_2024.csv","play_off_totals_2010_2024.csv"):
        if db.get(name):continue
        try:
            rows=totals(dl.raw(BASE+name,max_bytes=40_000_000),BASE+name,today)
            if len(rows)<100:raise ValueError("archive unexpectedly small")
            db[name]=rows;changed=True
        except Exception as e:print("::warning::NBA archive",name,str(e)[:160])
    if db and changed:cache(p,db)
    d=h.load(root/"history.json")
    if not d.get("matches"):return
    old=d["matches"].get("nba",[]);index={b.key(r):r for r in old};added=0
    for r in (r for rows in db.values() for r in rows):
        k=b.key(r);o=index.get(k)
        if o:
            if o.get("status")=="FT" and o.get("score")==r["score"]:
                for f in ("stats_home","stats_away","detail_source","event_id"):
                    if not o.get(f):o[f]=r[f]
            continue
        index[k]=r;added+=1
    d["matches"]["nba"]=sorted(index.values(),key=lambda x:x["date"]);d.setdefault("team_stats",{})["nba"]=h.team_stats(d["matches"]["nba"])
    d["nba_archive_expansion"]={"source":CREDIT,"added":added,"cache_games":sum(map(len,db.values()))}
    h.save(root/"history.json",d);print("NBA historical totals",added,"new games")
def minutes(s):
    m=re.fullmatch(r"(\d+):(\d{2})",str(s or ""))
    return int(m[1])+int(m[2])/60 if m and int(m[2])<60 else num(s)
def player_rows(blob,known):
    return player_rows_many([blob],known)
def player_rows_many(blobs,known):
    from itertools import chain
    groups=defaultdict(list);seen=defaultdict(set);bad=set()
    for r in chain.from_iterable(read_csv(blob) for blob in blobs):
        g=gid(r.get("gameId"));game=known.get(g)
        if not game:continue
        if str(r.get("game_date",""))[:10]!=game["date"]:bad.add(g);continue
        team=team_name(r.get("teamTricode"),str(r.get("teamCity",""))+" "+str(r.get("teamName","")),game["date"]);person=r.get("personId");name=r.get("personName");mn=minutes(r.get("minutes"))
        if mn is None or mn<=0:continue
        if team not in (game["home"],game["away"]) or not person or not name:bad.add(g);continue
        if person in seen[g]:bad.add(g);continue
        seen[g].add(person)
        vals={f:num(r.get(src),f=="plus_minus") for f,src in PLAYER_MAP.items()};vals["minutes"]=round(mn,4)
        groups[g].append([name,team,*[vals.get(f) for f in NBA_FIELDS]])
    result={}
    for g,rs in groups.items():
        if g in bad:continue
        game=known[g];pts=list(map(int,game["score"].split(":")))
        sides=[[r for r in rs if r[1]==team] for team in (game["home"],game["away"])]
        pidx=2+NBA_FIELDS.index("pts");midx=2+NBA_FIELDS.index("minutes")
        if any(not a or any(x[pidx] is None for x in a) or sum(x[pidx] for x in a)!=p for a,p in zip(sides,pts)):continue
        mm=[sum(x[midx] for x in a) for a in sides]
        if min(mm)<238 or abs(mm[0]-mm[1])>2 or abs(mm[0]-240-25*round((mm[0]-240)/25))>2:continue
        result[json.dumps(list(key(game)),ensure_ascii=False,separators=(",",":"))]=rs
    return result
def players(root=ROOT,today=None,dl=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date();dl=dl or b.Downloader();folder=root/"player_logs";folder.mkdir(exist_ok=True)
    state=h.load(root/"nba_deep_players_state.json")
    details=h.load(root/"match_details.json").get("matches",{}).get("nba",[])
    known={gid(r.get("event_id")):r for r in details if gid(r.get("event_id")) and r.get("status")=="FT"}
    batches={"regular_merged_v32":[f"regular_season_box_scores_2010_2024_part_{i}.csv" for i in (1,2,3)],"playoffs_v32":["play_off_box_scores_2010_2024.csv"]}
    for name,parts in batches.items():
        historical=sum(int(r["date"][:4])<=2024 for r in known.values())
        if state.get(name,{}).get("matches") and state[name].get("known_historical")==historical:continue
        try:
            rr=player_rows_many((dl.raw(BASE+part,max_bytes=100_000_000) for part in parts),known);per=defaultdict(dict)
            for k,v in rr.items():per[b.season_start(b.iso_day(json.loads(k)[0]))][k]=v
            if len(rr)<50:raise ValueError("too few validated games")
            for yr,rs in per.items():
                path=folder/f"nba-{yr}.json";old=h.load(path);games=old.get("games",{})
                if old and old.get("columns")!=["player","team",*NBA_FIELDS]:continue
                for k,v in rs.items():
                    if len(v)>len(games.get(k,[])):games[k]=v
                save(path,{**old,"source":old.get("source") or CREDIT,"additional_source":CREDIT,"columns":["player","team",*NBA_FIELDS],"games":games,"checked_at":str(today)})
            state[name]={"matches":len(rr),"checked":str(today),"known_historical":historical};h.save(root/"nba_deep_players_state.json",state)
            print("Historical NBA player boxes",name,len(rr))
        except Exception as e:print("::warning::NBA historical players",name,str(e)[:150])
    idx=h.load(folder/"index.json");files=idx.setdefault("files",{})
    for path in folder.glob("nba-*.json"):
        db=h.load(path)
        if db.get("games"):files[path.stem]={"file":path.name,"matches":len(db["games"]),"checked_at":db.get("checked_at")}
    save(folder/"index.json",idx)
if __name__=="__main__":
    import sys
    players() if "--players" in sys.argv else archive()
