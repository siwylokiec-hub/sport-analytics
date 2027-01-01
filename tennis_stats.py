"""Historical ATP/WTA singles. Data: Jeff Sackmann, CC BY-NC-SA 4.0."""
import csv
import io
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.request import Request, urlopen

OUT = Path("tennis_stats.json")
ROOT = "https://huggingface.co/datasets/Aneeshers/tennis-sackmann-archive"
YEARS = tuple(range(2019, 2027))
TOURS = ("atp", "wta")
VERSION = 3

LICENSE = {
    "author": "Jeff Sackmann",
    "license": "CC BY-NC-SA 4.0",
    "license_url": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
    "archive": ROOT,
    "original_atp": "https://github.com/JeffSackmann/tennis_atp",
    "original_wta": "https://github.com/JeffSackmann/tennis_wta",
    "changes": "Filtered completed singles, normalized and calculated statistics.",
    "snapshot": "2026-06",
    "live": False,
}

ROUND = {
    "RR": 0, "R128": 1, "R64": 2, "R32": 3,
    "R16": 4, "QF": 5, "SF": 6, "F": 7
}


def number(value):
    try:
        n = int(value)
        return n if n >= 0 else None
    except (ValueError, TypeError):
        return None


def ratio(a, b):
    return round(100 * a / b, 2) if a is not None and b and 0 <= a <= b else None


def download(tour, year):
    url = f"{ROOT}/resolve/main/{tour}/{tour}_matches_{year}.csv"

    req = Request(
        url,
        headers={
            "User-Agent": "SportAnalytics/1.6 (noncommercial research)"
        }
    )

    with urlopen(req, timeout=30) as resp:
        blob = resp.read(12_000_001)

    if len(blob) > 12_000_000:
        raise ValueError("CSV too large")

    return blob.decode("utf-8-sig")


def official_recent(tour,year):
    url=f"https://raw.githubusercontent.com/JeffSackmann/tennis_{tour}/master/{tour}_matches_{year}.csv"
    req=Request(url,headers={"User-Agent":"SportAnalytics/3.6 (noncommercial research)"})
    with urlopen(req,timeout=20) as res: blob=res.read(12_000_001)
    if len(blob)>12_000_000:raise ValueError("CSV too large")
    return blob.decode("utf-8-sig"),url

def refresh_recent(old,today,fetch=official_recent):
    # Refresh the current year and preserve the original archive when remote data is absent.
    groups=defaultdict(list)
    for p in old.get("players",[]):groups[p["id"]].extend(p["history"])
    reports=[]
    keys={pid:{(x["tournament_id"],x["match_num"],x["opponent_id"]):x for x in rs} for pid,rs in groups.items()}
    # A new calendar year must not cut off corrections to the prior season.
    years=[today.year]+([today.year-1] if today.month==1 else [])
    for tour in TOURS:
      for yr in years:
        try:
            raw,url=fetch(tour,yr)
            rows=[r for r in parse(raw,tour,yr) if r["date"]<=today.isoformat()]
            if not rows:raise ValueError("No current rows")
            added=0;enriched=0
            for r in rows:
                pid=r["id"];key=(r["tournament_id"],r["match_num"],r["opponent_id"])
                known=keys.setdefault(pid,{})
                if key in known:
                    prev=known[key]
                    # Supplement missing fields only when the recorded score/result agrees.
                    if all(prev.get(k)==r.get(k) for k in ("score","won","date")):
                        for k,v in r.items():
                            if k in prev and prev[k] is None and v is not None:
                                prev[k]=v;enriched+=1
                    continue
                groups[pid].append(r);known[key]=r;added+=1;r["source"]=url
            reports.append({"tour":tour,"year":yr,"source":url,"added_player_rows":added,"enriched_fields":enriched,"status":"ok","latest_tournament_start":max(r["date"] for r in rows)})
        except Exception as e:
            reports.append({"tour":tour,"year":yr,"status":"unavailable","error":str(e)[:160]})
    old["players"]=make_players(groups)
    old["recent_checked"]=today.isoformat();old["recent_reports"]=reports
    return old


def parse(raw, tour, year):
    reader = csv.DictReader(io.StringIO(raw))

    required = {
        "tourney_id", "tourney_date", "match_num",
        "winner_id", "loser_id",
        "winner_name", "loser_name",
        "score", "surface"
    }

    if not required.issubset(reader.fieldnames or []):
        raise ValueError("Unexpected CSV schema")

    seen = set()
    matches = []

    for row in reader:
        score = (row.get("score") or "").strip()

        if not re.fullmatch(r"[0-9()\-\s\[\]]+", score) or "-" not in score:
            continue

        try:
            date = datetime.strptime(
                row["tourney_date"], "%Y%m%d"
            ).date().isoformat()
        except (ValueError, TypeError):
            continue

        if abs(int(date[:4]) - year) > 1:
            continue

        ids = [row["winner_id"], row["loser_id"]]
        names = [row["winner_name"], row["loser_name"]]

        if not all(ids + names) or ids[0] == ids[1]:
            continue

        key = (
            tour,
            row["tourney_id"],
            row["match_num"],
            *ids
        )

        if key in seen:
            continue

        seen.add(key)

        for i, prefix in enumerate(("w_", "l_")):

            def val(k):
                return number(row.get(prefix + k))

            first = val("1stWon")
            second = val("2ndWon")

            points = (
                first + second
                if first is not None and second is not None
                else None
            )

            matches.append({
                "id": f"{tour}:{ids[i]}",
                "name": names[i],
                "tour": tour.upper(),
                "date": date,
                "tournament": row.get("tourney_name", ""),
                "tournament_id": row["tourney_id"],
                "round": row.get("round", ""),
                "match_num": row["match_num"],
                "best_of": number(row.get("best_of")),
                "rank": number(row.get(("winner_" if i==0 else "loser_")+"rank")),
                "rank_points": number(row.get(("winner_" if i==0 else "loser_")+"rank_points")),
                "serve_points": val("svpt"),
                "first_serve_in": val("1stIn"),
                "first_serve_won": first,
                "second_serve_won": second,
                "service_games": val("SvGms"),
                "break_points_saved": val("bpSaved"),
                "break_points_faced": val("bpFaced"),
                "first_serve_won_pct": ratio(first,val("1stIn")),
                "second_serve_won_pct": ratio(second, val("svpt")-val("1stIn") if val("svpt") is not None and val("1stIn") is not None and val("svpt")>=val("1stIn") else None),
                "surface": row.get("surface") or "Unknown",
                "opponent": names[1-i],
                "opponent_id": f"{tour}:{ids[1-i]}",
                "won": i == 0,
                "score": score,
                "aces": val("ace"),
                "double_faults": val("df"),
                "first_serve_pct": ratio(
                    val("1stIn"), val("svpt")
                ),
                "serve_points_won_pct": ratio(
                    points, val("svpt")
                ),
                "break_points_saved_pct": ratio(
                    val("bpSaved"), val("bpFaced")
                ),
                "minutes": number(row.get("minutes")),
            })

    if not matches:
        raise ValueError("No completed matches")

    return matches


def summarize(rows):
    result = {
        "matches": len(rows),
        "wins": sum(r["won"] for r in rows)
    }

    result["losses"] = (
        result["matches"] - result["wins"]
    )

    result["win_pct"] = ratio(
        result["wins"], result["matches"]
    )

    for field in (
        "aces",
        "double_faults",
        "first_serve_pct",
        "serve_points_won_pct",
        "break_points_saved_pct",
        "minutes", "first_serve_won_pct", "second_serve_won_pct",
        "serve_points", "service_games", "break_points_saved", "break_points_faced"
    ):
        values = [
            r[field] for r in rows
            if r[field] is not None
        ]

        result[field] = (
            round(sum(values) / len(values), 2)
            if values else None
        )

        result[field + "_n"] = len(values)

    return result


def make_players(groups):
    players = []

    for player_id, rows in groups.items():

        rows.sort(
            key=lambda r: (
                r["date"],
                r["tournament_id"],
                ROUND.get(r["round"], -1)
            ),
            reverse=True
        )

        surfaces = defaultdict(list)

        for r in rows:
            surfaces[r["surface"]].append(r)

        players.append({
            "id": player_id,
            "name": rows[0]["name"],
            "tour": rows[0]["tour"],

            "overall": summarize(rows),

            "windows": {
                str(n): summarize(rows[:n])
                for n in (5, 10, 15, 20, 50)
            },

            "surfaces": {
                s: summarize(rs)
                for s, rs in surfaces.items()
            },

            "history": rows,
        })

    players.sort(
        key=lambda p: (
            p["tour"],
            p["name"].casefold()
        )
    )

    return players

def build(fetch=download):
    groups = defaultdict(list)
    sources = []

    for tour in TOURS:
        for year in YEARS:

            source = {
                "tour": tour.upper(),
                "year": year
            }

            try:
                rows = parse(
                    fetch(tour, year), tour, year
                )

                source.update(
                    matches=len(rows) // 2,
                    status="ok",
                    latest_tournament_start=max(
                        r["date"] for r in rows
                    )
                )

                for row in rows:
                    groups[row["id"]].append(row)

            except Exception as exc:
                source.update(
                    status="error",
                    matches=0,
                    error=str(exc)
                )

                print(f"WARNING: {tour} {year}: {exc}")

            sources.append(source)

    players = make_players(groups)

    return {
        "version": VERSION,
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "license": LICENSE,

        "date_note": (
            "Dates are tournament start dates, "
            "not exact match dates."
        ),

        "complete": all(
            s["status"] == "ok" for s in sources
        ),

        "sources": sources,
        "players": players,
    }


def main():

    if OUT.exists():
        try:
            old = json.loads(
                OUT.read_text(encoding="utf-8")
            )

            if (
                old.get("version") == VERSION
                and old.get("complete")
                and old.get("players")
            ):
                data=refresh_recent(old,datetime.now(ZoneInfo("Europe/Warsaw")).date())
                tmp=OUT.with_suffix(".tmp")
                tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False),encoding="utf-8")
                tmp.replace(OUT)
                print("Tennis: recent archive checked",data.get("recent_reports",[]))
                return

        except (ValueError, OSError):
            pass

    data = build()

    if not data["complete"] and OUT.exists():
        try:
            previous=json.loads(OUT.read_text(encoding="utf-8"))
            if previous.get("complete") and previous.get("players"):
                print("WARNING: preserving previous complete tennis archive after partial fetch")
                return
        except (ValueError,OSError):
            pass

    tmp = OUT.with_suffix(".tmp")

    tmp.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False
        ),
        encoding="utf-8"
    )

    tmp.replace(OUT)

    print(
        "Tennis:",
        len(data["players"]),
        "players;",
        sum(s["matches"] for s in data["sources"]),
        "matches;",
        "complete" if data["complete"]
        else "partial archive"
    )


if __name__ == "__main__":
    main()



