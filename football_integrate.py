"""Feed validated recent results & fixtures into legacy views without duplicating worldwide archive."""
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
from collections import defaultdict
from football_deep import caches
from football_expand import clubkey
from triangle_sources import merge_stats
from htft_data import pair,valid_ht
import history_stats as h
import update_stats as b
ROOT=Path(__file__).resolve().parent
def k(r):return (r["league"],r["date"],clubkey(r["home"]),clubkey(r["away"]))
def merge(existing,incoming):
    old=defaultdict(list);new=defaultdict(list);names=defaultdict(set)
    for r in existing:
        if all(r.get(x) for x in ("league","date","home","away")):
            old[k(r)].append(r)
            for x in ("home","away"):names[(r["league"],clubkey(r[x]))].add(r[x])
    for r in incoming:new[k(r)].append(r)
    added=0
    for ix,rr in new.items():
        scores={r["score"] for r in rr if r.get("status")=="FT"}
        if len(scores)>1:continue
        original=old.get(ix,[])
        confirmed=[r for r in original if r.get("status")=="FT"]
        if any(r.get("status")=="CONFLICT" for r in original) or (confirmed and scores and any(r["score"] not in scores for r in confirmed)):continue
        if original:
            if len(original)!=1:continue
            base=original[0]
            if base.get("status")=="FT" and scores:
                same=[r for r in rr if r.get("score")==base["score"]]
                if not same:continue
                both=[base,*same];ht={r.get("half_time") for r in both if r.get("half_time")}
                if len(ht)==1:base["half_time"]=next(iter(ht))
                for f in ("stats_home","stats_away"):
                    v=merge_stats(both,f)
                    if v:base[f]=v
                for f in ("scorer_list","goal_events","goals_complete","referee","round","venue","city","attendance","attribution","kickoff_utc","detail_license"):
                    vals=[x[f] for x in both if x.get(f)]
                    if vals and all(v==vals[0] for v in vals):base[f]=vals[0]
                    elif vals:base.pop(f,None)
                detailed=next((r for r in same if r.get("stats_home") or r.get("stats_away")),None)
                if detailed:
                    base["detail_source"]=detailed.get("detail_source") or detailed.get("source")
                    if detailed.get("detail_license"):base["detail_license"]=detailed["detail_license"]
                    if detailed.get("attribution"):base["attribution"]=detailed["attribution"]
            elif base.get("status")=="NS" and not scores:
                # The TXT mirror may include a time omitted by the JSON file.
                timed=[r for r in rr if r.get("status")=="NS" and (r.get("kickoff_utc") or r.get("time"))]
                stamps={(r.get("kickoff_utc") or "",r.get("time") or "") for r in timed}
                if len(stamps)==1 and not (base.get("kickoff_utc") or base.get("time")):
                    for f in ("time","kickoff_utc","source","license","fixture_precision","fixture_checked","attribution"):
                        if timed[0].get(f):base[f]=timed[0][f]
                    if base.get("fixture_precision")=="round":base.pop("fixture_precision",None)
            elif base.get("status") in ("NS","UNKNOWN") and scores:
                r=next(r for r in rr if r.get("status")=="FT");base.update({x:v for x,v in r.items() if x not in ("home","away")})
            continue
        r=dict(next((r for r in rr if r.get("status")=="FT"),rr[0]))
        if scores:
            same=[x for x in rr if x.get("score")==r["score"]]
            ht={x.get("half_time") for x in same if x.get("half_time")}
            r["half_time"]=next(iter(ht)) if len(ht)==1 else ""
            for f in ("stats_home","stats_away"):
                r[f]=merge_stats(same,f)
            for f in ("scorer_list","goal_events","goals_complete","referee","round","venue","city","attendance","attribution","kickoff_utc","detail_license"):
                vals=[x[f] for x in same if x.get(f)]
                if vals and all(v==vals[0] for v in vals):r[f]=vals[0]
                elif vals:r.pop(f,None)
            detailed=next((x for x in same if x.get("stats_home") or x.get("stats_away")),None)
            if detailed:
                r["detail_source"]=detailed.get("detail_source") or detailed.get("source")
                if detailed.get("detail_license"):r["detail_license"]=detailed["detail_license"]
                if detailed.get("attribution"):r["attribution"]=detailed["attribution"]
        for side in ("home","away"):
            labels=names.get((r["league"],clubkey(r[side])),set())
            if len(labels)==1:r[side]=next(iter(labels))
        existing.append(r);added+=1
    return added
def run(root=ROOT,today=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date()
    hp=root/"history.json";dp=root/"data.json";hist=h.load(hp);data=h.load(dp)
    records=[];recent=[];fixtures=[]
    for name,p in caches(root):
        if not name.startswith(("openfootball","south","pddl-stats","poland-","world40","eleven45-")):continue
        for r in p.get("rows",[]):
            d=b.iso_day(r["date"])
            if not today-timedelta(days=365*3)<=d<=today:continue
            ft=pair(r["score"]);ht=pair(r.get("half_time"))
            if not ft:continue
            x=b.record("football",d,r["home"],r["away"],r["score"],"FT",r["source"],r.get("license") or ("ODC PDDL 1.0; Football-Data.co.uk" if name.startswith("pddl") else "CC0"),league=r["league"],half_time=r.get("half_time") if valid_ht(ht,ft) else "",stats_home=r.get("stats_home") or {},stats_away=r.get("stats_away") or {},detail_source=r.get("detail_source") or r["source"],date_basis="league-local")
            for f in ("scorer_list","goal_events","goals_complete","referee","round","venue","city","attendance","attribution","kickoff_utc","detail_license"):
                if r.get(f):x[f]=r[f]
            records.append(x)
            if d>=today-timedelta(days=90):recent.append(dict(x))
        # Never publish outdated fixtures from a stale cache.
        if p.get("checked")!=str(today):continue
        for r in p.get("fixtures",[]):
            if today<=b.iso_day(r["date"])<today+timedelta(days=14):
                fixtures.append(b.record("football",r["date"],r["home"],r["away"],"","NS",r["source"],r.get("license") or "CC0",league=r["league"],round=r.get("round",""),time=r.get("time",""),date_basis="league-local",kickoff_utc=r.get("kickoff_utc",""),attribution=r.get("attribution","")))
    old=hist.setdefault("matches",{}).setdefault("football",[])
    added=merge(old,records);hist["matches"]["football"]=sorted(old,key=lambda r:r["date"])
    hist.setdefault("team_stats",{})["football"]=h.team_stats(old)
    current=data.setdefault("football",[]);n=merge(current,recent+fixtures);data["football"]=sorted(current,key=lambda r:r["date"])
    from schedule46 import corrections,apply,resolve_provisional
    current=resolve_provisional(apply(current,corrections(root,today),today))
    data["football"]=sorted(current,key=lambda r:r["date"])
    state=data.setdefault("source_status",{}).setdefault("football",{})
    state["rows"]=len(current)
    state["latest_result"]=max((r["date"] for r in current if r.get("status")=="FT" and pair(r.get("score"))),default=None)
    state["latest_result_combined_history"]=max((r["date"] for r in old if r.get("status")=="FT" and pair(r.get("score"))),default=None)
    h.save(hp,hist);h.save(dp,data);print("Deep football integrated",added,"history",n,"current",len(fixtures),"available fixtures")
if __name__=="__main__":run()

