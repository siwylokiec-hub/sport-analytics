"""Supplement confirmed league scores from Wikimedia results grids.
Dates are taken from OpenFootball fixtures, not independently verified.
"""
import json
import re
import unicodedata
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote
from zoneinfo import ZoneInfo
from lxml import html

import update_stats as b
import history_stats as h

ROOT = Path(__file__).resolve().parent
PAGES = {
    "en.1": "Premier League",
    "en.2": "EFL Championship",
    "de.1": "Bundesliga",
    "es.1": "La Liga",
    "it.1": "Serie A",
    "fr.1": "Ligue 1",
    "nl.1": "Eredivisie",
    "pt.1": "Primeira Liga",
    "en.3": "EFL League One", "en.4": "EFL League Two",
    "de.2": "2. Bundesliga", "es.2": "Segunda División",
    "it.2": "Serie B", "fr.2": "Ligue 2",
    "at.1": "Austrian Football Bundesliga", "at.2": "Austrian Football Second League",
    "be.1": "Belgian Pro League", "gr.1": "Super League Greece",
    "sco.1": "Scottish Premiership", "tr.1": "Süper Lig",
}

# Explicit aliases only. Never guess a club by similarity.
ALIASES = {
    "Brighton & Hove Albion FC": ["Brighton", "Brighton and Hove Albion"],
    "Wolverhampton Wanderers FC": ["Wolves"],
    "Queens Park Rangers FC": ["QPR"],
    "West Bromwich Albion FC": ["West Brom", "West Bromwich Albion"],
    "1. FC Köln": ["Köln", "Cologne", "FC Köln"],
    "1. FC Union Berlin": ["Union Berlin"],
    "1. FSV Mainz 05": ["Mainz 05", "Mainz"],
    "Bayer 04 Leverkusen": ["Bayer Leverkusen", "Leverkusen"],
    "Borussia Mönchengladbach": ["Mönchengladbach", "Borussia M'gladbach"],
    "FC Bayern München": ["Bayern Munich", "Bayern München", "Bayern"],
    "FC Schalke 04": ["Schalke 04", "Schalke"],
    "Hamburger SV": ["Hamburg", "Hamburger"],
    "SC Paderborn 07": ["Paderborn", "SC Paderborn"],
    "SV 07 Elversberg": ["SV Elversberg", "Elversberg"],
    "TSG 1899 Hoffenheim": ["Hoffenheim", "TSG Hoffenheim"],
    "VfB Stuttgart": ["Stuttgart"],
    "Club Atlético de Madrid": ["Atlético Madrid", "Atletico Madrid", "Atlético de Madrid"],
    "Deportivo Alavés": ["Alavés", "Alaves"],
    "RC Celta de Vigo": ["Celta Vigo", "Celta"],
    "RC Deportivo La Coruña": ["Deportivo La Coruña", "Deportivo de La Coruña", "Deportivo"],
    "RCD Espanyol de Barcelona": ["Espanyol", "RCD Espanyol"],
    "Rayo Vallecano de Madrid": ["Rayo Vallecano"],
    "Real Betis Balompié": ["Real Betis", "Betis"],
    "Real Racing Club de Santander": ["Racing Santander", "Racing de Santander"],
    "Real Sociedad de Fútbol": ["Real Sociedad"],
    "Atalanta BC": ["Atalanta"],
    "Bologna FC 1909": ["Bologna"],
    "Cagliari Calcio": ["Cagliari"],
    "Como 1907": ["Como"],
    "FC Internazionale Milano": ["Inter Milan", "Inter", "Internazionale"],
    "Frosinone Calcio": ["Frosinone"],
    "Genoa CFC": ["Genoa"],
    "Parma Calcio 1913": ["Parma"],
    "US Sassuolo Calcio": ["Sassuolo"],
    "Udinese Calcio": ["Udinese"],
    "AS Monaco FC": ["Monaco"],
    "Angers SCO": ["Angers"],
    "ES Troyes AC": ["Troyes", "ESTAC Troyes"],
    "Lille OSC": ["Lille"],
    "Olympique Lyonnais": ["Lyon"],
    "Olympique de Marseille": ["Marseille"],
    "Paris Saint-Germain FC": ["Paris Saint-Germain", "PSG"],
    "RC Strasbourg Alsace": ["Strasbourg", "RC Strasbourg"],
    "Racing Club de Lens": ["Lens", "RC Lens"],
    "Stade Brestois 29": ["Brest", "Stade Brestois"],
    "Stade Rennais FC 1901": ["Rennes", "Stade Rennais"],
    "FC Twente '65": ["Twente", "FC Twente"],
    "Feyenoord Rotterdam": ["Feyenoord"],
    "SC Cambuur-Leeuwarden": ["Cambuur", "SC Cambuur"],
    "SBV Excelsior": ["Excelsior", "Excelsior Rotterdam"],
    "PSV": ["PSV Eindhoven"],
    "NEC": ["NEC Nijmegen", "N.E.C."],
    "Telstar 1963": ["Telstar", "SC Telstar"],
    "Willem II Tilburg": ["Willem II"],
    "Académico de Viseu FC": ["Académico de Viseu"],
    "CF Estrela da Amadora": ["Estrela da Amadora", "Estrela Amadora"],
    "GD Estoril Praia": ["Estoril"],
    "Gil Vicente FC": ["Gil Vicente"],
    "Sport Lisboa e Benfica": ["Benfica", "SL Benfica"],
    "Sporting Clube de Braga": ["Braga", "SC Braga"],
    "Sporting Clube de Portugal": ["Sporting CP", "Sporting Lisbon"],
    "Vitória Guimarães": ["Vitória de Guimarães", "Vitória SC"],
}

CLUB_WORDS = {
    "fc", "afc", "sc", "cf", "ac", "as", "ss", "us",
    "rc", "rcd", "ca", "cd", "aj", "bc", "cfc", "sv",
}

def norm(value):
    s = unicodedata.normalize("NFKD", str(value))
    s = s.encode("ascii", "ignore").decode().lower()
    words = re.findall(r"[a-z0-9]+", s.replace(".", ""))
    while words and words[0] in CLUB_WORDS:
        words.pop(0)
    while words and words[-1] in CLUB_WORDS:
        words.pop()
    return " ".join(words)

def lookup_for(teams):
    choices = defaultdict(set)
    for team in teams:
        for name in [team] + ALIASES.get(team, []):
            key = norm(name)
            if key:
                choices[key].add(team)
    return choices

def labels(cell):
    names = [cell.text_content().strip()]
    names.extend(cell.xpath(".//@title"))
    for href in cell.xpath(".//a/@href"):
        if href.startswith("/wiki/") or href.startswith("./"):
            name = unquote(href.split("/")[-1].split("#")[0])
            names.append(name.replace("_", " "))
    return names

def resolve(cell, choices):
    found = set()
    for name in labels(cell):
        found.update(choices.get(norm(name), set()))
    return next(iter(found)) if len(found) == 1 else None

def cells(row):
    return row.xpath("./th|./td")

def parse_grid(blob, teams):
    root = html.fromstring(blob, parser=html.HTMLParser(encoding="utf-8"))
    choices = lookup_for(teams)
    n = len(teams)
    candidates = []
    for table in root.xpath("//table"):
        rows = table.xpath("./thead/tr|./tbody/tr|./tr")
        if len(rows) != n + 1:
            continue
        matrix = [cells(r) for r in rows]
        if any(len(r) != n + 1 for r in matrix):
            continue
        if any(c.get("rowspan", "1") != "1" or c.get("colspan", "1") != "1"
               for row in matrix for c in row):
            continue
        header = norm(matrix[0][0].text_content())
        if "home" not in header or "away" not in header:
            continue
        homes = [resolve(row[0], choices) for row in matrix[1:]]
        aways = [resolve(c, choices) for c in matrix[0][1:]]
        matched_h = [x for x in homes if x]
        matched_a = [x for x in aways if x]
        if len(set(matched_h)) != len(matched_h) or len(set(matched_a)) != len(matched_a):
            continue
        if min(len(matched_h), len(matched_a)) * 5 < n * 4:
            continue
        out = {}
        invalid = False
        for home, row in zip(homes, matrix[1:]):
            if not home:
                continue
            for away, c in zip(aways, row[1:]):
                if not away:
                    continue
                m = re.fullmatch(r"\s*(\d{1,2})\s*[-–—−:]\s*(\d{1,2})\s*", c.text_content())
                if not m:
                    continue
                if home == away:
                    invalid = True
                    break
                out[(home, away)] = f"{int(m[1])}:{int(m[2])}"
            if invalid:
                break
        if not invalid and out:
            candidates.append((out, len(matched_h), len(matched_a)))
    if len(candidates) != 1:
        raise ValueError("Brak jednoznacznej tabeli wyników")
    return candidates[0]

def recover(fixture_blob, wiki_blob, fixture_url, wiki_url, league, today):
    matches = json.loads(fixture_blob)["matches"]
    teams = {m[k] for m in matches for k in ("team1", "team2")}
    grid, matched_h, matched_a = parse_grid(wiki_blob, teams)
    pairs = defaultdict(list)
    for m in matches:
        pairs[(m["team1"], m["team2"])].append(m)
    out = []
    for pair, ft in grid.items():
        bucket = pairs.get(pair, [])
        if len(bucket) != 1:
            continue
        m = bucket[0]
        if not m.get("date"):
            continue
        date = b.iso_day(m["date"])
        if date > today:
            continue
        raw = m.get("score")
        old = b.score_pair(raw.get("ft") if isinstance(raw, dict) else raw)
        conflict = bool(old and old != ft)
        r = b.record(
            "football", date, *pair,
            "" if conflict else ft,
            "CONFLICT" if conflict else "FT",
            wiki_url, "CC BY-SA 4.0", league=league,
            date_basis="OpenFootball fixture date; not independently verified",
            date_source=fixture_url,
            result_source=wiki_url,
            attribution=wiki_url + "?action=history",
            half_time=(b.score_pair(raw.get("ht")) if isinstance(raw, dict) and old == ft else "")
        )
        if conflict:
            r["conflicting_score_reports"] = [old, ft]
        out.append(r)
    if not out:
        raise ValueError("Brak wyników dopasowanych do terminarza")
    expected = sum(bool(m.get("date")) and b.iso_day(m["date"]) < today for m in matches)
    finished = [r for r in out if r["status"] == "FT"]
    report = {
        "teams": len(teams), "matched_home": matched_h, "matched_away": matched_a,
        "expected_past_fixtures": expected,
        "confirmed": len(finished),
        "conflicts": len(out) - len(finished),
        "latest_result": max((r["date"] for r in finished), default=None),
        "source": wiki_url,
    }
    return out, report

def run(root=ROOT, today=None, dl=None):
    today = today or datetime.now(ZoneInfo("Europe/Warsaw")).date()
    dl = dl or b.Downloader()
    year = b.season_start(today)
    season = b.season_label(year)
    wiki_season = f"{year}–{str(year+1)[-2:]}"
    path = root / "football_wiki_results.json"
    old = h.load(path)
    cached = old.get("matches", [])
    reports = []
    for code, page in PAGES.items():
        league = b.FOOT_LEAGUES[code]
        fixture_url = f"{b.FOOT}/{season}/{code}.json"
        wiki_url = b.wiki_url(wiki_season + " " + page)
        try:
            rows, info = recover(
                dl.raw(fixture_url), dl.wiki(wiki_url),
                fixture_url, wiki_url, league, today
            )
            for r in rows:
                r["season"] = season
            previous = [r for r in cached if r.get("league") == league and r.get("season") == season]
            if previous and len(rows) < len(previous) * 0.8:
                raise ValueError("Duży spadek liczby wyników; zachowano poprzednią migawkę")
            # Keep previously confirmed pairs when a table temporarily omits them.
            combined = {(r["home"], r["away"]): r for r in previous}
            for row in rows:
                combined[(row["home"], row["away"])] = row
            cached = [r for r in cached if not (r.get("league") == league and r.get("season") == season)] + list(combined.values())
            reports.append({"league": league, "state": "updated", **info})
        except Exception as e:
            kept = [r for r in cached if r.get("league") == league and r.get("season") == season and r.get("status") == "FT"]
            reports.append({
                "league": league, "state": "cached" if kept else "unavailable",
                "confirmed": len(kept),
                "latest_result": max((r["date"] for r in kept), default=None),
                "warning": str(e)[:180], "source": wiki_url
            })
    cached.sort(key=lambda r: (r["date"], r["league"], r["home"], r["away"]))
    h.save(path, {
        "checked_at": today.isoformat(),
        "season": season,
        "license": "CC BY-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "attribution": "English Wikipedia; article and author history linked per match. Dates: OpenFootball (public domain).",
        "coverage": reports,
        "matches": cached,
    })
    for report in reports:
        print(report["league"], report["state"], report["confirmed"], report["latest_result"])

if __name__ == "__main__":
    run()

