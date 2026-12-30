"""Validated, compact player box scores, split by sport and season."""
import io,json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import pyarrow.parquet as pq
import match_details as md
import history_stats as h
import update_stats as b

ROOT=Path(__file__).resolve().parent
NHL_PLAYERS="https://huggingface.co/datasets/jjerlee/nhl-analytics/resolve/main/data/player_box.parquet"
NBA_FIELDS=("minutes","pts","reb","ast","fgm","fga","fg3m","fg3a","ftm","fta","oreb","dreb","stl","blk","tov","pf","plus_minus")
NHL_FIELDS=("toi","goals","assists","points","plus_minus","pim","hits","sog","blocked_shots","faceoff_pct","saves","shots_against","save_pct")
def compact_key(r):return json.dumps(list(md.key(r)),ensure_ascii=False,separators=(",",":"))
def stat_value(key,v):
    if key=="toi" and isinstance(v,str):return v
    if key=="plus_minus":
        try:
            v=float(v)
            return v if __import__("math").isfinite(v) else None
        except (ValueError,TypeError):return None
    return md.number(v)
def save(path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False),encoding="utf-8")
    tmp.replace(path)
def nba_player_games(blob,today,known):
    accepted=set(md.nba_boxes(blob,"",today))
    by_pair={(k[0],k[2],k[3]):k for k in accepted if k in known}
    cols=["game_date","player_id","player_name","team","opponent","home",*NBA_FIELDS]
    rows=pq.ParquetFile(io.BytesIO(blob)).read(columns=cols,use_threads=False).to_pylist()
    out=defaultdict(list)
    for r in rows:
        a=b.team_name(r["team"],b.NBA_TEAMS);c=b.team_name(r["opponent"],b.NBA_TEAMS)
        if not a or not c or not r.get("player_name"):continue
        hn,an=(a,c) if r["home"] else (c,a)
        k=by_pair.get((b.iso_day(r["game_date"]).isoformat(),hn,an))
        if not k:continue
        out[compact_key(known[k])].append([r["player_name"],a,*[stat_value(f,r.get(f)) for f in NBA_FIELDS]])
    return out
def nhl_player_games(blob,known):
    cols=["game_id","game_date","player_id","player_name","team","position",*NHL_FIELDS]
    out=defaultdict(list);seen=set()
    pf=pq.ParquetFile(io.BytesIO(blob))
    for batch in pf.iter_batches(batch_size=8192,columns=cols,use_threads=False):
        for r in batch.to_pylist():
            g=known.get(str(r["game_id"]))
            if not g or not r.get("player_name") or b.iso_day(r["game_date"]).isoformat()!=g["date"]:continue
            team=b.team_name(r["team"],b.NHL_TEAMS)
            if team not in (g["home"],g["away"]):continue
            identity=(r["game_id"],r["player_id"])
            if identity in seen:continue
            seen.add(identity)
            out[compact_key(g)].append([r["player_name"],team,r.get("position"),*[stat_value(f,r.get(f)) for f in NHL_FIELDS]])
    return out
def run(root=ROOT,today=None,dl=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date()
    dl=dl or b.Downloader()
    target=root/"player_logs";target.mkdir(exist_ok=True)
    data=h.load(root/"match_details.json").get("matches",{})
    history=h.load(root/"history.json").get("matches",{})
    year=b.season_start(today);warnings=[]
    nba={md.key(r):r for r in data.get("nba",[])}
    nhl={md.key(r):r for r in data.get("nhl",[])}
    def write(sport,yr,rows,columns,source):
        p=target/f"{sport}-{yr}.json";previous=h.load(p)
        allowed=nba if sport=="nba" else nhl
        old={}
        for k,r in previous.get("games",{}).items():
            try:
                if tuple(json.loads(k)) in allowed:old[k]=r
            except (ValueError,TypeError):pass
        old.update(rows)
        if old:save(p,{"source":source,"columns":columns,"games":old,"checked_at":today.isoformat()})
        return len(old)
    for yr in range(year-h.HISTORY_SEASONS,year+1):
        p=target/f"nba-{yr}.json";old=h.load(p)
        if yr<year and old.get("games") and old.get("checked_at","")>=(today-h.timedelta(days=14)).isoformat():continue
        url=b.NBA_DATA+f"game_logs_{b.season_label(yr)}.parquet"
        try:
            rows=nba_player_games(dl.raw(url),today,nba)
            if rows:write("nba",yr,rows,["player","team",*NBA_FIELDS],url)
            else:warnings.append(f"NBA {yr}: no validated player match logs")
        except Exception as e:warnings.append(f"NBA {yr}: {str(e)[:160]}")
    ids={str(r["event_id"]):nhl[md.key(r)] for r in history.get("nhl",[]) if r.get("event_id") and md.key(r) in nhl}
    try:
        games=nhl_player_games(dl.raw(NHL_PLAYERS,max_bytes=100_000_000),ids)
        per=defaultdict(dict)
        for k,v in games.items():per[b.season_start(b.iso_day(json.loads(k)[0]))][k]=v
        for yr,rows in per.items():write("nhl",yr,rows,["player","team","position",*NHL_FIELDS],NHL_PLAYERS)
        if not games:warnings.append("NHL: no validated player match logs")
    except Exception as e:warnings.append("NHL players: "+str(e)[:160])
    # Never advertise or retain player tables for results no longer validated.
    summary={}
    for p in sorted(target.glob("*.json")):
        if p.name=="index.json":continue
        d=h.load(p);sport=p.stem.split("-")[0];allowed=nba if sport=="nba" else nhl
        good={k:v for k,v in d.get("games",{}).items() if tuple(json.loads(k)) in allowed}
        if good!=d.get("games",{}):d["games"]=good;save(p,d)
        if good:summary[p.stem]={"file":p.name,"matches":len(good),"checked_at":d.get("checked_at")}
    save(target/"index.json",{"files":summary,"warnings":warnings})
    print("Player box archive:",summary)
    for w in warnings:print("::warning::"+w)
if __name__=="__main__":run()

