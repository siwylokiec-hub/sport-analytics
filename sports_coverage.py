"""Actual coverage audit per season and source, based on reconciled matches."""
from collections import defaultdict
from datetime import date
from history_stats import load
from update_stats import season_start,iso_day
from triangle_sources import save
from pathlib import Path
def build(root,output,today):
    details=load(root/"match_details.json").get("matches",{})
    summary={}
    for sport in ("nba","nhl"):
        groups=defaultdict(lambda:{"matches":0,"boxes":0,"player_games":0,"first":None,"last":None,"sources":{}})
        valid=set()
        for r in details.get(sport,[]):
            if r.get("status") not in ("FT","AOT","AP") or not r.get("date") or not r.get("score"):continue
            k=(r["date"],r["league"],r["home"],r["away"],r["score"])
            if k in valid:continue
            valid.add(k);year=str(season_start(iso_day(r["date"])));g=groups[year]
            g["matches"]+=1;g["boxes"]+=bool(r.get("stats_home") and r.get("stats_away"))
            g["first"]=min(g["first"] or r["date"],r["date"]);g["last"]=max(g["last"] or r["date"],r["date"])
            src=r.get("source","unknown");g["sources"][src]=g["sources"].get(src,0)+1
        import json
        for p in (root/"player_logs").glob(sport+"-*.json"):
            for k,rr in load(p).get("games",{}).items():
                try:
                    ix=tuple(json.loads(k))
                    if ix not in valid:continue
                    year=str(season_start(iso_day(ix[0])));groups[year]["player_games"]+=1
                except (ValueError,TypeError):continue
        summary[sport]={"seasons":dict(sorted(groups.items())),"total":sum(g["matches"] for g in groups.values()),"boxes":sum(g["boxes"] for g in groups.values()),"player_games":sum(g["player_games"] for g in groups.values()),"last":max((g["last"] for g in groups.values() if g["last"]),default=None)}
    save(output/"sports_coverage.json",{"checked":str(today),"sports":summary})
