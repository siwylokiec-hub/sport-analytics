"""Read-only quality reports and chronological calibration for Sport Analytics 3.7."""
from collections import defaultdict, Counter
from datetime import date, timedelta
import math

WEIGHTS=(0.,.25,.5,.75,1.)
MIN_CALIBRATION=100

def weight(n,losses):
    """Select a blend only from earlier days. Baseline is the safe cold start."""
    return WEIGHTS[min(range(len(WEIGHTS)),key=lambda i:(losses[i],i))] if n>=MIN_CALIBRATION else 0.

def blend(p,baseline,w):
    return w*p+(1-w)*baseline

def calibration_losses(p,baseline,y):
    return [(blend(p,baseline,w)-y)**2 for w in WEIGHTS]

def quality(rows,idx,journal,today,fields):
    """The latest 30 days of exact calendar records; missing is never zero."""
    lo=str(today-timedelta(days=29));hi=str(today)
    data=defaultdict(lambda:{"finished":0,"conflicts":0,"unknown":0,"fields":Counter()})
    for r in rows:
        if not lo<=r["date"]<=hi:continue
        d=data[r["lid"]]
        if r["status"]=="CONFLICT":d["conflicts"]+=1;continue
        if r["status"]=="UNKNOWN" or (r["status"]=="NS" and r["date"]<hi):d["unknown"]+=1;continue
        if r["status"] not in ("FT","AOT","AP") or r["info"].get("partial_goal_only"):continue
        d["finished"]+=1
        for f in fields.get(r["sport"],[]):
            if all(type((r["info"].get("stats_"+s) or {}).get(f)) in (int,float)
                   and math.isfinite(r["info"]["stats_"+s][f])
                   and f not in r["info"].get("stats_"+s+"_conflicts",[]) for s in ("home","away")):
                d["fields"][f]+=1
    leagues=[]
    for lid,league in idx["leagues"].items():
        cover=league.get("coverage",{});d=data[lid]
        def age(v):
            try:return (today-date.fromisoformat(v)).days
            except (TypeError,ValueError):return None
        result_age=age(cover.get("last_result"));detail_age=age(cover.get("last_detail"))
        labels=[]
        if result_age is None:labels.append("Brak wyników")
        elif result_age>7:labels.append("Ostatni wynik starszy niż 7 dni")
        if detail_age is None:labels.append("Brak statystyk")
        elif detail_age>7:labels.append("Ostatnie statystyki starsze niż 7 dni")
        if d["conflicts"]:labels.append("Konflikty wyników (30 dni)")
        if d["unknown"]:labels.append("Niepotwierdzone mecze (30 dni)")
        years=cover.get("year_counts",{})
        gaps=[str(y) for y in range(int(min(years)),int(max(years))+1) if str(y) not in years] if years else []
        leagues.append({"name":league["name"],"sport":league["sport"],"country":league.get("country",""),
             "first_result":cover.get("first_result"),"year_counts":years,"year_gaps":gaps,"result_age":result_age,"detail_age":detail_age,"finished":d["finished"],
             "conflicts":d["conflicts"],"unknown":d["unknown"],"fields":{f:d["fields"][f] for f in fields.get(league["sport"],[])},
             "flags":labels,"upcoming":cover.get("upcoming",0)})
    pending=[p for rs in journal.values() for p in rs if p.get("status")=="pending" and p["date"]<hi]
    return {"from":lo,"to":hi,"leagues":sorted(leagues,key=lambda v:(v["sport"],v["country"],v["name"])),
            "overdue":len(pending),"pending_reasons":[{"reason":k,"count":v} for k,v in Counter(p.get("pending_reason") or "Oczekiwanie na aktualizację" for p in pending).most_common()]}

