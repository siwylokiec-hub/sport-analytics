"""Open historical archives for the triangle lab, independent of legacy data."""
import csv, io, json
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from collections import defaultdict
from football_expand import DATASET, CREDIT, LEAGUES, TZ, clubkey
from polish_clubs import polish_key
from update_stats import FOOT_LEAGUES, Downloader
from htft_data import pair, day, valid_ht

WFD="https://huggingface.co/datasets/mattcrawford/world-football-match-results/resolve/main/data/matches.csv"
WFD_CREDIT="Matt Crawford, World Football Database v1.0.0, https://doi.org/10.5281/zenodo.24420784 — CC BY 4.0; upstream CC0"
CREDITS=[CREDIT,WFD_CREDIT,"OpenFootball / existing Sport Analytics reconciled public archives"]
COUNTRY_TZ={"Algeria":"Africa/Algiers","Morocco":"Africa/Casablanca","Egypt":"Africa/Cairo","Tunisia":"Africa/Tunis","Israel":"Asia/Jerusalem","Poland":"Europe/Warsaw","Germany":"Europe/Berlin","Spain":"Europe/Madrid","Italy":"Europe/Rome","France":"Europe/Paris","England":"Europe/London","Scotland":"Europe/London","Portugal":"Europe/Lisbon","Netherlands":"Europe/Amsterdam","Belgium":"Europe/Brussels","Austria":"Europe/Vienna","Greece":"Europe/Athens","Turkey":"Europe/Istanbul","Czech Republic":"Europe/Prague","Denmark":"Europe/Copenhagen","Sweden":"Europe/Stockholm","Norway":"Europe/Oslo","Finland":"Europe/Helsinki","Ireland":"Europe/Dublin","Iceland":"Atlantic/Reykjavik","Switzerland":"Europe/Zurich","Estonia":"Europe/Tallinn","Latvia":"Europe/Riga","Lithuania":"Europe/Vilnius","Hungary":"Europe/Budapest","Romania":"Europe/Bucharest","Bulgaria":"Europe/Sofia","Serbia":"Europe/Belgrade","Slovenia":"Europe/Ljubljana","Japan":"Asia/Tokyo","South Korea":"Asia/Seoul","China":"Asia/Shanghai","Saudi Arabia":"Asia/Riyadh","India":"Asia/Kolkata","Kuwait":"Asia/Kuwait","Thailand":"Asia/Bangkok","Azerbaijan":"Asia/Baku"}
WFD_MAP={"Österr. 2. Liga":"at.2","Österr. Bundesliga":"at.1","Dutch Eredivisie":"nl.1","English Championship":"en.2","English Premier League":"en.1","Italian Serie B":"it.2","Portuguese Primeira Liga":"pt.1","Scottish Premiership":"sco.1","Segunda División de España":"es.2"}
def save(path,data):
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False),encoding="utf-8")
    temp.replace(path)
def read(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
def season(d): return str(d.year-(d.month<7))
def clean_season(s):
    s=str(s).strip()
    return s[:4] if len(s)>=4 and s[:4].isdigit() else ""
def domestic_season(s):
    return clean_season(s) if "-" in str(s) or "/" in str(s) else str(s)
def score(v):return ":".join(map(str,v)) if v is not None else ""
def make(d,league,ss,h,a,ft,ht,src,**kw):
    if not d or d.year<2010 or not ss or not league or not h or not a or not clubkey(h) or clubkey(h)==clubkey(a) or not ft:return None
    return dict(date=str(d),league=league,season=ss,home=h,away=a,home_id=clubkey(h),away_id=clubkey(a),score=score(ft),
                half_time=score(ht) if valid_ht(ht,ft) else "",source=src,**kw)
def ccby(blob,today):
    rows=[]
    for r in csv.DictReader(io.StringIO(blob.decode("utf-8-sig"))):
        try:
            d=day(r["match_date"]); code=LEAGUES.get(r["league"])
            kickoff=r.get("kickoff_utc")
            tz=TZ.get(code.split(".")[0]) if code else COUNTRY_TZ.get(r.get("country"))
            if tz and kickoff:
                utc=datetime.fromisoformat(kickoff.replace("Z","+00:00"))
                if not utc.tzinfo:continue
                d=utc.astimezone(ZoneInfo(tz)).date()
            if not d or d>=today:continue
            ft=pair(r["ft_result"])
            if ft!=(int(r["home_goals"]),int(r["away_goals"])):continue
            league=FOOT_LEAGUES[code] if code else ("England · National League" if r["country"]=="England" and r["league_name"]=="National League" else f'{r["country"]} · {r["league_name"]} [{r["league"]}]')
            row=make(d,league,domestic_season(r["season"]),r["home_team"],r["away_team"],ft,pair(r.get("ht_result")),"Devetak CC BY 4.0",date_basis="league-local" if tz and kickoff else "UTC",license="CC BY 4.0",attribution=CREDIT,kickoff_utc=kickoff or "")
            if row:
                minutes=[int(v) for v in str(r.get("all_goal_times","")).split(",") if v.isdigit() and 1<=int(v)<=130]
                if sum(ft)==len(minutes) and minutes:row["goal_minutes"]=minutes
                rows.append(row)
        except (ValueError,TypeError,KeyError):continue
    return rows
def wfd(blob,today):
    rows=[]
    for r in csv.DictReader(io.StringIO(blob.decode("utf-8-sig"))):
        try:
            d=day(r["date"])
            if not d or d>=today or d.year<2010:continue
            if not any(x in r["upstream_licence"].lower() for x in ("cc0","public domain")):continue
            # Exclude cup competitions, shootouts and non-domestic rows.
            if r.get("pen_home") or r.get("pen_away") or r["country"]=="International" or r["competition_name"].startswith(("World Cup","Euro","UEFA")):continue
            ft=pair(r["home_goals"]+":"+r["away_goals"])
            ht=pair(r["ht_home_goals"]+":"+r["ht_away_goals"])
            code=WFD_MAP.get(r["competition_name"])
            league=FOOT_LEAGUES[code] if code else ("England · National League" if r["competition_name"]=="English National League" else f'{r["country"]} · {r["competition_name"]} [WFD {r["competition_id"]}]')
            row=make(d,league,domestic_season(r["season"]),r["home_team"],r["away_team"],ft,ht,"Crawford CC BY 4.0",round=r.get("round",""),date_basis="source date")
            if row:rows.append(row)
        except (ValueError,TypeError,KeyError):continue
    return rows
def refresh(root,today,dl=None):
    dl=dl or Downloader()
    path=root/"triangle_source_cache.json"; old=read(path)
    for name,url,parser,min_rows,min_leagues in (("devetak",DATASET,ccby,60000,80),("crawford",WFD,wfd,3000,5)):
        try:
            rows=parser(dl.raw(url,max_bytes=40_000_000),today)
            before=old.get(name,{}).get("rows",[])
            if len(rows)<max(min_rows,len(before)*.90) or len({r["league"] for r in rows})<min_leagues:raise ValueError("archive unexpectedly small")
            old[name]={"checked":str(today),"rows":rows,"source":url}
        except Exception as e:
            print("::warning::Triangle source",name,str(e)[:160])
    if old:save(path,old)
    return old
def identity(r):return (r["league"],r["season"],r["date"],r["home_id"],r["away_id"])
def merge_stats(rows,field):
    keys={k for r in rows for k in (r.get(field) or {})}
    out={}
    for k in keys:
        v=[r[field][k] for r in rows if k in (r.get(field) or {}) and r[field][k] is not None]
        if v and all(x==v[0] for x in v):out[k]=v[0]
    return out
def unique(rows):
    groups=defaultdict(list)
    for r in rows:groups[identity(r)].append(r)
    out=[]
    for group in groups.values():
        if len({r["score"] for r in group})!=1:continue
        row=dict(group[0]);ht={r["half_time"] for r in group if r["half_time"]}
        row["half_time"]=next(iter(ht)) if len(ht)==1 else ""
        for f in ("scorer_list","goal_events","goal_minutes","goals_complete","referee","round","detail_source","detail_license","attribution","stats_home","stats_away"):
            vals=[r[f] for r in group if r.get(f)]
            if vals and all(v==vals[0] for v in vals):row[f]=vals[0]
        for f in ("stats_home","stats_away"):row[f]=merge_stats(group,f)
        out.append(row)
    return out
def collect(root,output,today):
    core=read(output/"htft_data.json")
    details=read(root/"match_details.json").get("matches",{}).get("football",[])
    index=defaultdict(list)
    for r in details:
        index[(r.get("league"),r.get("date"),clubkey(r.get("home","")),clubkey(r.get("away","")))].append(r)
    rows=[]
    for r in core.get("matches",{}).get("football",[]):
        d=day(r.get("date"));ft=pair(r.get("score"))
        if not d or not ft or d>today or r.get("status")!="FT":continue
        row=make(d,r["league"],season(d),r["home"],r["away"],ft,pair(r.get("half_time")),r.get("source") or "Existing verified archive",date_basis="league-local")
        if not row:continue
        matches=index.get((row["league"],row["date"],row["home_id"],row["away_id"]),[])
        if len(matches)==1 and matches[0].get("score")==row["score"]:
            for f in ("scorer_list","goal_events","goal_minutes","goals_complete","referee","round","detail_source","detail_license","attribution","stats_home","stats_away"):
                if matches[0].get(f):row[f]=matches[0][f]
        rows.append(row)
    from football_deep import caches
    cache=read(root/"triangle_source_cache.json")
    groups=defaultdict(lambda:defaultdict(list))
    all_sources=[("core",rows),("devetak",cache.get("devetak",{}).get("rows",[])),("crawford",cache.get("crawford",{}).get("rows",[]))]
    source_status={k:{"checked":v.get("checked"),"rows":len(v.get("rows",[]))} for k,v in cache.items()}
    source_status["core"]={"checked":core.get("checked_at"),"rows":len(rows)}
    new_fixtures=[]
    for name,p in caches(root):
        all_sources.append((name+("-goals" if name.startswith("incidents-") else ""),p.get("rows",[])))
        if p.get("goals"):all_sources.append((name+"-goals",p["goals"]))
        source_status[name]={"checked":p.get("checked"),"rows":len(p.get("rows",[])),"goal_records":len(p.get("goals",[])),"fixtures":len(p.get("fixtures",[]))}
        if p.get("checked")==str(today):new_fixtures.extend(p.get("fixtures",[]))
    for src,rr in all_sources:
        for r0 in rr:
            r=dict(r0,home_id=clubkey(r0["home"]),away_id=clubkey(r0["away"]))
            if r["home_id"]!=r["away_id"]:groups[(r["league"],r["season"])][src].append(r)
    result=[]
    for group,sources in groups.items():
        # A goal-only file excludes 0–0s and cannot define the denominator.
        full=[k for k in sources if not k.endswith("-goals")]
        if not full and all(k.startswith("incidents-") for k in sources):continue
        prim=max(full or list(sources),key=lambda k:(len({identity(r) for r in sources[k]}),k=="core",k=="devetak"))
        # Largest archive defines old coverage, but newer full sources must not
        # disappear simply because their total record count is smaller.
        base=unique(sources[prim])
        latest=max((r["date"] for r in base),default="")
        primary_ids={identity(r) for r in sources[prim]}
        # A smaller trusted full archive can fill holes inside the main season.
        # Require both clubs already known in that season, no same-day team clash
        # and no close-date duplicate of the same home/away pairing.
        primary_teams={t for r in base for t in (r["home_id"],r["away_id"])}
        occupied={(r["date"],t) for r in base for t in (r["home_id"],r["away_id"])}
        pair_dates=defaultdict(list)
        for r in base:
            pair_dates[(r["home_id"],r["away_id"])].append(day(r["date"]))
        def historical_gap(r):
            if r.get("season_known") is False or not {r["home_id"],r["away_id"]}<=primary_teams:return False
            if any((r["date"],t) in occupied for t in (r["home_id"],r["away_id"])):return False
            d=day(r["date"])
            return bool(d and not any(x and abs((d-x).days)<=3 for x in pair_dates[(r["home_id"],r["away_id"])]))
        second=defaultdict(list);new=defaultdict(list)
        for k,rr in sources.items():
            if k!=prim:
                for r in rr:
                    ix=identity(r)
                    second[ix].append(r)
                    if k in full and not r.get("partial_goal_only") and (r["date"]>latest or historical_gap(r)) and ix not in primary_ids:new[ix].append(r)
        extra=unique([r for rr in new.values() for r in rr])
        extra_teams=defaultdict(set)
        for r in extra:
            for t in (r["home_id"],r["away_id"]):extra_teams[(r["date"],t)].add(identity(r))
        extra=[r for r in extra if all(len(extra_teams[(r["date"],t)])==1 for t in (r["home_id"],r["away_id"]))]
        for r in base+extra:
            exact=second.get(identity(r),[])
            if any(x["score"]!=r["score"] for x in exact):continue
            hts={x["half_time"] for x in [r]+exact if x["half_time"]}
            r["half_time"]=next(iter(hts)) if len(hts)==1 else ""
            for f in ("scorer_list","goal_events","goal_minutes","goals_complete","referee","round","detail_source","detail_license","venue","city","attendance","attribution","license","kickoff_utc"):
                vals=[x[f] for x in [r]+exact if x.get(f)]
                if vals and all(v==vals[0] for v in vals):r[f]=vals[0]
                elif vals:r.pop(f,None)
            for f in ("stats_home","stats_away"):r[f]=merge_stats([r]+exact,f)
            if r.get("goal_events") and r.get("goals_complete"):
                r["detail_source"]=next((x.get("source") for x in exact if x.get("goal_events")==r["goal_events"]),r.get("detail_source") or r["source"])
            result.append(r)
    # Combine only dated upcoming fixtures, with a single identity per pair/date.
    seen=set();fixtures=[]
    finished={(r["league"],r["date"],r["home_id"],r["away_id"]) for r in result}
    for r in [*core.get("fixtures",[]),*new_fixtures]:
        d=day(r.get("date"))
        if not d or not 0<=(d-today).days<14:continue
        f=dict(r,season=r.get("season") or season(d),home_id=clubkey(r["home"]),away_id=clubkey(r["away"]))
        k=(f["league"],f["date"],f["home_id"],f["away_id"])
        if k not in seen and k not in finished:
            seen.add(k);fixtures.append(f)
    from schedule46 import corrections,apply,resolve_provisional
    fixtures=resolve_provisional(apply(fixtures,corrections(root,today),today))
    fixtures=[dict(r,season=r.get("season") or season(day(r["date"])),home_id=clubkey(r["home"]),away_id=clubkey(r["away"])) for r in fixtures if r.get("status")=="NS" and (r["league"],r["date"],clubkey(r["home"]),clubkey(r["away"])) not in finished]
    return sorted(result,key=lambda r:(r["date"],identity(r))),sorted(fixtures,key=lambda r:(r["date"],r["league"],r["home"])),source_status


