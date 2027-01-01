"""Offline-only analytic dataset. No external network calls, no fabricated box scores."""
import json, math, re, statistics
from collections import defaultdict
from datetime import datetime, timedelta, date
from pathlib import Path
from zoneinfo import ZoneInfo
import daily_insights as di
import history_stats as h

ROOT=Path(__file__).resolve().parent
LIMIT=250
SPORTS=("football","nba","nhl","dart","volleyball","tennis","nba_players","nhl_players")
COUNTS={
 "football":("first_half_goals","second_half_goals","corners","foul_events","yellow_cards","second_yellows","red_cards","shots","accurate_shots","passes","accurate_passes","xg","possession","offsides"),
 "nba":("reb","oreb","dreb","ast","stl","blk","tov","pf","fgm","fga","fg3m","fg3a","ftm","fta","fg_pct","fg3_pct","ft_pct"),
 "nhl":("shots","hits","shots_blocked","goals_pp","pim","takeaways","giveaways","faceoff_win_pct","corsi_for","corsi_against","fenwick_for","fenwick_against","xg"),
 "dart":("dart_avg","first9_avg","checkout_pct","180s")
}
PLAYER_FIELDS={"nba_players":("pts","reb","ast","stl","blk","tov","pf","fgm","fga","fg3m","fg3a","ftm","fta","oreb","dreb","minutes","plus_minus"),
"nhl_players":("goals","assists","points","plus_minus","pim","hits","sog","blocked_shots","faceoff_pct","saves","shots_against","save_pct")}
TENNIS=("aces","double_faults","first_serve_pct","serve_points_won_pct","break_points_saved_pct","minutes","first_serve_won_pct","second_serve_won_pct","serve_points","service_games","break_points_saved","break_points_faced")
def num(x):
    return x if type(x) in (float,int) and math.isfinite(x) else None
def valid_day(x,today):
    try:return date.fromisoformat(x)<=today
    except (ValueError,TypeError):return False
def pair(score):
    if not isinstance(score,str) or not re.fullmatch(r"\d+:\d+",score):return None
    return tuple(map(int,score.split(":")))
def metric_map(obj,fields):
    return {f:v for f in fields if (v:=num(obj.get(f))) is not None}
def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False),encoding="utf-8")
def entity(groups,league,name,eid):
    key=(league,eid)
    if key not in groups:groups[key]={"name":name,"id":eid,"league":league,"games":[]}
    return groups[key]["games"]
def game_type(sport,r):
    """Recognize documented game-id type codes only when a valid provider ID is present."""
    raw=str(r.get("event_id") or "")
    if sport=="nhl" and re.fullmatch(r"20[0-9]{8}",raw):
        return {"01":"preseason","02":"regular","03":"playoffs"}.get(raw[4:6],"unknown")
    if sport=="nba" and raw.isdigit() and 8<=len(raw)<=10:
        return {"001":"preseason","002":"regular","004":"playoffs","005":"play_in"}.get(raw.zfill(10)[:3],"unknown")
    return "unknown"
def team_groups(sport,rows,today):
    g={};blocked=set();seen={}
    for r in rows:
        try:
            if not valid_day(r.get("date"),today) or not all(r.get(x) for x in ("league","home","away")):continue
            k=(r["league"],r["date"],di.club_id(sport,r["league"],r["home"]),di.club_id(sport,r["league"],r["away"]))
            if r.get("status")=="CONFLICT":blocked.add(k);continue
            s=pair(r.get("score"))
            if not s or r.get("status") not in ("FT","AOT","AP"):continue
            if k in seen and seen[k]["score"]!=r["score"]:blocked.add(k)
            elif k not in seen or len(r.get("stats_home",{}))+len(r.get("stats_away",{}))>len(seen[k].get("stats_home",{}))+len(seen[k].get("stats_away",{})):seen[k]=r
        except (TypeError,KeyError,AttributeError):continue
    for k,r in seen.items():
        if k in blocked:continue
        sc=pair(r["score"]);ht=pair(r.get("half_time"))
        for i,side in enumerate(("home","away")):
            opp=("away","home")[i];name=r[side];league=r["league"]
            own,other=sc[i],sc[1-i]
            values={"for":own,"against":other,"total":own+other,"margin":own-other,"won":int(own>other)}
            if sport=="football":
                values.update(btts=int(min(sc)>0),clean_sheet=int(other==0),draw=int(own==other),home_ft_win=int(sc[0]>sc[1]),away_ft_win=int(sc[1]>sc[0]))
                if ht and all(a<=b for a,b in zip(ht,sc)):
                    values.update(first_half_goals=ht[i],second_half_goals=own-ht[i],ht_total=sum(ht),second_half_total=sum(sc)-sum(ht),
                                  half_against=ht[1-i],second_against=other-ht[1-i],half_won=int(ht[i]>ht[1-i]),second_won=int(own-ht[i]>other-ht[1-i]),both_halves_goal=int(ht[i]>0 and own-ht[i]>0),match_both_halves_goal=int(sum(ht)>0 and sum(sc)>sum(ht)),home_ht_win=int(ht[0]>ht[1]),away_ft_win=int(sc[1]>sc[0]),
                                  htft_reversal=int((ht[i]<ht[1-i] and own>other) or (ht[i]>ht[1-i] and own<other)),
                                  comeback=int(ht[i]<ht[1-i] and own>other),lost_lead=int(ht[i]>ht[1-i] and own<other))
            sv=metric_map(r.get("stats_"+side,{}) or {},[f for f in COUNTS.get(sport,()) if f not in r.get("stats_"+side+"_conflicts",[])])
            if sport=="football" and ht is None:
                # Do not mark missing half-time as zero.
                pass
            values.update(sv)
            # Known possession estimate / efficiency only from complete relevant fields.
            if sport=="nba":
                if all(f in sv for f in ("fga","fta","oreb","tov")):
                    est=sv["fga"]+.44*sv["fta"]-sv["oreb"]+sv["tov"]
                    if est>0:values["poss_est"]=round(est,2);values["off_rating_est"]=round(100*own/est,2)
                if sv.get("fga",0)>0 and all(f in sv for f in ("fgm","fg3m")) and sv["fg3m"]<=sv["fgm"]<=sv["fga"]:
                    values["efg_pct"]=round(100*(sv["fgm"]+.5*sv["fg3m"])/sv["fga"],2)
            if sport=="football" and "xg" in sv:values["goals_minus_xg"]=round(own-sv["xg"],2)
            if sport=="nhl" and sv.get("shots",0)>0:values["shooting_pct"]=round(100*own/sv["shots"],2) if own<=sv["shots"] else None
            if values.get("shooting_pct") is None:values.pop("shooting_pct",None)
            if sport=="nhl":
                for prefix in ("corsi","fenwick"):
                    a,b=sv.get(prefix+"_for"),sv.get(prefix+"_against")
                    if a is not None and b is not None and a>=0 and b>=0 and a+b>0:values[prefix+"_pct"]=round(100*a/(a+b),2)
            for field in ("corners","yellow_cards","red_cards","shots","accurate_shots","foul_events"):
                other_v=num((r.get("stats_"+opp,{}) or {}).get(field))
                if field in sv and other_v is not None and field not in r.get("stats_"+opp+"_conflicts",[]):values["total_"+field]=sv[field]+other_v
            row={"date":r["date"],"opponent":r[opp],"opponent_id":di.club_id(sport,league,r[opp]),"venue":side,"score":f"{own}:{other}","v":values,"archive":bool(r.get("archive")),"game_type":game_type(sport,r)}
            entity(g,league,name,di.club_id(sport,league,name)).append(row)
    # Only spacing between dated league matches, not all competitions or full rest.
    for profile in g.values():
        dated=sorted({r["date"] for r in profile["games"]})
        gaps={b:(date.fromisoformat(b)-date.fromisoformat(a)).days for a,b in zip(dated,dated[1:])}
        for r in profile["games"]:
            if r["date"] in gaps:r["v"]["league_gap_days"]=gaps[r["date"]]
    return g
def volleyball_groups(db,today):
    g={}
    for season,p in db.get("seasons",{}).items():
        for r in p.get("matches",[]):
            if r.get("status")!="FT" or not valid_day(r.get("date"),today):continue
            s=pair(r.get("score"))
            if not s or max(s)!=3 or min(s)>=3:continue
            for i,side in enumerate(("home","away")):
                opp=("away","home")[i];a,c=s[i],s[1-i]
                name=r[side];other=r[opp]
                entity(g,"Polska · najwyższa liga",name,name.casefold()).append({"date":r["date"],"opponent":other,"opponent_id":other.casefold(),"venue":side,"score":f"{a}:{c}","v":{"for":a,"against":c,"total":a+c,"margin":a-c,"won":int(a>c),"five_sets":int(a+c==5)}})
    return g
def tennis_groups(db,today):
    g={}
    for p in db.get("players",[]):
        name=p.get("name");pid=p.get("id");tour=p.get("tour")
        if not name or not pid or not tour:continue
        for r in p.get("history",[]):
            if not valid_day(r.get("date"),today) or not r.get("opponent"):continue
            v=metric_map(r,TENNIS)
            if isinstance(r.get("won"),bool):v["won"]=int(r["won"])
            # Dates are tournament-start dates, never claim precise match date.
            entity(g,tour,name,pid).append({"date":r["date"],"opponent":r["opponent"],"opponent_id":r.get("opponent_id",r["opponent"]),"venue":r.get("surface","Unknown"),"format":str(r.get("best_of") or ""), "score":r.get("score",""),"v":v,"date_basis":"tournament_start","event":str(r.get("tournament_id",""))+":"+str(r.get("match_num",""))})
    return g
def player_groups(root,sport,today,known):
    g={};short=sport.split("_")[0];path=root/"player_logs"
    # Player logs only include validated games, but verify membership again.
    for p in sorted(path.glob(short+"-*.json")):
        db=h.load(p);columns=db.get("columns",[])
        if "player" not in columns or "team" not in columns:continue
        for k,rows in db.get("games",{}).items():
            try:
                dt,league,home,away,score=json.loads(k)
                if tuple((dt,league,home,away,score)) not in known or not valid_day(dt,today):continue
            except (TypeError,ValueError):continue
            players={}
            for raw in rows:
                if len(raw)!=len(columns):continue
                r=dict(zip(columns,raw));name=r.get("player");team=r.get("team")
                if not name or team not in (home,away):continue
                # A name collision is ambiguous. Keep neither record.
                key=(name,team)
                if key in players:players[key]=None
                else:players[key]=r
            for r in players.values():
                if r is None:continue
                name=r["player"];team=r["team"];v=metric_map(r,PLAYER_FIELDS[sport])
                if short=="nba":
                    if v.get("minutes",0)<=0:continue
                    if all(x in v for x in ("pts","reb","ast")):v["pra"]=v["pts"]+v["reb"]+v["ast"]
                    for key,a,b in (("pts_reb","pts","reb"),("pts_ast","pts","ast"),("reb_ast","reb","ast")):
                        if a in v and b in v:v[key]=v[a]+v[b]
                    if all(x in v for x in ("pts","reb","ast","stl","blk")):
                        doubles=sum(v[x]>=10 for x in ("pts","reb","ast","stl","blk"));v["double_double"]=int(doubles>=2);v["triple_double"]=int(doubles>=3)
                    for key,a,b in (("fg_pct","fgm","fga"),("fg3_pct","fg3m","fg3a"),("ft_pct","ftm","fta")):
                        if a in v and v.get(b,0)>0 and 0<=v[a]<=v[b]:v[key]=round(100*v[a]/v[b],2)
                    if v.get("fga",0)>0 and all(k in v for k in ("fgm","fg3m")) and v["fg3m"]<=v["fgm"]<=v["fga"]:v["efg_pct"]=round(100*(v["fgm"]+.5*v["fg3m"])/v["fga"],2)
                    if all(k in v for k in ("pts","fga","fta")) and v["fga"]+.44*v["fta"]>0:v["ts_pct"]=round(100*v["pts"]/(2*(v["fga"]+.44*v["fta"])),2)
                else:
                    # Zero time on ice or unknown participation is not a played match.
                    toi=r.get("toi");m=re.fullmatch(r"(\d+):(\d{2})",str(toi or ""))
                    secs=int(m[1])*60+int(m[2]) if m else num(toi)
                    if secs is None or secs<=0:continue
                    if m:v["toi_minutes"]=round(secs/60,2)
                    # Goalie and skater metrics are distinct; missing stats remain missing.
                if short=="nhl":
                    # The verified player-box source stores these as fractions, e.g. 0.50.
                    for field in ("faceoff_pct","save_pct"):
                        if field in v:
                            if 0<=v[field]<=1:v[field]=round(100*v[field],2)
                            else:v.pop(field)
                if not v:continue
                opp=away if team==home else home;side="home" if team==home else "away"
                # Team part protects against a name collision and prevents silently combining traded-player records.
                entity(g,team,name,team+"|"+name.casefold()).append({"date":dt,"opponent":opp,"opponent_id":opp,"venue":side,"score":score,"v":v,"game_type":known.get((dt,league,home,away,score),"unknown") if isinstance(known,dict) else "unknown"})
    return g
def finalize(g):
    out=[]
    for p in g.values():
        games=sorted(p["games"],key=lambda r:(r["date"],r.get("event",""),r["opponent_id"]),reverse=True)
        seen=set();good=[]
        for r in games:
            k=(r["date"],r.get("event",""),r["opponent_id"],r["venue"],r["score"])
            if k in seen:continue
            seen.add(k);good.append(r)
        p["total"]=len(good);p["games"]=good[:LIMIT]
        if good:out.append(p)
    return sorted(out,key=lambda r:(r["league"],r["name"].casefold()))
def total_known(rows):
    return {tuple(r[k] for k in ("date","league","home","away","score")):game_type(r["league"].lower(),r) for r in rows if all(r.get(k) for k in ("date","league","home","away","score")) and r.get("status") in ("FT","AOT","AP") and pair(r["score"])}
def summarize(groups):
    return {"entities":len(groups),"records":sum(len(r["games"]) for r in groups),"available_metrics":len({k for p in groups for r in p["games"] for k in r["v"]})}
def daily_scan(grouped,data,today):
    """Fixed descriptive lines, min 15 known in last 20 games, never choose market based on future observations."""
    metrics={"football":{"for":0.5,"total":2.5,"btts":0.5,"corners":4.5,"yellow_cards":1.5,"shots":9.5,"accurate_shots":3.5,"foul_events":9.5},
        "nba":{"reb":39.5,"ast":19.5,"fg3m":9.5},"nhl":{"for":2.5,"total":5.5,"shots":24.5},"dart":{"dart_avg":89.5},"volleyball":{"total":3.5}}
    latest=today.isoformat();cut=(today-timedelta(days=120)).isoformat();recent=(today-timedelta(days=45)).isoformat()
    result=[]
    for sport,market in metrics.items():
        if sport not in ("football","nba","nhl"):continue # other sports have no consistently validated future fixtures in this schema
        lookup={(r["league"],r["id"]):r for r in grouped.get(sport,[])}
        for f in data.get(sport,[]):
            if f.get("status")!="NS" or not latest<=f.get("date","")<=(today+timedelta(days=6)).isoformat():continue
            for side in ("home","away"):
                p=lookup.get((f["league"],di.club_id(sport,f["league"],f[side])))
                if not p:continue
                opponent_id=di.club_id(sport,f["league"],f["away" if side=="home" else "home"])
                if any(r["date"]==f["date"] and r["opponent_id"]==opponent_id for r in p["games"]):continue
                rows=[r for r in p["games"] if not r["archive"] and cut<=r["date"]<latest and (sport=="football" or r.get("game_type")=="regular")][:20]
                if not rows or rows[0]["date"]<recent:continue
                for m,line in market.items():
                    vals=[r["v"][m] for r in rows if m in r["v"]]
                    if len(vals)<15:continue
                    n=len(vals);hits=sum(v>line for v in vals);direction="over" if hits>=n/2 else "under";hits=max(hits,n-hits)
                    lower=di.wilson(hits,n)
                    result.append({"sport":sport,"league":f["league"],"date":f["date"],"name":p["name"],"opponent":f["away" if side=="home" else "home"],"id":p["id"],"metric":m,"line":line,"direction":direction,"hits":hits,"n":n,"last":rows[0]["date"],"rank":round(lower,4)})
    days=defaultdict(list);seen=set()
    for r in sorted(result,key=lambda r:(-r["rank"],-r["n"],r["name"])):
        key=(r["date"],r["sport"],r["league"],r["name"],r["opponent"])
        if key in seen or len(days[r["date"]])>=10:continue
        seen.add(key);days[r["date"]].append(r)
    return dict(days)
def observed(rows,today):
    out=[]
    lo=(today-timedelta(days=45)).isoformat()
    for p in rows:
        games=p["games"]
        if len(games)<20 or games[0]["date"]<lo:continue
        for metric in sorted(set().union(*(g["v"].keys() for g in games[:20]))):
            latest=[g["v"][metric] for g in games[:5] if metric in g["v"]]
            prior=[g["v"][metric] for g in games[5:20] if metric in g["v"]]
            if len(latest)!=5 or len(prior)!=15:continue
            a=sum(latest)/5;b=sum(prior)/15
            if b<=0:continue
            change=(a-b)/b
            if abs(change)>=.25:out.append({"name":p["name"],"team":p["league"],"metric":metric,"last5":round(a,2),"prior15":round(b,2),"change":round(100*change,1),"last_date":games[0]["date"]})
    return sorted(out,key=lambda r:abs(r["change"]),reverse=True)[:30]

def build(root=ROOT,output=None,today=None,calendar_index=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date()
    out=(output or root/"_site")/"trend_data"
    source=h.load(root/"match_details.json").get("matches",{})
    team_source=source
    if calendar_index is not None:
        # Use the unified exact-dated archive, including Ekstraklasa and merged stat conflicts.
        from studio40 import calendar_rows
        team_source=defaultdict(list)
        for r in calendar_rows(output or root/"_site",calendar_index,str(today-timedelta(days=2922)),str(today)):
            if r["sport"] not in COUNTS or r["status"] not in ("FT","AOT","AP") or r["info"].get("partial_goal_only"):continue
            team_source[r["sport"]].append({**r["info"],**{k:r[k] for k in ("date","league","home","away","score","status")}})
    grouped={}
    reports={};observations={}
    for sport in SPORTS:
        if sport in COUNTS:g=team_groups(sport,team_source.get(sport,[]),today)
        elif sport=="volleyball":g=volleyball_groups(h.load(root/"volleyball_stats.json"),today)
        elif sport=="tennis":g=tennis_groups(h.load(root/"tennis_stats.json"),today)
        else:g=player_groups(root,sport,today,total_known(source.get(sport.split("_")[0],[])))
        rows=finalize(g);grouped[sport]=rows if sport in COUNTS else []
        reports[sport]=summarize(rows)
        if sport.endswith("_players"):observations[sport]=observed(rows,today)
        leagues=defaultdict(list)
        for r in rows:leagues[r["league"]].append(r)
        files=[]
        from league_catalog import country_for
        known_countries={(l.get("sport"),l.get("name")):l.get("country") for l in (calendar_index or {}).get("leagues",{}).values()}
        for i,(league,rs) in enumerate(sorted(leagues.items())):
            file=f"{sport}-{i:03}.json"
            save(out/file,{"sport":sport,"league":league,"checked_at":today.isoformat(),"entities":rs})
            country=known_countries.get((sport,league)) or (country_for(league) if sport=="football" else {"nba":"USA / Canada","nhl":"USA / Canada","nba_players":"USA / Canada","nhl_players":"USA / Canada","volleyball":"Poland"}.get(sport,"International"))
            files.append({"league":league,"country":country,"file":file,"entities":len(rs)})
        save(out/(sport+".json"),{"sport":sport,"checked_at":today.isoformat(),"limit":LIMIT,"entities":[],"files":files})
    save(out/"index.json",{"date":today.isoformat(),"sports":reports,"daily":daily_scan(grouped,h.load(root/"data.json"),today),"limit":LIMIT,"observed":observations})
    print("Trend Lab records:",reports)
if __name__=="__main__":build()


