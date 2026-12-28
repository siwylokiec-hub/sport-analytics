import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
import update_stats as m

TODAY = date(2026, 12, 28)


def row(score, status, source="https://en.wikipedia.org/wiki/Test"):
    return m.record(
        "nba", TODAY, "Boston Celtics",
        "Toronto Raptors", score, status,
        source, m.WIKI_LICENSE
    )


class Tests(unittest.TestCase):

    def test_football(self):
        blob = json.dumps({
            "matches": [
                {
                    "date": "2026-12-28",
                    "team1": "A",
                    "team2": "B",
                    "score": {"ft": [0, 0]}
                },
                {
                    "date": "2026-12-29",
                    "team1": "C",
                    "team2": "D"
                }
            ]
        }).encode()

        r = m.football_rows(blob, "source", "League", TODAY)

        self.assertEqual(
            [(x["score"], x["status"]) for x in r],
            [("0:0", "FT"), ("", "NS")]
        )

    def test_nba_away_score(self):
        b = b'<table><tr><th>Date</th><th>Team</th><th>Score</th></tr><tr><td>December 28</td><td>@ Toronto</td><td>W 101-96</td></tr></table>'

        r = m.wiki_team_rows(
            b, "source", "nba", "Boston Celtics", 2026, TODAY
        )[0]

        self.assertEqual(
            (r["home"], r["away"], r["score"]),
            ("Toronto Raptors", "Boston Celtics", "96:101")
        )

    def test_nhl_visitor_score(self):
        b = b'<table><tr><th>Date</th><th>Visitor</th><th>Home</th><th>Score</th><th>OT</th></tr><tr><td>December 28</td><td>Boston</td><td>Toronto</td><td>2-3</td><td>OT</td></tr></table>'

        r = m.wiki_team_rows(
            b, "source", "nhl", "Boston Bruins", 2026, TODAY
        )[0]

        self.assertEqual(
            (r["score"], r["status"]),
            ("3:2", "AOT")
        )

    def test_dart_rowspan(self):
        b = (
            "<div>Monday, 28 December 2026</div>"
            "<table><tr><th>Match no.</th><th>Round</th>"
            "<th>Player 1</th><th>Score</th><th>Player 2</th></tr>"
            "<tr><td>1</td><td rowspan='2'>3</td>"
            "<td>A 98.10</td><td>4–2</td><td>B 90.50</td></tr>"
            "<tr><td>2</td><td>C</td><td>–</td><td>D</td></tr>"
            "</table>"
        ).encode()

        r = m.dart_rows(b, "sample", TODAY)

        self.assertEqual(len(r), 2)

        self.assertEqual(
            (r[0]["score"], r[0]["avg_home"], r[1]["status"]),
            ("4:2", "98.10", "NS")
        )

    def test_no_overwrite_of_result(self):
        rows, _ = m.merge(
            [row("100:90", "FT")],
            [row("", "NS")],
            TODAY
        )

        self.assertEqual(rows[0]["score"], "100:90")

    def test_conflict(self):
        rows, c = m.merge(
            [],
            [row("100:90", "FT"), row("90:100", "FT")],
            TODAY
        )

        self.assertEqual(rows[0]["status"], "CONFLICT")
        self.assertEqual(rows[0]["score"], "")
        self.assertTrue(c)

    def test_preserve_old_on_total_failure(self):
        with tempfile.TemporaryDirectory() as d:

            f = Path(d) / "data.json"
            original = b'{"nba":[{"score":"1:2"}]}'
            f.write_bytes(original)

            with patch.object(
                m, "get_football", return_value=([], 0, ["offline"])
            ), patch.object(
                m, "get_wiki_league", return_value=([], 0, ["offline"])
            ), patch.object(
                m, "get_history", side_effect=RuntimeError("offline")
            ), patch.object(
                m, "get_dart", return_value=([], 0, ["offline"])
            ):

                with self.assertRaises(RuntimeError):
                    m.run(f, Path(d) / "manual.csv", TODAY, None)

            self.assertEqual(f.read_bytes(), original)

    def test_partial_sources_commit(self):
        with tempfile.TemporaryDirectory() as d:

            f = Path(d) / "data.json"
            f.write_text('{"nba":[{"score":"1:2"}]}')

            with patch.object(
                m, "get_football",
                return_value=(
                    [
                        m.record(
                            "football", TODAY, "A", "B",
                            "1:0", "FT", "source", "CC0"
                        )
                    ],
                    1,
                    []
                )
            ), patch.object(
                m, "get_wiki_league", return_value=([], 0, ["offline"])
            ), patch.object(
                m, "get_history", side_effect=RuntimeError("offline")
            ), patch.object(
                m, "get_dart", return_value=([], 0, ["offline"])
            ):

                data = m.run(
                    f, Path(d) / "manual.csv", TODAY, None
                )

            self.assertEqual(
                data["nba"],
                [{"score": "1:2"}]
            )

            self.assertEqual(
                data["source_status"]["nba"]["state"],
                "stale"
            )

            self.assertEqual(data["football"][0]["score"], "1:0")


if __name__ == "__main__":
    unittest.main()
