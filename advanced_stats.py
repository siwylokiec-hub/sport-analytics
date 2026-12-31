import json
import math

from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean
from zoneinfo import ZoneInfo

import daily_insights as di
import history_stats as h
import football_profiles as fp


ROOT = Path(__file__).resolve().parent


def numeric(value):

    try:

        n = float(
            str(value)
            .strip()
            .rstrip("%")
            .replace(",", ".")
        )

        return n if math.isfinite(n) and n >= 0 else None

    except (ValueError, TypeError):

        return None


def average(values):

    values = [
        v for v in values
        if v is not None
    ]

    return {
        "value": round(mean(values), 2) if values else None,
        "n": len(values)
    }


def matches(root):

    d = h.load(root / "data.json")

    hi = h.load(root / "history.json")

    ex = h.load(root / "extras.json")

    ol = h.load(root / "football_openligadb.json")

    wiki = h.load(root / "football_wiki_results.json")

    dart = h.load(root / "dart_openligadb.json")

    groups = {}

    for sport in di.SPORTS:

        current = (
            d.get(sport, [])
            if sport != "dart"
            else d.get("dart", {}).get("matches", [])
        )

        sources = [

            (
                "History",
                hi.get("matches", {}).get(sport, [])
            ),

            ("Current", current)

        ]

        if sport == "football":

            sources += [

                ("OpenLigaDB", ol.get("matches", [])),
                ("Wikipedia results grid", wiki.get("matches", [])),

                ("La Liga", ex.get("laliga", []))

            ]

        if sport == "dart":

            sources += [

                ("OpenLigaDB", dart.get("matches", []))

            ]

        groups[sport] = [

            r for r in di.combine(sport, sources)

            if di.score(r)

        ]

    return groups, d, hi, ex


def team_profiles(rows, sport):

    by_league = defaultdict(list)

    names = {}

    for r in rows:

        league = r["league"]

        by_league[league].append(r)

        for name in (r["home"], r["away"]):

            names.setdefault(

                (
                    league,
                    di.club_id(sport, league, name)
                ),

                name

            )

    out = []

    for (league, cid), name in sorted(names.items()):

        g = di.stat_rows(
            by_league[league],
            cid,
            sport
        )

        variants = {}

        for venue in ("all", "home", "away"):

            sub = g if venue == "all" else [

                x for x in g

                if x["home"] == (venue == "home")

            ]

            variants[venue] = {

                str(n): di.summarize(

                    sub if n == "all" else sub[:n],

                    sport

                )

                for n in (5, 10, 15, 20, 50, "all")

            }

        out.append({

            "club": name,

            "id": cid,

            "league": league,

            "stats": variants,
            "years": {f"{yr}/{str(yr+1)[-2:]}": di.summarize([x for x in g if int(x["date"][:4])-(int(x["date"][5:7])<7)==yr],sport) for yr in sorted({int(x["date"][:4])-(int(x["date"][5:7])<7) for x in g},reverse=True)[:3]},
            "year_basis":"seasons",

            "recent": [

                {
                    "date": r["date"],
                    "opponent": r["opponent"],
                    "scored": r["a"],
                    "conceded": r["b"],
                    "home": r["home"]
                }

                for r in g[:100]

            ]

        })

    return out


def manual_dart(rows, today):

    groups = defaultdict(list)

    seen = set()

    for r in rows:

        if (
            not r.get("player")
            or not r.get("date")
            or r["date"] > today.isoformat()
        ):

            continue

        ident = (

            r["player"].casefold(),

            r["date"],

            str(r.get("opponent", "")).casefold()

        )

        if ident in seen:

            continue

        seen.add(ident)

        groups[r["player"]].append(r)

    out = []

    for name, items in sorted(groups.items()):

        metrics = {}

        for key in (

            "avg_3_darts",

            "checkout_pct",

            "max_180s"

        ):

            vals = [

                numeric(r.get(key))

                for r in items

            ]

            if key == "checkout_pct":

                vals = [

                    n if n is not None and n <= 100
                    else None

                    for n in vals

                ]

            metrics[key] = average(vals)

        out.append({

            "player": name,

            "matches": len(items),

            "stats": metrics,

            "source": (
                "dart_manual.csv — wpisy użytkownika, "
                "niezweryfikowane niezależnie"
            )

        })

    return out


def backtest(hist, today, days=30):

    days = max(1, min(90, days))

    daily = []

    all_picks = []

    for offset in range(days, 0, -1):

        day = today - timedelta(days=offset)

        key = day.isoformat()

        train = {

            s: [

                r for r in hist[s]

                if r["date"] < key

            ]

            for s in di.SPORTS

        }

        results = {

            s: [

                r for r in hist[s]

                if r["date"] == key

            ]

            for s in di.SPORTS

        }

        fixtures = {

            s: [

                {
                    **r,
                    "status": "NS",
                    "score": ""
                }

                for r in results[s]

            ]

            for s in di.SPORTS

        }

        picks = di.rank_day(
            train,
            fixtures,
            day
        )

        di.evaluate(
            {key: picks},
            results,
            today
        )

        daily.append({

            "date": key,

            "hits": sum(
                p.get("status") == "hit"
                for p in picks
            ),

            "misses": sum(
                p.get("status") == "miss"
                for p in picks
            ),

            "qualified": len(picks)

        })

        all_picks.extend(picks)

    hit = sum(

        p.get("status") == "hit"

        for p in all_picks

    )

    miss = sum(

        p.get("status") == "miss"

        for p in all_picks

    )

    by_sport = {}

    for sport in di.MARKETS:

        items = [

            p for p in all_picks

            if p["sport"] == sport

        ]

        a = sum(

            p.get("status") == "hit"

            for p in items

        )

        b = sum(

            p.get("status") == "miss"

            for p in items

        )

        by_sport[sport] = {

            "hit": a,

            "miss": b,

            "rate": (
                round(100 * a / (a + b), 1)
                if a + b else None
            )

        }

    return {

        "days": days,

        "hit": hit,

        "miss": miss,

        "rate": (
            round(100 * hit / (hit + miss), 1)
            if hit + miss else None
        ),

        "daily": daily,

        "by_sport": by_sport,

        "note": (
            "Symulacja retrospektywna. Używa znanych "
            "zakończonych spotkań jako terminarza, "
            "tylko wcześniejszych wyników do oceny. "
            "Nie odtwarza dostępności danych ani kursów "
            "w dniu meczu; brak kalibracji i niezależnej próby. "
            "Nie jest historią faktycznych prognoz."
        )

    }


def run(root=ROOT, today=None):

    today = today or datetime.now(

        ZoneInfo("Europe/Warsaw")

    ).date()

    fp.run(root, today)

    hist, d, hi, ex = matches(root)

    hist = {

        s: [

            r for r in rows

            if r["date"] <= today.isoformat()

        ]

        for s, rows in hist.items()

    }

    payload = {

        "date": today.isoformat(),

        "football": h.load(

            root / "football_profiles.json"

        ).get("clubs", []),

        "teams": {

            s: team_profiles(hist[s], s)

            for s in ("nba", "nhl", "dart")

        },

        "players": {

            "nba": hi.get("nba_players", []),

            "nhl_skaters": ex.get("nhl_skaters", []),

            "nhl_goalies": ex.get("nhl_goalies", [])

        },

        "dart_manual": manual_dart(

            d.get("dart", {}).get("manual_stats", []),

            today

        ),

        "backtest": backtest(hist, today),

        "sources": {

            "football": (
                "OpenFootball CC0; OpenLigaDB ODbL 1.0; "
                "Wikipedia CC BY-SA 4.0"
            ),

            "nba": (
                "NBA Game Logs, personal/noncommercial; "
                "history.json"
            ),

            "nhl": (
                "MoneyPuck, existing player season summary; "
                "extras.json; NHL Analytics historical scores"
            ),

            "dart": (
                "Wikipedia CC BY-SA 4.0; OpenLigaDB ODbL 1.0; "
                "manual entries shown separately"
            )

        },

        "limits": (

            "Brak aktualnych zweryfikowanych fauli, "
            "rożnych, strzałów i xG piłkarskich. "
            "W darcie nie mieszamy różnych turniejów ani "
            "ręcznych danych z potwierdzonymi wynikami. "
            "Dane zawodników NHL obejmują sezon, "
            "NBA dostępne okno z bazy."

        )

    }

    out = root / "advanced_stats.json"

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

    print(

        "Profiles",

        len(payload["football"]),

        {
            s: len(v)
            for s, v in payload["teams"].items()
        },

        "backtest",

        payload["backtest"]["hit"],

        payload["backtest"]["miss"]

    )


if __name__ == "__main__":

    run()

