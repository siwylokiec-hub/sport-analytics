"""Supplement current seasons from upstream public-domain Football.TXT.
No sport API, no key. Download each known country's ZIP once, select exact league files.
"""
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import io, re, zipfile
from collections import defaultdict
from football_deep import cache_read,cache_write
from league_catalog import league_for
from football_expand import MONTHS,clubkey
from update_stats import Downloader,season_start,season_label
from triangle_sources import make

# Filename variants are deliberately explicit: no cup or playoff guessed by tier.
SOURCES={
 "england":{"1-premierleague":"en.1","2-championship":"en.2","3-leagueone":"en.3","3-league-one":"en.3","4-leaguetwo":"en.4","4-league-two":"en.4","5-nationalleague":"en.5","5-national-league":"en.5"},
 "deutschland":{"1-bundesliga":"de.1","2-bundesliga":"de.2","3-liga":"de.3"},
 "espana":{"1-liga":"es.1","2-liga":"es.2","2-segunda":"es.2"},
 "italy":{"1-seriea":"it.1","2-serieb":"it.2","2-serie-b":"it.2"},
 "austria":{"1-bundesliga":"at.1","2-liga":"at.2","2-erste-liga":"at.2"},
 "france":{"1-ligue1":"fr.1","1-ligue-1":"fr.1","2-ligue2":"fr.2","2-ligue-2":"fr.2","3-national":"fr.3"},
 "scotland":{"1-premiership":"sco.1","2-championship":"sco.2","3-leagueone":"sco.3","4-leaguetwo":"sco.4"},
 "portugal":{"1-liga":"pt.1","1-primeira":"pt.1","2-liga":"pt.2"},
 "netherlands":{"1-eredivisie":"nl.1","2-eerstedivisie":"nl.2","3-tweededivisie":"nl.3"},
 "belgium":{"1-liga":"be.1","1-pro-league":"be.1"},
}
# Europe stores countries together, e.g. scotland/2026-27_sco1.txt.
EURO_PATHS={"scotland":"sco","france":"fr","netherlands":"nl","portugal":"pt","greece":"gr","turkey":"tr","poland":"pl","switzerland":"ch","czech-republic":"cz","denmark":"dk","hungary":"hu","romania":"ro","bulgaria":"bg","slovenia":"si","serbia":"rs","slovakia":"sk","croatia":"hr","ukraine":"ua","russia":"ru","norway":"no","sweden":"se","finland":"fi","ireland":"ie","iceland":"is"}
SOURCES["europe"]={}
WEEKDAYS="Mon Tue Wed Thu Fri Sat Sun".split()

def parse_txt(blob,code,year,today,url):
    from datetime import date
    league=league_for(code);rows=[];fixtures=[];d=None;round_="";active=True;last_time=""
    if not league:return rows,fixtures
    for raw in blob.decode("utf-8-sig").splitlines():
        line=raw.strip()
        if line.startswith(("▪","::")):
            d=None;last_time="";round_=line.lstrip("▪: ").strip()
            active=bool(re.search(r"(?i)matchday|regular season|round|spieltag|jornada|^1st phase\s*-\s*\d+$",round_)) and not re.search(r"(?i)play.?off|final|cup|relegation|promotion",round_)
            continue
        if not active:continue
        dm=re.fullmatch(r"\[?(Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d{1,2})(?: (\d{4}))?\]?",line)
        if dm:
            last_time=""
            try:
                mo=MONTHS[dm[2]];d=date(int(dm[4]) if dm[4] else year+(mo<7),mo,int(dm[3]))
                if season_start(d)!=year or d.weekday()!=WEEKDAYS.index(dm[1]):d=None
            except (KeyError,ValueError):d=None
            continue
        if re.match(r"^\[?(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b",line) or re.match(r"^\[?\d{1,2}[./-]\d{1,2}",line):d=None;continue
        if not d or not line or line.startswith(("#","=","(")):continue
        game=re.fullmatch(r"(?:(\d{1,2}:\d{2})\s+)?(.+?)\s+v\s+(.+?)(?:\s+(\d+)-(\d+)(?:\s+\((\d+)-(\d+)\))?)?",line)
        if game:
            tm,h,a,x,y,hx,hy=game.groups()
        else:
            # Older Football.TXT expresses scores between club names.
            g=re.fullmatch(r"(?:(\d{1,2}:\d{2})\s+)?(.+?)\s+(\d+)-(\d+)(?:\s+\((\d+)-(\d+)\))?\s+(.+)",line)
            if not g:continue
            tm,h,x,y,hx,hy,a=g.groups()
        if tm:last_time=tm
        if not h or not a or clubkey(h)==clubkey(a) or any(t in h+a for t in "[]()") or re.search(r"(?i)postpon|cancel|abandon|awarded|tbd|\d+-\d+",h+a):continue
        if x is not None and d<today and max(int(x),int(y))<=50:
            ft=(int(x),int(y));ht=(int(hx),int(hy)) if hx is not None else (0,0) if ft==(0,0) else None
            r=make(d,league,str(year),h,a,ft,ht,url,round=round_,license="CC0",date_basis="league-local",attribution="OpenFootball Football.TXT — CC0")
            if r:rows.append(r)
        elif x is None and 0<=(d-today).days<14:
            fixtures.append(dict(date=str(d),league=league,season=str(year),home=h,away=a,home_id=clubkey(h),away_id=clubkey(a),status="NS",source=url,round=round_,time=last_time,date_basis="league-local",license="CC0"))
    return rows,fixtures

def parse_zip(blob,repo,today):
    rows=[];fixtures=[];touched=set()
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for f in z.infolist():
            parts=f.filename.split("/")
            if len(parts)!=3 or f.file_size>2_000_000:continue
            if repo=="europe":
                prefix=EURO_PATHS.get(parts[1])
                match=re.fullmatch(r"(20\d\d)-(\d\d)_([a-z]+)([1-4])\.txt",parts[2])
                if not match or not prefix or match[3]!=prefix:continue
                code=prefix+"."+match[4]
            else:
                match=re.fullmatch(r"(20\d\d)-(\d\d)",parts[1])
                code=SOURCES[repo].get(Path(parts[2]).stem)
            if not match or int(match[2])!=(int(match[1])+1)%100:continue
            year=int(match[1])
            if not season_start(today)-2<=year<=season_start(today):continue
            if not code or not parts[2].endswith(".txt"):continue
            try:
                rr,ff=parse_txt(z.read(f),code,year,today,"https://github.com/openfootball/"+repo+"/blob/master/"+"/".join(parts[1:]))
                if rr or ff:
                    rows.extend(rr);fixtures.extend(ff);touched.add(league_for(code))
            except (UnicodeError,ValueError,TypeError) as exc:print("::warning::TXT45",f.filename,str(exc)[:120])
    return rows,fixtures,touched

def refresh(root,today,dl=None):
    dl=dl or Downloader()
    folder=root/"football_deep";folder.mkdir(exist_ok=True)
    for repo in SOURCES:
        path=folder/("openfootball-txt45-"+repo+".json.gz");old=cache_read(path)
        if old.get("checked")==str(today):continue
        url="https://codeload.github.com/openfootball/"+repo+"/zip/refs/heads/master"
        try:
            rows,fixtures,leagues=parse_zip(dl.raw(url,max_bytes=80_000_000 if repo=="europe" else 40_000_000),repo,today)
            if not rows and not fixtures:raise ValueError("No matching season files")
            # Retain previously completed seasons if upstream publication is incomplete.
            grouped=defaultdict(list);prior=defaultdict(list)
            for r in rows:grouped[(r["league"],r["season"])].append(r)
            for r in old.get("rows",[]):prior[(r["league"],r["season"])].append(r)
            for k,rs in prior.items():
                if len(grouped.get(k,[]))<len(rs)*.85:grouped[k]=rs
            flat=[r for rs in grouped.values() for r in rs]
            cache_write(path,dict(checked=str(today),source=url,rows=flat,fixtures=fixtures,leagues=sorted(leagues),license="CC0"))
            print("OpenFootball TXT45",repo,len(flat),"results",len(fixtures),"fixtures",len(leagues),"leagues")
        except Exception as exc:print("::warning::TXT45",repo,str(exc)[:140])
