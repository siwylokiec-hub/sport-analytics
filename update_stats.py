import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import requests

API_KEY = os.environ.get("APISPORTS_KEY", "").strip()
HEADERS = {"x-apisports-key": API_KEY} if API_KEY else {}
OUTPUT_FILE = Path("data.json")


def read_csv_rows(filename: str):
    path = Path(filename)
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        rows = []
        for row in csv.DictReader(f):
            cleaned = {
                k.strip(): (v.strip() if isinstance(v, str) else "")
                for k, v in row.items()
                if k
            }
            if any(cleaned.values()):
                rows.append(cleaned)
        return rows


def fetch_api_sports(url: str, date_str: str):
    if not API_KEY:
        print("Brak APISPORTS_KEY — pomijam zapytanie.")
        return []
    try:
        r = requests.get(url, headers=HEADERS, params={"date": date_str}, timeout=15)
        r.raise_for_status()
        payload = r.json()
        errors = payload.get("errors")
        if errors:
            print(f"API errors dla {url}: {errors}")
        response = payload.get("response", [])
        return response if isinstance(response, list) else []
    except Exception as e:
        print(f"Błąd pobierania z {url}: {e}")
        return []


def format_football(items):
    out = []
    for m in items[:20]:
        teams = m.get("teams", {})
        goals = m.get("goals", {})
        status = m.get("fixture", {}).get("status", {}).get("short", "")
        date = str(m.get("fixture", {}).get("date", ""))[:10]
        home_goals = goals.get("home")
        away_goals = goals.get("away")
        score = (
            f"{home_goals if home_goals is not None else '-'}:{away_goals if away_goals is not None else '-'}"
            if (home_goals is not None or away_goals is not None)
            else ""
        )
        out.append({
            "date": date,
            "home": teams.get("home", {}).get("name", ""),
            "away": teams.get("away", {}).get("name", ""),
            "status": status,
            "score": score,
        })
    return out


def format_generic_games(items):
    out = []
    for g in items[:20]:
        teams = g.get("teams", {})
        scores = g.get("scores", {})
        status = g.get("status", {}).get("short", "") if isinstance(g.get("status"), dict) else ""
        date = str(g.get("date", ""))[:10]
        home_score = scores.get("home", {}).get("total") if isinstance(scores.get("home"), dict) else scores.get("home")
        away_score = scores.get("away", {}).get("total") if isinstance(scores.get("away"), dict) else scores.get("away")
        score = f"{home_score}:{away_score}" if home_score is not None and away_score is not None else ""
        out.append({
            "date": date,
            "home": teams.get("home", {}).get("name", ""),
            "away": teams.get("away", {}).get("name", ""),
            "status": status,
            "score": score,
        })
    return out


def main():
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    dart_manual = read_csv_rows("dart_manual.csv")

    football_raw = fetch_api_sports("https://v3.football.api-sports.io/fixtures", today)
    nba_raw = fetch_api_sports("https://v1.basketball.api-sports.io/games", today)
    nhl_raw = fetch_api_sports("https://v1.hockey.api-sports.io/games", today)

    data = {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "football": format_football(football_raw) if football_raw else read_csv_rows("football_manual.csv"),
        "nba": format_generic_games(nba_raw) if nba_raw else read_csv_rows("nba_manual.csv"),
        "nhl": format_generic_games(nhl_raw) if nhl_raw else read_csv_rows("nhl_manual.csv"),
        "dart": {
            "upcoming_events": [],
            "manual_stats": dart_manual,
        },
    }

    OUTPUT_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(
        f"Sukces! plik={OUTPUT_FILE}, football={len(data['football'])}, "
        f"nba={len(data['nba'])}, nhl={len(data['nhl'])}, dart_manual={len(dart_manual)}"
    )


if __name__ == "__main__":
    main()
