import unittest
import json
from datetime import date
import history_stats as h

D = date(2026, 12, 28)


class Tests(unittest.TestCase):

    def game(self, score="2:1", status="FT"):

        return h.base.record(
            "football",
            D,
            "A",
            "B",
            score,
            status,
            "source",
            "CC0",
            league="Test"
        )

    def test_stats(self):

        r = h.team_stats([self.game()])

        self.assertEqual(len(r), 4)
        self.assertEqual(r[0]["wins"], 1)
        self.assertEqual(r[0]["for_avg"], 2)

    def test_conflict(self):

        r = h.archive_merge(
            [],
            [
                self.game(),
                self.game("1:2"),
                self.game()
            ],
            D
        )

        self.assertEqual(r[0]["status"], "CONFLICT")
        self.assertEqual(h.team_stats(r), [])

    def test_ignore_unconfirmed(self):

        self.assertEqual(
            h.archive_merge(
                [],
                [self.game("", "NS")],
                D
            ),
            []
        )

    def test_openfootball_list(self):

        blob = json.dumps({
            "matches": [
                {
                    "date": str(D),
                    "team1": "A",
                    "team2": "B",
                    "score": [1, 0]
                }
            ]
        }).encode()

        self.assertEqual(
            h.openfootball_rows(
                blob, "source", "Test", D
            )[0]["score"],
            "1:0"
        )

    def test_ol(self):

        blob = json.dumps([
            {
                "matchIsFinished": True,
                "matchDateTime": str(D),
                "matchID": 1,
                "team1": {"teamName": "A"},
                "team2": {"teamName": "B"},

                "matchResults": [
                    {
                        "resultTypeKind": "After90Minutes",
                        "pointsTeam1": 2,
                        "pointsTeam2": 1
                    }
                ]
            }
        ]).encode()

        self.assertEqual(
            h.ol_rows(
                blob, "source", "Test", D
            )[0]["score"],
            "2:1"
        )


if __name__ == "__main__":
    unittest.main()
