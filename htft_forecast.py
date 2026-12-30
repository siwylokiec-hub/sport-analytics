"""Experimental, historical HT/FT estimates; no bookmaker odds or guaranteed picks."""
import json
from collections import defaultdict
from datetime import date
from pathlib import Path
from htft_data import pair, valid_ht, day, season

MIN_TEAM=15
LAST=20
MIN_LEAGUE=50
MIN_EVENTS=2
MAX_PICKS=10
DIRECTIONS=("1/2","2/1")

def result_kind(r):
    ht,ft=pair(r.get("half_time")),pair(r.get("score"))
    if not valid_ht(ht,ft): return None
    if ht[0]>ht[1] and ft[0]<ft[1]:return "1/2"
    if ht[0]<ht[1] and ft[0]>ft[1]:return "2/1"
    return ""

def wanted(row,team,role):
    """The focal club either leads then loses, or trails then wins."""
    ht,ft=pair(row.get("half_time")),pair(row.get("score"))
    if not valid_ht(ht,ft):return None
    if team==row["away_id"]:ht=ht[::-1];ft=ft[::-1]
    elif team!=row["home_id"]:return None
    half=ht[0]>ht[1] if role=="lead" else ht[0]<ht[1]
    end=ft[0]<ft[1] if role=="lead" else ft[0]>ft[1]
    return half, half and end

def smoothed(k,n,prior,weight):return (k+weight*prior)/(n+weight)

def history_sample(history,team):
    recent=[r for r in history if team in (r["home_id"],r["away_id"])][-LAST:]
    valid=[r for r in recent if result_kind(r) is not None]
    return recent,valid

def league_rates(league_valid,direction):
    # League baseline for the exact home/away direction.
    role="lead" if direction=="1/2" else "trail"
    obs=[wanted(r,r["home_id"],role) for r in league_valid]
    half=sum(x[0] for x in obs); hits=sum(x[1] for x in obs); n=len(obs)
    if n<MIN_LEAGUE or hits<MIN_EVENTS:return None
    base=(hits+0.5)/(n+1)
    lead=(half+0.5)/(n+1)
    conditional=(hits+0.5)/(half+1)
    return dict(n=n,hits=hits,base=base,half=lead,conditional=conditional)

def team_estimate(rows,team,role,prior):
    obs=[wanted(r,team,role) for r in rows]
    half=sum(x[0] for x in obs);hits=sum(x[1] for x in obs);n=len(obs)
    direct=smoothed(hits,n,prior["base"],30)
    p_half=smoothed(half,n,prior["half"],20)
    p_given=smoothed(hits,half,prior["conditional"],20)
    return dict(n=n,half=half,hits=hits,direct=direct,p_half=p_half,p_given=p_given)

def triangle_context(rows,fixture,direction):
    # Display graph context only; it is not a predictive feature.
    edges=defaultdict(set); names={}
    for r in rows:
        h,a=r["home_id"],r["away_id"];names[h]=r["home"];names[a]=r["away"]
        kind=result_kind(r)
        if kind=="1/2":edges[a].add(h)
        elif kind=="2/1":edges[h].add(a)
    winner,loser=(fixture["away_id"],fixture["home_id"]) if direction=="1/2" else (fixture["home_id"],fixture["away_id"])
    if loser in edges[winner]:return []
    return sorted(names.get(b,b) for b in edges.get(loser,set()) if b not in (winner,loser) and winner in edges.get(b,set()))

def estimate(fixture,history):
    d=day(fixture.get("date")); league=fixture.get("league")
    if not d:return None
    h,a=fixture["home_id"],fixture["away_id"]
    # No same-day outcomes, no future games, no mixing of leagues/seasons.
    rows=sorted((r for r in history if r.get("league")==league and day(r.get("date")) and
                 day(r["date"])<d and season(day(r["date"]))==season(d)),key=lambda r:r["date"])
    league_valid=[r for r in rows if result_kind(r) is not None]
    home_recent,home=history_sample(rows,h);away_recent,away=history_sample(rows,a)
    if len(home)<MIN_TEAM or len(away)<MIN_TEAM or len(league_valid)<MIN_LEAGUE:return None
    models=[]
    for direction in DIRECTIONS:
        prior=league_rates(league_valid,direction)
        if prior is None:continue
        hr,ar=("lead","trail") if direction=="1/2" else ("trail","lead")
        hm=team_estimate(home,h,hr,prior);am=team_estimate(away,a,ar,prior)
        direct=(hm["direct"]+am["direct"])/2
        conditional=((hm["p_half"]+am["p_half"])/2)*((hm["p_given"]+am["p_given"])/2)
        value=(direct+conditional)/2
        models.append(dict(direction=direction,score=value,empirical=direct,conditional=conditional,
                           league_rate=prior["base"],league_n=prior["n"],league_hits=prior["hits"],
                           home_n=hm["n"],away_n=am["n"],home_total=len(home_recent),away_total=len(away_recent),
                           home_hits=hm["hits"],away_hits=am["hits"],home_half=hm["half"],away_half=am["half"]))
    if not models:return None
    chosen=max(models,key=lambda m:(m["score"],m["league_hits"],m["direction"]))
    return {**fixture,"models":models,"selected":chosen["direction"],"estimate":chosen["score"],
            "triangle_context":triangle_context(rows,fixture,chosen["direction"])}

def rank_day(fixtures,history,d):
    candidates=[]
    for f in fixtures:
        if f.get("date")!=d:continue
        prediction=estimate(f,history)
        if prediction:candidates.append(prediction)
    return sorted(candidates,key=lambda x:(-x["estimate"],x["league"],x["home"],x["away"]))[:MAX_PICKS],len(candidates)

def backtest(history,checked):
    # Retrospective reconstruction, no snapshots/odds and therefore not a live-track record.
    current=season(day(checked))
    by_day=defaultdict(list)
    for r in history:
        d=day(r.get("date"))
        if d and r["date"]<checked and season(d)==current and result_kind(r) is not None:
            by_day[r["date"]].append(r)
    count=hits=0;error=baseline_error=pred_sum=0
    for d,fixtures in sorted(by_day.items()):
        predictions,_=rank_day(fixtures,history,d)
        for p in predictions:
            actual=int(result_kind(p)==p["selected"])
            selected=next(m for m in p["models"] if m["direction"]==p["selected"])
            count+=1;hits+=actual;pred_sum+=p["estimate"]
            error+=(p["estimate"]-actual)**2
            baseline_error+=(selected["league_rate"]-actual)**2
    return dict(n=count,hits=hits,rate=hits/count if count else None,
                mean_estimate=pred_sum/count if count else None,
                brier=error/count if count else None,baseline_brier=baseline_error/count if count else None)

def team_context(rows,team):
    games=[r for r in rows if team in (r["home_id"],r["away_id"])]
    def counts(sample):
        valid=[r for r in sample if result_kind(r) is not None]
        won=lost=0
        for r in valid:
            kind=result_kind(r)
            if kind:
                winner=r["away_id"] if kind=="1/2" else r["home_id"]
                won+=winner==team;lost+=winner!=team
        return dict(total=len(sample),valid=len(valid),won=won,lost=lost)
    prev=next((r for r in reversed(games) if result_kind(r) in DIRECTIONS),None)
    after=[r for r in games if prev and r["date"]>prev["date"]]
    months=defaultdict(list)
    for r in games:months[r["date"][:7]].append(r)
    return dict(season=counts(games),monthly=[{"month":m,**counts(rs)} for m,rs in sorted(months.items())],windows={str(n):counts(games[-n:]) for n in (5,10,15,20)},
                last_reversal=prev["date"] if prev else None, since=counts(after) if prev else None)

def scan_fixture(f,history,forecast):
    d=day(f["date"]);h,a=f["home_id"],f["away_id"]
    rows=sorted((r for r in history if r["league"]==f["league"] and day(r["date"])<d and season(day(r["date"]))==season(d)),key=lambda r:r["date"])
    league_valid=[r for r in rows if result_kind(r) is not None]
    hc=team_context(rows,h);ac=team_context(rows,a)
    h2h=[r for r in rows if {r["home_id"],r["away_id"]}=={h,a}]
    directions=[]
    for kind in DIRECTIONS:
        hr,ar=("lead","trail") if kind=="1/2" else ("trail","lead")
        def relevant(team,role):
            recent,valid=history_sample(rows,team)
            return sum(wanted(r,team,role)[1] for r in valid)
        directions.append(dict(direction=kind,league_n=len(league_valid),league_hits=sum(result_kind(r)==kind for r in league_valid),
                               home_hits=relevant(h,hr),away_hits=relevant(a,ar),triangle=triangle_context(rows,f,kind)))
    hv=hc["windows"]["20"]["valid"];av=ac["windows"]["20"]["valid"]
    evidence=any(x["triangle"] or (x["league_hits"] and (x["home_hits"] or x["away_hits"])) for x in directions)
    category="qualified" if forecast else "observe" if evidence else "insufficient"
    reasons=[]
    if hv<MIN_TEAM:reasons.append(f"Gospodarze: {hv}/{MIN_TEAM} wymaganych HT/FT")
    if av<MIN_TEAM:reasons.append(f"Goście: {av}/{MIN_TEAM} wymaganych HT/FT")
    if len(league_valid)<MIN_LEAGUE:reasons.append(f"Liga: {len(league_valid)}/{MIN_LEAGUE} wymaganych HT/FT")
    if not any(x["league_hits"]>=MIN_EVENTS for x in directions):reasons.append("Brak wystarczającej liczby łamaków danego kierunku w lidze")
    return dict(**f,category=category,forecast=forecast,home_stats=hc,away_stats=ac,directions=directions,
                h2h={"total":len(h2h),"valid":sum(result_kind(r)is not None for r in h2h),"reversals":sum(result_kind(r) in DIRECTIONS for r in h2h),
                     "recent":[{k:r.get(k) for k in ("date","home","away","score","half_time")} for r in h2h[-5:]]},reasons=reasons)

def generate(data):
    checked=data["checked_at"]; current=season(day(checked))
    history=[r for r in data.get("matches",{}).get("football",[]) if day(r.get("date")) and season(day(r["date"]))==current]
    fixtures=[f for f in data.get("fixtures",[]) if f.get("status")=="NS" and f.get("date")==checked]
    scanner=[scan_fixture(f,history,estimate(f,history)) for f in fixtures]
    qualified=sorted((x["forecast"] for x in scanner if x["forecast"]),key=lambda x:(-x["estimate"],x["league"],x["home"],x["away"]))
    picks=qualified[:MAX_PICKS]
    return dict(checked_at=checked,day=checked,fixture_count=len(fixtures),eligible=len(qualified),
                picks=picks,scanner=scanner,backtest=backtest(history,checked),
                rules=dict(min_team=MIN_TEAM,last=LAST,min_league=MIN_LEAGUE,min_events=MIN_EVENTS,max_picks=MAX_PICKS))

def identity(r):return (r["date"],r["league"],r["home_id"],r["away_id"])

def journal_update(old,payload,history,stamp):
    """Freeze first published qualified TOP 10 per day; settle only verified exact fixtures."""
    if old.get("schema",1)!=1 or not isinstance(old.get("days",{}),dict):
        raise ValueError("Nieznany format dziennika")
    days=old.get("days",{}).copy();checked=payload["day"]
    if checked not in days:
        picks=[]
        for p in payload["picks"]:
            picks.append({k:p[k] for k in ("date","league","home","away","home_id","away_id","selected","estimate")})
        days[checked]={"recorded_at":stamp,"fixture_count":payload["fixture_count"],"picks":picks}
    lookup=defaultdict(list)
    for r in history:
        if result_kind(r) is not None:lookup[identity(r)].append(r)
    totals={"hit":0,"miss":0,"pending":0}
    for d,entry in days.items():
        updated=[]
        for p in entry["picks"]:
            matches=lookup.get(identity(p),[])
            scores={(r["score"],r["half_time"]) for r in matches}
            state="pending";ft=ht=None
            if d<checked and len(scores)==1:
                r=matches[0];state="hit" if result_kind(r)==p["selected"] else "miss";ft=r["score"];ht=r["half_time"]
            updated.append({**p,"status":state,"ft":ft,"ht":ht})
            totals[state]+=1
        days[d]={**entry,"picks":updated}
    resolved=totals["hit"]+totals["miss"]
    totals["rate"]=totals["hit"]/resolved if resolved else None
    return {"schema":1,"updated_at":checked,"days":days,"summary":totals}

def atomic_json(path,payload):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":"),allow_nan=False),encoding="utf-8")
    tmp.replace(path)

def build_forecasts(output,root=None):
    from datetime import datetime,timezone
    root=root or output.parent
    data=json.loads((output/"htft_data.json").read_text(encoding="utf-8"))
    payload=generate(data)
    journal_path=root/"htft_journal.json"
    old=json.loads(journal_path.read_text(encoding="utf-8")) if journal_path.exists() else {"schema":1,"days":{}}
    journal=journal_update(old,payload,data.get("matches",{}).get("football",[]),datetime.now(timezone.utc).isoformat())
    atomic_json(output/"htft_forecast.json",payload)
    atomic_json(journal_path,journal)
    atomic_json(output/"htft_journal.json",journal)
    print("Łamaki dnia:",len(payload["picks"]),"of",payload["fixture_count"],"fixtures; qualified",payload["eligible"])
