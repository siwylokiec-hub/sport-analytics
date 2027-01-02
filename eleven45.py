"""11footy static release, non-commercial CC BY-NC 4.0, filtered/normalized.
Never publish old release fixtures as current. No API or credential.
"""
import hashlib,lzma,re,sqlite3,tempfile,math
from pathlib import Path
from datetime import date,timedelta,datetime
from league_catalog import league_for
from football_deep import cache_read,cache_write
from triangle_sources import make
from update_stats import Downloader,season_start
from football_expand import clubkey
SOURCE="https://github.com/fm-devlab/11footy-dataset"
BASE=SOURCE+"/releases/latest/download/"
LICENSE="CC BY-NC 4.0"
CREDIT="11footy — CC BY-NC 4.0; https://creativecommons.org/licenses/by-nc/4.0/; filtered and normalized"
PARTS={"england.premier-league":"en.1","england.championship":"en.2","spain.la-liga":"es.1","spain.segunda":"es.2","germany.bundesliga":"de.1","germany.2-bundesliga":"de.2","italy.serie-a":"it.1","italy.serie-b":"it.2","france.ligue-1":"fr.1","france.ligue-2":"fr.2"}
FIELDS={"shots":"shots","shots_on_target":"accurate_shots","corners":"corners","fouls":"foul_events","yellow_cards":"yellow_cards","red_cards":"red_cards"}
def safe_score(x,y):
    return (x,y) if all(type(v) is int and 0<=v<=50 for v in (x,y)) else None
def parse_db(path,part,today):
    league=league_for(PARTS[part])
    c=sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
    c.row_factory=sqlite3.Row
    try:
        version=c.execute("SELECT version,dataset,part,built_at,licence FROM format_version").fetchone()
        if not version or version["version"]!="VDF 1" or version["dataset"]!="11footy" or version["part"]!=part.replace(".","/") or "CC BY-NC 4.0" not in version["licence"]:raise ValueError("Unexpected dataset format or licence")
        built=date.fromisoformat(version["built_at"][:10])
        if built>today:raise ValueError("Future release")
        lo=str(date(season_start(today)-2,7,1));hi=str(today+timedelta(days=14))
        query="""SELECT m.*,h.name AS home_name,a.name AS away_name FROM matches m
        JOIN teams h ON h.team_id=m.home_team_id JOIN teams a ON a.team_id=m.away_team_id
        WHERE m.local_date>=? AND m.local_date<?"""
        rows=[];fixtures=[]
        for m in c.execute(query,(lo,hi)):
            try:d=date.fromisoformat(m["local_date"])
            except (TypeError,ValueError):continue
            h,a=m["home_name"],m["away_name"]
            if not h or not a or clubkey(h)==clubkey(a):continue
            if m["status"]=="played" and d<=min(today,built) and not m["extra_time_played"] and m["shootout_home_goals"] is None and m["shootout_away_goals"] is None:
                ft=safe_score(m["home_goals"],m["away_goals"])
                if ft is None:continue
                sides={}
                for s in c.execute("SELECT * FROM match_team_statistics WHERE match_id=? AND layer='report'",(m["match_id"],)):
                    sides[s["team_id"]]={k:s[f] for f,k in FIELDS.items() if type(s[f]) is int and 0<=s[f]<=150}
                r=make(d,league,str(season_start(d)),h,a,ft,safe_score(m["home_goals_half_time"],m["away_goals_half_time"]),SOURCE,license=LICENSE,detail_source=SOURCE,detail_license=LICENSE,attribution=CREDIT,date_basis="league-local",round=str(m["matchday"] or ""),stats_home=sides.get(m["home_team_id"],{}),stats_away=sides.get(m["away_team_id"],{}))
                if r:
                    if type(m["attendance"]) is int and m["attendance"]>0:r["attendance"]=m["attendance"]
                    if m["kickoff_precision"]=="minute" and m["kickoff_utc"]:r["kickoff_utc"]=m["kickoff_utc"]
                    rows.append(r)
            elif m["status"]=="scheduled" and today<=d<today+timedelta(days=14) and (today-built).days<=7 and m["kickoff_precision"]=="minute" and m["kickoff_utc"]:
                fixtures.append(dict(date=str(d),league=league,season=str(season_start(d)),home=h,away=a,home_id=clubkey(h),away_id=clubkey(a),status="NS",source=SOURCE,license=LICENSE,attribution=CREDIT,date_basis="league-local",kickoff_utc=m["kickoff_utc"]))
        return rows,fixtures,str(built)
    finally:c.close()
def refresh(root,today,dl=None):
    dl=dl or Downloader();folder=root/"football_deep";folder.mkdir(exist_ok=True)
    try:
        hashes={}
        for line in dl.raw(BASE+"SHA256SUMS",max_bytes=200_000).decode("ascii").splitlines():
            match=re.fullmatch(r"([0-9a-f]{64})\s+\*?([^/]+)",line)
            if match:hashes[match[2]]=match[1]
        if not hashes:raise ValueError("No checksums")
    except Exception as e:print("::warning::11footy release unavailable",str(e)[:120]);return
    for part in PARTS:
        path=folder/("eleven45-"+part+".json.gz");old=cache_read(path);name=part+".db.xz";digest=hashes.get(name)
        if not digest:continue
        try:
            if old.get("sha256")==digest:
                fixtures=[r for r in old.get("fixtures",[]) if str(today)<=r["date"]<str(today+timedelta(days=14)) and old.get("built_at","")>=str(today-timedelta(days=7))]
                if old.get("checked")!=str(today):cache_write(path,{**old,"checked":str(today),"fixtures":fixtures})
                continue
            blob=dl.raw(BASE+name,max_bytes=120_000_000)
            if hashlib.sha256(blob).hexdigest()!=digest:raise ValueError("SHA256 mismatch")
            with tempfile.TemporaryDirectory() as tmp:
                local=Path(tmp)/"source.db"
                with lzma.LZMAFile(__import__("io").BytesIO(blob)) as src,local.open("wb") as out:
                    total=0
                    while chunk:=src.read(1024*1024):
                        total+=len(chunk)
                        if total>600_000_000:raise ValueError("Unpacked database too large")
                        out.write(chunk)
                rows,fixtures,built=parse_db(local,part,today)
            if len(rows)<max(30,len(old.get("rows",[]))*.8):raise ValueError("Unexpectedly small archive")
            cache_write(path,dict(checked=str(today),built_at=built,source=SOURCE,license=LICENSE,sha256=digest,rows=rows,fixtures=fixtures))
            print("11footy",part,len(rows),"results",len(fixtures),"fixtures; release",built)
        except Exception as e:print("::warning::11footy",part,str(e)[:140])
