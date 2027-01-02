"""CC BY historical supplement and current open data coverage. No guessed dates or stats."""
from collections import defaultdict, Counter
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo
from pathlib import Path
import csv, io, re, json
from lxml import html
import update_stats as b
import history_stats as h
import daily_insights as di
import football_refresh as fr
from polish_clubs import polish_key

ROOT=Path(__file__).resolve().parent
DATASET="https://raw.githubusercontent.com/ddevetak/football-results-dataset/main/football_results.csv"
CREDIT="Football Charts / Damir Devetak — https://github.com/ddevetak/football-results-dataset — CC BY 4.0"
LEAGUES=dict(zip(
    ("premier","cha","germany1","spain1","italy1","france1","holland1","portugal1","eng1","eng2","germany2","spain2","italy2","france2","austria1","austria2","belgium1","greece1","scot-premier","turkey1"),
    ("en.1","en.2","de.1","es.1","it.1","fr.1","nl.1","pt.1","en.3","en.4","de.2","es.2","it.2","fr.2","at.1","at.2","be.1","gr.1","sco.1","tr.1")))
TZ={"en":"Europe/London","sco":"Europe/London","pt":"Europe/Lisbon","de":"Europe/Berlin","es":"Europe/Madrid","it":"Europe/Rome","fr":"Europe/Paris","nl":"Europe/Amsterdam","at":"Europe/Vienna","be":"Europe/Brussels","gr":"Europe/Athens","tr":"Europe/Istanbul"}

def pair(s):
    m=re.fullmatch(r"(\d+):(\d+)",str(s or ""))
    return tuple(map(int,m.groups())) if m else None

def parse_csv(blob,today):
    rows=[]
    for r in csv.DictReader(io.StringIO(blob.decode("utf-8-sig"))):
        code=LEAGUES.get(r.get("league"))
        if not code:continue
        try:
            d=date.fromisoformat(r["match_date"]);yr=int(r["season"].split("-")[0])
            kickoff=r.get("kickoff_utc","")
            if kickoff:
                utc=datetime.fromisoformat(kickoff.replace("Z","+00:00"))
                if not utc.tzinfo:continue
                d=utc.astimezone(ZoneInfo(TZ[code.split(".")[0]])).date()
            if b.season_start(d)!=yr or d>=today or not 2023<=yr<=b.season_start(today):continue
            ft=pair(r["ft_result"]);ht=pair(r.get("ht_result"))
            if not ft or ft!=(int(r["home_goals"]),int(r["away_goals"])):continue
            if ht and any(x>y for x,y in zip(ht,ft)):ht=None
            a,c=r["home_team"].strip(),r["away_team"].strip()
            if not a or not c or di.norm(a)==di.norm(c):continue
            if not all(x>=0 for x in ft):continue
            minutes=r.get("all_goal_times","").split(",")
            mins=[int(x) for x in minutes if x.isdigit() and 1<=int(x)<=130]
            meta={"attribution":CREDIT,"kickoff_utc":kickoff,"date_basis":"league-local"}
            if len(mins)==sum(ft) and mins:meta["goal_minutes"]=mins
            if ht:meta["half_time"]=":".join(map(str,ht))
            rows.append(b.record("football",d,a,c,":".join(map(str,ft)),"FT",DATASET,"CC BY 4.0",league=b.FOOT_LEAGUES[code],**meta))
        except (ValueError,KeyError,TypeError):continue
    return rows

# Explicit club identities from known provider spellings; only apply within a league season.
ALIASES = {
    "newcastle":"newcastle united","sheffield utd":"sheffield united",
    "man utd":"manchester united","man city":"manchester city",
    "wolves":"wolverhampton wanderers","brighton":"brighton hove albion",
    "brighton and hove albion":"brighton hove albion","west ham":"west ham united",
    "tottenham":"tottenham hotspur","nottingham":"nottingham forest",
    "liverpool":"liverpool","qpr":"queens park rangers","west brom":"west bromwich albion",
    "leeds":"leeds united","hull":"hull city","coventry":"coventry city",
    "ipswich":"ipswich town","luton":"luton town","birmingham":"birmingham city",
    "blackburn":"blackburn rovers","preston":"preston north end",
    "stoke":"stoke city","swansea":"swansea city","cardiff":"cardiff city",
    "norwich":"norwich city","bristol city":"bristol city","sheffield wed":"sheffield wednesday",
    "bayern munich":"bayern munchen","bayern":"bayern munchen",
    "leverkusen":"bayer 04 leverkusen","bayer leverkusen":"bayer 04 leverkusen",
    "mainz":"1 fsv mainz 05","mainz 05":"1 fsv mainz 05",
    "union berlin":"1 fc union berlin","koln":"1 fc koln","cologne":"1 fc koln",
    "atletico madrid":"atletico de madrid","atletico":"atletico de madrid",
    "athletic bilbao":"athletic club","inter milan":"inter","internazionale":"inter",
    "saint johnstone":"st johnstone","saint mirren":"st mirren","hearts":"heart of midlothian","morton":"greenock morton",
    "juventus":"juventus","ac milan":"milan","as roma":"roma",
}
# Existing manually verified aliases are safe across these recognized club labels.
for canonical,variants in fr.ALIASES.items():
    k=ALIASES.get(fr.norm(canonical),fr.norm(canonical))
    for variant in variants:ALIASES.setdefault(fr.norm(variant),k)
def clubkey(name):
    if (p:=polish_key(name)):return p
    k=fr.norm(name)
    return ALIASES.get(k,k)

def merge_archive(existing,extra):
    """Only add a new match into a populated season if both club names resolve exactly.
    Existing contradictory rows are not overwritten. Never merge by score alone."""
    groups=defaultdict(list)
    for r in existing:
        if r.get("date") and r.get("league"):groups[(r["league"],b.season_start(b.iso_day(r["date"])))].append(r)
    supplements=defaultdict(list)
    for r in extra:supplements[(r["league"],b.season_start(b.iso_day(r["date"])))].append(r)
    out=list(existing);added=enriched=skipped=0
    for group,rows in supplements.items():
        old=groups.get(group,[]);names=defaultdict(set);pairs=defaultdict(list)
        for r in old:
            for n in (r["home"],r["away"]):names[clubkey(n)].add(n)
            pairs[(clubkey(r["home"]),clubkey(r["away"]))].append(r)
        # Exclude repeated home/away pairs from the source if dates differ (playoff ambiguity).
        rr=defaultdict(list)
        for r in rows:rr[(clubkey(r["home"]),clubkey(r["away"]))].append(r)
        for k,variants in rr.items():
            if len(variants)!=1:skipped+=len(variants);continue
            r=variants[0]
            prev=pairs.get(k,[])
            if prev:
                good=[p for p in prev if p["date"]==r["date"] and p.get("status")=="FT" and p["score"]==r["score"]]
                if len(good)!=1:skipped+=1;continue
                p=good[0];changed=False
                for field in ("half_time","goal_minutes","kickoff_utc"):
                    if r.get(field) and not p.get(field):
                        p[field]=r[field];changed=True
                if changed:p["supplement_source"]=r["source"];p["supplement_license"]=r["license"];enriched+=1
                continue
            if old and not all(len(names[x])==1 for x in k):
                skipped+=1;continue
            # A matching pair on another date was already rejected above.
            if old:r={**r,"home":next(iter(names[k[0]])),"away":next(iter(names[k[1]]))}
            out.append(r);added+=1
    return sorted(out,key=lambda r:(r["date"],r["league"],r["home"],r["away"])),{"added":added,"enriched":enriched,"skipped":skipped}

TXT_SOURCES={"en.1":("england","1-premierleague.txt"),"en.2":("england","2-championship.txt"),"de.1":("deutschland","1-bundesliga.txt"),"es.1":("espana","1-liga.txt"),"it.1":("italy","1-seriea.txt")}
MONTHS={v:i for i,v in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),1)}
def parse_txt(blob,code,year,today,url):
    day=None;out=[]
    for line in blob.decode("utf-8-sig").splitlines():
        line=line.strip()
        if not line or line.startswith(("=","#","▪")):
            if line.startswith("▪"):day=None
            continue
        m=re.fullmatch(r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d{1,2})(?: (\d{4}))?",line)
        if m:
            try:
                mo=MONTHS[m[1]];day=date(int(m[3]) if m[3] else year+(mo<7),mo,int(m[2]))
                if b.season_start(day)!=year:day=None
            except (ValueError,KeyError):day=None
            continue
        if not day:continue
        game=re.fullmatch(r"(?:(\d{1,2}:\d{2})\s+)?(.+?)\s+v\s+(.+?)(?:\s+(\d+)-(\d+)(?:\s+\((\d+)-(\d+)\))?)?",line)
        if not game:continue
        tm,a,c,x,y,hx,hy=game.groups();a=a.strip();c=c.strip()
        if not a or not c or clubkey(a)==clubkey(c) or any(t in a+c for t in ("[","]","(",")")):continue
        if x is not None and day<=today:
            ft=f"{x}:{y}";ht=f"{hx}:{hy}" if hx is not None and int(hx)<=int(x) and int(hy)<=int(y) else ("0:0" if x==y=="0" else "")
            out.append(b.record("football",day,a,c,ft,"FT",url,"Public domain / CC0",league=b.FOOT_LEAGUES[code],half_time=ht,date_basis="league-local"))
        elif x is None and day>=today and not re.search(r"\d+-\d+|\b(?:postponed|cancelled|tbd)\b",c,re.I):
            out.append(b.record("football",day,a,c,"","NS",url,"Public domain / CC0",league=b.FOOT_LEAGUES[code],time=tm or "",date_basis="league-local"))
    if not any(r["status"]=="FT" for r in out):raise ValueError("No finished source matches")
    return out

def current_txt(root=ROOT,today=None,dl=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date()
    dl=dl or b.Downloader();year=b.season_start(today);season=b.season_label(year)
    path=root/"football_txt.json";old=h.load(path);rows=old.get("matches",[]) if old.get("season")==season else []
    db=h.load(root/"data.json")
    for code,(repo,file) in TXT_SOURCES.items():
        url=f"https://raw.githubusercontent.com/openfootball/{repo}/master/{season}/{file}"
        try:
            fresh=parse_txt(dl.raw(url),code,year,today,url)
            league=b.FOOT_LEAGUES[code];previous=[r for r in rows if r["league"]==league]
            finished=[r for r in fresh if r["status"]=="FT"]
            if previous and len(finished)<len(previous)*0.8:raise ValueError("Incomplete source")
            rows=[r for r in rows if r["league"]!=league]+finished
            # TXT is an independent CC0 fixture/result source. Fill missing
            # matches when club identity is unique; never merge different dates.
            existing=db.setdefault("football",[])
            lookup=defaultdict(list);names=defaultdict(set);pairs=defaultdict(list)
            for x in existing:
                if x["league"]!=league:continue
                hkey,akey=clubkey(x["home"]),clubkey(x["away"])
                lookup[(x["date"],hkey,akey)].append(x)
                pairs[(hkey,akey)].append(x)
                names[hkey].add(x["home"]);names[akey].add(x["away"])
            source=defaultdict(list)
            for x in fresh:source[(x["date"],clubkey(x["home"]),clubkey(x["away"]))].append(x)
            for k,variants in source.items():
                if len({(x["status"],x["score"],x.get("half_time","")) for x in variants})!=1:continue
                r=variants[0]
                if not b.in_window(r["date"],today):continue
                matched=lookup.get(k,[])
                if len(matched)>1:continue
                if not matched:
                    hkey,akey=k[1:]
                    if pairs[(hkey,akey)]:continue
                    # If the league already has a JSON roster, resolve both names;
                    # for a wholly missing league, accept the source's own names.
                    if names and not all(len(names[x])==1 for x in (hkey,akey)):continue
                    r=dict(r)
                    if names:r.update(home=next(iter(names[hkey])),away=next(iter(names[akey])))
                    existing.append(r);lookup[k].append(r);pairs[(hkey,akey)].append(r)
                    continue
                p=matched[0]
                if r["status"]=="FT" and p.get("status") in ("UNKNOWN","NS"):
                    p.update(score=r["score"],status="FT",half_time=r.get("half_time",""),source=r["source"],license=r["license"])
                elif r["status"]=="FT" and p.get("score")==r["score"] and not p.get("half_time") and p.get("status")=="FT":
                    p["half_time"]=r.get("half_time","")
                elif r["status"]=="FT" and p.get("score") and p["score"]!=r["score"]:
                    p["status"]="CONFLICT";p["conflicting_score_reports"]=[p["score"],r["score"]]
            print("Football.TXT",league,len(finished))
        except Exception as exc:print("::warning::Football.TXT",code,str(exc)[:120])
    h.save(path,{"season":season,"matches":rows,"license":"Public domain / CC0"})
    if db:
        db["football"]=sorted(db.get("football",[]),key=lambda r:(r["date"],r["league"],r["home"],r["away"]))
        h.save(root/"data.json",db)

def history(root=ROOT,today=None,dl=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date()
    dl=dl or b.Downloader();p=root/"football_ccby.json";cached=h.load(p)
    if not cached.get("matches") or cached.get("checked","")<str(today-timedelta(days=7)):
        try:
            rows=parse_csv(dl.raw(DATASET,max_bytes=20_000_000),today)
            if len(rows)<max(1000,len(cached.get("matches",[]))*.90) or len({r["league"] for r in rows})<15:raise ValueError("Incomplete CC BY source")
            cached={"matches":rows,"checked":str(today),"source":DATASET,"attribution":CREDIT,"license_url":"https://creativecommons.org/licenses/by/4.0/"}
            h.save(p,cached)
        except Exception as e:
            print("::warning::CC BY archive unavailable:",str(e)[:160])
    db=h.load(root/"history.json")
    if not db.get("matches"):return
    # Merge against all sources to prevent duplicate current archive pairs, retaining only main data in history.
    old=db["matches"]["football"]
    external=[]
    for name in ("football_openligadb.json","football_wiki_results.json"):
        external.extend(h.load(root/name).get("matches",[]))
    old_keys={(r["league"],r["date"],clubkey(r["home"]),clubkey(r["away"])) for r in old}
    refs=[dict(r) for r in external if (r["league"],r["date"],clubkey(r["home"]),clubkey(r["away"])) not in old_keys]
    out,report=merge_archive(old+refs,cached.get("matches",[])+h.load(root/"football_txt.json").get("matches",[]))
    # Remove unchanged external-only matches: they are already loaded by consumers.
    extkeys={(r["league"],r["date"],clubkey(r["home"]),clubkey(r["away"])) for r in refs}
    out=[r for r in out if (r["league"],r["date"],clubkey(r["home"]),clubkey(r["away"])) not in extkeys or r.get("supplement_source") in (DATASET,*[f"https://raw.githubusercontent.com/openfootball/{repo}/master/{b.season_label(b.season_start(today))}/{file}" for repo,file in TXT_SOURCES.values()])]
    db["matches"]["football"]=out;db["team_stats"]["football"]=h.team_stats(out)
    db["ccby_report"]={**report,"source_matches":len(cached.get("matches",[])),"source":DATASET,"attribution":CREDIT}
    h.save(root/"history.json",db)
    print("CC BY supplement:",report)

def standings(blob):
    fields={"pos":"position","team":"team","pld":"played","w":"wins","d":"draws","l":"losses","gf":"goals_for","ga":"goals_against","pts":"points"}
    groups={}
    for r,t in b.table_rows(html.fromstring(blob),set(fields)):
        try:
            row={v:r[k].strip() if k=="team" else int(r[k].strip()) for k,v in fields.items()}
            if not row["team"] or row["played"]!=row["wins"]+row["draws"]+row["losses"] or not 1<=row["position"]<=30:continue
            if min(row[k] for k in ("played","wins","draws","losses","goals_for","goals_against"))<0:continue
            n=row["played"];row["goals_avg"]=round(row["goals_for"]/n,2) if n else None;row["against_avg"]=round(row["goals_against"]/n,2) if n else None
            groups.setdefault(t,[]).append(row)
        except (KeyError,ValueError,TypeError):continue
    for rows in groups.values():
        rows.sort(key=lambda r:r["position"])
        if 8<=len(rows)<=30 and [r["position"] for r in rows]==list(range(1,len(rows)+1)) and len({r["team"] for r in rows})==len(rows):return rows
    return []

def coverage(root=ROOT,today=None,dl=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date()
    dl=dl or b.Downloader()
    import advanced_stats as adv
    hist,d,hi,_=adv.matches(root);year=b.season_start(today);season=b.season_label(year)
    path=root/"football_coverage.json";old=h.load(path);db=old.get("leagues",{}) if old.get("season")==season else {}
    groups=defaultdict(list)
    for r in hist["football"]:groups[r["league"]].append(r)
    for code,league in b.FOOT_LEAGUES.items():
        rows=groups[league]; current=[r for r in rows if b.season_start(b.iso_day(r["date"]))==year and r["date"]<=today.isoformat()]
        prior=db.get(league,{});url=b.wiki_url(f"{year}–{str(year+1)[-2:]} {fr.PAGES[code]}")
        payload={"total":len(rows),"current":len(current),"ht":sum(bool(r.get("half_time")) for r in rows),"minutes":sum(bool(r.get("goal_minutes") or r.get("goal_events")) for r in rows),"last_result":max((r["date"] for r in current),default=None),"fixtures":sum(r.get("league")==league and r.get("status")=="NS" and r["date"]>=today.isoformat() for r in d.get("football",[])),"standings":prior.get("standings",[]),"table_checked":prior.get("table_checked"),"table_source":url}
        # A published results matrix can be useful even if no fixture dates are available.
        # Store exclusively as a separate list; never merge undated results into chronology.
        payload["undated_results"]=prior.get("undated_results",[])
        payload["grid_checked"]=prior.get("grid_checked")
        try:
            blob=dl.wiki(url)
            table=standings(blob)
            if not table:raise ValueError("No compatible standings")
            if payload["standings"] and sum(r["played"] for r in table)<sum(r["played"] for r in payload["standings"]):raise ValueError("Older table")
            payload.update(standings=table,table_checked=today.isoformat(),table_state="ok")
            try:
                grid,_,_=fr.parse_grid(blob,{r["team"] for r in table})
                if len(grid)<len(payload["undated_results"])*0.8:
                    raise ValueError("Incomplete grid")
                payload["undated_results"]=[{"home":a,"away":c,"score":sc,"date":None} for (a,c),sc in sorted(grid.items())]
                payload["grid_checked"]=today.isoformat()
            except Exception as e:print("::warning::Result matrix",league,str(e)[:100])
        except Exception as e:payload["table_state"]="cached" if payload["standings"] else "unavailable";print("::warning::",league,str(e)[:120])
        db[league]=payload
    h.save(path,{"season":season,"date":today.isoformat(),"leagues":db,"archive_credit":CREDIT,"standings_license":"CC BY-SA 4.0"})
if __name__=="__main__":
    import sys
    (current_txt if "--current" in sys.argv else coverage if "--coverage" in sys.argv else history)()

