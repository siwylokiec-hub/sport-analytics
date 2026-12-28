import unittest

from datetime import date

from advanced_stats import (
    numeric,
    average,
    manual_dart,
    backtest
)

from football_profiles import profile

from daily_insights import SPORTS


class AdvancedTests(unittest.TestCase):

    def test_numeric(self):

        self.assertEqual(
            numeric("44%"),
            44
        )

        self.assertIsNone(
            numeric("")
        )

        self.assertIsNone(
            numeric("nan")
        )

        self.assertEqual(

            average([None, 0, 4]),

            {
                "value": 2.0,
                "n": 2
            }

        )


    def test_half_time(self):

        games = [

            dict(
                a=3,
                b=1,
                ht=(0, 1),
                date="2026-12-01"
            ),

            dict(
                a=0,
                b=0,
                ht=(0, 0),
                date="2026-11-30"
            ),

            dict(
                a=1,
                b=1,
                ht=(2, 0),
                date="2026-11-29"
            )

        ]

        p = profile(games)

        self.assertEqual(
            p["points"],
            5
        )

        self.assertEqual(
            p["ht_n"],
            2
        )

        self.assertEqual(
            p["comeback_win"],
            100
        )

        self.assertIsNone(
            p["lead_lost"]
        )


    def test_manual(self):

        r = {

            "player": "A",

            "opponent": "B",

            "date": "2026-12-01",

            "checkout_pct": "44%",

            "max_180s": "0"

        }

        future = {

            **r,

            "date": "2027-01-01"

        }

        p = manual_dart(

            [
                r,
                r.copy(),
                future
            ],

            date(2026, 12, 29)

        )[0]

        self.assertEqual(
            p["matches"],
            1
        )

        self.assertEqual(
            p["stats"]["checkout_pct"]["value"],
            44
        )

        self.assertEqual(
            p["stats"]["max_180s"]["value"],
            0
        )

        self.assertIsNone(
            p["stats"]["avg_3_darts"]["value"]
        )


    def test_empty_backtest(self):

        x = backtest(

            {
                s: []
                for s in SPORTS
            },

            date(2026, 12, 29),

            2

        )

        self.assertEqual(
            x["hit"],
            0
        )

        self.assertIsNone(
            x["rate"]
        )

        self.assertEqual(
            len(x["daily"]),
            2
        )


if __name__ == "__main__":

    unittest.main()
