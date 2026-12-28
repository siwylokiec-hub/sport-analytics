import unittest

from datetime import date, timedelta

from daily_insights import (
    SPORTS,
    DOMESTIC,
    norm,
    combine,
    stat_rows,
    summarize,
    rank_day,
    evaluate
)


DAY = date(2026, 12, 29)

LEAGUE = sorted(DOMESTIC)[0]


def row(
    home,
    away,
    score="2:1",
    day=DAY - timedelta(days=1),
    league=LEAGUE,
    **kw
):

    return dict(
        league=league,
        date=day.isoformat(),
        home=home,
        away=away,
        score=score,
        status="FT",
        **kw
    )


def empty():

    return {
        sport: []
        for sport in SPORTS
    }


class DailyTests(unittest.TestCase):

    def test_merge_and_conflict(self):

        self.assertEqual(
            norm("FC Arsenal"),
            norm("Arsenal FC")
        )

        r = row("FC Arsenal", "Chelsea")

        s = row(
            "Arsenal FC",
            "Chelsea",
            half_time="1:0"
        )

        out = combine(
            "football",
            [
                ("OpenFootball", [r]),
                ("OpenLigaDB", [s])
            ]
        )

        self.assertEqual(len(out), 1)

        self.assertEqual(
            out[0]["half_time"],
            "1:0"
        )

        out = combine(
            "football",
            [
                ("OpenFootball", [r]),
                (
                    "OpenLigaDB",
                    [row("Arsenal", "Chelsea", "0:0")]
                )
            ]
        )

        self.assertEqual(
            out[0]["status"],
            "CONFLICT"
        )

        self.assertEqual(
            stat_rows(out, "arsenal", "football"),
            []
        )


    def test_stat_denominators(self):

        rows = [
            row("A", "B", half_time="1:0"),
            row("C", "A", "0:0")
        ]

        z = summarize(
            stat_rows(rows, "a", "football"),
            "football"
        )

        self.assertEqual(z["games"], 2)

        self.assertEqual(z["btts"], 50)

        self.assertEqual(z["ht_n"], 1)

        self.assertEqual(z["ht_leading"], 100)

        self.assertEqual(z["clean_sheet"], 50)

        self.assertEqual(
            summarize([], "football"),
            {"games": 0}
        )


    def test_daily_rank_and_evaluation(self):

        h = empty()
        f = empty()

        for i in range(8):

            day = DAY - timedelta(days=i + 1)

            h["football"].extend([
                row("A", f"X{i}", day=day),
                row("B", f"Y{i}", day=day)
            ])

        h["football"].append(
            row(
                "A",
                "Z",
                "0:0",
                DAY + timedelta(days=1)
            )
        )

        fixture = row("A", "B", "", DAY)

        fixture["status"] = "NS"

        f["football"] = [
            fixture,
            fixture.copy()
        ]

        picks = rank_day(h, f, DAY)

        self.assertEqual(len(picks), 1)

        self.assertEqual(
            picks[0]["sample"],
            16
        )

        self.assertEqual(
            picks[0]["rate"],
            100
        )

        self.assertEqual(
            rank_day(
                h,
                f,
                DAY + timedelta(days=1)
            ),
            []
        )

        p = picks[0]

        result = row(
            "A",
            "B",
            "3:2",
            DAY
        )

        h["football"].append(result)

        evaluate(
            {DAY.isoformat(): picks},
            h,
            DAY + timedelta(days=1)
        )

        self.assertIn(
            p["status"],
            ("hit", "miss")
        )

        self.assertEqual(
            p["result"],
            "3:2"
        )

        self.assertEqual(
            rank_day(h, f, DAY),
            []
        )


    def test_no_small_samples(self):

        h = empty()
        f = empty()

        h["football"] = [
            row("A", "C"),
            row("B", "D")
        ]

        fixture = row("A", "B", "", DAY)

        fixture["status"] = "NS"

        f["football"] = [fixture]

        self.assertEqual(
            rank_day(h, f, DAY),
            []
        )


if __name__ == "__main__":

    unittest.main()
