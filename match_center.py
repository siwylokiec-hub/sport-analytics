import json

from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import daily_insights as di
import update_stats as base
import advanced_stats as adv


ROOT = Path(__file__).resolve().parent


def standings(rows, sport, today):

    if sport == "dart":
        return []

    year = base.season_start(today)

    leagues = defaultdict(list)

    for r in rows:

        day = base.iso_day(r["date"])

        if (
            day
            and day <= today
            and base.season_start(day) == year
            and di.score(r)
        ):

            if (
                sport != "football"
                or r["league"] in di.DOMESTIC
            ):

                leagues[r["league"]].append(r)

    out = []

    for league, games in sorted(leagues.items()):

        clubs = {}

        for r in games:

            a, b = di.score(r)

            for name, x, y in [

                (r["home"], a, b),

                (r["away"], b, a)

            ]:

                k = di.club_id(sport, league, name)

                t = clubs.setdefault(k, {

                    "club": name,

                    "games": 0,

                    "wins": 0,

                    "draws": 0,

                    "losses": 0,

                    "for": 0,

                    "against": 0

                })

                t["games"] += 1

                t["wins"] += int(x > y)

                t["draws"] += int(x == y)

                t["losses"] += int(x < y)

                t["for"] += x

                t["against"] += y


        for t in clubs.values():

            t["diff"] = t["for"] - t["against"]

            t["win_pct"] = round(

                100 * t["wins"] / t["games"],

                1

            )

            t["points"] = (

                3 * t["wins"] + t["draws"]

                if sport == "football"

                else None

            )


        ordered = sorted(

            clubs.values(),

            key=lambda x: (

                -(

                    x["points"]

                    if sport == "football"

                    else x["win_pct"]

                ),

                -x["diff"],

                -x["for"],

                x["club"]

            )

        )


        for i, t in enumerate(ordered, 1):

            t["position"] = i


        out.append({

            "sport": sport,

            "league": league,

            "season": f"{year}/{year + 1}",

            "match_count": len(games),

            "rows": ordered

        })

    return out


def elo(rows, sport):

    ratings = defaultdict(lambda: 1500.0)

    days = defaultdict(list)


    for r in rows:

        if di.score(r):

            days[r["date"]].append(r)


    for day in sorted(days):

        delta = defaultdict(float)


        for r in days[day]:

            a, b = di.score(r)

            league = r["league"]


            home = (

                league,

                di.club_id(
                    sport,
                    league,
                    r["home"]
                )

            )


            away = (

                league,

                di.club_id(
                    sport,
                    league,
                    r["away"]
                )

            )


            if home == away:

                continue


            expected = 1 / (

                1 + 10 ** (

                    (ratings[away] - ratings[home]) / 400

                )

            )


            actual = (

                1 if a > b

                else 0 if a < b

                else 0.5

            )


            change = 20 * (actual - expected)

            delta[home] += change

            delta[away] -= change


        for k, v in delta.items():

            ratings[k] += v


    return {

        k: round(v, 1)

        for k, v in ratings.items()

    }


def preview_for(f, rows, sport, today, ratings):

    league = f["league"]

    day = base.iso_day(f["date"])


    if day is None or day < today:

        return None


    home = di.club_id(

        sport,

        league,

        f["home"]

    )


    away = di.club_id(

        sport,

        league,

        f["away"]

    )


    past = [

        r for r in rows

        if r["league"] == league

        and r["date"] < min(

            f["date"],

            today.isoformat()

        )

    ]


    if any(

        di.match_key(sport, r)

        == di.match_key(sport, f)

        for r in rows

    ):

        return None


    def team(id, name):

        g = di.stat_rows(

            past,

            id,

            sport

        )


        recent = g[:10]


        latest = (

            base.iso_day(g[0]["date"])

            if g else None

        )


        return {

            "name": name,

            "last5": di.summarize(

                g[:5],

                sport

            ),

            "last10": di.summarize(

                recent,

                sport

            ),

            "last20": di.summarize(

                g[:20],

                sport

            ),

            "home10": di.summarize(

                [r for r in g if r["home"]][:10],

                sport

            ),

            "away10": di.summarize(

                [r for r in g if not r["home"]][:10],

                sport

            ),

            "elo": (

                ratings.get((league, id))

                if sport != "dart"

                else None

            ),

            "days_since_last_recorded": (

                (day - latest).days

                if latest

                else None

            ),

            "latest": (

                g[0]["date"]

                if g

                else None

            )

        }


    a = team(home, f["home"])

    b = team(away, f["away"])

    h2h = []


    for r in sorted(

        past,

        key=lambda x: x["date"],

        reverse=True

    ):

        ids = {

            di.club_id(

                sport,

                league,

                r["home"]

            ),

            di.club_id(

                sport,

                league,

                r["away"]

            )

        }


        if ids == {home, away} and di.score(r):

            h2h.append({

                k: r.get(k)

                for k in (

                    "date",

                    "home",

                    "away",

                    "score"

                )

            })


    return {

        "sport": sport,

        "league": league,

        "date": f["date"],

        "home": a,

        "away": b,

        "h2h": h2h[:10],

        "source": f.get("source", ""),

        "sample_warning": (

            a["last10"]["games"] < 8

            or b["last10"]["games"] < 8

        )

    }


def run(root=ROOT, today=None):

    today = today or datetime.now(

        ZoneInfo("Europe/Warsaw")

    ).date()


    hist, d, _, _ = adv.matches(root)


    hist = {

        s: [

            r for r in hist[s]

            if r["date"] <= today.isoformat()

        ]

        for s in di.SPORTS

    }


    fixtures = {

        s: (

            d.get(s, [])

            if s != "dart"

            else d.get("dart", {}).get(

                "upcoming_events",

                []

            )

        )

        for s in di.SPORTS

    }


    tables = []

    previews = []

    quality = {}


    for s in di.SPORTS:

        tables.extend(

            standings(

                hist[s],

                s,

                today

            )

        )


        ratings = (

            elo(

                [

                    r for r in hist[s]

                    if r["date"] < today.isoformat()

                ],

                s

            )

            if s != "dart"

            else {}

        )


        seen = set()
        finished_keys = {di.match_key(s,r) for r in hist[s]}


        for f in fixtures[s]:

            if (

                f.get("status") != "NS"

                or not all(

                    f.get(k)

                    for k in (

                        "date",

                        "league",

                        "home",

                        "away"

                    )

                )

            ):

                continue


            if not today.isoformat() <= f["date"]:

                continue


            key = di.match_key(s, f)


            if key in seen or key in finished_keys:

                continue


            seen.add(key)


            p = preview_for(

                f,

                hist[s],

                s,

                today,

                ratings

            )


            if p is not None:

                previews.append(p)


        latest = max(

            (r["date"] for r in hist[s]),

            default=None

        )


        quality[s] = {

            "results": len(hist[s]),

            "latest": latest,

            "fixtures": sum(

                p["sport"] == s

                for p in previews

            ),

            "days_since_latest": (

                (today - base.iso_day(latest)).days

                if latest

                else None

            )

        }


    payload = {

        "date": today.isoformat(),

        "tables": tables,

        "previews": sorted(

            previews,

            key=lambda r: (

                r["date"],

                r["sport"],

                r["league"],

                r["home"]["name"]

            )

        ),

        "quality": quality,

        "notes": [

            (
                "Tabele nieoficjalne, tylko z wyników "
                "dostępnych w bazie. Bez korekt punktowych "
                "i oficjalnych tie-breaków. NBA/NHL "
                "uporządkowane wg odsetka wygranych, "
                "nie oficjalna tabela NHL."
            ),

            (
                "Elo: indeks względnej siły w danej lidze, "
                "start 1500, K=20. Nie jest prognozą "
                "prawdopodobieństwa. Brak uwzględnienia "
                "kontuzji i składów."
            ),

            (
                "Odpoczynek oznacza dni od ostatniego "
                "zapisanego meczu w danej lidze; "
                "może pomijać inne rozgrywki. "
                "Brak godzin i niekompletna historia."
            )

        ]

    }


    path = root / "match_center.json"

    tmp = path.with_suffix(".tmp")


    tmp.write_text(

        json.dumps(

            payload,

            ensure_ascii=False,

            allow_nan=False,

            separators=(",", ":")

        ) + "\n",

        encoding="utf-8"

    )


    tmp.replace(path)


    print(

        "Match center:",

        len(tables),

        "tables,",

        len(previews),

        "previews"

    )


if __name__ == "__main__":

    run()

