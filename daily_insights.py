import json
import math
import re
import unicodedata

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import history_stats as h
import update_stats as b
from polish_clubs import polish_key

ROOT = Path(__file__).resolve().parent

SPORTS = ("football", "nba", "nhl", "dart")

DOMESTIC = set(b.FOOT_LEAGUES.values())

ALIAS = {
    "tsg hoffenheim": "tsg 1899 hoffenheim",
    "az alkmaar": "az",
    "excelsior rotterdam": "sbv excelsior",
    "twente enschede": "twente 65",
    "nec nijmegen": "nec",
    "psv eindhoven": "psv",
    "cambuur": "cambuur leeuwarden",
    "telstar": "telstar 1963",
    "willem ii": "willem ii tilburg"
}


def norm(name):
    if (p:=polish_key(name)):return p
    s = unicodedata.normalize("NFKD", str(name))
    s = s.encode("ascii", "ignore").decode().lower()

    s = re.sub(
        r"\b(f\s*\.\s*c\s*\.?|a\s*\.\s*f\s*\.\s*c\s*\.?)\b",
        " ",
        s
    )

    words = re.findall(r"[a-z0-9]+", s)

    while words and words[0] in ("fc", "afc", "sc", "cf", "sv"):
        words.pop(0)

    while words and words[-1] in ("fc", "afc", "sc", "cf", "sv"):
        words.pop()

    s = " ".join(words)

    return ALIAS.get(s, s)


def club_id(sport, league, name):
    if sport == "football":
        return norm(name)

    return str(name).strip().casefold()


def score(r):
    if r.get("status") not in ("FT", "AOT", "AP"):
        return None

    m = re.fullmatch(
        r"(\d+):(\d+)",
        str(r.get("score", ""))
    )

    return tuple(map(int, m.groups())) if m else None


def match_key(sport, r):
    league = r["league"]

    home = club_id(sport, league, r["home"])
    away = club_id(sport, league, r["away"])

    if sport == "football" and league in DOMESTIC:
        slot = str(b.season_start(b.iso_day(r["date"])))
    else:
        slot = r["date"]

    return sport, league, slot, home, away


def combine(sport, groups):
    merged = {}

    for source, rows in groups:

        for original in rows:

            if not all(
                original.get(k)
                for k in ("league", "date", "home", "away")
            ):
                continue

            r = {
                **original,
                "data_origin": source
            }

            k = match_key(sport, r)
            p = merged.get(k)

            if p is None:
                merged[k] = r
                continue

            if (
                p.get("status") == "CONFLICT"
                or r.get("status") == "CONFLICT"
            ):
                merged[k] = {
                    **p,
                    "status": "CONFLICT",
                    "score": ""
                }
                continue

            a = score(p)
            c = score(r)

            if a and c and a != c:

                merged[k] = {
                    **p,
                    "status": "CONFLICT",
                    "score": "",
                    "conflicting_score_reports": [
                        p["score"],
                        r["score"]
                    ]
                }

                continue

            if a and c and a == c:
                for field in ("half_time","goal_minutes","supplement_source","supplement_license","attribution"):
                    if r.get(field) and not p.get(field):
                        p[field]=r[field]
                    elif p.get(field) and not r.get(field):
                        r[field]=p[field]

            if c and (
                not a
                or source in ("OpenLigaDB", "La Liga")
            ):

                merged[k] = {
                    **r,
                    "half_time": (
                        r.get("half_time")
                        or p.get("half_time", "")
                    )
                }

    return list(merged.values())


def stat_rows(rows, team, sport):

    out = []

    for r in rows:

        sc = score(r)

        if not sc:
            continue

        league = r["league"]

        at = club_id(
            sport,
            league,
            r["home"]
        ) == team

        if (
            not at
            and club_id(
                sport,
                league,
                r["away"]
            ) != team
        ):
            continue

        a, c = sc if at else sc[::-1]

        ht = re.fullmatch(
            r"(\d+):(\d+)",
            str(r.get("half_time", ""))
        )

        pair = tuple(map(int, ht.groups())) if ht else None

        if pair and not at:
            pair = pair[::-1]

        darts = r.get(
            "avg_home" if at else "avg_away"
        )

        try:
            d = float(darts)
            d = d if math.isfinite(d) else None

        except (ValueError, TypeError):
            d = None

        out.append({
            "date": r["date"],
            "a": a,
            "b": c,
            "home": at,
            "ht": pair,
            "dart_avg": d,
            "source": r.get("source", ""),
            "opponent": r["away"] if at else r["home"]
        })

    return sorted(
        out,
        key=lambda r: r["date"],
        reverse=True
    )


def summarize(g, sport):

    n = len(g)

    if not n:
        return {"games": 0}

    def rate(count, den=n):
        return round(100 * count / den, 1) if den else None

    def avg(vals):
        return round(sum(vals) / len(vals), 2) if vals else None

    W = sum(r["a"] > r["b"] for r in g)
    D = sum(r["a"] == r["b"] for r in g)

    z = {
        "games": n,
        "wins": W,
        "draws": D,
        "losses": n - W - D,
        "win_rate": rate(W),
        "scored_total": sum(r["a"] for r in g),
        "conceded_total": sum(r["b"] for r in g),
        "scored_avg": avg([r["a"] for r in g]),
        "conceded_avg": avg([r["b"] for r in g]),
        "total_avg": avg([r["a"] + r["b"] for r in g]),
        "latest": g[0]["date"],
        "form": [
            "W" if r["a"] > r["b"]
            else "R" if r["a"] == r["b"]
            else "P"
            for r in g[:10]
        ]
    }

    if sport == "football":

        z.update({
            "over_15": rate(
                sum(r["a"] + r["b"] >= 2 for r in g)
            ),
            "over_25": rate(
                sum(r["a"] + r["b"] >= 3 for r in g)
            ),
            "over_35": rate(
                sum(r["a"] + r["b"] >= 4 for r in g)
            ),
            "btts": rate(
                sum(r["a"] > 0 and r["b"] > 0 for r in g)
            ),
            "clean_sheet": rate(
                sum(r["b"] == 0 for r in g)
            ),
            "failed_to_score": rate(
                sum(r["a"] == 0 for r in g)
            )
        })

        ht = [
            r["ht"]
            for r in g
            if r["ht"] is not None
        ]

        z.update({
            "ht_n": len(ht),
            "ht_leading": rate(
                sum(x > y for x, y in ht),
                len(ht)
            ),
            "ht_over_05": rate(
                sum(x + y >= 1 for x, y in ht),
                len(ht)
            ),
            "ht_goals_avg": avg(
                [x + y for x, y in ht]
            )
        })

    if sport == "nba":

        z.update({
            f"over_{line}": rate(
                sum(r["a"] + r["b"] > line for r in g)
            )
            for line in (219.5, 229.5, 239.5)
        })

    if sport == "nhl":

        z.update({
            "over_45": rate(
                sum(r["a"] + r["b"] >= 5 for r in g)
            ),
            "over_55": rate(
                sum(r["a"] + r["b"] >= 6 for r in g)
            ),
            "over_65": rate(
                sum(r["a"] + r["b"] >= 7 for r in g)
            ),
            "shutout": rate(
                sum(r["b"] == 0 for r in g)
            )
        })

    if sport == "dart":

        av = [
            r["dart_avg"]
            for r in g
            if r["dart_avg"] is not None
        ]

        z["dart_avg"] = avg(av)
        z["dart_avg_n"] = len(av)

    return z


def directory(hist, fixtures, today):

    result = []

    for sport in SPORTS:

        buckets = defaultdict(list)
        names = {}
        scheduled = set()

        for r in hist[sport] + fixtures[sport]:

            if not all(
                r.get(k)
                for k in ("league", "home", "away")
            ):
                continue

            league = r["league"]

            for name in (r["home"], r["away"]):

                k = (
                    league,
                    club_id(sport, league, name)
                )

                names.setdefault(k, name)

            if score(r):
                buckets[league].append(r)

        for r in fixtures[sport]:

            if (
                r.get("status") == "NS"
                and r["date"] >= today.isoformat()
            ):

                for name in (r["home"], r["away"]):

                    scheduled.add((
                        r["league"],
                        club_id(
                            sport,
                            r["league"],
                            name
                        )
                    ))

        for (league, cid), name in sorted(names.items()):

            g = stat_rows(
                buckets[league],
                cid,
                sport
            )

            variants = {}

            for venue in ("all", "home", "away"):

                filtered = g if venue == "all" else [
                    x for x in g
                    if x["home"] == (venue == "home")
                ]

                variants[venue] = {
                    str(n): summarize(
                        filtered if n == "all"
                        else filtered[:n],
                        sport
                    )
                    for n in (5, 10, 20, "all")
                }

            result.append({
                "sport": sport,
                "league": league,
                "club": name,
                "id": cid,
                "upcoming": (league, cid) in scheduled,
                "stats": variants,
                "recent": [
                    {
                        "date": r["date"],
                        "opponent": r["opponent"],
                        "score": f'{r["a"]}:{r["b"]}',
                        "venue": "Dom" if r["home"] else "Wyjazd"
                    }
                    for r in g[:10]
                ]
            })

    return sorted(
        result,
        key=lambda r: (
            r["sport"],
            r["league"],
            r["club"].casefold()
        )
    )


MARKETS = {

    "football": [
        ("f_o15", "Powyżej 1,5 gola"),
        ("f_o25", "Powyżej 2,5 gola"),
        ("f_btts", "Obie drużyny strzelą"),
        ("f_u35", "Poniżej 3,5 gola")
    ],

    "nba": [
        ("b_o219", "Powyżej 219,5 pkt"),
        ("b_u239", "Poniżej 239,5 pkt"),
        ("b_o229", "Powyżej 229,5 pkt")
    ],

    "nhl": [
        ("n_o45", "Powyżej 4,5 gola"),
        ("n_o55", "Powyżej 5,5 gola"),
        ("n_u65", "Poniżej 6,5 gola")
    ]
}


def event(code, a, b):

    t = a + b

    return {
        "f_o15": t >= 2,
        "f_o25": t >= 3,
        "f_btts": a > 0 and b > 0,
        "f_u35": t <= 3,
        "b_o219": t >= 220,
        "b_u239": t <= 239,
        "b_o229": t >= 230,
        "n_o45": t >= 5,
        "n_o55": t >= 6,
        "n_u65": t <= 6
    }.get(code)


def wilson(k, n):

    if not n:
        return 0

    p = k / n
    z = 1.96

    return (
        p
        + z * z / (2 * n)
        - z * math.sqrt(
            p * (1 - p) / n
            + z * z / (4 * n * n)
        )
    ) / (1 + z * z / n)


def rank_day(hist, fixtures, today):

    candidates = []

    d = today.isoformat()

    cut = (
        today - timedelta(days=90)
    ).isoformat()

    recent_cut = (
        today - timedelta(days=45)
    ).isoformat()

    for sport, markets in MARKETS.items():

        seen = set()

        for f in fixtures[sport]:

            if (
                f.get("status") != "NS"
                or f.get("date") != d
            ):
                continue

            k = match_key(sport, f)

            if k in seen:
                continue

            seen.add(k)

            league = f["league"]

            home = club_id(sport, league, f["home"])
            away = club_id(sport, league, f["away"])

            if any(
                match_key(sport, r) == k
                and (
                    score(r)
                    or r.get("status") == "CONFLICT"
                )
                for r in hist[sport]
            ):
                continue

            rows = [
                r for r in hist[sport]
                if r["league"] == league
                and score(r)
                and cut <= r["date"] < d
            ]

            def sample(team):

                return sorted(
                    [
                        r for r in rows
                        if team in (
                            club_id(sport, league, r["home"]),
                            club_id(sport, league, r["away"])
                        )
                    ],
                    key=lambda r: r["date"],
                    reverse=True
                )[:20]

            ga = sample(home)
            gb = sample(away)

            if (
                len(ga) < 8
                or len(gb) < 8
                or ga[0]["date"] < recent_cut
                or gb[0]["date"] < recent_cut
            ):
                continue

            unique = {
                match_key(sport, r): r
                for r in ga + gb
            }

            g = list(unique.values())
            n = len(g)

            options = []

            for code, label in markets:

                hits = sum(
                    bool(event(code, *score(r)))
                    for r in g
                )

                lower = wilson(hits, n)

                if hits / n < 0.65 or lower < 0.50:
                    continue

                options.append({
                    "sport": sport,
                    "league": league,
                    "date": d,
                    "home": f["home"],
                    "away": f["away"],
                    "market_code": code,
                    "market": label,
                    "hits": hits,
                    "sample": n,
                    "home_n": len(ga),
                    "away_n": len(gb),
                    "rate": round(100 * hits / n, 1),
                    "rank_score": round(100 * lower, 1),
                    "source": f.get("source", ""),
                    "status": "pending"
                })

            if options:

                candidates.append(
                    max(
                        options,
                        key=lambda x: (
                            x["rank_score"],
                            x["rate"],
                            x["sample"]
                        )
                    )
                )

    return sorted(
        candidates,
        key=lambda x: (
            -x["rank_score"],
            -x["rate"],
            -x["sample"],
            x["home"]
        )
    )[:10]


# Team-specific historical reference lines, not bookmaker lines.
TEAM_MARKETS = {
    "football": [(1, "Gole drużyny: minimum 1"), (2, "Gole drużyny: minimum 2"),
                 (3, "Gole drużyny: minimum 3")],
    "nba": [(100, "Punkty drużyny: minimum 100"), (110, "Punkty drużyny: minimum 110"),
            (120, "Punkty drużyny: minimum 120")],
    "nhl": [(2, "Gole drużyny: minimum 2"), (3, "Gole drużyny: minimum 3"),
            (4, "Gole drużyny: minimum 4")],
}

def team_rank(hist, fixtures, target, as_of):
    """No future results, stale history, or repeated fixture/team in the ranking."""
    cutoff = (as_of - timedelta(days=90)).isoformat()
    recent = (as_of - timedelta(days=45)).isoformat()
    cap = min(target, as_of).isoformat()
    out = []
    for sport, markets in TEAM_MARKETS.items():
        past = {}
        finished = set()
        blocked = set()
        for r in hist.get(sport, []):
            k = match_key(sport, r)
            if r.get("status") == "CONFLICT":
                blocked.add(k)
            if score(r):
                finished.add(k)
                if cutoff <= r["date"] < cap:
                    past[k] = r
        for k in blocked:
            past.pop(k, None)
        groups = defaultdict(list)
        for r in past.values():
            a, b = score(r)
            for name, val in ((r["home"], a), (r["away"], b)):
                groups[(r["league"], club_id(sport,r["league"],name))].append((r["date"],val))
        seen = set()
        for f in fixtures.get(sport, []):
            if f.get("status") != "NS" or f.get("date") != target.isoformat():
                continue
            k = match_key(sport,f)
            if k in seen or k in finished or k in blocked:
                continue
            seen.add(k)
            for side in ("home","away"):
                name = f[side]
                sample = sorted(groups.get((f["league"],club_id(sport,f["league"],name)),[]), reverse=True)[:20]
                if len(sample)<15 or sample[0][0]<recent:
                    continue
                options=[]
                for threshold,label in markets:
                    n=len(sample);hits=sum(v>=threshold for _,v in sample)
                    lower=wilson(hits,n)
                    if hits/n<0.65 or lower<0.50:
                        continue
                    options.append({"sport":sport,"league":f["league"],"date":target.isoformat(),
                        "home":f["home"],"away":f["away"],"team":name,"side":side,
                        "market":name+" — "+label,"market_code":"team_min_"+str(threshold),
                        "sample":n,"hits":hits,"rate":round(100*hits/n,1),"rank_score":round(100*lower,1),
                        "average":round(sum(v for _,v in sample)/n,2),"source":f.get("source",""),
                        "status":"pending","scope":"team"})
                if options:
                    out.append(max(options,key=lambda r:(r["rank_score"],r["rate"],r["market_code"])))
    return sorted(out,key=lambda r:(-r["rank_score"],-r["rate"],r["team"]))

def upcoming_rankings(hist,fixtures,today):
    """Compatibility key for the old UI: only today's ranking is prepared."""
    return {today.isoformat(): {
        "match":rank_day(hist,fixtures,today),
        "team":team_rank(hist,fixtures,today,today)
    }}


def evaluate(snapshots, hist, today):

    for date, items in snapshots.items():

        if date >= today.isoformat():
            continue

        for p in items:

            if p.get("status") in ("hit", "miss"):
                continue

            k = match_key(p["sport"], p)

            for r in hist[p["sport"]]:

                if (
                    match_key(p["sport"], r) == k
                    and r["date"] == date
                    and score(r)
                ):

                    p["status"] = (
                        "hit"
                        if event(p["market_code"], *score(r))
                        else "miss"
                    )

                    p["result"] = r["score"]

                    break


def run(root=ROOT, today=None):

    today = today or datetime.now(
        ZoneInfo("Europe/Warsaw")
    ).date()

    d = h.load(root / "data.json")

    history = h.load(root / "history.json")

    ol = h.load(root / "football_openligadb.json")

    wiki = h.load(root / "football_wiki_results.json")

    extra = h.load(root / "extras.json")

    dart = h.load(root / "dart_openligadb.json")

    raw = history.get("matches", {})

    fixtures = {
        s: list(
            d.get(s, [])
            if s != "dart"
            else d.get(s, {}).get("upcoming_events", [])
        )
        for s in SPORTS
    }

    hist = {
        s: combine(
            s,
            [
                ("History", raw.get(s, [])),
                ("Current", fixtures[s])
            ]
        )
        for s in SPORTS
    }

    hist["football"] = combine(
        "football",
        [
            ("OpenFootball", hist["football"]),
            ("OpenLigaDB", ol.get("matches", [])),
                ("Wikipedia results grid", wiki.get("matches", [])),
            ("La Liga", extra.get("laliga", []))
        ]
    )

    hist["dart"] = combine(
        "dart",
        [
            ("Wikipedia", hist["dart"]),
            ("OpenLigaDB", dart.get("matches", []))
        ]
    )

    hist = {
        s: [
            r for r in hist[s]
            if r["date"] <= today.isoformat()
            and (
                score(r)
                or r.get("status") == "CONFLICT"
            )
        ]
        for s in SPORTS
    }

    p = root / "insights.json"

    old = h.load(p)

    snapshots = old.get("pick_history", {})

    today_key = today.isoformat()

    start = (
        today - timedelta(days=366)
    ).isoformat()

    snapshots = {
        k: v
        for k, v in snapshots.items()
        if start <= k <= today_key
    }

    picks = rank_day(hist, fixtures, today)

    if picks and not snapshots.get(today_key):
        snapshots[today_key] = picks

    evaluate(snapshots, hist, today)

    payload = {

        "date": today_key,

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "fixture_updated_at": d.get("updated_at"),

        "catalog": directory(
            hist,
            fixtures,
            today
        ),

        "today_picks": snapshots.get(today_key, []),

        "pick_history": snapshots,
        "research36_journal": old.get("research36_journal", {}),
        "risk39_journal": old.get("risk39_journal", {}),
        "journal45_rejected":old.get("journal45_rejected",{}),
        "risk45_rejected":old.get("risk45_rejected",{}),
        "risk46_excluded":old.get("risk46_excluded",{}),
        "upcoming_rankings": upcoming_rankings(hist,fixtures,today),

        "method": (
            "Frequency in up to 20 recent matches per team "
            "(90 days); deduplicated; Wilson lower bound "
            "ranks events; minimum 8 matches per team; "
            "not a calibrated probability or odds. "
            "Fixed reference totals; final scores include "
            "extra time where reported. "
            "No qualifying events are fabricated."
        ),

        "sources": [
            "OpenFootball (public domain)",
            "OpenLigaDB (ODbL 1.0; https://openligadb.de)",
            "Wikipedia (CC BY-SA 4.0)",
            "NBA Game Logs (personal noncommercial)",
            "NHL Analytics (publisher MIT)"
        ],

        "notes": [
            "Sources are reconciled conservatively by league "
            "and team name. Conflicting scores are excluded.",

            "Dates are league-local; start times are not "
            "verified; picks are a daily snapshot, not live.",

            "No validated dart total format or sufficient "
            "player statistics for ranking; no darts picks.",

            "No Bookmaker odds or expected value."
        ]
    }

    temp = p.with_suffix(".tmp")

    temp.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False
        ) + "\n",
        encoding="utf-8"
    )

    temp.replace(p)

    print(
        "League directory",
        len(h.load(p)["catalog"]),
        "daily picks",
        len(snapshots.get(today_key, []))
    )


if __name__ == "__main__":
    run()



