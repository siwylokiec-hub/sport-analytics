"""Reconciled match history and explicit source freshness for the static UI."""
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import daily_insights as di
import history_stats as h

ROOT = Path(__file__).resolve().parent

def run(root=ROOT, today=None):
    today = today or datetime.now(ZoneInfo("Europe/Warsaw")).date()
    day = today.isoformat()
    raw = h.load(root / "data.json")
    history = h.load(root / "history.json")
    ol = h.load(root / "football_openligadb.json")
    wiki = h.load(root / "football_wiki_results.json")
    extra = h.load(root / "extras.json")
    dart = h.load(root / "dart_openligadb.json")
    index = {}
    report = []
    for sport in di.SPORTS:
        fixtures = (raw.get(sport, []) if sport != "dart" else
                    raw.get("dart", {}).get("upcoming_events", []))
        sources = [("History", history.get("matches", {}).get(sport, [])), ("Current", fixtures)]
        if sport == "football":
            sources.extend([("OpenLigaDB", ol.get("matches", [])), ("La Liga", extra.get("laliga", [])), ("Wikipedia results grid", wiki.get("matches", []))])
        if sport == "dart":
            sources.append(("OpenLigaDB", dart.get("matches", [])))
            sources.append(("Current matches", raw.get("dart", {}).get("matches", [])))
        rows = di.combine(sport, sources)
        groups = defaultdict(list)
        games = []
        for r in rows:
            groups[r["league"]].append(r)
            sc = di.score(r)
            if sc and r["date"] <= day:
                games.append([r["date"], r["league"], di.club_id(sport,r["league"],r["home"]), di.club_id(sport,r["league"],r["away"]), r["home"], r["away"], *sc, r.get("source",""), r.get("date_basis","")])
        index[sport] = sorted(games, reverse=True)
        for league, group in sorted(groups.items()):
            dates = [r["date"] for r in group if di.score(r) and r["date"] <= day]
            report.append({
                "sport": sport, "league": league, "confirmed": len(dates),
                "oldest": min(dates,default=None), "latest": max(dates,default=None),
                "past_without_result": sum(r["date"] < day and not di.score(r) and r.get("status") != "CONFLICT" for r in group),
                "conflicts": sum(r.get("status") == "CONFLICT" for r in group),
                "upcoming": sum(r["date"] >= day and r.get("status") == "NS" for r in group),
            })
    h.save(root / "h2h.json", {"checked_at":day,"columns":["date","league","home_id","away_id","home","away","home_score","away_score","source","date_basis"],"matches":index})
    h.save(root / "data_quality.json", {
        "checked_at":day, "fixture_updated_at":raw.get("updated_at"),
        "leagues":report, "wiki_coverage":wiki.get("coverage",[]),
        "warnings":history.get("warnings",[])+ol.get("warnings",[])+[f"{sport}: {warning}" for sport,state in raw.get("source_status",{}).items() for warning in state.get("warnings",[])],
    })
    print("Confirmed results:", {s:len(r) for s,r in index.items()})

if __name__ == "__main__":
    run()
