import io
import unittest
from datetime import date
import pyarrow as pa
import pyarrow.parquet as pq
import match_details as m

D=date(2026,12,29)

def parquet(rows):
    f=io.BytesIO()
    pq.write_table(pa.Table.from_pylist(rows),f)
    return f.getvalue()

class Tests(unittest.TestCase):
    def test_nba_box(self):
        rows=[]
        for home,team,opp,pts in [(True,"ATL","BOS",20),(False,"BOS","ATL",19)]:
            for i in range(5):
                row=dict(game_id="1",game_date=D,player_id=i+(0 if home else 5),team=team,opponent=opp,home=home,minutes=48,pts=pts)
                row.update({f:2 for f in m.NBA_FIELDS})
                row.update(fgm=3,fga=5)
                rows.append(row)
        boxes=m.nba_boxes(parquet(rows),"source",D)
        self.assertEqual(len(boxes),1)
        home,away=next(iter(boxes.values()))
        self.assertEqual(home["reb"],10)
        self.assertEqual(home["fg_pct"],60)
        rows[0]["reb"]=None
        home,_=next(iter(m.nba_boxes(parquet(rows),"source",D).values()))
        self.assertNotIn("reb",home)

    def test_nhl_box(self):
        rows=[]
        for team,home,goals in [("BOS",True,3),("BUF",False,2)]:
            row=dict(game_id="1",game_date=D,team=team,is_home=home,goals=goals)
            row.update({f:20 for f in m.NHL_FIELDS})
            rows.append(row)
        known=[dict(date=str(D),league="NHL",home="Boston Bruins",away="Buffalo Sabres",score="3:2",status="FT")]
        boxes=m.nhl_boxes(parquet(rows),known,D)
        self.assertEqual(len(boxes),1)
        self.assertEqual(next(iter(boxes.values()))[0]["shots"],20)
        known[0]["score"]="4:2"
        self.assertFalse(m.nhl_boxes(parquet(rows),known,D))

    def test_halves(self):
        row=dict(date=str(D),sport="football",league="Premier League",home="A",away="B",score="3:1",status="FT",half_time="1:0")
        r=m.detail(row)
        self.assertEqual(r["stats_home"]["second_half_goals"],2)
        self.assertEqual(r["stats_away"]["second_half_goals"],1)
        row["half_time"]="4:0"
        self.assertFalse(m.detail(row)["stats_home"])

    def test_missing(self):
        self.assertIsNone(m.number("NaN"))
        self.assertEqual(m.number(0),0)
        self.assertNotIn("ast",m.team_sum([{"ast":None}],["ast"]))
        self.assertIsNone(m.ratio(0,0))

if __name__=="__main__":unittest.main()
