import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
import history_stats as h
import football_refresh as w
import analytics_quality as q
import daily_insights as di

D = date(2026, 12, 29)
GRID = b"""<table><tr><th>Home / Away</th><th>A</th><th>B</th></tr>
<tr><th>A</th><td>-</td><td>2-1</td></tr>
<tr><th>B</th><td>0-0</td><td>-</td></tr></table>"""

class Tests(unittest.TestCase):
    def row(self, d, score="2:1", status="FT"):
        return h.base.record("football",d,"A","B",score,status,"test","CC0",league="Premier League")

    def test_long_archive(self):
        self.assertEqual(len(h.archive_merge([], [self.row(date(2022,1,1))], D)),1)
        self.assertEqual(h.archive_merge([], [self.row(date(2019,1,1))], D),[])

    def test_recover(self):
        f=json.dumps({"matches":[{"team1":"A","team2":"B","date":"2026-12-26"},
                                    {"team1":"B","team2":"A","date":"2027-01-01"}]}).encode()
        out,info=w.recover(f,GRID,"fixtures","wiki","Premier League",D)
        self.assertEqual(len(out),1)
        self.assertEqual(out[0]["score"],"2:1")
        self.assertEqual(info["confirmed"],1)
        self.assertIn("not independently verified",out[0]["date_basis"])

    def test_conflict(self):
        f=json.dumps({"matches":[{"team1":"A","team2":"B","date":"2026-12-26","score":[1,1]},
                                  {"team1":"B","team2":"A","date":"2027-01-01"}]}).encode()
        out,_=w.recover(f,GRID,"fixtures","wiki","Premier League",D)
        self.assertEqual(out[0]["status"],"CONFLICT")
        self.assertFalse(di.score(out[0]))

    def test_quality_and_h2h(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            past=self.row(date(2026,12,26),"","NS")
            confirmed=self.row(date(2026,12,26))
            h.save(root/"data.json",{"football":[past]})
            h.save(root/"football_wiki_results.json",{"matches":[confirmed]})
            q.run(root,D)
            report=h.load(root/"data_quality.json")["leagues"][0]
            self.assertEqual(report["confirmed"],1)
            self.assertEqual(report["past_without_result"],0)
            self.assertEqual(h.load(root/"h2h.json")["matches"]["football"][0][6:8],[2,1])

if __name__=="__main__":
    unittest.main()
