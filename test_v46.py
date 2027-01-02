import unittest,io,zipfile
from datetime import date,timedelta
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import risk39
from research36 import build,make_pick
from match_calendar import calendar_build,save,load,league_id
from schedule46 import corrections,apply,normalize
from test_v38 import row

DAY=date(2027,1,2)
def pick(home,away,scope="match",h=8):
    r=row(DAY,sp="football",home=home,away=away,status="NS",score="")
    return make_pick(r,"f_o25","min 3",h,20,.3,20,20,scope=scope,issued=str(DAY))
class V46Tests(unittest.TestCase):
    def test_risk_excludes_any_scope_and_duplicate_reversed(self):
        normal=pick("A","B","team")
        alternate={**pick("B","A"),"lid":"alternate"}
        pool=[alternate,pick("C","D"),pick("C","D",h=3),pick("E","F",h=3)]
        groups=risk39.select(pool,{risk39.match_key(normal)})
        result=[p for xs in groups.values() for p in xs]
        self.assertEqual(len(result),2)
        self.assertNotIn(risk39.match_key(normal),{risk39.match_key(p) for p in result})
    def test_existing_collision_removed_but_history_kept(self):
        t=str(DAY);y=str(DAY-timedelta(days=1));normal=pick("A","B","team")
        clash=risk39.enrich(pick("B","A"));good=risk39.enrich(pick("C","D"))
        former={**clash,"date":y,"issued":y}
        with TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/"out"
            save(root/"insights.json",{"research36_journal":{t:[normal]},"risk39_journal":{t:[clash,good],y:[former]}})
            db=build(root,out,{"checked":t,"months":{},"leagues":{}},DAY)
            risk=load(out/"risk39.json")
            self.assertEqual([x["home"] for x in risk["journal"][t]],["C"])
            self.assertEqual(risk["journal"][y][0]["home"],"B")
            self.assertEqual(load(root/"insights.json")["risk46_excluded"][t][0]["home"],"B")
            self.assertNotIn("risk46_excluded",db)
    def test_fixture_date_correction_and_no_wrong_date_duplicate(self):
        lookup=corrections(Path("."),DAY)
        orig=dict(date="2027-01-03",league="Serie A",home="AC Monza",away="AC Milan",status="NS",score="",source="openfootball")
        corrected=normalize(orig,lookup)
        self.assertEqual(corrected["date"],str(DAY))
        self.assertEqual(corrected["time"],"20:45")
        self.assertEqual(corrected["fixture_precision"],"verified")
        self.assertEqual(len([r for r in apply([orig,corrected],lookup,DAY) if r["home"]=="AC Monza"]),1)
        finished={**orig,"status":"FT","score":"1:2"}
        rr=apply([orig,finished],lookup,DAY)
        self.assertEqual([r for r in rr if r["home"]=="AC Monza"],[finished])
    def test_calendar_many_leagues_and_provisional_label(self):
        lookup=corrections(Path("."),DAY)
        with TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/"out"
            (root/"schedule46.json").write_text(Path("schedule46.json").read_text())
            fixtures=[dict(date="2027-01-03",league="Serie A",home="AC Monza",away="AC Milan",status="NS",score="",source="openfootball"),
                dict(date=str(DAY),league="Premier League",home="A",away="B",status="NS",score="",source="openfootball")]
            save(root/"data.json",{"football":fixtures})
            idx=calendar_build(root,out,DAY)
            day=load(out/"calendar_data"/idx["months"]["2027-01"]["parts"][2])
            self.assertEqual(len(day),35)
            self.assertEqual(len({r[1] for r in day}),8)
            self.assertEqual(next(r for r in day if r[2]=="A")[-1]["fixture_precision"],"round")
            nextday=load(out/"calendar_data"/idx["months"]["2027-01"]["parts"][3])
            self.assertFalse(any(r[2]=="AC Monza" for r in nextday))

    def test_europe_grouped_file_first_phase_and_time_inheritance(self):
        from open45 import parse_zip
        blob=io.BytesIO()
        with zipfile.ZipFile(blob,"w") as z:
            z.writestr("europe-master/scotland/2026-27_sco1.txt","▪ 1st Phase - 22\nSat Jan 2 2027\n12:30 A v B\n15:00 C v D\nE v F\nSun Jan 3\nG v H\n▪ Relegation - 1\nSun Jan 3\nI v J")
        _,fixtures,leagues=parse_zip(blob.getvalue(),"europe",DAY)
        self.assertEqual(len(fixtures),4)
        self.assertEqual([x["time"] for x in fixtures],["12:30","15:00","15:00",""])
        self.assertIn("Scottish Premiership",leagues)
    def test_risk_maximum_slots_with_flexible_candidate(self):
        regular=[pick("A","B"),pick("C","D"),pick("E","F")]
        options=regular+[pick("A","B",h=5),pick("G","H",h=5),pick("I","J",h=5),pick("K","L")]
        result=risk39.select(options)
        self.assertEqual(len(result["raised"]),3)
        self.assertEqual(len(result["high"]),3)
        self.assertEqual(len({risk39.match_key(p) for xs in result.values() for p in xs}),6)

    def test_round_placeholder_resolves_only_unique_timed_fixture(self):
        from schedule46 import resolve_provisional
        r=dict(date="2027-01-03",league="Serie A",home="A",away="B",status="NS",source="openfootball",time="")
        s={**r,"date":"2027-01-02","time":"15:00"}
        self.assertEqual(resolve_provisional([r,s]),[s])
        q={**s,"date":"2027-01-04"}
        self.assertEqual(len(resolve_provisional([r,s,q])),3)
