"""Separate experimental, uncalibrated frequency-based risk journal."""
from datetime import date
import math
from collections import Counter

BANDS=("raised","high","very_high")
TOTALS={
    "football": (1,2,3,4,5,6),
    "nba": (200,210,220,230,240,250,260,270),
    "nhl": (3,4,5,6,7,8,9),
    "volleyball": (4,5),
    "tennis": (3,),
}
UNIT={"football":"goli","nba":"punktów","nhl":"goli","volleyball":"setów","tennis":"setów"}

def events(sport,info):
    if sport=="tennis" and info.get("best_of")!=3:return []
    out=[]
    for line in TOTALS.get(sport,()):
        for direction in ("over","under"):
            if sport=="volleyball" and line==5 and direction=="under":continue
            out.append((f"risk_total_{direction}_{line}",
                        ("Łącznie min. " if direction=="over" else "Łącznie poniżej ")+f"{line} {UNIT[sport]}"))
    if sport=="football":out.append(("risk_no_btts","Nie obie drużyny strzelą"))
    return out

def event(code,sport,p,info):
    if not p:return None
    if sport=="tennis" and (info.get("best_of")!=3 or max(p)!=2 or min(p)>1):return None
    if sport=="volleyball" and (max(p)!=3 or min(p)>2):return None
    if code=="risk_no_btts":return min(p)==0 if sport=="football" else None
    if not code.startswith("risk_total_"):return None
    try:_,_,direction,line=code.split("_");line=int(line)
    except ValueError:return None
    if line not in TOTALS.get(sport,()) or direction not in ("over","under"):return None
    return sum(p)>=line if direction=="over" else sum(p)<line

def band(odds):
    if odds<2:return None
    if odds<3:return "raised"
    if odds<5:return "high"
    return "very_high"

def enrich(p):
    n=p.get("sample",0);h=p.get("hits",0)
    # No unseen events or single-observation estimates, and no fabricated bookmaker quotes.
    if n<15 or h<2 or h>n:return None
    prob=(h+.5)/(n+1)
    odds=1/prob;k=band(odds)
    if k is None:return None
    return {**p,"risk_band":k,"method":"3.9-experimental","model_odds":round(odds,2),
            "model_probability":round(100*prob,1),"bookmaker_odds":None,
            "odds_kind":"historical-frequency-model"}

def select(items):
    result={k:[] for k in BANDS};seen=set()
    pool=[q for p in items if (q:=enrich(p))]
    # Rank by sample support and historical lower bound, then stable keys.
    pool.sort(key=lambda p:(-p["sample"],-p["rank_score"],p["league"],p["home"],p["away"],p["market_code"],p.get("player_key","")))
    for p in pool:
        k=p["risk_band"];match=(p["date"],p["lid"],p["hid"],p["aid"])
        # One distinct match per category; the same event cannot fill multiple slots.
        key=(k,match)
        if key in seen or len(result[k])>=3:continue
        result[k].append(p);seen.add(key)
    return result

def grouped(entries):
    return {k:[p for p in entries if p.get("risk_band")==k] for k in BANDS}

def summary(journal):
    return {k:dict(Counter(p.get("status","pending") for xs in journal.values() for p in xs if p.get("risk_band")==k)) for k in BANDS}
