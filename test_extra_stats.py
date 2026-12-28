import unittest
import json
from datetime import date
import extra_stats as e

D = date(2026, 12, 28)


class Tests(unittest.TestCase):

    def test_mp_skater(self):

        blob = (
            b"playerId,name,team,position,situation,"
            b"games_played,icetime,I_F_goals,I_F_points,"
            b"I_F_primaryAssists,I_F_secondaryAssists,"
            b"I_F_shotsOnGoal\n"
            b"1,A,BOS,C,all,2,2400,2,3,1,0,8\n"
        )

        r = e.moneypuck_rows(
            blob,
            "skaters",
            "source"
        )[0]

        self.assertEqual(
            (
                r["minutes"],
                r["goals"],
                r["assists"],
                r["shots"]
            ),
            (20, 1, 0.5, 4)
        )

    def test_mp_goalie(self):

        blob = (
            b"playerId,name,team,position,situation,"
            b"games_played,icetime,goals,ongoal,xGoals\n"
            b"1,A,BOS,G,all,2,7200,4,50,5\n"
        )

        r = e.moneypuck_rows(
            blob,
            "goalies",
            "source"
        )[0]

        self.assertEqual(
            r["save_pct"],
            92
        )

    def test_dart(self):

        x = [
            {

                "matchIsFinished": True,

                "matchDateTime": str(D),

                "matchID": 1,

                "team1": {
                    "teamName": "A"
                },

                "team2": {
                    "teamName": "B"
                },

                "matchResults": [
                    {

                        "resultTypeKind":
                            "After90Minutes",

                        "pointsTeam1": 10,

                        "pointsTeam2": 4
                    }
                ]
            }
        ]

        r = e.darts_rows(
            json.dumps(x).encode(),
            "source",
            "World Matchplay",
            D
        )[0]

        self.assertEqual(
            (
                r["score"],
                r["score_unit"]
            ),
            ("10:4", "legs")
        )

    def test_nan(self):

        self.assertIsNone(
            e.number("NaN")
        )


if __name__ == "__main__":

    unittest.main()
