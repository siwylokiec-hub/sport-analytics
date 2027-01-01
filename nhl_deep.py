"""CC BY 4.0 SportsDataverse season files, not a live API."""
import io,json,math,re
from collections import defaultdict
from datetime import datetime,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import pyarrow.parquet as pq
import history_stats as h
import update_stats as b
from match_details import key
from player_match_logs import NHL_FIELDS,save
ROOT=Path(__file__).resolve().parent
BASE="https://github.com/sportsdataverse/sportsdataverse-data/releases/download/"
CREDIT="SportsDataverse / fastRhockey-nhl-data, CC BY 4.0, filtered and normalized; https://github.com/sportsdataverse/fastRhockey-nhl-data"
def rows(blob):
    pf=pq.ParquetFile(io.BytesIO(blob))
    for batch in pf.iter_batches(batch_size=8192):yield from batch.to_pylist()
def num(x):
    return x if type(x) in (float,int) and math.isfinite(x) else None
def schedule(blob,today,url):
    out=[]
    for r in rows(blob):
        try:
            dt=b.iso_day(r["game_date"]);game=str(r["game_id"]);a=b.team_name(r["home_team_abbr"],b.NHL_TEAMS);c=b.team_name(r["away_team_abbr"],b.NHL_TEAMS)
            if not a or not c or a==c or game[4:6] not in ("02","03") or not 2010<=dt.year:continue
            x,y=r.get("home_score"),r.get("away_score");state=r.get("game_state")
            if state in ("OFF","FINAL") and dt<=today and type(x) is int and type(y) is int and 0<=min(x,y)<max(x,y)<=30:
                out.append(b.record("nhl",dt,a,c,f"{x}:{y}","FT",url,"CC BY 4.0",event_id=game,attribution=CREDIT,date_basis="league-local"))
            elif state in ("FUT","PRE") and today<=dt<=today+timedelta(days=13):
                out.append(b.record("nhl",dt,a,c,"","NS",url,"CC BY 4.0",event_id=game,attribution=CREDIT,date_basis="league-local",kickoff_utc=str(r["game_time"]) if r.get("game_time") is not None else ""))
        except (ValueError,TypeError,KeyError):continue
    return out
def archive(root=ROOT,today=None,dl=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date();dl=dl or b.Downloader()
    hp=root/"history.json";dp=root/"data.json";hist=h.load(hp);data=h.load(dp)
    current=b.season_start(today)+1;state=h.load(root/"nhl_deep_state.json")
    old=hist.setdefault("matches",{}).setdefault("nhl",[]);index={b.key(r):r for r in old};added=0
    # Current season always; rotate two historically incomplete seasons daily.
    # A failed or partial season is retried later, not treated as complete.
    season_counts=defaultdict(int)
    for r in old:
        if r.get("event_id") and r.get("status") in ("FT","AOT","AP"):
            try:season_counts[b.season_start(b.iso_day(r["date"]))+1]+=1
            except (ValueError,KeyError,TypeError):pass
    candidates=[]
    for yr in range(2011,current):
        status=state.get(str(yr),{})
        count=season_counts[yr]
        if status.get("results",0)>=100 and count>=status["results"]*.97 and status.get("checked","")>=str(today-timedelta(days=90)):continue
        attempt=status.get("attempted","")
        if attempt>=str(today-timedelta(days=7)):continue
        # Unchecked seasons first; then oldest attempts. Prioritize smaller coverage as a tiebreaker.
        candidates.append((attempt,count,-yr,yr))
    for yr in [current]+[v[3] for v in sorted(candidates)[:2]]:
        state.setdefault(str(yr),{})["attempted"]=str(today)
        url=BASE+f"nhl_schedules/nhl_schedule_{yr}.parquet"
        try:
            rr=schedule(dl.raw(url,max_bytes=30_000_000),today,url)
            count=0
            for r in rr:
                if r["status"]!="FT":continue
                k=b.key(r);prev=index.get(k)
                if prev:
                    if prev.get("score")==r["score"] and not prev.get("event_id"):prev["event_id"]=r["event_id"]
                    continue
                index[k]=r;added+=1;count+=1
            if yr==current:
                # only add future games not contradicted by existing confirmed results
                games=data.setdefault("matches",{}) if isinstance(data.get("matches"),dict) else data
                existing=games.get("nhl",[])
                if isinstance(existing,list):
                    known={b.key(r) for r in existing}
                    existing.extend(r for r in rr if r["status"]=="NS" and b.key(r) not in known)
                    games["nhl"]=existing
            if sum(r["status"]=="FT" for r in rr)>=100:state[str(yr)]={"results":sum(r["status"]=="FT" for r in rr),"checked":str(today),"attempted":str(today)}
            print("NHL static season",yr,count,"new",len(rr),"records")
        except Exception as e:print("::warning::NHL static season",yr,str(e)[:160])
    hist["matches"]["nhl"]=sorted(index.values(),key=lambda x:x["date"]);hist.setdefault("team_stats",{})["nhl"]=h.team_stats(hist["matches"]["nhl"])
    h.save(hp,hist);h.save(dp,data);h.save(root/"nhl_deep_state.json",state)
def player_boxes(blob,known):
    groups=defaultdict(dict);bad=set()
    for r in rows(blob):
        game=known.get(str(r.get("game_id")))
        if not game:continue
        team=b.team_name(r.get("team_abbrev"),b.NHL_TEAMS);name=r.get("player_name");pid=r.get("player_id");pos=r.get("position")
        if team not in (game["home"],game["away"]) or not name or not pid or str(r.get("game_date"))[:10]!=game["date"]:continue
        side=r.get("home_away")
        if side in ("home","away") and team!=game[side]:continue
        toi=r.get("toi")
        if not isinstance(toi,str) or not re.fullmatch(r"\d+:\d{2}",toi) or toi=="00:00" or toi=="0:00":continue
        vals={f:num(r.get(f)) for f in NHL_FIELDS};vals["toi"]=toi;vals["sog"]=num(r.get("shots_on_goal"))
        # Derive percentages only from documented values; percentages may be fractions or 0–100.
        fo=num(r.get("faceoff_winning_pctg"));vals["faceoff_pct"]=(fo/100 if fo>1 else fo) if fo is not None and 0<=fo<=100 else None
        m=re.fullmatch(r"(\d+)/(\d+)",str(r.get("save_shots_against","")))
        if pos=="G" and m and 0<=int(m[1])<=int(m[2]):
            vals["saves"],vals["shots_against"]=map(int,m.groups())
            vals["save_pct"]=vals["saves"]/vals["shots_against"] if vals["shots_against"] else None
        k=json.dumps(list(key(game)),ensure_ascii=False,separators=(",",":"));line=[name,team,pos,*[vals.get(f) for f in NHL_FIELDS]]
        if pid in groups[k] and groups[k][pid]!=line:bad.add(k)
        groups[k][pid]=line
    return {k:list(v.values()) for k,v in groups.items() if k not in bad and len(v)>=20 and len({r[1] for r in v.values()})==2}
def players(root=ROOT,today=None,dl=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date();dl=dl or b.Downloader();folder=root/"player_logs";folder.mkdir(exist_ok=True)
    records=h.load(root/"match_details.json").get("matches",{}).get("nhl",[])
    known={str(r["event_id"]):r for r in records if r.get("event_id") and r.get("status") in ("FT","AOT","AP")}
    idx=h.load(folder/"index.json");files=idx.setdefault("files",{})
    current=b.season_start(today)+1
    counts=defaultdict(int)
    for r in known.values():counts[b.season_start(b.iso_day(r["date"]))+1]+=1
    candidates=[]
    for yr,n in counts.items():
        if not 2011<=yr<current or n<50:continue
        old=h.load(folder/f"nhl-{yr-1}.json")
        if len(old.get("games",{}))/n<.95 and old.get("static_checked","")<str(today-timedelta(days=14)):
            candidates.append((len(old.get("games",{}))/n,-yr,yr))
    for yr in [current]+[v[2] for v in sorted(candidates)[:2]]:
        p=folder/f"nhl-{yr-1}.json";old=h.load(p)
        if yr!=current and old.get("static_checked","")>=str(today-timedelta(days=14)):continue
        try:
            url=BASE+f"nhl_player_boxscores/player_box_{yr}.parquet"
            rr=player_boxes(dl.raw(url,max_bytes=35_000_000),known);games=old.get("games",{})
            columns=["player","team","position",*NHL_FIELDS]
            if old and old.get("columns")!=columns:continue
            rr={k:v for k,v in rr.items() if b.season_start(b.iso_day(json.loads(k)[0]))==yr-1}
            if len(rr)<(1 if yr==current else 50):raise ValueError("too few matched games")
            for k,v in rr.items():
                # Keep the existing validated box unless new data has more participants.
                if len(v)>len(games.get(k,[])):games[k]=v
            save(p,{**old,"source":old.get("source") or CREDIT,"additional_source":CREDIT,"columns":columns,"games":games,"checked_at":str(today),"static_checked":str(today)})
            files[p.stem]={"file":p.name,"matches":len(games),"checked_at":str(today)}
            print("NHL static players",yr,len(rr))
        except Exception as e:print("::warning::NHL static players",yr,str(e)[:160])
    save(folder/"index.json",idx)
if __name__=="__main__":
    import sys
    players() if "--players" in sys.argv else archive()


