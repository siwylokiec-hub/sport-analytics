import json

from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean
from zoneinfo import ZoneInfo

import daily_insights as di
import history_stats as h


ROOT = Path(__file__).resolve().parent

LIMITS = (5, 10, 15, 20, 50, "all")


def rate(values):

    return round(100 * mean(values), 1) if values else None


def average(values):

    return round(mean(values), 2) if values else None


def profile(games):

    n = len(games)

    if not n:
        return {"games": 0}

    ht = [
        r for r in games
        if r["ht"] is not None
        and r["ht"][0] <= r["a"]
        and r["ht"][1] <= r["b"]
    ]

    leading = [
        r for r in ht
        if r["ht"][0] > r["ht"][1]
    ]

    trailing = [
        r for r in ht
        if r["ht"][0] < r["ht"][1]
    ]

    wins = sum(r["a"] > r["b"] for r in games)

    draws = sum(r["a"] == r["b"] for r in games)

    points = 3 * wins + draws

    return {

        **di.summarize(games, "football"),

        "points": points,

        "points_per_game": round(points / n, 2),

        "goal_difference": sum(
            r["a"] - r["b"]
            for r in games
        ),

        "scored_rate": rate([
            r["a"] > 0
            for r in games
        ]),

        "conceded_rate": rate([
            r["b"] > 0
            for r in games
        ]),

        "team_over_15": rate([
            r["a"] >= 2
            for r in games
        ]),

        "team_over_25": rate([
            r["a"] >= 3
            for r in games
        ]),

        "opponent_over_15": rate([
            r["b"] >= 2
            for r in games
        ]),

        "over_05": rate([
            r["a"] + r["b"] >= 1
            for r in games
        ]),

        "over_45": rate([
            r["a"] + r["b"] >= 5
            for r in games
        ]),

        "under_25": rate([
            r["a"] + r["b"] <= 2
            for r in games
        ]),

        "under_35": rate([
            r["a"] + r["b"] <= 3
            for r in games
        ]),

        "win_to_nil": rate([
            r["a"] > 0 and r["b"] == 0
            for r in games
        ]),

        "ht_n": len(ht),

        "ht_scored_avg": average([
            r["ht"][0]
            for r in ht
        ]),

        "ht_conceded_avg": average([
            r["ht"][1]
            for r in ht
        ]),

        "ht_draw": rate([
            r["ht"][0] == r["ht"][1]
            for r in ht
        ]),

        "ht_losing": rate([
            r["ht"][0] < r["ht"][1]
            for r in ht
        ]),

        "ht_leading": rate([
            r["ht"][0] > r["ht"][1]
            for r in ht
        ]),

        "ht_over_05": rate([
            sum(r["ht"]) >= 1
            for r in ht
        ]),

        "ht_goals_avg": average([
            sum(r["ht"])
            for r in ht
        ]),

        "second_half_scored_avg": average([
            r["a"] - r["ht"][0]
            for r in ht
        ]),

        "second_half_conceded_avg": average([
            r["b"] - r["ht"][1]
            for r in ht
        ]),

        "second_half_over_05": rate([
            r["a"] + r["b"] - sum(r["ht"]) >= 1
            for r in ht
        ]),

        "second_half_over_15": rate([
            r["a"] + r["b"] - sum(r["ht"]) >= 2
            for r in ht
        ]),

        "comeback_n": len(trailing),

        "comeback_win": rate([
            r["a"] > r["b"]
            for r in trailing
        ]),

        "lead_n": len(leading),

        "lead_lost": rate([
            r["a"] <= r["b"]
            for r in leading
        ])
    }


def run(root=ROOT, today=None):

    today = today or datetime.now(
        ZoneInfo("Europe/Warsaw")
    ).date()

    d = h.load(root / "data.json")

    history = h.load(root / "history.json")

    ol = h.load(root / "football_openligadb.json")

    wiki = h.load(root / "football_wiki_results.json")

    extra = h.load(root / "extras.json")

    fixtures = d.get("football", [])

    rows = di.combine(

        "football",

        [

            (
                "History",
                history.get("matches", {}).get("football", [])
            ),

            ("Current", fixtures),

            ("OpenLigaDB", ol.get("matches", [])),
                ("Wikipedia results grid", wiki.get("matches", [])),

            ("La Liga", extra.get("laliga", []))

        ]
    )

    leagues = defaultdict(list)

    names = {}

    for r in rows:

        league = r["league"]

        for name in (r["home"], r["away"]):

            names.setdefault(
                (league, di.norm(name)),
                name
            )

        if (
            r["date"] <= today.isoformat()
            and di.score(r)
        ):

            leagues[league].append(r)

    result = []

    for (league, cid), name in sorted(names.items()):

        g = di.stat_rows(
            leagues[league],
            cid,
            "football"
        )

        variants = {}

        for venue in ("all", "home", "away"):

            filtered = g if venue == "all" else [

                r for r in g

                if r["home"] == (venue == "home")

            ]

            variants[venue] = {

                str(n): profile(
                    filtered if n == "all"
                    else filtered[:n]
                )

                for n in LIMITS

            }

        result.append({

            "league": league,

            "club": name,

            "id": cid,

            "stats": variants,
            "years": {yr: profile([x for x in g if x["date"][:4]==yr]) for yr in sorted({x["date"][:4] for x in g},reverse=True)[:3]},

            "recent": [

                {
                    "date": r["date"],
                    "opponent": r["opponent"],
                    "scored": r["a"],
                    "conceded": r["b"],
                    "home": r["home"],
                    "half_time": r["ht"]
                }

                for r in g[:100]

            ]

        })

    payload = {

        "date": today.isoformat(),

        "clubs": result,

        "sources": [

            "OpenFootball: https://github.com/openfootball/football.json",

            "OpenLigaDB (ODbL 1.0): https://openligadb.de",

            "Wikipedia (CC BY-SA 4.0): https://en.wikipedia.org/wiki/2026%E2%80%9327_La_Liga"

        ],

        "note": (
            "Historical score-based statistics; "
            "no current verified shots, fouls, "
            "corners, cards or xG."
        )

    }

    out = root / "football_profiles.json"

    tmp = out.with_suffix(".tmp")

    tmp.write_text(

        json.dumps(
            payload,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":")
        ) + "\n",

        encoding="utf-8"

    )

    tmp.replace(out)

    print("Football profiles:", len(result))


if __name__ == "__main__":

    run()

