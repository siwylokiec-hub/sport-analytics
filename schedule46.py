"""Reconcile independently verified fixture dates, without replacing results.
Manual source file holds a small, dated set of factual schedule corrections.
Unverified round dates remain visible as provisional, not as confirmed kickoffs.
"""
from datetime import date,datetime,timedelta,timezone
from zoneinfo import ZoneInfo
from collections import defaultdict
import json,re
from football_expand import clubkey
from league_catalog import league_for

def pair_key(r):
    return (r.get("league"),clubkey(r.get("home","")),clubkey(r.get("away","")))

def corrections(root,today):
    p=root/"schedule46.json"
    if not p.exists():return {}
    obj=json.loads(p.read_text(encoding="utf-8"))
    checked=date.fromisoformat(obj["checked"])
    if checked>today:return {}
    collected={}
    for group in obj["sources"]:
        league=league_for(group["league"]);zone=ZoneInfo(group["zone"])
        for d,tm,h,a in group["matches"]:
            day=date.fromisoformat(d)
            # Archive the known fixture date for 90 days; never assert live status.
            if not checked-timedelta(days=2)<=day<=checked+timedelta(days=14) or not today-timedelta(days=90)<=day<=today+timedelta(days=14):continue
            local=datetime.fromisoformat(d+"T"+tm).replace(tzinfo=zone)
            r=dict(date=d,home=h,away=a,league=league,score="",status="NS" if day>=today else "UNKNOWN",time=tm,kickoff_utc=local.astimezone(timezone.utc).isoformat().replace("+00:00","Z"),source=group["url"],fixture_precision="verified",fixture_checked=str(checked),date_basis="league-local",attribution="Ręcznie zweryfikowany termin; źródło organizatora rozgrywek")
            k=pair_key(r)
            if k in collected:raise ValueError("Duplicate correction "+str(k))
            collected[k]=r
    return collected

def normalize(r,lookup):
    r=dict(r)
    if r.get("status") not in ("NS","UNKNOWN") or r.get("score"):return r
    fixed=lookup.get(pair_key(r))
    if fixed:
        try:near=abs((date.fromisoformat(r["date"])-date.fromisoformat(fixed["date"])).days)<=3
        except (ValueError,TypeError):near=False
        if near:
            # Preserve established labels, season and identity; replace date & kickoff only.
            return {**r,**{k:v for k,v in fixed.items() if k not in ("home","away","league")}}
    if r.get("status")=="NS" and r.get("fixture_precision")!="verified" and "openfootball" in str(r.get("source","")).lower() and not (r.get("kickoff_utc") or re.fullmatch(r"\d{1,2}:\d{2}",str(r.get("time","")))):
        r["fixture_precision"]="round"
    return r

def apply(rows,lookup,today,add_missing=True):
    out=[];seen={};blocked=set()
    # Do not recreate any fixture if there is a finished or explicitly cancelled/postponed
    # matching event near the verified date, even if the old result disagrees.
    for r in rows:
        k=pair_key(r);fixed=lookup.get(k)
        if fixed and r.get("status") not in ("NS","UNKNOWN"):
            try:
                if abs((date.fromisoformat(r["date"])-date.fromisoformat(fixed["date"])).days)<=3:blocked.add(k)
            except (TypeError,ValueError):pass
    for raw in rows:
        k=pair_key(raw);r=normalize(raw,lookup)
        if k in blocked and r.get("fixture_precision")=="verified" and raw.get("status") in ("NS","UNKNOWN"):continue
        if r.get("fixture_precision")!="verified" or r.get("status") not in ("NS","UNKNOWN"):
            out.append(r);continue
        key=(k,r["date"])
        if key not in seen:seen[key]=r;out.append(r)
    if add_missing:
        for k,r in lookup.items():
            if k not in blocked and (k,r["date"]) not in seen and date.fromisoformat(r["date"])>=today:
                out.append(dict(r))
    return out

def resolve_provisional(rows):
    """Only collapse an uncertain round date when a *unique* timed fixture for
    the same ordered pair and league is within 3 days. Preserve real results,
    cancellations and distinct timed fixtures. Never infer a new date."""
    timed=defaultdict(list)
    for r in rows:
        if r.get("status")=="NS" and (r.get("kickoff_utc") or re.fullmatch(r"\d{1,2}:\d{2}",str(r.get("time","")))):
            timed[pair_key(r)].append(r)
    result=[]
    for r in rows:
        if r.get("status")=="NS" and (r.get("fixture_precision")=="round" or ("openfootball" in str(r.get("source","")).lower() and not (r.get("time") or r.get("kickoff_utc")))):
            candidates={v["date"] for v in timed[pair_key(r)] if abs((date.fromisoformat(v["date"])-date.fromisoformat(r["date"])).days)<=3}
            if len(candidates)==1 and r["date"] not in candidates:continue
        result.append(r)
    return result
