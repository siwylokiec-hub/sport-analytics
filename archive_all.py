"""Supplement unified archive with tennis records and unresolved/next fixtures."""
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import history_stats as h
import daily_insights as di
import match_details as md

ROOT=Path(__file__).resolve().parent
TENNIS_METRICS=("aces","double_faults","first_serve_pct","serve_points_won_pct","break_points_saved_pct","minutes","rank","rank_points","serve_points","first_serve_in","first_serve_won","second_serve_won","service_games","break_points_saved","break_points_faced","first_serve_won_pct","second_serve_won_pct")

def tennis_rows(data,today):
    by=defaultdict(list)
    for p in data.get("players",[]):
        for r in p.get("history",[]):
            if r.get("date","9999")>today.isoformat():continue
            if not r.get("name") or not r.get("opponent") or not r.get("score"):continue
            winner,loser=(r.get("id"),r.get("opponent_id")) if r.get("won") else (r.get("opponent_id"),r.get("id"))
            k=(r.get("tour"),r.get("tournament_id"),r.get("date"),r.get("round"),r.get("match_num"),winner,loser,r.get("score"))
            by[k].append(r)
    out=[]
    def stats(r):return {k:v for k in TENNIS_METRICS if (v:=md.number(r.get(k))) is not None}
    for _,rows in by.items():
        w=[r for r in rows if r.get("won") is True]
        l=[r for r in rows if r.get("won") is False]
        if len(w)!=1 or len(l)>1:continue
        r=w[0]
        out.append({"date":r["date"],"date_basis":"tournament start, not exact match date","league":r.get("tour","Tenis"),
                    "home":r["name"],"away":r["opponent"],"score":r["score"],"status":"FT",
                    "tournament":r.get("tournament"),"round":r.get("round"),"surface":r.get("surface"),
                    "best_of":r.get("best_of"),"source":"https://github.com/JeffSackmann/tennis_"+r.get("tour","ATP").lower(),
                    "license":"CC BY-NC-SA 4.0 · Jeff Sackmann","stats_home":stats(r),"stats_away":stats(l[0]) if l else {}})
    return sorted(out,key=lambda r:r["date"],reverse=True)

def fixtures(raw,details,today):
    result={}
    for sport in di.SPORTS:
        finished={di.match_key(sport,r) for r in details.get(sport,[]) if not r.get("archive") and di.score(r)}
        records=raw.get(sport,[]) if sport!="dart" else raw.get("dart",{}).get("matches",[])
        out=[]
        for r in di.combine(sport,[("Current",records)]):
            if di.match_key(sport,r) in finished or di.score(r):continue
            status=r.get("status","UNKNOWN")
            if status=="NS" and r["date"]<today.isoformat():status="UNKNOWN"
            out.append({"date":r["date"],"league":r["league"],"home":r["home"],"away":r["away"],"score":"","status":status,
                        "source":r.get("source",""),"date_basis":r.get("date_basis",""),
                        "stats_home":{},"stats_away":{}})
        result[sport]=out
    return result

def run(root=ROOT,today=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date()
    d=h.load(root/"match_details.json")
    extra=fixtures(h.load(root/"data.json"),d.get("matches",{}),today)
    tennis=h.load(root/"tennis_stats.json")
    extra["tennis"]=tennis_rows(tennis,today)
    payload={"checked_at":today.isoformat(),"matches":extra,"tennis_source":tennis.get("license",{}),
             "tennis_coverage":tennis.get("sources",[])}
    p=root/"archive_extra.json";tmp=p.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":"),allow_nan=False),encoding="utf-8")
    tmp.replace(p)
    print("Unified archive supplemental:",{k:len(v) for k,v in extra.items()})

if __name__=="__main__":run()
