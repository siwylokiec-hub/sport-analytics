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
    "bl2": "2. Bundesliga",
    "pl": "Premier League",
    "ere": "Eredivisie",
    "ucl": "Champions League"
}

SPORTS = ("football", "nba", "nhl", "dart")
HISTORY_DAYS = 7 * 366
HISTORY_SEASONS = 7
NHL_HISTORY_DAYS = 17 * 366
NBA_HISTORY_DAYS = 17 * 366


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
            indent=None if p.name == "history.json" else 2,
            separators=(",", ":") if p.name == "history.json" else None,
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

    start = today - timedelta(days=HISTORY_DAYS)
    result = {}

    for r in list(old) + list(new):

        if (
            not isinstance(r, dict)
            or not r.get("source")
            or not r.get("date")
        ):
            continue

        sport_start=today-timedelta(days=NBA_HISTORY_DAYS if r.get("league")=="NBA" else NHL_HISTORY_DAYS if r.get("league")=="NHL" else HISTORY_DAYS)
        if not sport_start <= base.iso_day(r["date"]) <= today:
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

        if not today - timedelta(days=HISTORY_DAYS) <= d <= today:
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

        if not today - timedelta(days=HISTORY_DAYS) <= d <= today:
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

        # OpenLigaDB goal events and venue data are optional. Never infer absent events.
        final=tuple(map(int,ft.split(":")))
        goals={}
        for g in m.get("goals") or []:
            pair_score=(g.get("scoreTeam1"),g.get("scoreTeam2"))
            if not all(type(v) is int and 0<=v<=lim for v,lim in zip(pair_score,final)) or sum(pair_score)==0:
                continue
            if g.get("isOvertime") is True:continue
            item={"score":f"{pair_score[0]}:{pair_score[1]}"}
            name=g.get("goalGetterName")
            if isinstance(name,str) and name.strip():item["scorer"]=name.strip()
            minute=g.get("matchMinute")
            if type(minute) is int and 0<minute<=130:item["minute"]=minute
            for src,dst in (("isPenalty","penalty"),("isOwnGoal","own_goal")):
                if isinstance(g.get(src),bool):item[dst]=g[src]
            goals[pair_score]=item
        ordered=sorted(goals,key=sum)
        # Only claim full goal chronology when every score progresses by one.
        complete=len(ordered)==sum(final) and all(
            (pair[0]-prev[0],pair[1]-prev[1]) in ((1,0),(0,1))
            for prev,pair in zip([(0,0)]+ordered,ordered)
        ) and (not ordered or ordered[-1]==final)
        location=m.get("location") or {}
        group=m.get("group") or {}
        meta={"goal_events":[goals[k] for k in ordered],"goals_complete":complete}
        for k,v in (("venue",location.get("locationStadium")),("city",location.get("locationCity")),("round",group.get("groupName")),("kickoff_utc",m.get("matchDateTimeUTC"))):
            if isinstance(v,str) and v.strip():meta[k]=v.strip()
        viewers=m.get("numberOfViewers")
        if type(viewers) is int and viewers>0:meta["attendance"]=viewers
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
                event_id=str(m["matchID"]),
                **meta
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
            ("Całe archiwum", games),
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
        "tov",
        "fgm", "fga", "fg3a", "ftm", "fta", "oreb", "dreb", "pf", "plus_minus"
    ]

    table = pq.ParquetFile(io.BytesIO(blob)).read(
        columns=fields, use_threads=False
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
            ("Ostatnie 5", rows[:5]),
            ("Ostatnie 10", rows[:10]),
            ("Ostatnie 15", rows[:15]),
            ("Ostatnie 20", rows[:20])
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

            for label, made, att in (("fg_pct","fgm","fga"),("fg3_pct","fg3m","fg3a"),("ft_pct","ftm","fta")):
                paired=[(r[made],r[att]) for r in g if r[made] is not None and r[att] is not None and 0<=r[made]<=r[att]]
                attempts=sum(x[1] for x in paired)
                v[label]=round(100*sum(x[0] for x in paired)/attempts,2) if attempts else None
                v[label+"_n"]=len(paired)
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

    successful = set()
    checked = dict(old.get("archive_checked_v2", {}))
    if not old.get("ol_metadata_v1"):
        checked={u:v for u,v in checked.items() if not u.startswith(OL_BASE)}

    def recently_checked(url, yr):
        stamp = checked.get(url)
        return yr < y and stamp and stamp >= (today - timedelta(days=14)).isoformat()

    y = base.season_start(today)

    # ARCHIWUM PILKI NOZNEJ

    for yr in range(y - HISTORY_SEASONS, y + 1):

        for code, league in base.FOOT_LEAGUES.items():

            url = (
                f"{base.FOOT}/"
                f"{base.season_label(yr)}/{code}.json"
            )

            if recently_checked(url, yr):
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
                    checked[url] = today.isoformat()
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
            t - timedelta(days=HISTORY_DAYS)
            <= base.iso_day(d)
            <= t
        )

        for yr in range(y - HISTORY_SEASONS, y + 1):

            url = (
                base.NBA_DATA
                + f"game_logs_{base.season_label(yr)}.parquet"
            )

            if recently_checked(url, yr):
                continue

            try:

                blob = dl.raw(url)

                rows = base.nba_history_rows(
                    blob,
                    url,
                    today
                )

                fresh["nba"].extend(rows)
                if not rows:
                    issues.append(f"NBA {yr}: no games passed validation")

                if yr < y and rows:
                    checked[url] = today.isoformat()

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

        base.in_window = lambda d,t: t-timedelta(days=NHL_HISTORY_DAYS)<=base.iso_day(d)<=t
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

        # Previous championships use the same validated session-table parser.
        # Older editions may have a different layout; never guess scores.
        dart_year = today.year + (today.month >= 11)
        for yr in range(dart_year - HISTORY_SEASONS, dart_year + 1):
            url = base.wiki_url(f"{yr} PDC World Darts Championship")
            if yr < dart_year and checked.get(url, "") >= (today - timedelta(days=14)).isoformat():
                continue
            try:
                rows = [r for r in base.dart_rows(dl.wiki(url), url, today) if valid(r)]
                if not rows:
                    raise ValueError("No compatible finished matches")
                fresh["dart"].extend(rows)
                if yr < dart_year:
                    checked[url] = today.isoformat()
            except Exception as e:
                issues.append(f"Dart {yr}: {str(e)[:120]}")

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

    for yr in range(y - HISTORY_SEASONS, y + 1):
      for code, league in OL_LEAGUES.items():

        url = f"{OL_BASE}/{code}/{yr}"
        if recently_checked(url, yr):
            continue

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
            if yr < y:
                checked[url] = today.isoformat()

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
            "archive_checked_v2": checked,
            "ol_metadata_v1": True,
            "history_days": HISTORY_DAYS,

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


