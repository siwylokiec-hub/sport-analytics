"""Ekstraklasa: open historical results, exact goal progression and incident counts.
No protected live feed, no guessed fixtures/statistics. Source-specific caches.
"""
from collections import defaultdict, Counter
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import csv, io, json, re
from football_deep import cache_read,cache_write
from football_expand import clubkey,MONTHS
from league_catalog import league_for
from triangle_sources import make,score
from update_stats import Downloader,season_start
ROOT=Path(__file__).resolve().parent
LEAGUE=league_for("pl.1")
OPEN="https://raw.githubusercontent.com/openfootball/europe/master/poland/"
ODC="https://raw.githubusercontent.com/schochastics/football-data/master/data/goals_time2/"
CCBY="https://raw.githubusercontent.com/ddevetak/football-results-dataset/main/leagues/poland-ekstraklasa.csv"
CREDIT="David Schoch, football-data — ODC-BY 1.0; https://github.com/schochastics/football-data"
INCIDENT_LEAGUES={"polen_ekstraklasa":"pl.1","england_premier-league":"en.1","deutschland_bundesliga":"de.1","spanien_la-liga":"es.1","italien_serie-a":"it.1","frankreich_ligue-1":"fr.1","niederlande_eredivisie":"nl.1","belgien_jupiler-league":"be.1","danemark_superliga":"dk.1","osterreich_bundesliga":"at.1","portugal_liga-portugal":"pt.1","schweiz_super-league":"ch.1"}
# Explicit Polish club identity mapping for slugs in the source.
POLISH={"ks-gornik-zabrze":"Górnik Zabrze","korona-kielce":"Korona Kielce","jagiellonia-bialystok":"Jagiellonia Białystok","mks-pogon-szczecin":"Pogoń Szczecin","lechia-gdansk":"Lechia Gdańsk","gks-katowice":"GKS Katowice","lech-posen":"Lech Poznań","piast-gliwice":"Piast Gliwice","legia-warschau":"Legia Warszawa","fks-stal-mielec":"Stal Mielec","puszcza":"Puszcza Niepołomice","slask-wroclaw":"Śląsk Wrocław","radomiak-radom":"Radomiak Radom","motor-lublin":"Motor Lublin","rakow-czestochowa":"Raków Częstochowa","widzew-lodz":"Widzew Łódź","zaglebie-lubin":"Zagłębie Lubin","ks-cracovia":"Cracovia","wisla-krakow":"Wisła Kraków","gks-gornik-leczna":"Górnik Łęczna","belchatow":"GKS Bełchatów","ts-podbeskidzie-bielsko-biala":"Podbeskidzie Bielsko-Biała","ruch-chorzow":"Ruch Chorzów","zawisza":"Zawisza Bydgoszcz","wisla-plock":"Wisła Płock","arka-gdynia":"Arka Gdynia","lks-lodz":"ŁKS Łódź","warta-posen":"Warta Poznań","sandecja-nowy-sacz":"Sandecja Nowy Sącz","miedz-legnica":"Miedź Legnica","nieciecza":"Termalica Nieciecza","brukt-bet-termalica-nieciecza":"Termalica Nieciecza","bruk-bet-termalica-nieciecza":"Termalica Nieciecza","warta-poznan":"Warta Poznań","zaglebie-sosnowiec":"Zagłębie Sosnowiec","stomil-olsztyn":"Stomil Olsztyn"}
def integer(x,n=100):
    if type(x) is int:return x if 0<=x<=n else None
    if isinstance(x,str) and x.isdigit():return int(x) if int(x)<=n else None
    return None

def parse_incidents(blob,slug,year,today,url):
    league=league_for(INCIDENT_LEAGUES[slug]);rows=[];seen={}
    obj=json.loads(blob)
    if not isinstance(obj,list):raise ValueError("Unexpected incident schema")
    for item in obj:
        try:
            if item["league"]!=f"{slug}-{year}-{year+1}":continue
            d=date.fromisoformat(item["date"])
            if not date(year,7,1)<=d<date(year+1,7,1) or d>=today:continue
            home,away=(POLISH.get(item[k],item[k].replace("-"," ")) if slug=="polen_ekstraklasa" else item[k].replace("-"," ") for k in ("home","away"))
            ft=(integer(item["GH"],50),integer(item["GA"],50))
            if None in ft:continue
            inc=item["incident"];events=inc["incidents"]
            if not isinstance(events,list) or not events:continue
            goals=[];stamps=[];goal_people=[];cards=defaultdict(Counter);scorers=[[],[]]
            for e in events:
                side=e.get("team");kind=e.get("incident_type")
                if side not in ("home","away"):continue
                if kind in ("Yellow Card","Red Card","Substitution"):
                    cards[side][{"Yellow Card":"reported_yellow_cards","Red Card":"reported_red_cards","Substitution":"reported_substitutions"}[kind]]+=1
                if kind not in ("Goal","Own goal"):continue
                g=(integer(e.get("home_score"),50),integer(e.get("away_score"),50))
                m=re.fullmatch(r"(\d+)(?:\+(\d+))?['’]?",str(e.get("minute","")))
                if None in g or not m or not 1<=int(m[1])<=90 or int(m[2] or 0)>30:
                    goals.append(None);continue
                t=(int(m[1]),int(m[2] or 0));goals.append(g);stamps.append(t);goal_people.append(e.get("player_name",""))
                scorers[0 if side=="home" else 1].append({"minute":m[1]+("+"+m[2] if m[2] else ""),"player":e.get("player_name",""),"assist":e.get("assist_player_name","")})
            # Explicit running score is the authoritative per-goal sequence.
            good=(len(goals)==sum(ft) and len(stamps)==len(goals) and all(x is not None for x in goals) and stamps==sorted(stamps)
                  and (not goals or goals[-1]==ft) and all((b[0]-a[0],b[1]-a[1]) in ((1,0),(0,1)) for a,b in zip([(0,0)]+goals,goals)))
            ht=None;meta={"date_basis":"source date","license":"ODC-BY 1.0","attribution":CREDIT,"detail_source":url}
            if good:
                before=[g for g,t in zip(goals,stamps) if t[0]<=45];ht=before[-1] if before else (0,0)
                meta.update(goal_events=[{"score":score(x),"minute":str(t[0])+("+"+str(t[1]) if t[1] else "")} for x,t in zip(goals,stamps)],goals_complete=True)
                for g,name in zip(meta["goal_events"],goal_people):
                    if name:g["scorer"]=name
                if [len(x) for x in scorers]==list(ft):meta["scorer_list"]=scorers
            # Counts are only explicitly reported incidents; never use as complete card markets.
            for side in ("home","away"):
                if cards[side]:meta["stats_"+side]=dict(cards[side])
            md=inc.get("metadata")
            if isinstance(md,list) and len(md)==1 and isinstance(md[0],dict):
                for f in ("referee","venue","city"):
                    if isinstance(md[0].get(f),str) and md[0][f].strip():meta[f]=md[0][f]
                att=integer(str(md[0].get("attendance","")).replace(" ",""),200000)
                if att is not None:meta["attendance"]=att
            r=make(d,league,str(year),home,away,ft,ht,url,**meta)
            if r:
                if slug!="polen_ekstraklasa":r["partial_goal_only"]=True
                k=(r["date"],r["home_id"],r["away_id"])
                if k not in seen:seen[k]=r
                elif seen[k]!=r:seen[k]=None
        except (KeyError,AttributeError,TypeError,ValueError):continue
    return [r for r in seen.values() if r is not None]

def parse_open(blob,year,today,url):
    rows=[];fixtures=[];d=None;round_=""
    for raw in blob.decode("utf-8-sig").splitlines():
        line=raw.strip()
        if line.startswith("▪"):round_=line.lstrip("▪ ").strip();d=None;continue
        date_match=re.fullmatch(r"(Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d{1,2})(?: (\d{4}))?",line)
        if date_match:
            try:
                mo=MONTHS[date_match[2]];d=date(int(date_match[4]) if date_match[4] else year+(mo<7),mo,int(date_match[3]))
                if season_start(d)!=year or d.weekday()!="Mon Tue Wed Thu Fri Sat Sun".split().index(date_match[1]):d=None
            except (ValueError,KeyError):d=None
            continue
        if not d or not line or line.startswith(("#","=")):continue
        m=re.fullmatch(r"(?:(\d{1,2}:\d{2})\s+)?(.+?)\s+v\s+(.+?)(?:\s+(\d+)-(\d+)(?:\s+\((\d+)-(\d+)\))?)?",line)
        if not m:continue
        tm,h,a,x,y,hx,hy=m.groups()
        if any(z in h+a for z in ("[","]","(",")")) or re.search(r"\b(?:postponed|cancelled|abandoned|tbd)\b|\d+-\d+",h+a,re.I):continue
        if x is not None and d<today:
            ft=(int(x),int(y));ht=(int(hx),int(hy)) if hx else ((0,0) if ft==(0,0) else None)
            r=make(d,LEAGUE,str(year),h,a,ft,ht,url,round=round_,date_basis="league-local",license="CC0")
            if r:rows.append(r)
        elif x is None and 0<=(d-today).days<14:
            fixtures.append({"date":str(d),"league":LEAGUE,"season":str(year),"home":h,"away":a,"home_id":clubkey(h),"away_id":clubkey(a),"status":"NS","time":tm or "","round":round_,"source":url,"license":"CC0","date_basis":"league-local"})
    return rows,fixtures

def parse_ccby(blob,today):
    rows=[]
    for x in csv.DictReader(io.StringIO(blob.decode("utf-8-sig"))):
        try:
            if x["country"]!="Poland" or x["league"]!="poland1" or x["league_name"]!="Ekstraklasa":continue
            utc=datetime.fromisoformat(x["kickoff_utc"].replace("Z","+00:00"))
            if not utc.tzinfo:continue
            d=utc.astimezone(ZoneInfo("Europe/Warsaw")).date();yr=int(x["season"][:4])
            if d>=today or season_start(d)!=yr:continue
            ft=(int(x["home_goals"]),int(x["away_goals"]))
            if not all(0<=v<=50 for v in ft) or score(ft)!=x["ft_result"]:continue
            ht=tuple(map(int,x["ht_result"].split(":"))) if re.fullmatch(r"\d+:\d+",x["ht_result"]) else None
            r=make(d,LEAGUE,str(yr),x["home_team"],x["away_team"],ft,ht,CCBY,license="CC BY 4.0",attribution="Damir Devetak / Football Charts, CC BY 4.0",kickoff_utc=x["kickoff_utc"],date_basis="league-local")
            if r:rows.append(r)
        except (KeyError,TypeError,ValueError):continue
    return rows

STATFIELDS=("corners","shots","accurate_shots","foul_events","yellow_cards","red_cards","offsides","passes","accurate_passes","possession","xg")
def parse_authorized(blob,today):
    """Optional CSV only when uploader provides permission for public redistribution."""
    rows=[];fixtures=[]
    for x in csv.DictReader(io.StringIO(blob.decode("utf-8-sig"))):
        try:
            if x.get("license") not in ("CC0","CC BY 4.0","ODC-BY 1.0","CC BY-SA 4.0") or not x.get("source","").startswith("https://") or not x.get("attribution"):continue
            d=date.fromisoformat(x["date"]);h=x["home"].strip();a=x["away"].strip()
            if d.year<2010 or not h or not a or clubkey(h)==clubkey(a):continue
            common={"license":x["license"],"source":x["source"],"attribution":x["attribution"],"date_basis":"league-local"}
            if x["status"]=="NS" and 0<=(d-today).days<14:
                fixtures.append(dict(date=str(d),league=LEAGUE,season=str(season_start(d)),home=h,away=a,home_id=clubkey(h),away_id=clubkey(a),status="NS",**common));continue
            if x["status"]!="FT" or d>today:continue
            ft=tuple(integer(x.get(k),50) for k in ("home_goals","away_goals"))
            if None in ft:continue
            ht=tuple(integer(x.get(k),50) for k in ("home_ht","away_ht"))
            stats={}
            for side in ("home","away"):
                v={}
                for f in STATFIELDS:
                    raw=x.get(side+"_"+f,"")
                    if not raw:continue
                    try:n=float(raw)
                    except ValueError:continue
                    if 0<=n<=1000 and (f in ("xg","possession") or n.is_integer()) and (f!="possession" or n<=100):v[f]=n if f in ("xg","possession") else int(n)
                if v.get("accurate_shots",0)>v.get("shots",10000):v.pop("accurate_shots")
                stats["stats_"+side]=v
            r=make(d,LEAGUE,str(season_start(d)),h,a,ft,ht if None not in ht else None,x["source"],detail_source=x["source"],**{k:v for k,v in common.items() if k!="source"},**stats)
            if r:rows.append(r)
        except (KeyError,ValueError,TypeError):continue
    return rows,fixtures

def refresh(root=ROOT,today=None,dl=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date();dl=dl or Downloader()
    folder=root/"football_deep";folder.mkdir(exist_ok=True)
    reports=[]
    def get(name,url,parser,min_rows,ttl=30):
        path=folder/(name+".json.gz");old=cache_read(path)
        if old.get("checked","")>=str(today-timedelta(days=ttl-1)) and old.get("rows"):
            reports.append({"source":url,"state":"cached","rows":len(old["rows"]),"checked":old["checked"]});return
        try:
            rows,fixtures=parser(dl.raw(url,max_bytes=12_000_000))
            if len(rows)<max(min_rows,len(old.get("rows",[]))*.85):raise ValueError("Incomplete source; saved rows retained")
            cache_write(path,{"checked":str(today),"source":url,"rows":rows,"fixtures":fixtures})
            reports.append({"source":url,"state":"updated","rows":len(rows),"checked":str(today)})
        except Exception as e:
            reports.append({"source":url,"state":"unavailable","rows":len(old.get("rows",[])),"error":str(e)[:160]})
            print("::warning::",name,str(e)[:140])
    for y in range(2014,2025):
        slug="polen_ekstraklasa";url=f"{ODC}{slug}-{y}-{y+1}.json"
        get(f"poland-odc-{y}",url,lambda blob,y=y,url=url:(parse_incidents(blob,slug,y,today,url),[]),100,90)
    get("poland-ccby",CCBY,lambda blob:(parse_ccby(blob,today),[]),500,30)
    for y in sorted({2023,2024,season_start(today)}):
        url=f"{OPEN}{y}-{str(y+1)[-2:]}_pl1.txt"
        get(f"poland-open-{y}",url,lambda blob,y=y,url=url:parse_open(blob,y,today,url),1,1 if y==season_start(today) else 90)
    # Additional ODC leagues: bounded rolling historical enrichment, at most four new files/run.
    jobs=[(slug,y) for y in range(2024,2013,-1) for slug in INCIDENT_LEAGUES if slug!="polen_ekstraklasa"]
    pending=[(s,y) for s,y in jobs if not (folder/f"incidents-{s}-{y}.json.gz").exists()]
    start=(today.toordinal()*4)%len(pending) if pending else 0
    pending=pending[start:]+pending[:start]
    for slug,y in pending[:4]:
        url=f"{ODC}{slug}-{y}-{y+1}.json"
        get(f"incidents-{slug}-{y}",url,lambda blob,slug=slug,y=y,url=url:(parse_incidents(blob,slug,y,today,url),[]),100,365)
    local=root/"ekstraklasa_authorized.csv"
    if local.exists():
        rows,fixtures=parse_authorized(local.read_bytes(),today)
        if rows or fixtures:cache_write(folder/"poland-authorized.json.gz",{"checked":str(today),"source":"ekstraklasa_authorized.csv","rows":rows,"fixtures":fixtures})
        reports.append({"source":local.name,"state":"local","rows":len(rows),"fixtures":len(fixtures)})
    (root/"poland38_report.json").write_text(json.dumps({"checked":str(today),"sources":reports},ensure_ascii=False),encoding="utf-8")
    print("Ekstraklasa and incident archives:",sum(x.get("rows",0) for x in reports),"source rows (before dedup)")
if __name__=="__main__":refresh()
