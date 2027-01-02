"""Static open-data import; no sports API, no credentials. Source cache is gzip partitioned."""
import csv, io, json, re, gzip, zipfile, subprocess, tempfile
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from triangle_sources import make, score, domestic_season, day, pair, valid_ht
from league_catalog import league_for, country_for, country_top
from football_expand import clubkey, MONTHS
from update_stats import Downloader
ROOT=Path(__file__).resolve().parent
ODC="https://github.com/schochastics/football-data"
OPEN="https://github.com/openfootball/football.json"
SOUTH="https://github.com/openfootball/south-america"
CREDITS=["https://github.com/datasets/football-datasets — ODC PDDL 1.0; upstream Football-Data.co.uk, data normalized",OPEN+" — CC0",SOUTH+" — CC0","https://github.com/openfootball/world — CC0",ODC+" — David Schoch, Open Data Commons Attribution License 1.0; https://opendatacommons.org/licenses/by/1-0/ — filtered, normalized, aggregated"]
CREDITS.append("11footy — CC BY-NC 4.0; https://github.com/fm-devlab/11footy-dataset — filtered and normalized; https://creativecommons.org/licenses/by-nc/4.0/")
GOAL_MAP={
"eng-premier-league":"en.1","aut-bundesliga":"at.1","ger-bundesliga":"de.1","deu-bundesliga":"de.1","esp-primera-division":"es.1","esp-la-liga":"es.1","ita-serie-a":"it.1","fra-ligue-1":"fr.1","ned-eredivisie":"nl.1","nld-eredivisie":"nl.1","por-primeira-liga":"pt.1","prt-primeira-liga":"pt.1","bel-first-division":"be.1","bel-jupiler-pro-league":"be.1","sco-premiership":"sco.1","sco-premier-league":"sco.1","tur-super-lig":"tr.1","gre-super-league":"gr.1","greece-super-league":"gr.1","sui-super-league":"ch.1","sui-superleague":"ch.1","cze-first-league":"cz.1","pol-ekstraklasa":"pl.1","den-superliga":"dk.1"}
def cache_write(path,obj):
    tmp=path.with_suffix(".tmp")
    with gzip.open(tmp,"wt",encoding="utf-8",compresslevel=6) as f:json.dump(obj,f,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    tmp.replace(path)
def cache_read(path):
    if not path.exists():return {}
    with gzip.open(path,"rt",encoding="utf-8") as f:return json.load(f)
def caches(root):
    for p in sorted((root/"football_deep").glob("*.json.gz")):
        yield p.name,cache_read(p)
def ft_pair(v):
    return tuple(v) if isinstance(v,list) and len(v)==2 and all(type(x) is int and 0<=x<=50 for x in v) else None
def parse_json(blob,code,ss,today,url):
    league=league_for(code)
    if not league:return [],[]
    rows=[];fixtures=[]
    obj=json.loads(blob)
    for m in (obj if isinstance(obj,list) else obj.get("matches",[]) if isinstance(obj,dict) else []):
        if not isinstance(m,dict):continue
        d=day(m.get("date"));h=m.get("team1");a=m.get("team2")
        if not d or d.year<2010 or not isinstance(h,str) or not isinstance(a,str) or not h or not a or clubkey(h)==clubkey(a):continue
        s=m.get("score") or {}
        if not isinstance(s,dict):continue
        if any(s.get(k) is not None for k in ("et","p","pen","pens")):continue
        status=str(m.get("status","")).lower()
        if any(t in status for t in ("cancel","postpon","abandon","tbd")):continue
        ft=ft_pair(s.get("ft"));ht=ft_pair(s.get("ht"))
        round_=m.get("round","")
        if ft and (d<today or d==today and status in ("ft","finished","final","completed","full time")):
            r=make(d,league,ss,h,a,ft,ht,url,round=round_,date_basis="league-local")
            if not r:continue
            groups=[m.get("goals1"),m.get("goals2")]
            if all(isinstance(g,list) and len(g)==n and all(isinstance(x,dict) and re.fullmatch(r"\d+(?:\+\d+)?",str(x.get("minute",""))) for x in g) for g,n in zip(groups,ft)):
                r["scorer_list"]=[[{"minute":str(x["minute"])} for x in g] for g in groups]
            refs=m.get("referees")
            if isinstance(refs,list) and refs and isinstance(refs[0],dict) and refs[0].get("name"):r["referee"]=refs[0]["name"]
            rows.append(r)
        elif not any(v is not None for v in s.values()) and d>=today and (d-today).days<14:
            fixtures.append({"date":str(d),"league":league,"season":ss,"home":h,"away":a,"home_id":clubkey(h),"away_id":clubkey(a),"status":"NS","source":url,"round":round_,"date_basis":"league-local","time":m.get("time","")})
    return rows,fixtures
def parse_open_zip(blob,today):
    rows=[];fixtures=[]
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for p in z.infolist():
            if p.file_size>8_000_000:continue
            m=re.fullmatch(r"[^/]+/(20\d\d(?:-\d\d)?)/([a-z]+\.\d(?:\.[a-z]+)?)(-full)?\.json",p.filename)
            if not m or int(m[1][:4])<2010 or int(m[1][:4])>today.year:continue
            try:
                rr,ff=parse_json(z.read(p),m[2],m[1][:4],today,OPEN+"/blob/master/"+"/".join(p.filename.split("/")[1:]))
                rows+=rr;fixtures+=ff
            except (ValueError,TypeError,AttributeError,UnicodeError) as e:print("::warning::Skipped JSON member",p.filename,str(e)[:100])
    return rows,fixtures
# Native Football.TXT historical formats vary. Only accept explicit date headers
# and unambiguous score lines, with no cup / playoff / phase guesses.
SOUTH_CODES={"argentina":"ar","brazil":"br","colombia":"co","ecuador":"ec","paraguay":"py","chile":"cl","bolivia":"bo","uruguay":"uy","peru":"pe","venezuela":"ve"}
SOUTH_FILES={"1-liga","1-primera","1-primera-division","1-primera_division","1-seriea","1-serie-a","1-brasileirao","1-campeonato","1-campeonato-brasileiro","1-categoria-primera-a","1-ligapro","1-serie_a","1-primera-a","1-primeraa","1-liga-profesional","1-primera-division-a","1-nacional"}
def parse_south_txt(blob,code,ss,today,url):
    league=league_for(code);rows=[];fixtures=[];d=None;round_="";year=int(ss)
    if not league:return rows,fixtures
    for raw in blob.decode("utf-8-sig").splitlines():
        line=raw.strip()
        if line.startswith("▪"):round_=line.lstrip("▪ ").strip();d=None;continue
        # e.g. Fri Aug 21 2026 or [Fri Aug 21] (season is calendar).
        m=re.fullmatch(r"\[?(Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d{1,2})(?: (\d{4}))?\]?",line)
        if m:
            try:
                if m[4]:year=int(m[4])
                d=date(year,MONTHS[m[2]],int(m[3]))
                if d.weekday()!="Mon Tue Wed Thu Fri Sat Sun".split().index(m[1]):d=None
            except (KeyError,ValueError):d=None
            continue
        if not d or d.year!=int(ss) or not line or line.startswith(("#","=")):continue
        # New format: Team v Team FT (HT). Older formats: Team 2-1 Team.
        m=re.fullmatch(r"(?:(\d{1,2}:\d{2})\s+)?(.+?)\s+v\s+(.+?)(?:\s+(\d+)-(\d+)(?:\s+\((\d+)-(\d+)\))?)?",line)
        if m:tm,h,a,x,y,hx,hy=m.groups()
        else:
            m=re.fullmatch(r"(?:(\d{1,2}:\d{2})\s+)?(.+?)\s+(\d+)-(\d+)\s+(.+?)(?:\s+\((\d+)-(\d+)\))?",line)
            if not m:continue
            tm,h,x,y,a,hx,hy=m.groups()
        if any(t in h+a for t in ("[","]","(",")")) or re.search(r"\b(?:postponed|cancelled|abandoned|tbd)\b|\d+-\d+",h+a,re.I):continue
        if x is not None and d<today:
            r=make(d,league,ss,h,a,(int(x),int(y)),(int(hx),int(hy)) if hx else None,url,round=round_,date_basis="league-local")
            if r:rows.append(r)
        elif x is None and 0<=(d-today).days<14 and h and a and clubkey(h)!=clubkey(a):
            fixtures.append({"date":str(d),"league":league,"season":ss,"home":h,"away":a,"home_id":clubkey(h),"away_id":clubkey(a),"status":"NS","source":url,"time":tm or "","round":round_,"date_basis":"league-local"})
    return rows,fixtures
def parse_south_zip(blob,today):
    rows=[];fixtures=[]
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for p in z.infolist():
            if p.file_size>2_000_000:continue
            m=re.fullmatch(r"[^/]+/([a-z]+)/(20\d\d)(?:-\d\d)?_([a-z]{2})([12])\.txt",p.filename)
            if m and "-" not in Path(p.filename).stem.split("_")[0] and SOUTH_CODES.get(m[1])==m[3] and 2010<=int(m[2])<=today.year:
                code=m[3]+"."+m[4];ss=m[2]
            else:
                m=re.fullmatch(r"[^/]+/([a-z]+)/(20\d\d)/([^/]+)\.txt",p.filename)
                if not m or m[1] not in SOUTH_CODES or int(m[2])<2010 or int(m[2])>today.year or m[3] not in SOUTH_FILES:continue
                code=SOUTH_CODES[m[1]]+".1";ss=m[2]
            try:
                rr,ff=parse_south_txt(z.read(p),code,ss,today,SOUTH+"/blob/master/"+"/".join(p.filename.split("/")[1:]))
                rows+=rr;fixtures+=ff
            except (ValueError,TypeError,UnicodeError) as e:print("::warning::Skipped TXT member",p.filename,str(e)[:100])
    return rows,fixtures
def parse_goal_csv(blob,league,today,source):
    groups=defaultdict(list)
    for r in csv.DictReader(io.StringIO(blob.decode("utf-8-sig"))):
        d=day(r.get("date"))
        if d and 2010<=d.year and d<today:groups[(str(d),r.get("game"),r.get("season"))].append(r)
    result=[]
    for (d,g,ss),rr in groups.items():
        try:
            m=re.fullmatch(r"(.+?) vs\. (.+?) (\d+):(\d+)",g or "")
            if not m or not ss:continue
            h,a,x,y=m.groups();ft=(int(x),int(y))
            scores=sorted({(int(r["GH"]),int(r["GA"])) for r in rr},key=sum)
            if len(scores)!=len(rr) or len(scores)!=sum(ft) or not scores or scores[-1]!=ft or any((b[0]-c[0],b[1]-c[1]) not in ((1,0),(0,1)) for c,b in zip([(0,0)]+scores,scores)):continue
            ht=None
            ordered=sorted(rr,key=lambda v:int(v["GH"])+int(v["GA"]))
            stamps=[re.fullmatch(r"(\d+)(?:\+(\d+))?",str(v.get("time",""))) for v in ordered]
            if all(stamps):
                ts=[(int(m[1]),int(m[2] or 0)) for m in stamps]
                if all(0<t[0]<=90 and t[1]<=30 for t in ts) and ts==sorted(ts):
                    before=[sc for sc,t in zip(scores,ts) if t[0]<=45]
                    ht=before[-1] if before else (0,0)
            r=make(day(d),league,domestic_season(ss),h,a,ft,ht,source,goal_events=[{"score":score(x)} for x in scores],goals_complete=True,partial_goal_only=True,date_basis="source date")
            if r:result.append(r)
        except (ValueError,TypeError,KeyError):continue
    return result
# These countries use calendar years for the historic aggregate; do not
# claim a precise season where Apertura/Clausura or split calendars differ.
CALENDAR={"Brazil","Argentina","Chile","Bolivia","Paraguay","Uruguay","Ecuador","Peru","Venezuela","Colombia","Costa Rica","Sweden","Norway","Finland","Ireland","Japan","South Korea","Estonia","Latvia","Lithuania","China","Iceland"}
EURO={"England","Germany","Spain","Italy","France","Netherlands","Portugal","Austria","Belgium","Greece","Scotland","Turkey","Poland","Switzerland","Czech Republic","Denmark","Hungary","Romania","Bulgaria","Slovenia","Serbia","Russia"}
def parse_results(blob,today):
    import pyarrow.parquet as pq
    pf=pq.ParquetFile(io.BytesIO(blob));cols=["home","away","date","gh","ga","competition","full_time","level","home_country","away_country"]
    rows=[]
    for batch in pf.iter_batches(batch_size=16384,columns=cols):
        for v in batch.to_pylist():
            try:
                raw=v["date"];d=raw.date() if isinstance(raw,datetime) else raw if isinstance(raw,date) else day(str(raw)[:10])
                if not d or not 2010<=d.year or d>=today or v["level"]!="national" or v["full_time"]!="F":continue
                country=v["competition"]
                if not isinstance(country,str) or country!=v["home_country"] or country!=v["away_country"]:continue
                if any(type(x) not in (int,float) or not float(x).is_integer() or not 0<=x<=50 for x in (v["gh"],v["ga"])):continue
                league=country_top(country);ss=str(d.year-(d.month<7)) if country in EURO else str(d.year)
                r=make(d,league,ss,v["home"],v["away"],(int(v["gh"]),int(v["ga"])),None,ODC+" · historical FT (ODC-BY)",date_basis="source date",season_known=country in EURO or country in {"Brazil","Sweden","Norway","Finland","Ireland","Japan","South Korea","Estonia","Latvia","Lithuania","China","Iceland"})
                if r:rows.append(r)
            except (ValueError,TypeError,KeyError):continue
    return rows
def git_archive(today):
    rows=[];goals=[];warnings=[]
    with tempfile.TemporaryDirectory() as tmp:
        def git(*args,timeout=120):
            return subprocess.check_output(["git","-C",tmp,*args],stderr=subprocess.DEVNULL,timeout=timeout)
        subprocess.run(["git","clone","--depth","1","--filter=blob:none","--no-checkout",ODC+".git",tmp],check=True,timeout=180,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        files=git("ls-tree","-r","--name-only","HEAD").decode().splitlines()
        for f in files:
            if (f.startswith(("data/results/","results/")) or f in ("data/results.parquet","results.parquet")) and f.endswith(".parquet"):
                try:rows+=parse_results(git("show","HEAD:"+f,timeout=180),today)
                except Exception as e:warnings.append(f+": "+str(e)[:100])
            elif f.startswith(("data/goals_time/","goals_time/")) and f.endswith(".csv"):
                code=GOAL_MAP.get(Path(f).stem)
                if code:
                    try:goals+=parse_goal_csv(git("show","HEAD:"+f),league_for(code),today,ODC+"/blob/master/"+f+" · ODC-BY")
                    except Exception as e:warnings.append(f+": "+str(e)[:100])
    return rows,goals,warnings
STATS_REPO="https://github.com/datasets/football-datasets"
STATS_LEAGUES={"premier-league":"en.1","bundesliga":"de.1","la-liga":"es.1","serie-a":"it.1","ligue-1":"fr.1"}
STAT_FIELDS={"S":"shots","ST":"accurate_shots","F":"foul_events","C":"corners","Y":"yellow_cards","R":"red_cards"}
def parse_stats_csv(blob,code,ss,today,url):
    try:txt=blob.decode("utf-8-sig")
    except UnicodeDecodeError:txt=blob.decode("latin-1")
    out=[]
    def i(v,limit=100):
        return int(v) if isinstance(v,str) and v.isdigit() and int(v)<=limit else None
    for v in csv.DictReader(io.StringIO(txt)):
        d=day(v.get("Date"));h=v.get("HomeTeam");a=v.get("AwayTeam")
        if not d or not 2010<=d.year or d>=today or not h or not a:continue
        ft=tuple(i(v.get(k),50) for k in ("FTHG","FTAG"))
        if None in ft or v.get("FTR")!=("H" if ft[0]>ft[1] else "A" if ft[0]<ft[1] else "D"):continue
        ht=tuple(i(v.get(k),50) for k in ("HTHG","HTAG"))
        stats=[{n:x for k,n in STAT_FIELDS.items() if (x:=i(v.get(side+k))) is not None} for side in ("H","A")]
        for stat in stats:
            if "shots" in stat and stat.get("accurate_shots",0)>stat["shots"]:stat.pop("accurate_shots",None)
        r=make(d,league_for(code),ss,h,a,ft,ht if None not in ht else None,url,stats_home=stats[0],stats_away=stats[1],referee=v.get("Referee") or "",detail_source=url,date_basis="league-local")
        if r:out.append(r)
    return out
def parse_stats_zip(blob,today):
    rows=[]
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for p in z.infolist():
            m=re.fullmatch(r"[^/]+/datasets/([^/]+)/season-(\d{2})(\d{2})\.csv",p.filename)
            if not m or m[1] not in STATS_LEAGUES or not 10<=int(m[2])<=today.year%100 or p.file_size>2_000_000:continue
            rows.extend(parse_stats_csv(z.read(p),STATS_LEAGUES[m[1]],"20"+m[2],today,STATS_REPO+"/blob/main/"+"/".join(p.filename.split("/")[1:])))
    return rows,[]
def refresh(root=ROOT,today=None,dl=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date();dl=dl or Downloader()
    folder=root/"football_deep";folder.mkdir(exist_ok=True)
    for name,url,parser,min_rows in (("openfootball","https://codeload.github.com/openfootball/football.json/zip/refs/heads/master",parse_open_zip,1000),("south","https://codeload.github.com/openfootball/south-america/zip/refs/heads/master",parse_south_zip,20),("pddl-stats","https://codeload.github.com/datasets/football-datasets/zip/refs/heads/main",parse_stats_zip,1000)):
        path=folder/(name+".json.gz");old=cache_read(path)
        try:
            rows,fixtures=parser(dl.raw(url,max_bytes=100_000_000),today)
            if len(rows)<max(min_rows,len(old.get("rows",[]))*.85):raise ValueError("archive unexpectedly small")
            cache_write(path,{"checked":str(today),"rows":rows,"fixtures":fixtures,"source":url})
            print("Football deep",name,len(rows),len(fixtures))
        except Exception as e:print("::warning::Football deep",name,str(e)[:140])
    from open45 import refresh as refresh_txt45
    refresh_txt45(root,today,dl)
    from eleven45 import refresh as refresh_eleven
    refresh_eleven(root,today,dl)
    from world40 import refresh as refresh_world
    refresh_world(root,today,dl)
    rp=folder/"odc-results.json.gz";gp=folder/"odc-goals.json.gz"
    old=cache_read(rp);oldg=cache_read(gp)
    if any(not x.get("checked") or x["checked"]<str(today-timedelta(days=30)) for x in (old,oldg)):
        try:
            rows,goals,warnings=git_archive(today)
            if len(rows)>=max(5000,len(old.get("rows",[]))*.85):
                cache_write(rp,{"checked":str(today),"rows":rows,"source":ODC,"warnings":warnings})
            else:print("::warning::ODC historical FT archive incomplete",len(rows))
            if len(goals)>=max(1000,len(oldg.get("goals",[]))*.85):
                cache_write(gp,{"checked":str(today),"goals":goals,"source":ODC,"warnings":warnings})
            else:print("::warning::ODC goal archive incomplete",len(goals))
            print("ODC historical",len(rows),"goal progressions",len(goals))
            for w in warnings:print("::warning::",w)
        except Exception as e:print("::warning::ODC archive",str(e)[:140])
if __name__=="__main__":
    refresh()
    from poland38 import refresh as refresh_poland
    refresh_poland()

