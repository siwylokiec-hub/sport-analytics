from __future__ import annotations

import argparse, csv, io, json, re, time
import urllib.request, urllib.error, urllib.robotparser
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo
from lxml import html
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent
PROJECT = "https://github.com/siwylokiec-hub/sport-analytics"
UA = f"SportAnalytics/1.1 ({PROJECT})"

WIKI = "https://en.wikipedia.org"
WIKI_LICENSE = "CC BY-SA 4.0"

FOOT = "https://raw.githubusercontent.com/openfootball/football.json/master"
NBA_DATA = "https://huggingface.co/datasets/cbratkovics/nba-game-logs/resolve/main/game_logs/"
NHL_DATA = "https://huggingface.co/datasets/jjerlee/nhl-analytics/resolve/main/data/games.parquet"

FOOT_LEAGUES = {
    "en.1": "Premier League",
    "en.2": "Championship",
    "de.1": "Bundesliga",
    "es.1": "La Liga",
    "it.1": "Serie A",
    "fr.1": "Ligue 1",
    "nl.1": "Eredivisie",
    "pt.1": "Primeira Liga",
    "en.3": "League One", "en.4": "League Two",
    "de.2": "2. Bundesliga", "es.2": "Segunda División",
    "it.2": "Serie B", "fr.2": "Ligue 2",
    "at.1": "Austrian Bundesliga", "at.2": "Austrian 2. Liga",
    "be.1": "Belgian Pro League", "gr.1": "Greek Super League",
    "sco.1": "Scottish Premiership", "tr.1": "Süper Lig"
}

NBA_TEAMS = {
    "New Jersey Nets": "NJN|New Jersey",
    "Charlotte Bobcats": "CHA Bobcats|Charlotte Bobcats",
    "New Orleans Hornets": "NOH|New Orleans Hornets",
    "Atlanta Hawks": "ATL|Atlanta",
    "Boston Celtics": "BOS|Boston",
    "Brooklyn Nets": "BKN|BRK|Brooklyn",
    "Charlotte Hornets": "CHA|Charlotte",
    "Chicago Bulls": "CHI|Chicago",
    "Cleveland Cavaliers": "CLE|Cleveland",
    "Dallas Mavericks": "DAL|Dallas",
    "Denver Nuggets": "DEN|Denver",
    "Detroit Pistons": "DET|Detroit",
    "Golden State Warriors": "GSW|GS|Golden State",
    "Houston Rockets": "HOU|Houston",
    "Indiana Pacers": "IND|Indiana",
    "Los Angeles Clippers": "LAC|LA Clippers|L.A. Clippers",
    "Los Angeles Lakers": "LAL|LA Lakers|L.A. Lakers",
    "Memphis Grizzlies": "MEM|Memphis",
    "Miami Heat": "MIA|Miami",
    "Milwaukee Bucks": "MIL|Milwaukee",
    "Minnesota Timberwolves": "MIN|Minnesota",
    "New Orleans Pelicans": "NOP|NO|New Orleans",
    "New York Knicks": "NYK|NY|New York",
    "Oklahoma City Thunder": "OKC|Oklahoma City",
    "Orlando Magic": "ORL|Orlando",
    "Philadelphia 76ers": "PHI|Philadelphia",
    "Phoenix Suns": "PHX|PHO|Phoenix",
    "Portland Trail Blazers": "POR|Portland",
    "Sacramento Kings": "SAC|Sacramento",
    "San Antonio Spurs": "SAS|SA|San Antonio",
    "Toronto Raptors": "TOR|Toronto",
    "Utah Jazz": "UTA|Utah",
    "Washington Wizards": "WAS|WSH|Washington"
}

NHL_TEAMS = {
    "Arizona Coyotes": "ARI|Arizona",
    "Phoenix Coyotes": "PHX|Phoenix",
    "Anaheim Ducks": "ANA|Anaheim",
    "Boston Bruins": "BOS|Boston",
    "Buffalo Sabres": "BUF|Buffalo",
    "Calgary Flames": "CGY|Calgary",
    "Carolina Hurricanes": "CAR|Carolina",
    "Chicago Blackhawks": "CHI|Chicago",
    "Colorado Avalanche": "COL|Colorado",
    "Columbus Blue Jackets": "CBJ|Columbus",
    "Dallas Stars": "DAL|Dallas",
    "Detroit Red Wings": "DET|Detroit",
    "Edmonton Oilers": "EDM|Edmonton",
    "Florida Panthers": "FLA|Florida",
    "Los Angeles Kings": "LAK|LA|Los Angeles|L.A. Kings",
    "Minnesota Wild": "MIN|Minnesota",
    "Montreal Canadiens": "MTL|MON|Montreal|Montréal",
    "Nashville Predators": "NSH|Nashville",
    "New Jersey Devils": "NJD|NJ|New Jersey",
    "New York Islanders": "NYI|NY Islanders|N.Y. Islanders|New York Islanders",
    "New York Rangers": "NYR|NY Rangers|N.Y. Rangers|New York Rangers",
    "Ottawa Senators": "OTT|Ottawa",
    "Philadelphia Flyers": "PHI|Philadelphia",
    "Pittsburgh Penguins": "PIT|Pittsburgh",
    "San Jose Sharks": "SJS|SJ|San Jose",
    "Seattle Kraken": "SEA|Seattle",
    "St. Louis Blues": "STL|St. Louis|St Louis",
    "Tampa Bay Lightning": "TBL|TB|Tampa Bay",
    "Toronto Maple Leafs": "TOR|Toronto",
    "Utah Mammoth": "UTA|Utah",
    "Vancouver Canucks": "VAN|Vancouver",
    "Vegas Golden Knights": "VGK|Vegas|Las Vegas",
    "Washington Capitals": "WSH|WAS|Washington",
    "Winnipeg Jets": "WPG|Winnipeg"
}


def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def aliases(teams):
    return {
        norm(alias): name
        for name, short in teams.items()
        for alias in [name, *short.split("|")]
    }


def team_name(s, teams):
    return aliases(teams).get(norm(s))


def iso_day(v):
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    return date.fromisoformat(str(v)[:10])


def season_start(d):
    return d.year if d.month >= 7 else d.year - 1


def season_label(y):
    return f"{y}-{str(y + 1)[-2:]}"


def wiki_url(title):
    return WIKI + "/wiki/" + quote(
        title.replace(" ", "_"), safe="_"
    )


class Downloader:

    def __init__(self):
        self.robots = None
        self.wiki_blocked = False
        self.last_wiki = 0.0
        self.wiki_failures = 0

    def raw(self, url, max_bytes=25_000_000):
        # One bounded retry for transient failures from static-file hosts.
        # Never retry permission/rate-limit failures, or scrape an alternative endpoint.
        from urllib.parse import urlsplit
        host=urlsplit(url).hostname
        static=host in {"raw.githubusercontent.com","codeload.github.com","github.com","huggingface.co"}
        try:return self._raw_once(url,max_bytes)
        except urllib.error.HTTPError as e:
            if not static or e.code not in (502,503,504):raise
        except (urllib.error.URLError,TimeoutError,ConnectionError):
            if not static:raise
        time.sleep(2)
        return self._raw_once(url,max_bytes)

    def _raw_once(self, url, max_bytes=25_000_000):
        if __import__("os").environ.get("SPORT_STATIC_ONLY")=="1" and __import__("urllib.parse",fromlist=["urlsplit"]).urlsplit(url).hostname=="api.openligadb.de":
            raise ValueError("Static-only mode: retained historical OpenLigaDB cache, no API requests")
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": UA,
                "Accept-Encoding": "gzip"
            }
        )

        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = resp.read(max_bytes + 1)

                if len(data) > max_bytes:
                    raise ValueError("File too large")

                if resp.headers.get(
                    "Content-Encoding", ""
                ).lower() == "gzip":
                    import gzip

                    with gzip.GzipFile(
                        fileobj=io.BytesIO(data)
                    ) as gz:
                        data = gz.read(max_bytes + 1)

                    if len(data) > max_bytes:
                        raise ValueError("Expanded file too large")

                return data

        except urllib.error.HTTPError as e:
            if url.startswith(WIKI) and e.code in (403, 429):
                self.wiki_blocked = True
            raise

    def wiki(self, url):

        if self.wiki_blocked:
            raise RuntimeError(
                "Wikimedia denied access; stopping requests"
            )

        if self.robots is None:
            self.robots = urllib.robotparser.RobotFileParser()

            try:
                self.robots.parse(
                    self.raw(
                        WIKI + "/robots.txt", 500_000
                    ).decode("utf-8-sig").splitlines()
                )
            except Exception:
                self.wiki_blocked = True
                raise

        if not self.robots.can_fetch("SportAnalytics", url):
            raise RuntimeError("robots.txt does not allow this URL")

        time.sleep(
            max(0, 1.1 - (time.monotonic() - self.last_wiki))
        )

        try:
            data = self.raw(url, 6_000_000)
            self.wiki_failures = 0
            return data

        except urllib.error.HTTPError:
            raise

        except (urllib.error.URLError, TimeoutError, OSError):
            self.wiki_failures += 1

            if self.wiki_failures >= 3:
                self.wiki_blocked = True

            raise

        finally:
            self.last_wiki = time.monotonic()


def record(
    sport, d, home, away, score, status,
    source, license_, league=None, **extra
):
    if not home or not away or home == away:
        raise ValueError("Invalid teams")

    return {
        "date": iso_day(d).isoformat(),
        "home": home,
        "away": away,
        "score": score,
        "status": status,
        "league": league or sport.upper(),
        "source": source,
        "license": license_,
        **extra
    }


def key(r):
    if (
        r.get("event_id")
        and r.get("league") == "PDC World Championship"
    ):
        return (r["league"], r["event_id"])

    return (
        r.get("league"),
        r["date"],
        norm(r.get("home", r.get("match", ""))),
        norm(r.get("away", ""))
    )


def in_window(d, today):
    return (
        today - timedelta(days=30)
        <= iso_day(d)
        <= today + timedelta(days=13)
    )


def score_pair(v):
    if (
        isinstance(v, (list, tuple))
        and len(v) == 2
        and all(type(x) is int and x >= 0 for x in v)
    ):
        return f"{v[0]}:{v[1]}"

    return ""


# PILKA NOZNA

def football_rows(blob, url, league, today):

    obj = json.loads(blob)
    matches = obj.get("matches")

    if not isinstance(matches, list) or not matches:
        raise ValueError("Missing matches")

    out = []

    for m in matches:

        if not isinstance(m,dict) or not m.get("date") or not in_window(m["date"], today):
            continue

        d = iso_day(m["date"])
        raw = m.get("score")
        score = score_pair(raw.get("ft") if isinstance(raw, dict) else raw)

        status_text=str(m.get("status","")).lower()
        if any(x in status_text for x in ("cancel","postpon","abandon")):continue
        if d>today and score:continue
        if isinstance(raw,dict) and any(raw.get(k) is not None for k in ("et","p","pen","pens")):continue
        if score and any(x in status_text for x in ("live","in progress","playing","halftime")):continue
        status = "FT" if score else (
            "NS" if d >= today else "UNKNOWN"
        )

        out.append(
            record(
                "football",
                d,
                m["team1"],
                m["team2"],
                score,
                status,
                url,
                "Public domain / CC0",
                league=league,
                time=m.get("time", ""),
                half_time=score_pair(raw.get("ht")) if isinstance(raw, dict) else "",
                date_basis="league-local"
            )
        )

    return out


def get_football(dl, today):

    out = []
    errors = []
    ok = 0

    years = {
        season_start(today - timedelta(days=30)),
        season_start(today + timedelta(days=13))
    }

    for y in sorted(years):

        for code, league in FOOT_LEAGUES.items():

            url = f"{FOOT}/{season_label(y)}/{code}.json"

            try:
                rows = football_rows(
                    dl.raw(url), url, league, today
                )
                if not rows:raise ValueError("No matching dates")
                out.extend(rows)
                ok += 1

            except Exception as e:
                try:
                    alt=f"{FOOT}/{season_label(y)}/{code}-full.json"
                    rows=football_rows(dl.raw(alt),alt,league,today)
                    if not rows:raise ValueError("No matching dates")
                    out.extend(rows);ok+=1
                except Exception:
                    errors.append(f"{code}: {str(e)[:150]}")

    # OpenLigaDB supplies 2. Bundesliga when OpenFootball has no current file.
    try:
        import history_stats as hist
        y=season_start(today)
        url=f"{hist.OL_BASE}/bl2/{y}"
        blob=dl.raw(url)
        rows=[r for r in hist.ol_rows(blob,url,"2. Bundesliga",today) if in_window(r["date"],today)]
        for m in json.loads(blob):
            if m.get("leagueShortcut") not in (None,"bl2") or m.get("matchIsFinished") is not False:continue
            d=iso_day(m["matchDateTime"])
            if not today<=d<=today+timedelta(days=13):continue
            rows.append(record("football",d,m["team1"]["teamName"],m["team2"]["teamName"],"","NS",url,"ODbL 1.0",league="2. Bundesliga",kickoff_utc=m.get("matchDateTimeUTC"),date_basis="league-local"))
        # Avoid mixing inconsistent naming from two schedule providers.
        if rows and not any(r["league"]=="2. Bundesliga" for r in out):
            out.extend(rows);ok+=1
    except Exception as e:
        errors.append("OpenLigaDB bl2: "+str(e)[:120])
    return out, ok, errors


# PARSER TABEL HTML

def clean_cell(cell):

    for el in cell.xpath(
        './/style|.//script|'
        './/sup[contains(@class,"reference")]|'
        './/*[contains(concat(" ",normalize-space(@class)," ")," sr-only ")]|'
        './/*[contains(concat(" ",normalize-space(@class)," ")," sortkey ")]'
    ):
        if el.getparent() is not None:
            el.drop_tree()

    return " ".join(cell.text_content().split())


def table_rows(root, required):

    for table in root.xpath("//table"):

        rows = table.xpath("./tr|./tbody/tr|./thead/tr")
        header = None
        collect = []
        carried = {}

        for row in rows:

            cells = row.xpath("./th|./td")

            if not cells:
                continue

            texts = []
            col = 0
            spans = {}

            for cell in cells:

                while col in carried:

                    val, left = carried[col]
                    texts.append(val)

                    if left > 1:
                        spans[col] = (val, left - 1)

                    col += 1

                val = clean_cell(cell)

                try:
                    width = min(
                        int(cell.get("colspan", "1")), 30
                    )
                    height = min(
                        int(cell.get("rowspan", "1")), 100
                    )
                except ValueError:
                    width = height = 1

                for _ in range(max(width, 1)):

                    texts.append(val)

                    if height > 1:
                        spans[col] = (val, height - 1)

                    col += 1

            while col in carried:

                val, left = carried[col]
                texts.append(val)

                if left > 1:
                    spans[col] = (val, left - 1)

                col += 1

            carried = spans
            lower = [norm(x) for x in texts]

            if required.issubset(lower):
                header = lower
                continue

            if header and len(texts) > max(
                header.index(k) for k in required
            ):
                collect.append(
                    (dict(zip(header, texts)), table)
                )

        if header:
            yield from collect


MONTHS = {
    m.lower(): i
    for i, m in enumerate([
        "January", "February", "March", "April",
        "May", "June", "July", "August",
        "September", "October", "November", "December"
    ], 1)
}

MONTHS.update({
    m[:3]: v for m, v in list(MONTHS.items())
})


def english_date(s, y):

    m = re.search(r"([A-Za-z]+)\.?\s+(\d{1,2})", s)

    if not m:
        return None

    month = MONTHS.get(m.group(1).lower())

    if not month:
        return None

    try:
        return date(
            y if month >= 7 else y + 1,
            month,
            int(m.group(2))
        )
    except ValueError:
        return None


# NBA I NHL

def wiki_team_rows(blob, url, sport, club, y, today):

    root = html.fromstring(
        blob,
        parser=html.HTMLParser(encoding="utf-8")
    )

    required = (
        {"date", "team", "score"}
        if sport == "nba"
        else {"date", "visitor", "home", "score"}
    )

    out = []
    recognized = 0

    for row, table in table_rows(root, required):

        d = english_date(row["date"], y)

        if not d:
            continue

        context = " ".join(
            table.xpath(
                "./caption//text()|./tbody/tr[1]/th[1]//text()"
            )
        ).lower()

        if "preseason" in context or "pre-season" in context:
            continue

        recognized += 1

        if not in_window(d, today):
            continue

        txt = row["score"]
        score = ""
        status = "NS" if d >= today else "UNKNOWN"

        if re.search(r"postpon|cancel", txt, re.I):
            status = (
                "POST" if re.search("postpon", txt, re.I)
                else "CANC"
            )

        if sport == "nba":

            away_club = row["team"].lstrip().startswith("@")

            opp = team_name(
                row["team"].lstrip("@ "), NBA_TEAMS
            )

            if not opp:
                continue

            home, away = (
                (opp, club) if away_club else (club, opp)
            )

            m = re.search(
                r"\b([WL])\s*(\d{2,3})\s*[-–—−:]\s*(\d{2,3})",
                txt
            )

            if m:
                a, b = int(m[2]), int(m[3])

                if (
                    (m[1] == "W" and a > b)
                    or (m[1] == "L" and a < b)
                ):
                    score = f"{b}:{a}" if away_club else f"{a}:{b}"
                    status = "FT"

        else:

            home = team_name(row["home"], NHL_TEAMS)
            away = team_name(row["visitor"], NHL_TEAMS)

            if not (home and away):
                continue

            m = re.fullmatch(
                r"\s*(\d{1,2})\s*[-–—−:]\s*(\d{1,2})\s*",
                txt
            )

            if m and m[1] != m[2]:

                score = f"{m[2]}:{m[1]}"

                status = (
                    "AOT" if row.get("ot") == "OT"
                    else ("AP" if row.get("ot") == "SO" else "FT")
                )

        if home and away and home != away:

            out.append(
                record(
                    sport, d, home, away, score,
                    status, url, WIKI_LICENSE,
                    date_basis="league-local"
                )
            )

    if not recognized:
        raise ValueError("Game log structure was not recognized")

    return out


def get_wiki_league(dl, sport, today):

    teams = NBA_TEAMS if sport == "nba" else NHL_TEAMS

    y = season_start(today)
    season = season_label(y).replace("-", "–")

    out = []
    errors = []
    ok = 0

    retired={"New Jersey Nets","Charlotte Bobcats","New Orleans Hornets"} if sport=="nba" else {"Arizona Coyotes","Phoenix Coyotes"}
    for club in teams:

        if y>=2025 and club in retired:continue
        if dl.wiki_blocked:
            errors.append(
                "Wikimedia access blocked; remaining pages skipped"
            )
            break

        title = f"{season} {club} season"
        url = wiki_url(title)

        try:
            out.extend(
                wiki_team_rows(
                    dl.wiki(url), url, sport,
                    club, y, today
                )
            )
            ok += 1

        except Exception as e:
            errors.append(f"{club}: {str(e)[:130]}")

    return out, ok, errors


# PUBLICZNE ZBIORY HISTORYCZNE NBA

def nba_history_rows(blob, url, today):

    tab = pq.read_table(
        io.BytesIO(blob),
        columns=[
            "game_id", "game_date", "player_id",
            "team", "opponent", "home", "minutes", "pts"
        ]
    )

    groups = defaultdict(list)

    for r in tab.to_pylist():
        if in_window(r["game_date"], today):
            groups[r["game_id"]].append(r)

    out = []

    for game, rows in groups.items():

        halves = {True: [], False: []}

        for r in rows:
            halves[r["home"]].append(r)

        h, a = halves[True], halves[False]

        if not h or not a:
            continue

        if len({r["player_id"] for r in rows}) != len(rows):
            continue

        if (
            len({r["team"] for r in h}) != 1
            or len({r["team"] for r in a}) != 1
        ):
            continue

        if (
            {r["opponent"] for r in h} != {a[0]["team"]}
            or {r["opponent"] for r in a} != {h[0]["team"]}
        ):
            continue

        hm = sum(r["minutes"] or 0 for r in h)
        am = sum(r["minutes"] or 0 for r in a)

        if (
            hm < 238
            or am < 238
            or abs(hm - am) > 2
            or abs((hm - 240) - 25 * round((hm - 240) / 25)) > 2
        ):
            continue

        if any(r["pts"] is None for r in rows):
            continue

        hs = sum(r["pts"] for r in h)
        as_ = sum(r["pts"] for r in a)

        home = team_name(h[0]["team"], NBA_TEAMS)
        away = team_name(a[0]["team"], NBA_TEAMS)

        if not home or not away or hs == as_:
            continue

        out.append(
            record(
                "nba", h[0]["game_date"], home, away,
                f"{hs}:{as_}", "FT", url,
                "CC0 packaging; personal/non-commercial use",
                event_id=str(game),
                date_basis="league-local",
                score_method="sum player points; minutes validated"
            )
        )

    return out


# PUBLICZNE ZBIORY HISTORYCZNE NHL

def nhl_history_rows(blob, url, today):

    tab = pq.read_table(
        io.BytesIO(blob),
        columns=[
            "game_id", "game_date", "time_start",
            "home_team", "away_team", "home_score",
            "away_score", "winning_team", "period_ending"
        ]
    )

    out = []

    for r in tab.to_pylist():

        if not in_window(r["game_date"], today):
            continue

        if not r["winning_team"]:
            continue

        h = team_name(r["home_team"], NHL_TEAMS)
        a = team_name(r["away_team"], NHL_TEAMS)

        hs = r["home_score"]
        as_ = r["away_score"]

        if (
            not h
            or not a
            or hs is None
            or as_ is None
            or not float(hs).is_integer()
            or not float(as_).is_integer()
            or hs == as_
        ):
            continue

        if r["winning_team"] != (
            r["home_team"] if hs > as_ else r["away_team"]
        ):
            continue

        status = {
            "OT": "AOT",
            "SO": "AP"
        }.get(r["period_ending"], "FT")

        out.append(
            record(
                "nhl", r["game_date"], h, a,
                f"{int(hs)}:{int(as_)}",
                status, url, "MIT (dataset publisher)",
                event_id=str(r["game_id"]),
                kickoff=r["time_start"],
                date_basis="league-local"
            )
        )

    return out


def get_history(dl, sport, today):

    u = (
        NBA_DATA
        + f"game_logs_{season_label(season_start(today))}.parquet"
        if sport == "nba"
        else NHL_DATA
    )

    parse = (
        nba_history_rows if sport == "nba" else nhl_history_rows
    )

    return parse(dl.raw(u), u, today)


# DART

def dart_rows(blob, url, today):

    root = html.fromstring(
        blob,
        parser=html.HTMLParser(encoding="utf-8")
    )

    out = []
    recognized = 0

    required = {"matchno", "player1", "player2", "score"}
    day_cache = {}

    for row, t in table_rows(root, required):

        if t not in day_cache:

            d = None

            candidates = t.xpath(
                'preceding::*[self::div or self::p or self::h3 '
                'or self::h4 or self::caption or self::th]'
                '[not(descendant::table)]'
            )

            for node in reversed(candidates):

                txt = " ".join(node.text_content().split())

                m = re.fullmatch(
                    r"(?:[A-Za-z]+,\s*)?(\d{1,2}) ([A-Za-z]+) (20\d{2})",
                    txt
                )

                if m and m[2].lower() in MONTHS:

                    try:
                        d = date(
                            int(m[3]),
                            MONTHS[m[2].lower()],
                            int(m[1])
                        )
                        break

                    except ValueError:
                        pass

            day_cache[t] = d

        d = day_cache[t]

        if not d:
            continue

        recognized += 1

        if not in_window(d, today):
            continue

        names = []
        avgs = []

        for p in (row["player1"], row["player2"]):

            m = re.search(r"\s+(\d{2,3}\.\d{1,2})$", p)

            avgs.append(m[1] if m else "")

            name = p[:m.start()].strip() if m else p.strip()

            names.append(name)

        if any(
            not x
            or x.lower() in {
                "tbd", "tba", "winner", "–", "—", "-"
            }
            or re.search(
                r"winner of|winner match|^winner\b", x, re.I
            )
            for x in names
        ):
            continue

        m = re.fullmatch(
            r"\s*(\d+)\s*[-–—−:]\s*(\d+)\s*",
            row["score"]
        )

        score = f"{m[1]}:{m[2]}" if m and m[1] != m[2] else ""

        out.append(
            record(
                "dart", d, *names, score,
                "FT" if score else (
                    "NS" if d >= today else "UNKNOWN"
                ),
                url, WIKI_LICENSE,
                league="PDC World Championship",
                event_id=f"{url}#{row['matchno']}",
                match=" – ".join(names),
                avg_home=avgs[0],
                avg_away=avgs[1],
                date_basis="tournament-local"
            )
        )

    if not recognized:
        raise ValueError("Darts session table not recognized")

    return out


def get_dart(dl, today):

    years = {
        d.year + (d.month >= 11)
        for d in (
            today - timedelta(days=30),
            today + timedelta(days=13)
        )
    }

    out = []
    ok = 0
    errors = []

    for y in sorted(years):

        url = wiki_url(f"{y} PDC World Darts Championship")

        try:
            out.extend(dart_rows(dl.wiki(url), url, today))
            ok += 1

        except Exception as e:
            errors.append(str(e)[:170])

    return out, ok, errors


# LACZENIE DANYCH I OCHRONA POPRZEDNICH WYNIKOW

def merge(old, new, today):

    stored = {
        key(r): r
        for r in old
        if isinstance(r, dict)
        and r.get("source")
        and r.get("date")
        and in_window(r["date"], today)
    }

    current = {}
    conflicts = []

    for r in new:

        k = key(r)
        p = current.get(k)

        if (
            p
            and p.get("score")
            and r.get("score")
            and p["score"] != r["score"]
        ):

            conflicts.append(
                f"{r['date']} {r['home']} vs {r['away']}"
            )

            current[k] = {
                **p,
                "score": "",
                "status": "CONFLICT",
                "conflicting_score_reports": sorted({
                    p["score"], r["score"]
                })
            }

            continue

        if p and p.get("status") == "CONFLICT":
            continue

        if (
            not p
            or r.get("score")
            or (
                not p.get("score")
                and r.get("status") in ("POST", "CANC")
            )
        ):
            current[k] = r

    for k, r in current.items():

        p = stored.get(k)

        if r.get("status") == "CONFLICT":

            stored[k] = (
                r if not (p and p.get("score"))
                else {
                    **p,
                    "status": "CONFLICT",
                    "conflicting_score_reports":
                        r["conflicting_score_reports"]
                }
            )

        elif not (p and p.get("score") and not r.get("score")):
            stored[k] = r

    return sorted(
        stored.values(),
        key=lambda x: (
            x["date"], x.get("home", ""), x.get("away", "")
        )
    ), conflicts


def read_manual(path):

    if not path.exists():
        return None

    with path.open(encoding="utf-8-sig", newline="") as f:

        return [
            r for r in csv.DictReader(f)
            if any(r.values())
        ]


# GLOWNA AKTUALIZACJA

def run(output, manual, today, dl):

    old = (
        json.loads(output.read_text(encoding="utf-8"))
        if output.exists()
        else {}
    )

    if not isinstance(old, dict):
        raise ValueError("Invalid database")

    now = datetime.now(timezone.utc).isoformat(
        timespec="seconds"
    )

    data = dict(old)
    states = {}
    success = 0

    for sport in ("football", "nba", "nhl", "dart"):

        try:

            if sport == "football":

                fresh, ok, errors = get_football(dl, today)

            elif sport == "dart":

                fresh, ok, errors = get_dart(dl, today)

            else:

                fresh, ok, errors = get_wiki_league(
                    dl, sport, today
                )

                try:

                    historical = get_history(dl, sport, today)

                    wiki_keys = {
                        key(r) for r in fresh
                        if r.get("score")
                    }

                    fresh.extend(
                        r for r in historical
                        if key(r) not in wiki_keys
                    )

                    if historical:
                        ok += 1
                    else:
                        errors.append(
                            "Historical source had no recent results"
                        )

                except Exception as e:

                    errors.append(
                        f"Historical dataset: {str(e)[:150]}"
                    )

            previous = (
                old.get(sport, [])
                if sport != "dart"
                else (old.get("dart") or {}).get("matches", [])
            )

            if not ok or not fresh:

                raise RuntimeError(
                    "; ".join(errors)
                    or "No records for the selected window"
                )

            merged, conflicts = merge(previous, fresh, today)

            past_unconfirmed = sum(
                r["date"] < today.isoformat()
                and r["status"] in ("UNKNOWN", "NS")
                for r in merged
            )

            if past_unconfirmed:

                errors.append(
                    f"{past_unconfirmed} past fixtures have no confirmed result"
                )

            if not any(
                r.get("score") and r["status"] != "CONFLICT"
                for r in merged
            ):

                errors.append(
                    "No confirmed results in the 30-day history; fixtures only"
                )

            if sport == "dart":

                dart = dict(old.get("dart") or {})

                dart["matches"] = merged

                dart["upcoming_events"] = [
                    r for r in merged
                    if iso_day(r["date"]) >= today
                    and r["status"] in ("NS", "UNKNOWN", "POST")
                ]

                data["dart"] = dart

            else:

                data[sport] = merged

            success += 1

            states[sport] = {

                "state": "partial" if errors or conflicts else "ok",

                "checked_at": now,

                "last_success": now,

                "rows": len(merged),

                "fresh_rows": len(fresh),

                "latest_result": max(
                    (
                        r["date"] for r in merged
                        if r.get("score")
                        and r["status"] != "CONFLICT"
                    ),
                    default=None
                ),

                "warnings": errors[:40] + [
                    f"Conflicting reports: {c}"
                    for c in conflicts[:20]
                ]
            }

        except Exception as e:

            prior = (
                (old.get("source_status") or {}).get(sport, {})
            )

            states[sport] = {
                "state": "stale",
                "checked_at": now,
                "last_success": prior.get("last_success"),
                "warnings": [str(e)[:1500]]
            }

            print(f"::warning::{sport}: {str(e)[:500]}")

    if not success:

        raise RuntimeError(
            "All sources failed; data.json unchanged"
        )

    dart = dict(data.get("dart") or {})

    m = read_manual(manual)

    if m is not None:
        dart["manual_stats"] = m

    dart.setdefault("manual_stats", [])
    dart.setdefault("upcoming_events", [])

    data["dart"] = dart

    data["updated_at"] = datetime.now(
        timezone.utc
    ).strftime("%Y-%m-%d %H:%M UTC")

    data["source_status"] = states
    data["schema_version"] = 2

    data["date_note"] = (
        "League-local calendar dates; "
        "not always Polish dates. No live-score guarantee."
    )

    output.parent.mkdir(parents=True, exist_ok=True)

    tmp = output.with_suffix(".json.tmp")

    tmp.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
            allow_nan=False
        ) + "\n",
        encoding="utf-8"
    )

    tmp.replace(output)

    for sport, status in states.items():

        print(
            sport,
            status["state"],
            status.get("rows", ""),
            status.get("latest_result", "")
        )

    return data


if __name__ == "__main__":

    p = argparse.ArgumentParser()

    p.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data.json"
    )

    p.add_argument(
        "--manual",
        type=Path,
        default=ROOT / "dart_manual.csv"
    )

    p.add_argument(
        "--today",
        type=date.fromisoformat,
        default=datetime.now(
            ZoneInfo("Europe/Warsaw")
        ).date()
    )

    args = p.parse_args()

    run(
        args.output,
        args.manual,
        args.today,
        Downloader()
    )


