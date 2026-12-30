"""Open historical archives for the triangle lab, independent of legacy data."""
import csv, io, json
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from collections import defaultdict
from football_expand import DATASET, CREDIT, LEAGUES, TZ, clubkey
from update_stats import FOOT_LEAGUES, Downloader
from htft_data import pair, day, valid_ht

WFD="https://huggingface.co/datasets/mattcrawford/world-football-match-results/resolve/main/data/matches.csv"
WFD_CREDIT="Matt Crawford, World Football Database v1.0.0, https://doi.org/10.5281/zenodo.24420784 — CC BY 4.0; upstream CC0"
CREDITS=[CREDIT,WFD_CREDIT,"OpenFootball / existing Sport Analytics reconciled public archives"]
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
            if code and kickoff:
                utc=datetime.fromisoformat(kickoff.replace("Z","+00:00"))
                if not utc.tzinfo:continue
                d=utc.astimezone(ZoneInfo(TZ[code.split(".")[0]])).date()
            if not d or d>=today:continue
            ft=pair(r["ft_result"])
            if ft!=(int(r["home_goals"]),int(r["away_goals"])):continue
            league=FOOT_LEAGUES[code] if code else ("England · National League" if r["country"]=="England" and r["league_name"]=="National League" else f'{r["country"]} · {r["league_name"]} [{r["league"]}]')
            row=make(d,league,domestic_season(r["season"]),r["home_team"],r["away_team"],ft,pair(r.get("ht_result")),"Devetak CC BY 4.0",date_basis="league-local" if code else "UTC")
            if row:rows.append(row)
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
            if old.get(name,{}).get("checked")==str(today):continue
            rows=parser(dl.raw(url,max_bytes=40_000_000),today)
            before=old.get(name,{}).get("rows",[])
            if len(rows)<max(min_rows,len(before)*.90) or len({r["league"] for r in rows})<min_leagues:raise ValueError("archive unexpectedly small")
            old[name]={"checked":str(today),"rows":rows,"source":url}
        except Exception as e:
            print("::warning::Triangle source",name,str(e)[:160])
    if old:save(path,old)
    return old
def identity(r):return (r["league"],r["season"],r["date"],r["home_id"],r["away_id"])
def unique(rows):
    groups=defaultdict(list)
    for r in rows:groups[identity(r)].append(r)
    out=[]
    for group in groups.values():
        if len({r["score"] for r in group})!=1:continue
        row=dict(group[0]);ht={r["half_time"] for r in group if r["half_time"]}
        row["half_time"]=next(iter(ht)) if len(ht)==1 else ""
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
        if not d or not ft or d>=today or r.get("status")!="FT":continue
        row=make(d,r["league"],season(d),r["home"],r["away"],ft,pair(r.get("half_time")),r.get("source") or "Existing verified archive",date_basis="league-local")
        if not row:continue
        matches=index.get((row["league"],row["date"],row["home_id"],row["away_id"]),[])
        if len(matches)==1 and matches[0].get("score")==row["score"]:
            for f in ("scorer_list","goal_events","goals_complete","referee","round","detail_source"):
                if matches[0].get(f):row[f]=matches[0][f]
        rows.append(row)
    # Choose one primary source per entire league/season. This avoids
    # name/date alias collisions; enrich only exact identities and FT scores.
    cache=read(root/"triangle_source_cache.json")
    groups=defaultdict(lambda:defaultdict(list))
    for src,rr in (("core",rows),("devetak",cache.get("devetak",{}).get("rows",[])),("crawford",cache.get("crawford",{}).get("rows",[]))):
        for r in rr:groups[(r["league"],r["season"])][src].append(r)
    result=[]
    for group,sources in groups.items():
        prim=max(sources,key=lambda k:(len(sources[k]),k=="core",k=="devetak"))
        second=defaultdict(list)
        for k,rr in sources.items():
            if k!=prim:
                for r in rr:second[identity(r)].append(r)
        for r in unique(sources[prim]):
            exact=second.get(identity(r),[])
            if any(x["score"]!=r["score"] for x in exact):continue
            hts={x["half_time"] for x in [r]+exact if x["half_time"]}
            r["half_time"]=next(iter(hts)) if len(hts)==1 else ""
            for f in ("scorer_list","goal_events","goals_complete","referee","round","detail_source"):
                vals=[x[f] for x in exact if x.get(f)]
                if vals and not r.get(f) and all(v==vals[0] for v in vals):r[f]=vals[0]
            result.append(r)
    fixtures=[]
    for r in core.get("fixtures",[]):
        d=day(r.get("date"))
        if d and 0<=(d-today).days<14:
            fixtures.append(dict(r,season=season(d),home_id=clubkey(r["home"]),away_id=clubkey(r["away"])))
    return sorted(result,key=lambda r:(r["date"],identity(r))),fixtures,{k:{"checked":v.get("checked"),"rows":len(v.get("rows",[]))} for k,v in cache.items()}
