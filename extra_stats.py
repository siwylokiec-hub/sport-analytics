import csv
import io
import json
import math
import re
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from lxml import html
import update_stats as b
import history_stats as h

ROOT = Path(__file__).resolve().parent

TEAMS = {
    "ALA": "Deportivo Alavés",
    "ATH": "Athletic Club",
    "ATM": "Club Atlético de Madrid",
    "BAR": "FC Barcelona",
    "CEL": "RC Celta de Vigo",
    "DEP": "RC Deportivo La Coruña",
    "ELC": "Elche CF",
    "ESP": "RCD Espanyol de Barcelona",
    "GET": "Getafe CF",
    "LEV": "Levante UD",
    "MAL": "Málaga CF",
    "OSA": "CA Osasuna",
    "RAC": "Real Racing Club de Santander",
    "RAY": "Rayo Vallecano de Madrid",
    "BET": "Real Betis Balompié",
    "RMA": "Real Madrid CF",
    "RSO": "Real Sociedad de Fútbol",
    "SEV": "Sevilla FC",
    "VAL": "Valencia CF",
    "VIL": "Villarreal CF"
}

DART_LEAGUES = {
    "PDCWMP": "World Matchplay",
    "PDCUKO": "UK Open",
    "PDCGSOD": "Grand Slam of Darts",
    "PDCPCF": "Players Championship Finals",
    "PDCEDC": "European Championship"
}

MP = "https://moneypuck.com/moneypuck/playerData/seasonSummary"


# LA LIGA

def laliga_rows(
    fixture_blob,
    wiki_blob,
    fixture_url,
    wiki_url,
    today
):

    matches = json.loads(fixture_blob)["matches"]

    root = html.fromstring(
        wiki_blob,
        parser=html.HTMLParser(encoding="utf-8")
    )

    grid = {}

    for table in root.xpath("//table"):

        rows = table.xpath("./tr|./tbody/tr")

        if not rows:
            continue

        heads = rows[0].xpath("./th|./td")

        codes = [
            c.text_content().strip()
            for c in heads[1:]
        ]

        if set(codes) != set(TEAMS) or len(codes) != 20:
            continue

        if len(rows) != 21:
            raise ValueError("Unexpected La Liga table size")

        for code, row in zip(codes, rows[1:]):

            cells = row.xpath("./th|./td")

            if len(cells) != 21:
                raise ValueError("Unexpected La Liga row size")

            if (
                cells[0].xpath(".//a/@href")[:1]
                != heads[
                    codes.index(code) + 1
                ].xpath(".//a/@href")[:1]
            ):

                raise ValueError("La Liga row order changed")

            for away, cell in zip(codes, cells[1:]):

                m = re.fullmatch(
                    r"\s*(\d{1,2})\s*[-–—−:]\s*(\d{1,2})\s*",
                    cell.text_content()
                )

                if m and code != away:

                    grid[
                        (TEAMS[code], TEAMS[away])
                    ] = f"{m[1]}:{m[2]}"

        break

    if not grid:
        raise ValueError("La Liga results grid not recognized")

    pairs = {}

    for m in matches:

        k = (m["team1"], m["team2"])

        if k in pairs:
            raise ValueError("Duplicate fixture pair")

        pairs[k] = m

    out = []

    for k, m in pairs.items():

        d = b.iso_day(m["date"])

        if d > today or d < today - timedelta(days=365):
            continue

        raw = m.get("score")

        ft = b.score_pair(
            raw.get("ft")
            if isinstance(raw, dict)
            else raw
        )

        ht = (
            b.score_pair(raw.get("ht"))
            if isinstance(raw, dict)
            else ""
        )

        w = grid.get(k, "")

        if not (ft or w):
            continue

        conflict = bool(ft and w and ft != w)

        r = b.record(
            "football",
            d,
            *k,
            "" if conflict else ft or w,
            "CONFLICT" if conflict else "FT",
            fixture_url if ft and not conflict else wiki_url,
            "Public domain / CC0"
            if ft and not conflict
            else "CC BY-SA 4.0",
            league="La Liga",
            half_time=ht,
            date_basis="fixture date; not independently confirmed",
            date_source=fixture_url
        )

        if conflict:

            r["conflicting_score_reports"] = [
                ft,
                w
            ]

        if w:

            r["result_source"] = wiki_url

        out.append(r)

    if len(out) < 10:
        raise ValueError("Insufficient exact fixture matches")

    return out


# BEZPIECZNA KONWERSJA LICZB

def number(x):

    try:

        n = float(x)

        return n if math.isfinite(n) else None

    except (TypeError, ValueError):

        return None


# SZCZEGOLOWE STATYSTYKI NHL

def moneypuck_rows(blob, kind, url):

    rows = csv.DictReader(
        io.StringIO(
            blob.decode("utf-8-sig")
        )
    )

    out = []

    for r in rows:

        if r.get("situation") != "all":
            continue

        n = number(r.get("games_played"))

        if not n or n <= 0:
            continue

        v = {
            "player": r["name"],

            "player_id": r["playerId"],

            "team": (
                b.team_name(
                    r["team"],
                    b.NHL_TEAMS
                )
                or r["team"]
            ),

            "position": r["position"],

            "games": int(n),

            "source": url,

            "season": r.get("season"),

            "window": "Sezon"
        }

        fieldmap = {
            "minutes": "icetime",
            "goals": "I_F_goals",
            "points": "I_F_points",
            "shots": "I_F_shotsOnGoal",
            "hits": "I_F_hits",
            "blocks": "shotsBlockedByPlayer",
            "xg": "I_F_xGoals"
        }

        if kind == "goalies":

            fieldmap = {
                "minutes": "icetime",
                "goals_against": "goals",
                "shots_against": "ongoal",
                "xga": "xGoals"
            }

        for k, f in fieldmap.items():

            value = number(r.get(f))

            v[k] = (
                None
                if value is None
                else round(
                    value / n / (
                        60 if k == "minutes" else 1
                    ),
                    2
                )
            )

        if kind == "skaters":

            a = number(
                r.get("I_F_primaryAssists")
            )

            c = number(
                r.get("I_F_secondaryAssists")
            )

            v["assists"] = (
                round((a + c) / n, 2)
                if a is not None and c is not None
                else None
            )

        else:

            shots = number(r.get("ongoal"))
            goals = number(r.get("goals"))

            v["save_pct"] = (
                round(
                    100 * (shots - goals) / shots,
                    2
                )

                if shots
                and goals is not None
                and 0 <= goals <= shots

                else None
            )

        out.append(v)

    if not out:
        raise ValueError("MoneyPuck schema or data missing")

    return out


# DODATKOWE TURNIEJE DARTA

def darts_rows(blob, url, league, today):

    out = []

    for r in h.ol_rows(
        blob,
        url,
        league,
        today
    ):

        r["league"] = league

        r["match"] = (
            r["home"] + " – " + r["away"]
        )

        r["score_unit"] = "legs"

        r.pop("half_time", None)

        out.append(r)

    return out


# GLOWNA AKTUALIZACJA

def run(root=ROOT, today=None, dl=None):

    today = today or datetime.now(
        ZoneInfo("Europe/Warsaw")
    ).date()

    dl = dl or b.Downloader()

    old = h.load(root / "extras.json")

    y = b.season_start(today)

    issues = []

    la = old.get("laliga", [])

    # LA LIGA

    fu = (
        f"{b.FOOT}/"
        f"{b.season_label(y)}/es.1.json"
    )

    wu = b.wiki_url(
        f"{b.season_label(y).replace('-', '–')} La Liga"
    )

    try:

        fresh = laliga_rows(
            dl.raw(fu),
            dl.wiki(wu),
            fu,
            wu,
            today
        )

        la = h.archive_merge(
            la,
            fresh,
            today
        )

    except Exception as e:

        issues.append(
            "La Liga: " + str(e)[:180]
        )

    # STATYSTYKI NHL

    mp = {}

    for kind in ("skaters", "goalies"):

        url = (
            f"{MP}/{y}/regular/{kind}.csv"
        )

        try:

            mp[kind] = moneypuck_rows(
                dl.raw(url),
                kind,
                url
            )

        except Exception as e:

            mp[kind] = old.get(
                "nhl_" + kind,
                []
            )

            issues.append(
                kind + ": " + str(e)[:150]
            )

    # ZAPIS ROZSZERZONYCH STATYSTYK

    h.save(
        root / "extras.json",
        {

            "checked_at": today.isoformat(),

            "laliga": la,

            "nhl_skaters": mp["skaters"],

            "nhl_goalies": mp["goalies"],

            "warnings": issues,

            "moneyPuck_attribution":
                "MoneyPuck.com — non-commercial use; season per-game averages.",

            "date_note":
                "La Liga: dates from OpenFootball fixtures, not independently confirmed."
        }
    )

    # ARCHIWUM DARTA

    od = h.load(
        root / "dart_openligadb.json"
    )

    fresh = []
    warnings = []

    for yr in sorted({

        today.year,

        (today - timedelta(days=365)).year

    }):

        for code, league in DART_LEAGUES.items():

            url = f"{h.OL_BASE}/{code}/{yr}"

            try:

                fresh.extend(
                    darts_rows(
                        dl.raw(url),
                        url,
                        league,
                        today
                    )
                )

            except Exception as e:

                warnings.append(
                    league + ": " + str(e)[:120]
                )

    rows = h.archive_merge(
        od.get("matches", []),
        fresh,
        today
    )

    h.save(
        root / "dart_openligadb.json",
        {

            "checked_at": today.isoformat(),

            "matches": rows,

            "warnings": warnings,

            "license": "ODbL 1.0",

            "attribution":
                "Data: OpenLigaDB https://openligadb.de",

            "license_url":
                "https://opendatacommons.org/licenses/odbl/1-0/"
        }
    )

    print(
        "Extras",
        len(la),
        len(mp["skaters"]),
        len(mp["goalies"]),
        len(rows),
        "warnings",
        issues + warnings
    )


if __name__ == "__main__":
    run()
