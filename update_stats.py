import csv
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests


API_KEY = os.environ.get("APISPORTS_KEY", "").strip()
HEADERS = {"x-apisports-key": API_KEY}
OUTPUT_FILE = Path("data.json")
TZ = ZoneInfo("Europe/Warsaw")

DAYS_AHEAD = 7
HISTORY_DAYS = 30

ENDPOINTS = {
    "football": "https://v3.football.api-sports.io/fixtures",
    "nba": "https://v1.basketball.api-sports.io/games",
    "nhl": "https://v1.hockey.api-sports.io/games",
}

SESSION = requests.Session()


def read_csv_rows(filename):
    path = Path(filename)

    if not path.exists():
        return []

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return [
            row for row in csv.DictReader(f)
            if any(row.values())
        ]


def load_previous_data():
    if not OUTPUT_FILE.exists():
        return {}

    with OUTPUT_FILE.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, dict):
        raise RuntimeError("Nieprawidlowy format data.json")

    return data


def fetch_games(sport, date_str):
    if not API_KEY:
        raise RuntimeError("Brak klucza APISPORTS_KEY")

    response = SESSION.get(
        ENDPOINTS[sport],
        headers=HEADERS,
        params={
            "date": date_str,
            "timezone": "Europe/Warsaw",
        },
        timeout=30,
    )

    response.raise_for_status()
    payload = response.json()

    if payload.get("errors"):
        raise RuntimeError(
            f"Blad API: {sport}, {date_str}: "
            f"{payload['errors']}"
        )

    games = payload.get("response")

    if not isinstance(games, list):
        raise RuntimeError(
            f"Nieprawidlowa odpowiedz API: {sport}"
        )

    paging = payload.get("paging") or {}

    if paging.get("total", 1) > 1:
        raise RuntimeError(
            f"Niepelna odpowiedz API: {sport}, {date_str}"
        )

    return games


def get_score(home, away):
    if isinstance(home, dict):
        home = home.get("total")

    if isinstance(away, dict):
        away = away.get("total")

    if home is None or away is None:
        return ""

    return f"{home}:{away}"


def format_game(game, sport, date_str):
    league = game.get("league") or {}
    league_name = str(league.get("name", "")).strip()

    if sport == "nba" and league_name.upper() != "NBA":
        return None

    if sport == "nhl" and league_name.upper() != "NHL":
        return None

    teams = game.get("teams") or {}

    if sport == "football":
        fixture = game.get("fixture") or {}
        scores = game.get("goals") or {}

        game_id = fixture.get("id")
        game_date = fixture.get("date", "")
        status = fixture.get("status") or {}

    else:
        scores = game.get("scores") or {}

        game_id = game.get("id")
        game_date = game.get("date", "")
        status = game.get("status") or {}

    if isinstance(status, dict):
        status = status.get("short", "")

    home = (teams.get("home") or {}).get("name", "")
    away = (teams.get("away") or {}).get("name", "")

    if game_id is None or not home or not away:
        raise RuntimeError(
            f"Niepelny rekord meczu: {sport}, {date_str}"
        )

    return {
        "id": game_id,
        "date": date_str,
        "kickoff": game_date,
        "league": league_name,
        "league_id": league.get("id"),
        "home": home,
        "away": away,
        "status": status,
        "score": get_score(
            scores.get("home"),
            scores.get("away"),
        ),
    }


def merge_history(old_games, new_games, sport, dates, cutoff):
    result = {}

    for game in old_games:
        if not isinstance(game, dict):
            continue

        date = game.get("date", "")
        league = str(game.get("league", "")).upper()

        if not cutoff <= date < dates[0]:
            continue

        if sport == "nba" and league != "NBA":
            continue

        if sport == "nhl" and league != "NHL":
            continue

        key = game.get("id")

        if key is None:
            key = (
                date,
                game.get("home"),
                game.get("away"),
            )

        result[key] = game

    for game in new_games:
        result[game["id"]] = game

    return sorted(
        result.values(),
        key=lambda g: (
            g.get("date", ""),
            g.get("kickoff", ""),
            g.get("home", ""),
        ),
    )


def main():
    if not API_KEY:
        raise RuntimeError("Brak klucza APISPORTS_KEY")

    today = datetime.now(TZ).date()
    cutoff = (
        today - timedelta(days=HISTORY_DAYS)
    ).isoformat()

    dates = [
        (today + timedelta(days=offset)).isoformat()
        for offset in range(-1, DAYS_AHEAD)
    ]

    previous = load_previous_data()
    data = dict(previous)

    for sport in ENDPOINTS:
        collected = []

        for date_str in dates:
            games = fetch_games(sport, date_str)

            formatted = [
                format_game(game, sport, date_str)
                for game in games
            ]

            valid_games = [
                game for game in formatted
                if game is not None
            ]

            collected.extend(valid_games)

            print(
                f"{sport} | {date_str} | "
                f"pobrano: {len(valid_games)}"
            )

        data[sport] = merge_history(
            previous.get(sport, []),
            collected,
            sport,
            dates,
            cutoff,
        )

    dart = previous.get("dart") or {}

    if Path("dart_manual.csv").exists():
        dart_manual = read_csv_rows("dart_manual.csv")
    else:
        dart_manual = dart.get("manual_stats", [])

    data["dart"] = {
        "upcoming_events": dart.get(
            "upcoming_events", []
        ),
        "manual_stats": dart_manual,
    }

    data["updated_at"] = datetime.now(
        timezone.utc
    ).strftime("%Y-%m-%d %H:%M UTC")

    temp_file = OUTPUT_FILE.with_suffix(".json.tmp")

    temp_file.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    temp_file.replace(OUTPUT_FILE)

    print("Aktualizacja zakonczona pomyslnie!")
    print(f"Pilka nozna: {len(data['football'])}")
    print(f"NBA: {len(data['nba'])}")
    print(f"NHL: {len(data['nhl'])}")
    print(f"Dart: {len(dart_manual)}")


if __name__ == "__main__":
    main()
