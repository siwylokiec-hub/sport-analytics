"""Detailed match stats, aligned with reconciled final scores. No missing-value imputation."""
import io
import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import pyarrow.parquet as pq
import advanced_stats as adv
import daily_insights as di
import history_stats as h
import update_stats as b

ROOT=Path(__file__).resolve().parent
NHL_BOX="https://huggingface.co/datasets/jjerlee/nhl-analytics/resolve/main/data/team_box.parquet"
NBA_FIELDS=("reb","oreb","dreb","ast","stl","blk","tov","pf","fgm","fga","fg3m","fg3a","ftm","fta")
NHL_FIELDS=("shots","hits","shots_blocked","goals_pp","pim","takeaways","giveaways","faceoff_win_pct")
NHL_STATIC="https://github.com/sportsdataverse/sportsdataverse-data/releases/download/nhl_team_boxscores/"
NHL_STATIC_CREDIT="Data: SportsDataverse (sportsdataverse.org), CC BY 4.0, filtered and normalized; underlying NHL rights retained. https://creativecommons.org/licenses/by/4.0/"
NHL_MAP={"shots":"shots_on_goal","hits":"hits","shots_blocked":"blocked_shots","goals_pp":"power_play_goals","pim":"pim","takeaways":"takeaways","giveaways":"giveaways"}
NBA_STATIC_BASE="https://github.com/sportsdataverse/sportsdataverse-data/releases/download/"
NBA_STATIC_CREDIT="Data: SportsDataverse (sportsdataverse.org), CC BY 4.0, filtered and normalized; underlying NBA rights retained. https://creativecommons.org/licenses/by/4.0/"
NBA_STATIC_MAP={"fgm":"field_goals_made","fga":"field_goals_attempted","fg3m":"three_pointers_made","fg3a":"three_pointers_attempted","ftm":"free_throws_made","fta":"free_throws_attempted","oreb":"rebounds_offensive","dreb":"rebounds_defensive","reb":"rebounds_total","ast":"assists","stl":"steals","blk":"blocks","tov":"turnovers","pf":"fouls_personal","pts":"points","plus_minus":"plus_minus_points"}
FOOT_FIELDS=("corners","foul_events","yellow_cards","second_yellows","red_cards","shots","accurate_shots","passes","accurate_passes")

def number(x):
    try:
        if isinstance(x,bool): return None
        v=float(x)
        if not math.isfinite(v) or v<0:return None
        return int(v) if v.is_integer() else round(v,2)
    except (ValueError,TypeError,OverflowError):return None

def ratio(a,c):
    return round(a/c*100,2) if a is not None and c and 0<=a<=c else None

def team_sum(rows, fields):
    result={}
    for f in fields:
        vals=[number(r.get(f)) for r in rows]
        if vals and all(v is not None for v in vals):
            result[f]=sum(vals)
    for label,m,a in (("fg_pct","fgm","fga"),("fg3_pct","fg3m","fg3a"),("ft_pct","ftm","fta")):
        v=ratio(result.get(m),result.get(a))
        if v is not None:result[label]=v
    return result

def key(r):
    return (r["date"],r["league"],r["home"],r["away"],r["score"])

def detail(r):
    score=di.score(r)
    if not score:return {}
    row={"date":r["date"],"league":r["league"],"home":r["home"],"away":r["away"],"score":r["score"],"status":r["status"],"source":r.get("source",""),"stats_home":{},"stats_away":{}}
    sport=r.get("sport")
    if sport:
        row["home_id"]=di.club_id(sport,r["league"],r["home"])
        row["away_id"]=di.club_id(sport,r["league"],r["away"])
    for field in ("scorer_list","referee","goal_events","goal_minutes","supplement_source","supplement_license","goals_complete","venue","city","round","kickoff_utc","attendance","date_basis","event_id"):
        if r.get(field) is not None:row[field]=r[field]
    if r.get("half_time"):
        try:
            a,c=map(int,r["half_time"].split(":"))
            if 0<=a<=score[0] and 0<=c<=score[1]:
                row["half_time"]=f"{a}:{c}"
                row["stats_home"]={"first_half_goals":a,"second_half_goals":score[0]-a}
                row["stats_away"]={"first_half_goals":c,"second_half_goals":score[1]-c}
        except (ValueError,TypeError,AttributeError):pass
    if sport in ("nba","nhl","football"):
        for side in ("home","away"):
            if isinstance(r.get("stats_"+side),dict):row["stats_"+side].update(r["stats_"+side])
        if r.get("detail_source"):row["detail_source"]=r["detail_source"]
    if r.get("avg_home") is not None or r.get("avg_away") is not None:
        for side in ("home","away"):
            v=number(r.get("avg_"+side))
            if v is not None and 0<v<=180:row["stats_"+side]["dart_avg"]=v
    return row

def nba_boxes(blob,url,today):
    # Verify both lineups and the summed final score before attaching totals.
    cols=["game_id","game_date","player_id","team","opponent","home","minutes","pts",*NBA_FIELDS]
    table=pq.ParquetFile(io.BytesIO(blob)).read(columns=cols,use_threads=False)
    groups=defaultdict(list)
    for r in table.to_pylist():
        d=b.iso_day(r["game_date"])
        if isinstance(r["home"],bool) and today-h.timedelta(days=h.HISTORY_DAYS)<=d<=today:
            groups[str(r["game_id"])].append(r)
    out={}
    for rows in groups.values():
        home=[r for r in rows if r["home"]];away=[r for r in rows if not r["home"]]
        if not home or not away or len({r["player_id"] for r in rows})!=len(rows):continue
        if len({r["game_date"] for r in rows})!=1:continue
        if len({r["team"] for r in home})!=1 or len({r["team"] for r in away})!=1:continue
        if {r["opponent"] for r in home}!={away[0]["team"]} or {r["opponent"] for r in away}!={home[0]["team"]}:continue
        hm=sum(r["minutes"] or 0 for r in home);am=sum(r["minutes"] or 0 for r in away)
        if hm<238 or am<238 or abs(hm-am)>2 or abs((hm-240)-25*round((hm-240)/25))>2:continue
        if any(number(r["pts"]) is None for r in rows):continue
        hs=sum(r["pts"] for r in home);as_=sum(r["pts"] for r in away)
        hn=b.team_name(home[0]["team"],b.NBA_TEAMS);an=b.team_name(away[0]["team"],b.NBA_TEAMS)
        if not hn or not an or hs==as_:continue
        r={"date":b.iso_day(home[0]["game_date"]).isoformat(),"league":"NBA","home":hn,"away":an,"score":f"{hs}:{as_}"}
        out[key(r)]=(team_sum(home,NBA_FIELDS),team_sum(away,NBA_FIELDS))
    return out

def nhl_boxes(blob,known,today):
    table=pq.ParquetFile(io.BytesIO(blob)).read(columns=["game_id","game_date","team","is_home","goals",*NHL_FIELDS],use_threads=False)
    groups=defaultdict(list)
    for r in table.to_pylist():
        d=b.iso_day(r["game_date"])
        if today-h.timedelta(days=h.NHL_HISTORY_DAYS)<=d<=today:
            groups[str(r["game_id"])].append(r)
    out={}
    lookup={(r["date"],r["home"],r["away"]):r for r in known}
    for rows in groups.values():
        if len(rows)!=2 or {r["is_home"] for r in rows}!={True,False}:continue
        home,away=sorted(rows,key=lambda r:not r["is_home"])
        if b.iso_day(home["game_date"])!=b.iso_day(away["game_date"]):continue
        names=[b.team_name(r["team"],b.NHL_TEAMS) for r in (home,away)]
        r=lookup.get((b.iso_day(home["game_date"]).isoformat(),*names))
        if not r:continue
        # A shootout may add one official goal not counted in the team box.
        goals=tuple(number(x.get("goals")) for x in (home,away))
        actual=di.score(r)
        if goals!=actual:
            if r.get("status")!="AP" or None in goals or not (
                (actual[0]>actual[1] and goals==(actual[0]-1,actual[1])) or
                (actual[1]>actual[0] and goals==(actual[0],actual[1]-1))
            ):continue
        out[key(r)]=tuple({f:v for f in NHL_FIELDS if (v:=number(x.get(f))) is not None} for x in (home,away))
    return out

def nba_id(v):
    x=str(v or "")
    if not x.isdigit() or not 8<=len(x)<=10:return ""
    x=x.zfill(10)
    return x if x[:3] in ("002","004","005") else ""

def nba_known(data):
    known={};bad=set()
    for r in data:
        gid=nba_id(r.get("event_id"))
        if not gid or not di.score(r):continue
        if gid in known and key(known[gid])!=key(r):bad.add(gid)
        known[gid]=r
    return {k:v for k,v in known.items() if k not in bad}

def nba_static_boxes(blob,known,today):
    """The source has no date column: require unique official game ID, season, side, teams and exact score."""
    required={"game_id","season","side","team_tricode","points"}
    pf=pq.ParquetFile(io.BytesIO(blob));cols=set(pf.schema_arrow.names)
    if not required<=cols:raise ValueError("Unexpected NBA static box schema")
    groups=defaultdict(list)
    for batch in pf.iter_batches(batch_size=8192,columns=sorted(required|(set(NBA_STATIC_MAP.values())&cols))):
        for r in batch.to_pylist():
            gid=nba_id(r["game_id"])
            if gid in known:groups[gid].append(r)
    result={}
    for gid,rr in groups.items():
        g=known[gid]
        if len(rr)!=2 or {r["side"] for r in rr}!={"home","away"} or g["date"]>str(today):continue
        sides=sorted(rr,key=lambda r:r["side"]!="home")
        if any(r["season"]!=b.season_start(b.iso_day(g["date"]))+1 for r in sides):continue
        if [b.team_name(r["team_tricode"],b.NBA_TEAMS) for r in sides]!=[g["home"],g["away"]]:continue
        if tuple(number(r.get("points")) for r in sides)!=di.score(g):continue
        result[key(g)]=[{field:v for field,src in NBA_STATIC_MAP.items() if field in NBA_FIELDS and (v:=number(r.get(src))) is not None and type(v) is int} for r in sides]
    return result

def supplement_nba(data,years,dl,today,warnings):
    known=nba_known(data);by_key={key(r):r for r in known.values()}
    current=b.season_start(today)+1;counts=defaultdict(lambda:[0,0])
    for r in known.values():
        yr=b.season_start(b.iso_day(r["date"]))+1
        counts[yr][0]+=1
        counts[yr][1]+=all(all(r.get("stats_"+side,{}).get(f) is not None and f not in r.get("stats_"+side+"_conflicts",[]) for f in ("reb","ast","fg3m")) for side in ("home","away"))
    candidates=[yr for yr,(n,k) in counts.items() if 2011<=yr<current and n>=50 and k/n<.95 and years.get(str(yr),"")<str(today-h.timedelta(days=14))]
    dates=([current] if counts[current][0] and counts[current][1]<counts[current][0] else [])+sorted(candidates,key=lambda yr:(counts[yr][1]/counts[yr][0],-yr))[:2]
    for yr in dates:
        url=NBA_STATIC_BASE+f"nba_stats_team_boxscores/team_boxscores_{yr}.parquet"
        try:
            matched=nba_static_boxes(dl.raw(url,max_bytes=12_000_000),known,today)
            if not matched:raise ValueError("no exact matching NBA rows")
            for k,stats in matched.items():
                target=by_key[k]
                add_static_stats(target,stats,url,NBA_STATIC_CREDIT)
            years[str(yr)]=str(today)
            print("NBA verified static team boxes",yr,len(matched))
        except Exception as e:warnings.append("NBA static team box "+str(yr)+": "+str(e)[:140])
    return years

def add_static_stats(target,stats,url,credit):
    for side,values in zip(("home","away"),stats):
        dest=target.setdefault("stats_"+side,{})
        added=target.setdefault("stat_sources_"+side,{})
        conflicts=set(target.get("stats_"+side+"_conflicts",[]))
        for field,value in values.items():
            previous=dest.get(field)
            if previous is None and field not in conflicts:
                dest[field]=value;added[field]=url
            elif previous is not None and field in ("ast","fg3m","shots","hits"):
                if previous!=value:
                    conflicts.add(field)
                elif added.get(field)!=url:
                    conflicts.discard(field)
        if conflicts:target["stats_"+side+"_conflicts"]=sorted(conflicts)
        else:target.pop("stats_"+side+"_conflicts",None)
        if added:
            target["supplement_source"]=url;target["supplement_license"]=credit

def nhl_static_boxes(blob,known,today):
    """Use published team-box season files only; exact confirmed date, teams, ID and score."""
    groups=defaultdict(list)
    pf=pq.ParquetFile(io.BytesIO(blob))
    required={"game_id","game_date","home_away","team_abbrev","goals"}
    cols=set(pf.schema_arrow.names)
    if not required<=cols:raise ValueError("Unexpected NHL static box schema")
    for batch in pf.iter_batches(batch_size=8192,columns=sorted(required|(set(NHL_MAP.values())&cols))):
        for r in batch.to_pylist():
            g=str(r["game_id"])
            if g in known:groups[g].append(r)
    result={}
    for gid,rr in groups.items():
        game=known[gid]
        if len(rr)!=2 or {r["home_away"] for r in rr}!={"home","away"}:continue
        sides=sorted(rr,key=lambda r:r["home_away"]!="home")
        try:
            if game["date"]>str(today) or any(b.iso_day(r["game_date"]).isoformat()!=game["date"] for r in sides):continue
            if [b.team_name(r["team_abbrev"],b.NHL_TEAMS) for r in sides]!=[game["home"],game["away"]]:continue
            if tuple(number(r.get("goals")) for r in sides)!=di.score(game):continue
        except (ValueError,TypeError,KeyError):continue
        stats=[]
        for r in sides:
            stats.append({field:v for field,src in NHL_MAP.items() if (v:=number(r.get(src))) is not None and type(v) is int})
        result[key(game)]=stats
    return result

def supplement_nhl(data,years,dl,today,warnings):
    known={str(r["event_id"]):r for r in data if r.get("event_id") and r["status"] in ("FT","AOT","AP")}
    by_key={key(r):r for r in known.values()}
    current=b.season_start(today)+1;counts=defaultdict(lambda:[0,0])
    for r in known.values():
        yr=b.season_start(b.iso_day(r["date"]))+1
        counts[yr][0]+=1
        counts[yr][1]+=all(all(r.get("stats_"+side,{}).get(f) is not None and f not in r.get("stats_"+side+"_conflicts",[]) for f in ("shots","hits")) for side in ("home","away"))
    candidates=[yr for yr,(n,k) in counts.items() if 2011<=yr<current and n>=50 and k/n<.95 and years.get(str(yr),"")<str(today-h.timedelta(days=14))]
    dates=([current] if counts[current][0] and counts[current][1]<counts[current][0] else [])+sorted(candidates,key=lambda yr:(counts[yr][1]/counts[yr][0],-yr))[:2]
    for yr in dates:
        url=NHL_STATIC+f"team_box_{yr}.parquet"
        try:
            matched=nhl_static_boxes(dl.raw(url,max_bytes=12_000_000),known,today)
            if not matched:raise ValueError("no exact matching NHL rows")
            for k,stats in matched.items():
                target=by_key[k]
                add_static_stats(target,stats,url,NHL_STATIC_CREDIT)
            years[str(yr)]=str(today)
            print("NHL verified static team boxes",yr,len(matched))
        except Exception as e:warnings.append("NHL static team box "+str(yr)+": "+str(e)[:140])
    return years

def historical_football(root):
    # Separate historical 2017/18 event material, never mixed with current averages.
    source=h.load(root/"football_events.json");out=[]
    for club in source.get("clubs",[]):
        for r in club.get("history",[]):
            if r.get("venue")!="home":continue
            a,c=number(r.get("goals")),number(r.get("conceded"))
            if a is None or c is None:continue
            out.append({"date":r["date"],"league":club["league"],"home":club["name"],"away":r["opponent"],"score":f"{a}:{c}","status":"FT","archive":True,"source":"https://doi.org/10.6084/m9.figshare.c.4415000","stats_home":{f:v for f in FOOT_FIELDS if (v:=number(r.get(f))) is not None},"stats_away":{f:v for f in FOOT_FIELDS if (v:=number(r.get("against",{}).get(f))) is not None}})
    for r in out:
        for side in ("stats_home","stats_away"):
            st=r[side]
            for label,made,att in (("pass_accuracy_pct","accurate_passes","passes"),("shot_accuracy_pct","accurate_shots","shots")):
                v=ratio(st.get(made),st.get(att))
                if v is not None:st[label]=v
    return out

def football_full(rows,old,dl,warnings,today=None):
    """Enrich exact date, league, team and score matches from openfootball full files."""
    import json,re
    lookup=defaultdict(list)
    for r in rows:lookup[(r["league"],r["date"],di.norm(r["home"]),di.norm(r["away"]),r["score"])].append(r)
    today=today or max((b.iso_day(r["date"]) for r in rows),default=datetime.now(ZoneInfo("Europe/Warsaw")).date())
    year=b.season_start(today)
    for pr in old.get("matches",{}).get("football",[]):
        if not str(pr.get("detail_source","")).startswith("https://raw.githubusercontent.com/openfootball/football.json/"):continue
        dest=lookup.get((pr["league"],pr["date"],di.norm(pr["home"]),di.norm(pr["away"]),pr["score"]),[])
        if len(dest)==1:
            r=dest[0]
            for f in ("venue","attendance","referee","lineups","scorer_list","detail_source","detail_license"):
                if f in pr and f not in r:r[f]=pr[f]
            for side in ("home","away"):
                for k,v in pr.get("stats_"+side,{}).items():r["stats_"+side].setdefault(k,v)
    for yr,code in ((yr,code) for yr in (year-1,year) for code in ("en.1","de.1","at.1")):
        league=b.FOOT_LEAGUES[code]
        url=f"https://raw.githubusercontent.com/openfootball/football.json/master/{b.season_label(yr)}/{code}-full.json"
        previous=[r for r in old.get("matches",{}).get("football",[]) if r.get("detail_source")==url]
        fields=("venue","attendance","referee","lineups","scorer_list","detail_source","detail_license")
        def copy(pr,r):
            for f in fields:
                if f in pr and f not in r:r[f]=pr[f]
            for side in ("home","away"):
                for k,v in pr.get("stats_"+side,{}).items():r["stats_"+side].setdefault(k,v)
        for pr in previous:
            dest=lookup.get((league,pr["date"],di.norm(pr["home"]),di.norm(pr["away"]),pr["score"]),[])
            if len(dest)==1:copy(pr,dest[0])
        if yr<year and len(previous)>=50:continue
        try:
            payload=json.loads(dl.raw(url));matched=0
            for m in payload.get("matches",[]):
                if not isinstance(m,dict) or not isinstance(m.get("score"),dict):continue
                if any(m["score"].get(k) is not None for k in ("et","p","pen","pens")):continue
                ft=m["score"].get("ft")
                if not isinstance(ft,list) or len(ft)!=2 or not all(type(v) is int and v>=0 for v in ft):continue
                try:
                    if b.season_start(b.iso_day(m.get("date")))!=yr:continue
                except (ValueError,TypeError):continue
                k=(league,m.get("date"),di.norm(m.get("team1","")),di.norm(m.get("team2","")),":".join(map(str,ft)))
                dest=lookup.get(k,[])
                if len(dest)!=1:continue
                r=dest[0];matched+=1
                r["detail_source"]=url;r["detail_license"]="Public domain / CC0"
                ht=m["score"].get("ht")
                if isinstance(ht,list) and len(ht)==2 and all(type(v) is int and 0<=v<=ft[i] for i,v in enumerate(ht)):
                    formatted=f"{ht[0]}:{ht[1]}"
                    if not r.get("half_time") or r["half_time"]==formatted:
                        r["half_time"]=formatted
                        for i,side in enumerate(("home","away")):
                            r["stats_"+side].update(first_half_goals=ht[i],second_half_goals=ft[i]-ht[i])
                    elif r["half_time"]!=formatted:
                        r.pop("half_time",None)
                        for side in ("home","away"):
                            for k in ("first_half_goals","second_half_goals"):r["stats_"+side].pop(k,None)

                if isinstance(m.get("ground"),str):r.setdefault("venue",m["ground"])
                if type(m.get("attendance")) is int and m["attendance"]>=0:r.setdefault("attendance",m["attendance"])
                refs=m.get("referees")
                if isinstance(refs,list) and refs and refs[0].get("name"):r["referee"]=refs[0]["name"]
                bookings=m.get("bookings")
                if isinstance(bookings,list) and len(bookings)==2 and all(isinstance(side,list) and all(isinstance(x,dict) and x.get("type") in ("Y","R","Y/R") for x in side) for side in bookings):
                    for name,side in zip(("home","away"),bookings):
                        r["stats_"+name].update(yellow_cards=sum(x["type"]=="Y" for x in side),red_cards=sum(x["type"]=="R" for x in side),second_yellows=sum(x["type"]=="Y/R" for x in side))
                lineup=m.get("lineup")
                if isinstance(lineup,list) and len(lineup)==2 and all(isinstance(a,dict) and len(a.get("starter",[]))==11 and all(isinstance(p,dict) and p.get("name") for p in a["starter"]) for a in lineup):
                    r["lineups"]=[[p["name"] for p in a["starter"]] for a in lineup]
                goal_groups=[m.get("goals1",[]),m.get("goals2",[])]
                if all(isinstance(g,list) and len(g)==n and all(isinstance(x,dict) and x.get("name") and re.fullmatch(r"[0-9]+(?:\+[0-9]+)?",str(x.get("minute",""))) for x in g) for g,n in zip(goal_groups,ft)):
                    r["scorer_list"]=[[{"name":x["name"],"minute":str(x["minute"])} for x in g] for g in goal_groups]
            print("Football full",code,matched)
        except Exception as e:warnings.append("Football full "+code+": "+str(e)[:140])

def run(root=ROOT,today=None,dl=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date()
    dl=dl or b.Downloader()
    hist,*_=adv.matches(root)
    hist={s:[r for r in rows if r["date"]<=today.isoformat()] for s,rows in hist.items()}
    path=root/"match_details.json";old=h.load(path);warnings=[]
    data={s:[detail({**r,"sport":s}) for r in rows] for s,rows in hist.items()}
    for sport in ("nba","nhl"):
        previous={key(x):x for x in old.get("matches",{}).get(sport,[])}
        for r in data[sport]:
            p=previous.get(key(r))
            if p and (p.get("detail_source") or p.get("supplement_source")):
                for side in ("home","away"):r["stats_"+side]={**p["stats_"+side],**r["stats_"+side]}
                r["detail_source"]=p.get("detail_source") or p.get("supplement_source")
                for f in ("supplement_source","supplement_license","stat_sources_home","stat_sources_away","stats_home_conflicts","stats_away_conflicts"):
                    if p.get(f):r[f]=p[f]
    lookup={s:{key(r):r for r in data[s]} for s in ("nba","nhl")}
    season=b.season_start(today)
    checked=old.get("nba_checked",{})
    for yr in range(season-h.HISTORY_SEASONS,season+1):
        url=b.NBA_DATA+f"game_logs_{b.season_label(yr)}.parquet"
        if yr<season and checked.get(url,"")>=(today-h.timedelta(days=14)).isoformat() and any(r.get("detail_source")==url for r in data["nba"]):continue
        try:
            boxes=nba_boxes(dl.raw(url),url,today)
            matched=0
            for k,(a,c) in boxes.items():
                if k in lookup["nba"]:
                    r=lookup["nba"][k]
                    for side,values in (("home",a),("away",c)):
                        r["stats_"+side].update(values)
                        for field in values:r.get("stat_sources_"+side,{}).pop(field,None)
                    r["detail_source"]=url;matched+=1
                else:
                    # The verified player-point sum can fill otherwise absent games,
                    # but must not overwrite a conflicting score from existing sources.
                    pass
            if matched:checked[url]=today.isoformat()
            else:warnings.append(f"NBA {yr}: no matching validated games")
        except Exception as e:warnings.append(f"NBA {yr}: {str(e)[:160]}")
    try:
        boxes=nhl_boxes(dl.raw(NHL_BOX),hist["nhl"],today)
        for k,(a,c) in boxes.items():
            r=lookup["nhl"][k]
            for side,values in (("home",a),("away",c)):
                r["stats_"+side].update(values)
                for field in values:r.get("stat_sources_"+side,{}).pop(field,None)
            r["detail_source"]=NHL_BOX
        if not boxes:warnings.append("NHL: no matching validated team boxes")
    except Exception as e:warnings.append("NHL: "+str(e)[:160])
    nba_static_checked=supplement_nba(data["nba"],old.get("nba_static_checked",{}),dl,today,warnings)
    nhl_static_checked=supplement_nhl(data["nhl"],old.get("nhl_static_checked",{}),dl,today,warnings)
    football_full(data["football"],old,dl,warnings,today)
    data["football"].extend(historical_football(root))
    for rows in data.values():rows.sort(key=lambda r:r["date"],reverse=True)
    payload={"checked_at":today.isoformat(),"matches":data,"warnings":warnings,"nhl_static_checked":nhl_static_checked,"nba_static_checked":nba_static_checked,"nba_checked":checked,
             "sources":{"football":"OpenFootball / OpenLigaDB / Wikipedia, plus historical Wyscout CC BY 4.0","nba":"cbratkovics NBA Game Logs; CC0 packaging, underlying league rights reserved","nhl":"jjerlee NHL Analytics; publisher MIT, underlying league rights reserved","dart":"Existing validated sources"}}
    # Compact JSON, atomic persistence.
    import json
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":"),allow_nan=False),encoding="utf-8")
    tmp.replace(path)
    print("Detailed matches:",{s:sum(bool(r["stats_home"] or r["stats_away"]) for r in rows) for s,rows in data.items()})
    for w in warnings:print("::warning::"+w)

if __name__=="__main__":run()

