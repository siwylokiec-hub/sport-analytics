import csv
import json
import os
from datetime import datetime, timezone
import urllib.error
import urllib.request

FOOTBALL_API_KEY = os.getenv("FOOTBALL_API_KEY", "")
APISPORTS_KEY = os.getenv("APISPORTS_KEY", "")


def fetch_json(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "SportAnalyticsBot/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"Błąd HTTP {e.code} dla {url}: {e.reason}")
        return None
    except Exception as e:
        print(f"Błąd połączenia dla {url}: {e}")
        return None


def get_football_matches():
    if not FOOTBALL_API_KEY:
        return []
    url = "https://api.football-data.org/v4/competitions/PL/matches?status=SCHEDULED,FINISHED"
    data = fetch_json(url, headers={"X-Auth-Token": FOOTBALL_API_KEY})
    if not data or "matches" not in data:
        return []
    matches = []
    for m in data["matches"][-15:]:
        matches.append({
            "date": m.get("utcDate"),
            "home": m.get("homeTeam", {}).get("shortName") or m.get("homeTeam", {}).get("name"),
            "away": m.get("awayTeam", {}).get("shortName") or m.get("awayTeam", {}).get("name"),
            "status": m.get("status"),
            "score": f"{m.get('score', {}).get('fullTime', {}).get('home', '-')}:{m.get('score', {}).get('fullTime', {}).get('away', '-')}",
        })
    return matches


def get_nba_games():
    if not APISPORTS_KEY:
        return []
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    url = f"https://v2.nba.api-sports.io/games?date={today}"
    data = fetch_json(url, headers={"x-apisports-key": APISPORTS_KEY})
    if not data or "response" not in data:
        return []
    games = []
    for g in data["response"]:
        teams = g.get("teams", {})
        scores = g.get("scores", {})
        games.append({
            "date": g.get("date", {}).get("start"),
            "home": teams.get("home", {}).get("name"),
            "away": teams.get("visitors", {}).get("name"),
            "status": g.get("status", {}).get("long"),
            "score": f"{scores.get('home', {}).get('points', '-')}:{scores.get('visitors', {}).get('points', '-')}",
        })
    return games


def get_nhl_games():
    if not APISPORTS_KEY:
        return []
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    url = f"https://v1.hockey.api-sports.io/games?date={today}&league=57"
    data = fetch_json(url, headers={"x-apisports-key": APISPORTS_KEY})
    if not data or "response" not in data:
        return []
    games = []
    for g in data["response"]:
        teams = g.get("teams", {})
        scores = g.get("scores", {})
        games.append({
            "date": g.get("date"),
            "home": teams.get("home", {}).get("name"),
            "away": teams.get("away", {}).get("name"),
            "status": g.get("status", {}).get("long"),
            "score": f"{scores.get('home', '-')}:{scores.get('away', '-')}",
        })
    return games


def get_dart_data():
    events = []
    url = "https://www.thesportsdb.com/api/v1/json/3/eventsnextleague.php?id=4554"
    data = fetch_json(url)
    if data and data.get("events"):
        for e in data["events"][:10]:
            events.append({
                "date": e.get("dateEvent"),
                "match": e.get("strEvent"),
                "league": e.get("strLeague"),
                "score": f"{e.get('intHomeScore') or '-'}:{e.get('intAwayScore') or '-'}",
            })
    manual_stats = []
    if os.path.exists("dart_manual.csv"):
        with open("dart_manual.csv", mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                manual_stats.append(row)
    return {
        "upcoming_events": events,
        "manual_stats": manual_stats,
    }


def main():
    output = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "football": get_football_matches(),
        "nba": get_nba_games(),
        "nhl": get_nhl_games(),
        "dart": get_dart_data(),
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print("Sukces! Plik data.json został zaktualizowany.")


if __name__ == "__main__":
    main()
