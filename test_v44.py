import unittest
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from match_calendar import load,save
from research36 import build,make_pick,read_rows
from test_v38 import row,TODAY

class V44Tests(unittest.TestCase):
    def test_one_day_and_immutable_issue(self):
        day=str(TODAY); tomorrow=TODAY+timedelta(days=1); next_day=str(tomorrow)
        current=row(TODAY,sp="football",status="NS",score="")
        future=row(tomorrow,sp="football",home="C",away="D",status="NS",score="")
        risk_current=row(TODAY,sp="football",home="E",away="F",status="NS",score="")
        risk_future=row(tomorrow,sp="football",home="G",away="H",status="NS",score="")
        finished={**current,"status":"FT","score":"2:1"}
        risk_finished={**risk_current,"status":"FT","score":"2:1"}
        def choose(r,a,b):
            return make_pick(r,"f_o25","min. 3",18,20,.7,20,20) if r["home"] in ("A","C") else None
        def risk(r,a,b,risk=False):
            return [("f_o25","min. 3",8,20,.25,20,20)] if risk and r["home"] in ("E","G") else []
        with TemporaryDirectory() as t:
            root=Path(t);out=root/"out"
            idx={"checked":day,"leagues":{}}
            with patch("research36.read_rows",return_value=[current,risk_current,future,risk_future]) as read,patch("research36.chronological",return_value=({},[])),patch("research36.choose",side_effect=choose) as select,patch("research36.market_candidates",side_effect=risk) as risk_select,patch("research36.team_choose",return_value=[]),patch("research36.pr.candidates",return_value=[]):
                db=build(root,out,idx,TODAY)
                self.assertEqual(list(db["upcoming_rankings"]),[day])
                self.assertEqual(list(db["pick_history"]),[day])
                self.assertNotIn("current_preview",db)
                self.assertTrue(db["daily_only"])
                self.assertEqual(select.call_count,2)
                self.assertEqual(risk_select.call_count,2)
                rd=load(out/"risk39.json")
                self.assertEqual(list(rd["days"]),[day])
                self.assertEqual(rd["journal"][day][0]["date"],day)
                read.return_value=[finished,risk_finished,future,risk_future]
                db=build(root,out,idx,TODAY)
                self.assertEqual(select.call_count,2)
                self.assertEqual(risk_select.call_count,2)
                self.assertEqual(db["today_picks"][0]["status"],"hit")
                self.assertEqual(load(out/"risk39.json")["journal"][day][0]["status"],"hit")
                db=build(root,out,idx,tomorrow)
                self.assertEqual(select.call_count,4)
                self.assertEqual(risk_select.call_count,4)
                self.assertEqual(list(db["upcoming_rankings"]),[next_day])
                self.assertEqual(set(db["pick_history"]),{day,next_day})
                self.assertEqual(db["today_picks"][0]["home"],"C")
                self.assertEqual(db["pick_history"][day][0]["status"],"hit")
                rd=load(out/"risk39.json")
                self.assertEqual(list(rd["days"]),[next_day])
                self.assertEqual(set(rd["journal"]),{day,next_day})
    def test_empty_day_does_not_republish_yesterday_or_tomorrow(self):
        with TemporaryDirectory() as t:
            root=Path(t);out=root/"out"
            tomorrow=TODAY+timedelta(days=1)
            future=row(tomorrow,sp="football",status="NS",score="")
            with patch("research36.read_rows",return_value=[future]),patch("research36.choose") as choose:
                db=build(root,out,{"checked":str(TODAY),"leagues":{}},TODAY)
                choose.assert_not_called()
                self.assertEqual(db["today_picks"],[])
                self.assertEqual(list(db["upcoming_rankings"]),[str(TODAY)])
                self.assertEqual(db["pick_history"],{})
    def test_calendar_read_ignores_future(self):
        with TemporaryDirectory() as t:
            out=Path(t)
            save(out/"calendar_data"/"test.json",[[1,"f","A","B","","NS",None,"a","b",None,{}],[2,"f","C","D","","NS",None,"c","d",None,{}]])
            idx={"months":{"2027-01":{"parts":{"f":"test.json"}}},"leagues":{"f":{"name":"Liga","sport":"football","country":"PL"}}}
            self.assertEqual([r["date"] for r in read_rows(out,idx,TODAY,{})],[str(TODAY)])
    def test_ui_no_future_picker(self):
        html=Path("daily_picks.html").read_text()
        self.assertNotIn('id="rankDate"',html)
        self.assertNotIn("current_preview",html)
        self.assertIn("const selected = today()",html)
        self.assertIn("db.date === selected",html)
        js=Path("risk39.js").read_text()
        self.assertIn("day<=current",js)
        self.assertNotIn("db.days",js)
