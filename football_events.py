"""Historical football events, Wyscout / Pappalardo et al., CC BY 4.0."""

import hashlib
import io
import json
import time
import zipfile

from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen


OUT = Path("football_events.json")
VERSION = 1

LEAGUES = {
    "England": "Premier League",
    "Spain": "La Liga",
    "Germany": "Bundesliga",
    "Italy": "Serie A",
    "France": "Ligue 1",
}

FIELDS = (
    "corners",
    "foul_events",
    "yellow_cards",
    "second_yellows",
    "red_cards",
    "shots",
    "accurate_shots",
    "passes",
    "accurate_passes"
)

SOURCE = {
    "name": "Wyscout / Pappalardo et al. (2019)",
    "collection": "https://doi.org/10.6084/m9.figshare.c.4415000",
    "paper": "https://doi.org/10.1038/s41597-019-0247-7",
    "license": "CC BY 4.0",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "season": "2017/18",
    "live": False,
    "changes": "Aggregated event counts per match and club; excludes shootouts.",
    "note": "Foul events include misconduct. Accurate shots are Wyscout tags, not official shots on target. No xG available.",
}


def download(file_id, limit, checksum=None):

    urls = [
        f"https://api.figshare.com/v2/file/download/{file_id}?download=1",
        f"https://api.figshare.com/v2/file/download/{file_id}?download=1&v=1",
        f"https://ndownloader.figshare.com/files/{file_id}?download=1",
        f"https://ndownloader.figshare.com/files/{file_id}",
    ]

    error = None

    for url in urls:

        try:

            req = Request(
                url,
                headers={
                    "User-Agent": "SportAnalytics/1.6"
                }
            )

            with urlopen(req, timeout=90) as response:
                data = response.read(limit + 1)

            if len(data) > limit:
                raise ValueError("File too large")

            if checksum and hashlib.md5(data).hexdigest() != checksum:
                raise ValueError("Archive checksum mismatch")

            return data

        except Exception as exc:

            error = exc
            time.sleep(1)

    raise RuntimeError(
        f"Download failed {file_id}: {error}"
    )


def empty():

    return dict.fromkeys(FIELDS, 0)


def count_event(counter, event):

    eid = event.get("eventId")
    sub = event.get("subEventId")

    tags = {
        t["id"] for t in event.get("tags", [])
    }

    if eid == 2:
        counter["foul_events"] += 1

    if eid == 3 and sub == 30:
        counter["corners"] += 1

    if eid == 10 or (
        eid == 3 and sub in (33, 35)
    ):

        counter["shots"] += 1

        counter["accurate_shots"] += int(
            1801 in tags
        )

    if eid == 8:

        counter["passes"] += 1

        counter["accurate_passes"] += int(
            1801 in tags
        )

    for tag, field in (
        (1702, "yellow_cards"),
        (1703, "second_yellows"),
        (1701, "red_cards")
    ):

        counter[field] += int(tag in tags)


def averages(rows):

    out = {
        "matches": len(rows)
    }

    for f in FIELDS:

        out[f] = (
            round(
                sum(r[f] for r in rows) / len(rows),
                2
            )
            if rows else None
        )

    passes = sum(
        r["passes"] for r in rows
    )

    out["pass_accuracy_pct"] = (
        round(
            100 * sum(
                r["accurate_passes"] for r in rows
            ) / passes,
            2
        )
        if passes else None
    )

    return out


def build(events_blob, matches_blob, teams_blob):

    names = {
        int(t["wyId"]): t["name"]
        for t in json.loads(teams_blob)
    }

    groups = defaultdict(list)

    coverage = []

    with zipfile.ZipFile(io.BytesIO(events_blob)) as ez, \
         zipfile.ZipFile(io.BytesIO(matches_blob)) as mz:

        for country, league in LEAGUES.items():

            meta = json.load(
                mz.open(f"matches_{country}.json")
            )

            matches = {
                m["wyId"]: m
                for m in meta
                if m.get("status") == "Played"
                and len(m.get("teamsData", {})) == 2
            }

            counts = defaultdict(empty)

            seen = set()

            for e in json.load(
                ez.open(f"events_{country}.json")
            ):

                mid = e.get("matchId")
                tid = e.get("teamId")

                if (
                    mid not in matches
                    or str(tid) not in matches[mid]["teamsData"]
                ):
                    continue

                if e.get("matchPeriod") not in (
                    "1H", "2H", "E1", "E2"
                ):
                    continue

                if e["id"] in seen:
                    continue

                seen.add(e["id"])

                count_event(
                    counts[(mid, tid)],
                    e
                )

            covered = 0

            for mid, m in matches.items():

                sides = {
                    t["side"]: t
                    for t in m["teamsData"].values()
                }

                if set(sides) != {"home", "away"}:
                    continue

                home = sides["home"]
                away = sides["away"]

                if any(
                    (mid, t["teamId"]) not in counts
                    for t in (home, away)
                ):
                    continue

                covered += 1

                for a, b, venue in (
                    (home, away, "home"),
                    (away, home, "away")
                ):

                    tid = a["teamId"]
                    oid = b["teamId"]

                    row = {
                        "match_id": mid,
                        "date": m["dateutc"][:10],
                        "opponent": names.get(oid, str(oid)),
                        "venue": venue,
                        "goals": a["score"],
                        "conceded": b["score"],
                        **counts[(mid, tid)],
                    }

                    row["against"] = counts[(mid, oid)]

                    groups[(league, tid)].append(row)

            coverage.append({
                "league": league,
                "matches": covered,
                "expected": len(matches)
            })

            print(
                league,
                covered,
                "/",
                len(matches),
                flush=True
            )

    clubs = []

    for (league, tid), rows in sorted(groups.items()):

        rows.sort(
            key=lambda r: (
                r["date"],
                r["match_id"]
            ),
            reverse=True
        )

        clubs.append({

            "id": tid,

            "name": names.get(
                tid, str(tid)
            ),

            "league": league,

            "overall": averages(rows),

            "home": averages([
                r for r in rows
                if r["venue"] == "home"
            ]),

            "away": averages([
                r for r in rows
                if r["venue"] == "away"
            ]),

            "history": rows,
        })

    return {

        "version": VERSION,

        "source": SOURCE,

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "complete": bool(clubs) and all(
            c["matches"] == c["expected"]
            for c in coverage
        ),

        "coverage": coverage,

        "clubs": clubs,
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
                and old.get("clubs")
            ):

                print(
                    "Football events: fixed archive already downloaded."
                )

                return

        except (ValueError, OSError):
            pass

    try:

        data = build(

            download(
                14464685,
                100_000_000,
                "7c20e8647e7eda58d7838a0c7b1ec6ab"
            ),

            download(
                14464622,
                3_000_000,
                "51d80beb17480919f69a53a0152c2d71"
            ),

            download(
                15073697,
                2_000_000
            ),
        )

    except Exception as exc:

        print(
            "WARNING: historical football data unavailable:",
            exc
        )

        data = {
            "version": VERSION,
            "source": SOURCE,
            "complete": False,
            "coverage": [],
            "clubs": [],
            "error": str(exc)
        }

    tmp = OUT.with_suffix(".tmp")

    tmp.write_text(

        json.dumps(
            data,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":")
        ),

        encoding="utf-8"
    )

    tmp.replace(OUT)


if __name__ == "__main__":
    main()
