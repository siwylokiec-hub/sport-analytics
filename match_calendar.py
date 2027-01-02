"""Publish a date-indexed, read-only calendar from already validated static data.
Core verified stats are embedded; extended archive details remain referenced. No network calls.
"""
from collections import defaultdict, Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import hashlib, json, re, math
from football_expand import clubkey
from league_catalog import country_for
from triangle_sources import merge_stats

SPORTS=("football","nba","nhl","dart","volleyball","tennis")
FINISHED={"FT","AOT","AP"}
DETAIL_FIELDS=("stat_sources_home","stat_sources_away","stats_home_conflicts","stats_away_conflicts","source","detail_source","detail_license","license","half_time","stats_home","stats_away","scorer_list","goal_events","goal_minutes","goals_complete","lineups","referee","round","venue","city","attendance","date_basis","kickoff_utc","event_id","surface","tournament","best_of","supplement_source","supplement_license","attribution","labels","season_known","fixture_precision","fixture_checked")
# Array shape versioned in the index, reconstructed by calendar.js.
FIELDS=("day","league_id","home","away","score","status","season","home_id","away_id","time","detail")
def load(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
def save(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":"),allow_nan=False),encoding="utf-8")
def date_of(s):
    try:
        d=date.fromisoformat(s)
        return d if d.isoformat()==s else None
    except (ValueError,TypeError):return None
def team_id(sport,name):
    return clubkey(name) if sport=="football" else str(name).strip().casefold()
def league_id(sport,league):
    return hashlib.sha256((sport+"|"+league).encode()).hexdigest()[:16]
def is_finished(r):
    return r.get("status") in FINISHED and bool(r.get("score"))
def exact_date(r):
    basis=str(r.get("date_basis","")).lower()
    return bool(date_of(r.get("date"))) and not any(x in basis for x in ("not exact","tournament start","undated","approximate"))
def entry(sport,r,today,archive_season=None):
    if not exact_date(r) or not all(isinstance(r.get(k),str) and r[k].strip() for k in ("league","home","away")):return None
    d=r["date"]
    status=r.get("status","UNKNOWN")
    if status in FINISHED and d>today:return None
    if status=="NS" and d<today:status="UNKNOWN"
    if status in FINISHED and not r.get("score"):status="UNKNOWN"
    # No stale or unverified live results.
    if status not in FINISHED|{"NS","POST","CANC","ABD","CONFLICT","UNKNOWN"}:status="UNKNOWN"
    h,a=team_id(sport,r["home"]),team_id(sport,r["away"])
    if not h or not a or h==a:return None
    info={k:r[k] for k in DETAIL_FIELDS if r.get(k) is not None and r.get(k)!="" and r.get(k)!=[] and r.get(k)!={}}
    if archive_season is not None:
        # The existing season shard contains this detail. Preserve only date basis
        # and reference; richer results will be merged on exact agreement below.
        # Small verified snapshot survives an unavailable season shard.
        rich=bool(r.get("stats_home") or r.get("stats_away") or r.get("half_time") or r.get("goal_events"))
        core=("stats_home","stats_away","stats_home_conflicts","stats_away_conflicts","half_time","labels")
        keys=core+("source","detail_source","detail_license","license") if rich else core
        info={k:info[k] for k in keys if k in info}
        info.update(triangle=True,rich=rich)
        if r.get("home_id") and r.get("away_id") and [r["home_id"],r["away_id"]]!=[h,a]:
            info["archive_ids"]=[r["home_id"],r["away_id"]]
        if r.get("partial_goal_only"):info["partial_goal_only"]=True
    if r.get("partial_goal_only"):info["partial_goal_only"]=True
    for key in ("stats_home","stats_away"):
        if info.get(key+"_conflicts") and info.get(key):
            info[key]={f:v for f,v in info[key].items() if f not in info[key+"_conflicts"]}
    if r.get("kickoff_utc"):info["kickoff_utc"]=str(r["kickoff_utc"])
    return [int(d[-2:]),league_id(sport,r["league"]),r["home"],r["away"],str(r.get("score","")) if status in FINISHED else "",status,archive_season or "",h,a,str(r.get("time") or ""),info]
def merged(old,new):
    a,b=old[:],new[:];ai,bi=dict(a[-1]),dict(b[-1])
    fa,fb=a[5] in FINISHED,b[5] in FINISHED
    if a[5]=="CONFLICT" or b[5]=="CONFLICT" or fa and fb and a[4]!=b[4]:
        a[4]="";a[5]="CONFLICT";a[-1]={"conflict":True};return a
    if fa and not fb:
        # Do not attach pre-match data as match statistics.
        if not a[9]:a[9]=b[9]
        if bi.get("kickoff_utc") and not ai.get("kickoff_utc"):ai["kickoff_utc"]=bi["kickoff_utc"]
        a[-1]=ai;return a
    if fb and not fa:return merged(b,a)
    # A full football archive record has stable identity and a lazy details ref.
    if bi.get("triangle") and not ai.get("triangle"):
        a,b,ai,bi=b,a,bi,ai
    elif a[5]=="NS" and b[5] in ("POST","CANC","ABD"):
        return b
    c={**bi,**ai}
    if not ai.get("partial_goal_only") or not bi.get("partial_goal_only"):
        c.pop("partial_goal_only",None)
    for f in ("stats_home","stats_away"):
        stats=merge_stats([ai,bi],f)
        left,right=ai.get(f,{}) or {},bi.get(f,{}) or {}
        bad=set(ai.get(f+"_conflicts",[]))|set(bi.get(f+"_conflicts",[]))
        bad.update(k for k in left.keys() & right.keys() if left[k] is not None and right[k] is not None and left[k]!=right[k])
        if bad:
            c[f+"_conflicts"]=sorted(bad)
            stats={k:v for k,v in stats.items() if k not in bad}
        if stats:c[f]=stats
        else:c.pop(f,None)
    if ai.get("ht_conflict") or bi.get("ht_conflict") or (ai.get("half_time") and bi.get("half_time") and ai["half_time"]!=bi["half_time"]):
        c.pop("half_time",None);c["ht_conflict"]=True
        if "labels" in c:c["labels"]={**c["labels"],"HTFT":None}
    if bi.get("triangle") or ai.get("triangle"):c["triangle"]=True
    if ai.get("rich") or bi.get("rich"):c["rich"]=True
    if ai.get("fixture_precision")=="verified" or bi.get("fixture_precision")=="verified":
        verified_info=ai if ai.get("fixture_precision")=="verified" else bi
        for f in ("fixture_precision","fixture_checked","kickoff_utc","source","attribution"):
            if verified_info.get(f):c[f]=verified_info[f]
    elif c.get("fixture_precision")=="round" and (a[9] or b[9] or c.get("kickoff_utc")):
        c.pop("fixture_precision",None)
    a[-1]=c
    if not a[9]:a[9]=b[9]
    return a
def nba_player_totals(a,columns,rows,source):
    """Fill unavailable additive stats only from a complete, exact-score NBA box.
    Never override an existing team total or resolve a recorded conflict.
    """
    if a[5] not in FINISHED or a[-1].get("partial_goal_only") or not source:return
    if not isinstance(columns,list) or len(set(columns))!=len(columns):return
    if not {"player","team","pts","minutes"}<=set(columns):return
    if not isinstance(rows,list) or not rows or any(not isinstance(r,list) or len(r)!=len(columns) for r in rows):return
    records=[dict(zip(columns,r)) for r in rows]
    if any(not isinstance(r["player"],str) or not r["player"] or r["team"] not in (a[2],a[3]) for r in records):return
    if len({(r["team"],r["player"]) for r in records})!=len(records):return
    sides=[[r for r in records if r["team"]==team] for team in (a[2],a[3])]
    def valid(v):return type(v) in (int,float) and math.isfinite(v) and v>=0
    def total(rs,field):
        vs=[r.get(field) for r in rs]
        return sum(vs) if vs and all(valid(v) for v in vs) else None
    if not re.fullmatch(r"\d+:\d+",a[4]):return
    scores=list(map(int,a[4].split(":")))
    minutes=[total(rs,"minutes") for rs in sides]
    if any(m is None or m<238 or abs(m-240-25*round((m-240)/25))>2 for m in minutes):return
    if abs(minutes[0]-minutes[1])>2 or any(total(rs,"pts")!=score for rs,score in zip(sides,scores)):return
    for side,rs in zip(("home","away"),sides):
        key="stats_"+side
        stats=a[-1].get(key,{}) or {};added=[]
        for field in ("fg3m","ast","stl","blk","fgm","fga","fg3a","ftm","fta"):
            v=total(rs,field)
            if field not in a[-1].get(key+"_conflicts",[]) and stats.get(field) is None and v is not None and v==int(v):
                stats[field]=int(v);added.append(field)
        if added:
            a[-1][key]=stats
            a[-1]["player_totals_fields_"+side]=added
            a[-1]["player_totals_source"]=source

def enrich_nba_logs(root,month,leagues,today):
    folder=root/"player_logs"
    if not folder.is_dir():return
    # Only current and recent months; historic coverage is otherwise unchanged.
    cutoff=(date.fromisoformat(today)-timedelta(days=240)).isoformat()
    for path in sorted(folder.glob("nba-*.json")):
        try:year=int(path.stem.split("-")[-1])
        except ValueError:continue
        if year<int(cutoff[:4])-1:continue
        data=load(path)
        for key,rows in data.get("games",{}).items():
            try:d,league,h,a,score=json.loads(key)
            except (ValueError,TypeError):continue
            if not isinstance(d,str) or not cutoff<=d<=today or not date_of(d) or league!="NBA":continue
            lid=league_id("nba",league)
            match=month.get(d[:7],{}).get((int(d[-2:]),lid,team_id("nba",h),team_id("nba",a)))
            if match and (match[2],match[3],match[4])==(h,a,score):
                nba_player_totals(match,data.get("columns"),rows,data.get("source"))

def calendar_build(root,output,today=None):
    today=str(today or datetime.now(ZoneInfo("Europe/Warsaw")).date())
    dest=output/"calendar_data"
    month=defaultdict(dict);leagues={};counts=Counter();undated=Counter();tri=load(output/"triangle_data/index.json")
    from schedule46 import corrections,normalize
    verified=corrections(root,date.fromisoformat(today))
    def add(s,r,season=None):
        if s=="football":r=normalize(r,verified)
        if not exact_date(r):
            undated[s]+=1;return
        a=entry(s,r,today,season)
        if not a:return
        lid=a[1];l=r["league"]
        if lid not in leagues:
            country=country_for(l) if s=="football" else {"nba":"USA / Canada","nhl":"USA / Canada","volleyball":"Poland","dart":"International","tennis":"International"}[s]
            leagues[lid]={"sport":s,"name":l,"country":country}
        key=(a[0],lid,a[7],a[8]);m=month[r["date"][:7]]
        if key in m:m[key]=merged(m[key],a)
        else:m[key]=a
    # Prefer the exact full-archive identity as the primary link.
    for l in tri.get("leagues",[]):
        lid=league_id("football",l["league"])
        meta=load(output/"triangle_data"/(l["id"]+".json"))
        for season,file in meta.get("match_files",{}).items():
            for r in load(output/"triangle_data"/file).get("matches",[]):
                add("football",{**r,"league":l["league"],"status":"FT"},season)
        leagues.setdefault(lid,{"sport":"football","name":l["league"],"country":l.get("country") or country_for(l["league"])})
        leagues[lid]["triangle_id"]=l["id"]
    # Exact same day, league, teams and score is required for enriching a record.
    for s,rows in load(root/"match_details.json").get("matches",{}).items():
        if s in SPORTS:
            for r in rows:add(s,r)
    for s,rows in load(root/"history.json").get("matches",{}).items():
        if s in SPORTS:
            for r in rows:
                if isinstance(r,dict):add(s,r)
    for s,rows in load(root/"archive_extra.json").get("matches",{}).items():
        if s in SPORTS:
            for r in rows:add(s,r)
    for filename in ("football_txt.json","football_openligadb.json","football_wiki_results.json"):
        for r in load(root/filename).get("matches",[]):
            if isinstance(r,dict) and r.get("status") in FINISHED:add("football",r)
    raw=load(root/"data.json")
    for s in SPORTS:
        rs=raw.get(s,[])
        if isinstance(rs,dict):rs=rs.get("matches",[])
        if isinstance(rs,list):
            for r in rs:
                if isinstance(r,dict):add(s,r)
    for p in tri.get("fixtures",[]):
        r=p.get("fixture",{})
        if r:
            r=normalize(r,verified)
            add("football",r)
            d=r.get("date","")
            lid=league_id("football",r["league"])
            k=(int(d[-2:]),lid,team_id("football",r["home"]),team_id("football",r["away"]))
            a=month[d[:7]].get(k)
            if a and a[5]=="NS":a[-1]["analysis"]={"models":p.get("models",{}),"paths":p.get("paths",[])}
    for v in load(root/"volleyball_stats.json").get("seasons",{}).values():
        undated["volleyball"]+=len(v.get("undated_matches",[]))
        for r in v.get("matches",[]):
            add("volleyball",{**r,"league":"Polska · najwyższa liga mężczyzn","source":v.get("source",""),"date_basis":"league-local"})
    # Explicit, source-verified tennis matches are separate from approximate tournament dates.
    for r in load(root/"tennis_stats.json").get("exact_matches",[]):
        add("tennis",r)
    for r in verified.values():
        d=r["date"];lid=league_id("football",r["league"]);fid=team_id("football",r["home"]);aid=team_id("football",r["away"])
        # If the raw data has an explicitly terminal event nearby, do not resurrect it.
        blocked=False
        for offset in range(-3,4):
            q=(date.fromisoformat(d)+timedelta(days=offset)).isoformat()
            a=month.get(q[:7],{}).get((int(q[-2:]),lid,fid,aid))
            if a and a[5] not in ("NS","UNKNOWN"):blocked=True;break
        if blocked:
            key=(int(d[-2:]),lid,fid,aid)
            old=month.get(d[:7],{}).get(key)
            if old and old[5] in ("NS","UNKNOWN"):month[d[:7]].pop(key,None)
        elif d>=today:add("football",r)
    # Independently merged archive shards can carry an old round-day placeholder.
    # Drop only the provisional copy when there is exactly one nearby timed day.
    timed=defaultdict(set)
    for m,entries in month.items():
        for a in entries.values():
            if leagues[a[1]]["sport"]=="football" and a[5]=="NS" and (a[9] or a[-1].get("kickoff_utc")):
                timed[(a[1],a[7],a[8])].add(date.fromisoformat(f"{m}-{a[0]:02}"))
    for m,entries in month.items():
        for key,a in list(entries.items()):
            if a[5]!="NS" or a[-1].get("fixture_precision")!="round":continue
            day=date.fromisoformat(f"{m}-{a[0]:02}")
            nearby={d for d in timed[(a[1],a[7],a[8])] if abs((d-day).days)<=3}
            if len(nearby)==1 and day not in nearby:del entries[key]
    enrich_nba_logs(root,month,leagues,today)
    months={};hist=defaultdict(list);first=None;last=None
    coverage=defaultdict(lambda:{"finished":0,"detailed":0,"first_result":None,"last_result":None,"last_detail":None,"upcoming":0,"next_fixture":None,"last_fixture":None,"conflicts":0})
    league_coverage=defaultdict(lambda:{"finished":0,"detailed":0,"first_result":None,"last_result":None,"last_detail":None,"upcoming":0,"next_fixture":None,"last_fixture":None,"conflicts":0})
    horizon=(date.fromisoformat(today)+timedelta(days=14)).isoformat()
    recent=(date.fromisoformat(today)-timedelta(days=45)).isoformat()
    for m,rr in sorted(month.items()):
        rows=sorted(rr.values(),key=lambda x:(x[0],x[1],x[9],x[2],x[3]))
        days=Counter();sport_days=defaultdict(Counter);parts={};batches=defaultdict(list)
        for a in rows:
            d=f"{m}-{a[0]:02}";s=leagues[a[1]]["sport"];counts[s]+=1;days[a[0]]+=1;sport_days[s][a[0]]+=1
            first=min(first,d) if first else d;last=max(last,d) if last else d
            for record in (coverage[s],league_coverage[a[1]]):
                if a[5] in FINISHED and not a[-1].get("partial_goal_only"):
                    record["finished"]+=1;record["last_result"]=d
                    record["first_result"]=record["first_result"] or d
                    ys=record.setdefault("year_counts",{});ys[d[:4]]=ys.get(d[:4],0)+1
                    if a[-1].get("stats_home") or a[-1].get("stats_away"):
                        record["detailed"]+=1;record["last_detail"]=d
                elif a[5]=="NS" and today<=d<=horizon:
                    record["upcoming"]+=1;record["next_fixture"]=record["next_fixture"] or d;record["last_fixture"]=d
                elif a[5]=="CONFLICT":record["conflicts"]+=1
            part=f"{m}-{a[0]:02}.json" if d>=recent else f"{m}-w{(a[0]-1)//7+1}.json"
            batches[part].append(a);parts[a[0]]=part
            # Non-football histories are compact per league, loaded only on request.
            # Football uses its existing league/season index to avoid duplication.
            if a[5] in FINISHED and not a[-1].get("partial_goal_only") and not a[-1].get("triangle"):
                hist[a[1]].append([d,a[2],a[3],a[4],a[7],a[8],a[-1].get("stats_home",{}),a[-1].get("stats_away",{}),a[-1].get("half_time","")])
        for part,items in batches.items():save(dest/part,items)
        months[m]={"days":dict(days),"sport_days":{s:dict(v) for s,v in sport_days.items()},"matches":len(rows),"parts":parts}
    for lid,rr in hist.items():
        save(dest/"history"/(lid+".json"),rr)
        leagues[lid]["history"]=True
    for lid,r in league_coverage.items():leagues[lid]["coverage"]=r
    for s in SPORTS:coverage[s]["undated"]=undated[s]
    idx={"version":2,"fields":FIELDS,"checked":today,"first":first,"last":last,"counts":dict(counts),"undated":dict(undated),"months":months,"leagues":leagues,"coverage":dict(coverage)}
    save(dest/"index.json",idx)
    print("Match calendar:",sum(counts.values()),"dated records",len(months),"months",dict(counts),"undated excluded",dict(undated))
    return idx


