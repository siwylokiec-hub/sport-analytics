import json
import io
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import pyarrow.parquet as pq
import update_stats as base

ROOT = Path(__file__).resolve().parent

OL_BASE = "https://api.openligadb.de/getmatchdata"

OL_LEAGUES = {
    "bl1": "Bundesliga",
    "pl": "Premier League",
    "ere": "Eredivisie",
    "ucl": "Champions League"
}

SPORTS = ("football", "nba", "nhl", "dart")


def load(p):
    return (
        json.loads(p.read_text(encoding="utf-8"))
        if p.exists()
        else {}
    )


def save(p, data):
    t = p.with_suffix(p.suffix + ".tmp")

    t.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
            allow_nan=False
        ) + "\n",
        encoding="utf-8"
    )

    t.replace(p)


def valid(r):

    if r.get("status") not in ("FT", "AOT", "AP"):
        return False

    try:
        a, b = map(int, r["score"].split(":"))

        return (
            a >= 0
            and b >= 0
            and bool(r["home"] and r["away"] and r["source"])
        )

    except (ValueError, TypeError, KeyError):
        return False


def archive_key(r):
    return base.key(r)


def archive_merge(old, new, today):

    start = today - timedelta(days=365)
    result = {}

    for r in list(old) + list(new):

        if (
            not isinstance(r, dict)
            or not r.get("source")
            or not r.get("date")
        ):
            continue

        if not start <= base.iso_day(r["date"]) <= today:
            continue

        k = archive_key(r)
        prev = result.get(k)

        if r.get("status") == "CONFLICT":

            if prev:
                result[k] = {
                    **prev,
                    "status": "CONFLICT"
                }
            else:
                result[k] = r

        elif valid(r):

            if prev and prev.get("status") == "CONFLICT":
                continue

            if prev and valid(prev) and prev["score"] != r["score"]:

                result[k] = {
                    **prev,
                    "status": "CONFLICT",
                    "conflicting_score_reports": [
                        prev["score"],
                        r["score"]
                    ]
                }

            else:
                result[k] = r

    return sorted(
        result.values(),
        key=lambda r: (
            r["date"],
            r["league"],
            r["home"],
            r["away"]
        )
    )


# HISTORYCZNE DANE OPENFOOTBALL

def openfootball_rows(blob, url, league, today):

    out = []

    for r in json.loads(blob)["matches"]:

        if not r.get("date"):
            continue

        d = base.iso_day(r["date"])

        if not today - timedelta(days=365) <= d <= today:
            continue

        raw = r.get("score")

        ft = base.score_pair(
            raw.get("ft") if isinstance(raw, dict) else raw
        )

        if not ft:
            continue

        ht = (
            base.score_pair(raw.get("ht"))
            if isinstance(raw, dict)
            else ""
        )

        out.append(
            base.record(
                "football",
                d,
                r["team1"],
                r["team2"],
                ft,
                "FT",
                url,
                "Public domain / CC0",
                league=league,
                half_time=ht
            )
        )

    return out


# NOWE ZRODLO PILKARSKIE OPENLIGADB

def ol_rows(blob, url, league, today):

    out = []

    for m in json.loads(blob):

        if not m.get("matchIsFinished"):
            continue

        d = base.iso_day(m["matchDateTime"])

        if not today - timedelta(days=365) <= d <= today:
            continue

        results = m.get("matchResults") or []

        def pair(kind):

            rr = [
                r for r in results
                if r.get("resultTypeKind") == kind
            ]

            if len(rr) != 1:
                return ""

            return base.score_pair([
                rr[0].get("pointsTeam1"),
                rr[0].get("pointsTeam2")
            ])

        ft = pair("After90Minutes")
        ht = pair("HalfTime")

        if not ft:
            continue

        h = m["team1"]["teamName"]
        a = m["team2"]["teamName"]

        out.append(
            base.record(
                "football",
                d,
                h,
                a,
                ft,
                "FT",
                url,
                "ODbL 1.0",
                league=league,
                half_time=ht,
                event_id=str(m["matchID"])
            )
        )

    return out


# STATYSTYKI DRUZYN

def team_stats(rows):

    groups = defaultdict(list)

    for r in rows:

        if not valid(r):
            continue

        h, a = map(int, r["score"].split(":"))

        groups[(r["league"], r["home"])].append(
            (r["date"], h, a, r.get("avg_home"))
        )

        groups[(r["league"], r["away"])].append(
            (r["date"], a, h, r.get("avg_away"))
        )

    output = []

    for (league, team), games in groups.items():

        games.sort(
            key=lambda x: x[0],
            reverse=True
        )

        for label, g in (
            ("365 dni", games),
            ("Ostatnie 10", games[:10])
        ):

            n = len(g)
            av = []

            for x in g:

                try:
                    if x[3] not in ("", None):
                        av.append(float(x[3]))

                except (ValueError, TypeError):
                    pass

            output.append({

                "league": league,

                "team": team,

                "window": label,

                "games": n,

                "wins": sum(
                    x[1] > x[2] for x in g
                ),

                "draws": sum(
                    x[1] == x[2] for x in g
                ),

                "losses": sum(
                    x[1] < x[2] for x in g
                ),

                "for_avg": round(
                    sum(x[1] for x in g) / n, 2
                ),

                "against_avg": round(
                    sum(x[2] for x in g) / n, 2
                ),

                "total_avg": round(
                    sum(x[1] + x[2] for x in g) / n, 2
                ),

                "dart_avg": (
                    round(sum(av) / len(av), 2)
                    if av else None
                ),

                "dart_avg_n": len(av),

                "latest": g[0][0]
            })

    return sorted(
        output,
        key=lambda r: (
            r["league"],
            r["team"],
            r["window"]
        )
    )


# SZCZEGOLOWE STATYSTYKI ZAWODNIKOW NBA

def nba_players(blob, accepted, today):

    fields = [
        "game_id",
        "game_date",
        "player_id",
        "player_name",
        "team",
        "minutes",
        "pts",
        "reb",
        "ast",
        "stl",
        "blk",
        "fg3m",
        "tov"
    ]

    table = pq.read_table(
        io.BytesIO(blob),
        columns=fields
    )

    groups = defaultdict(list)

    ids = {
        str(r["event_id"])
        for r in accepted
        if valid(r) and r.get("event_id")
    }

    for r in table.to_pylist():

        if (
            str(r["game_id"]) in ids
            and base.iso_day(r["game_date"]) <= today
            and (r["minutes"] or 0) > 0
        ):

            groups[
                (r["player_id"], r["team"])
            ].append(r)

    out = []

    for (_, team), rows in groups.items():

        rows.sort(
            key=lambda r: r["game_date"],
            reverse=True
        )

        for label, g in (
            ("Sezon", rows),
            ("Ostatnie 10", rows[:10])
        ):

            v = {
                "player": g[0]["player_name"],
                "team": (
                    base.team_name(team, base.NBA_TEAMS)
                    or team
                ),
                "window": label,
                "games": len(g)
            }

            for f in fields[5:]:

                nums = [
                    r[f] for r in g
                    if r[f] is not None
                ]

                v[f] = (
                    round(sum(nums) / len(nums), 2)
                    if nums else None
                )

                v[f + "_n"] = len(nums)

            out.append(v)

    return sorted(
        out,
        key=lambda r: (
            r["player"],
            r["team"],
            r["window"]
        )
    )


# GLOWNA AKTUALIZACJA BAZY HISTORYCZNEJ

def run(root=ROOT, today=None, dl=None):

    today = today or datetime.now(
        ZoneInfo("Europe/Warsaw")
    ).date()

    dl = dl or base.Downloader()

    old = load(root / "history.json")
    current = load(root / "data.json")

    past = old.get("matches", {})

    fresh = {
        s: list(
            current.get(s, [])
            if s != "dart"
            else current.get(s, {}).get("matches", [])
        )
        for s in SPORTS
    }

    issues = []

    successful = set(
        old.get("completed_openfootball", [])
    )

    y = base.season_start(today)

    # ARCHIWUM PILKI NOZNEJ

    for yr in (y - 1, y):

        for code, league in base.FOOT_LEAGUES.items():

            url = (
                f"{base.FOOT}/"
                f"{base.season_label(yr)}/{code}.json"
            )

            if yr < y and url in successful:
                continue

            try:

                rows = openfootball_rows(
                    dl.raw(url),
                    url,
                    league,
                    today
                )

                fresh["football"].extend(rows)

                if yr < y and rows:
                    successful.add(url)

            except Exception as e:

                issues.append(
                    f"{code}: {str(e)[:120]}"
                )

    # ARCHIWUM NBA I NHL

    original_window = base.in_window
    players = old.get("nba_players", [])

    try:

        base.in_window = lambda d, t: (
            t - timedelta(days=365)
            <= base.iso_day(d)
            <= t
        )

        for yr in (y - 1, y):

            url = (
                base.NBA_DATA
                + f"game_logs_{base.season_label(yr)}.parquet"
            )

            try:

                blob = dl.raw(url)

                rows = base.nba_history_rows(
                    blob,
                    url,
                    today
                )

                fresh["nba"].extend(rows)

                if yr == y and rows:

                    players = nba_players(
                        blob,
                        rows,
                        today
                    )

            except Exception as e:

                issues.append(
                    f"NBA {yr}: {str(e)[:120]}"
                )

        try:

            fresh["nhl"].extend(
                base.nhl_history_rows(
                    dl.raw(base.NHL_DATA),
                    base.NHL_DATA,
                    today
                )
            )

        except Exception as e:

            issues.append(
                f"NHL: {str(e)[:120]}"
            )

    finally:

        base.in_window = original_window

    merged = {

        s: archive_merge(
            past.get(s, []),
            fresh[s],
            today
        )

        for s in SPORTS
    }

    # OSOBNA BAZA OPENLIGADB

    ol = load(root / "football_openligadb.json")

    ol_new = []
    ol_errors = []

    for code, league in OL_LEAGUES.items():

        url = f"{OL_BASE}/{code}/{y}"

        try:

            rows = ol_rows(
                dl.raw(url),
                url,
                league,
                today
            )

            if not rows:

                raise ValueError(
                    "No finished results"
                )

            ol_new.extend(rows)

        except Exception as e:

            ol_errors.append(
                f"{league}: {str(e)[:120]}"
            )

    ol_merged = archive_merge(
        ol.get("matches", []),
        ol_new,
        today
    )

    save(
        root / "football_openligadb.json",
        {

            "license": "ODbL 1.0",

            "attribution":
                "Data: OpenLigaDB (https://openligadb.de)",

            "license_url":
                "https://opendatacommons.org/licenses/odbl/1-0/",

            "matches": ol_merged,

            "team_stats": team_stats(ol_merged),

            "checked_at": today.isoformat(),

            "warnings": ol_errors
        }
    )

    # ZAPIS GLOWNEJ BAZY HISTORYCZNEJ

    save(
        root / "history.json",
        {

            "checked_at": today.isoformat(),

            "matches": merged,

            "team_stats": {
                s: team_stats(merged[s])
                for s in SPORTS
            },

            "nba_players": players,

            "warnings": issues,

            "completed_openfootball":
                sorted(successful),

            "nba_player_source":
                "https://huggingface.co/datasets/cbratkovics/nba-game-logs",

            "nba_player_use":
                "Personal non-commercial aggregate statistics; source CC0 packaging, underlying NBA rights not relicensed."
        }
    )

    print(
        "Archive:",
        {
            s: sum(valid(r) for r in merged[s])
            for s in SPORTS
        },
        "OpenLigaDB:",
        len(ol_merged),
        "Player rows:",
        len(players)
    )

    print(
        "Warnings:",
        issues + ol_errors
    )


if __name__ == "__main__":
    run()
