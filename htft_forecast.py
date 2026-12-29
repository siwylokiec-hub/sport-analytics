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

def generate(data):
    checked=data["checked_at"]; current=season(day(checked))
    history=[r for r in data.get("matches",{}).get("football",[]) if day(r.get("date")) and season(day(r["date"]))==current]
    # Only NS fixtures already present in the reconciled schedule. No result or kickoff invented.
    fixtures=[f for f in data.get("fixtures",[]) if f.get("status")=="NS" and f.get("date")==checked]
    picks,eligible=rank_day(fixtures,history,checked)
    return dict(checked_at=checked,day=checked,fixture_count=len(fixtures),eligible=eligible,
                picks=picks,backtest=backtest(history,checked),
                rules=dict(min_team=MIN_TEAM,last=LAST,min_league=MIN_LEAGUE,min_events=MIN_EVENTS,max_picks=MAX_PICKS))

def build_forecasts(output):
    data=json.loads((output/"htft_data.json").read_text(encoding="utf-8"))
    payload=generate(data)
    (output/"htft_forecast.json").write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":"),allow_nan=False),encoding="utf-8")
    print("Łamaki dnia:",len(payload["picks"]),"of",payload["fixture_count"],"fixtures; qualified",payload["eligible"])
