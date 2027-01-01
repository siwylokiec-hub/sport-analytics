"""CC0 Football.TXT world archive. Only explicit competition directory/code and exact dates."""
import io,zipfile,re
from collections import defaultdict
from datetime import date
from league_catalog import league_for
from football_expand import clubkey,MONTHS
from triangle_sources import make
from update_stats import season_start
from football_deep import cache_read,cache_write
URL="https://codeload.github.com/openfootball/world/zip/refs/heads/master"
REPO="https://github.com/openfootball/world/blob/master/"
DIRS={"africa/egypt":"eg","africa/morocco":"ma","africa/algeria":"dz","middle-east/israel":"il","africa/nigeria":"ng","africa/tunisia":"tn","central-america/costa-rica":"cr","north-america/mexico":"mx","asia/japan":"jp","asia/china":"cn","asia/south-korea":"kr","pacific/australia":"au","middle-east/saudi-arabia":"sa"}
def parse_txt(blob,code,year,cross,today,url):
    league=league_for(code);rows=[];fixtures=[];seen={};d=None;round_="";regular=False
    for raw in blob.decode("utf-8-sig").splitlines():
        line=raw.strip()
        if line.startswith("▪"):
            round_=line.lstrip("▪ ").strip();d=None
            regular=bool(re.search(r"(?i)\b(matchday|round|jornada)\s+\d+\b",round_)) and not re.search(r"(?i)play.?off|final|cup|relegation|promotion",round_)
            continue
        if not regular:continue
        dm=re.fullmatch(r"\[?(Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d{1,2})(?: (\d{4}))?\]?",line)
        if dm:
            try:
                mo=MONTHS[dm[2]];d=date(int(dm[4]) if dm[4] else year+int(cross and mo<7),mo,int(dm[3]))
                if (season_start(d) if cross else d.year)!=year or d.weekday()!="Mon Tue Wed Thu Fri Sat Sun".split().index(dm[1]):d=None
            except (ValueError,KeyError):d=None
            continue
        # Never carry a preceding exact date across an unsupported date heading.
        if re.fullmatch(r"\[?\d{1,2}[./-]\d{1,2}[./-](?:\d{2,4})?\]?",line) or re.match(r"^\[?(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b",line):d=None;continue
        if not d or not line or line.startswith(("#","=")):continue
        m=re.fullmatch(r"(?:(\d{1,2}:\d{2})\s+)?(.+?)\s+v\s+(.+?)(?:\s+(\d+)-(\d+)(?:\s+\((\d+)-(\d+)\))?)?",line)
        if not m:continue
        tm,h,a,x,y,hx,hy=m.groups()
        if not h or not a or clubkey(h)==clubkey(a) or any(t in h+a for t in "[]()") or re.search(r"(?i)postpon|cancel|abandon|awarded|tbd|\d+-\d+",h+a):continue
        if x is not None and d<today and max(int(x),int(y))<=50:
            ft=(int(x),int(y));ht=(int(hx),int(hy)) if hx is not None else (0,0) if ft==(0,0) else None
            r=make(d,league,str(year),h,a,ft,ht,url,round=round_,date_basis="league-local",license="CC0",attribution="openfootball/world — CC0")
            if r:
                k=r["date"],r["home_id"],r["away_id"]
                if k not in seen:seen[k]=r
                elif seen[k]!=r:seen[k]=None
        elif x is None and 0<=(d-today).days<14:
            fixtures.append({"date":str(d),"league":league,"season":str(year),"home":h,"away":a,"home_id":clubkey(h),"away_id":clubkey(a),"status":"NS","source":url,"time":tm or "","round":round_,"date_basis":"league-local","license":"CC0"})
    return [r for r in seen.values() if r],fixtures
def parse_zip(blob,today):
    rows=[];fixtures=[]
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for f in z.infolist():
            parts=f.filename.split("/")
            if len(parts)!=4 or f.file_size>2_000_000:continue
            folder="/".join(parts[1:3]);cc=DIRS.get(folder)
            if not cc:continue
            m=re.fullmatch(r"(20\d\d)(?:-(\d\d))?_"+cc+r"([12])\.txt",parts[-1])
            if not m or not 2010<=int(m[1])<=today.year or m[2] and int(m[2])!=(int(m[1])+1)%100:continue
            try:
                rr,ff=parse_txt(z.read(f),cc+"."+m[3],int(m[1]),bool(m[2]),today,REPO+"/".join(parts[1:]))
                rows+=rr;fixtures+=ff
            except (UnicodeError,ValueError,TypeError) as e:print("::warning::World member",f.filename,str(e)[:100])
    return rows,fixtures
def preserve_groups(previous,fresh):
    old=defaultdict(list);new=defaultdict(list)
    for r in previous:old[(r["league"],r["season"])].append(r)
    for r in fresh:new[(r["league"],r["season"])].append(r)
    retained=[]
    for group,rows in old.items():
        if len(new.get(group,[]))<len(rows)*.85:
            new[group]=rows;retained.append(" / ".join(group))
    return [r for rs in new.values() for r in rs],retained
def refresh(root,today,dl):
    path=root/"football_deep/world40.json.gz";old=cache_read(path)
    try:
        rows,fixtures=parse_zip(dl.raw(URL,max_bytes=30_000_000),today)
        if len(rows)<max(100,len(old.get("rows",[]))*.85):raise ValueError("archive unexpectedly small")
        rows,retained=preserve_groups(old.get("rows",[]),rows)
        cache_write(path,{"checked":str(today),"source":URL,"rows":rows,"fixtures":fixtures,"warnings":["Preserved prior archive: "+r for r in retained]})
        print("World CC0:",len(rows),len(fixtures))
    except Exception as e:print("::warning::World CC0",str(e)[:150])
