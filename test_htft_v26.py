import unittest
from datetime import date,timedelta
from htft_forecast import estimate,generate,scan_fixture,journal_update,result_kind

def row(i,h,a,ht="0:1",ft="2:1",league="La Liga"):
    d=(date(2026,7,1)+timedelta(days=i)).isoformat()
    return dict(date=d,home=h,away=a,home_id=h.lower(),away_id=a.lower(),league=league,status="FT",score=ft,half_time=ht)
def fixture(i,h="A",a="B",league="La Liga"):
    return {**row(i,h,a,league=league),"status":"NS","score":"","half_time":""}
def history():
    return [row(i,"A","C", "0:1" if i%2 else "1:0","2:1" if i%2 else "1:2") for i in range(20)]+[row(i,"D","B","1:0" if i%2 else "0:1","1:2" if i%2 else "2:1") for i in range(20)]+[row(i,"E","F","0:1","2:1") for i in range(20)]

class TestHTFT26(unittest.TestCase):
    def test_scanner_categories(self):
        rows=history()
        f=fixture(21)
        model=estimate(f,rows)
        self.assertIsNotNone(model)
        scan=scan_fixture(f,rows,model)
        self.assertEqual(scan["category"],"qualified")
        self.assertEqual(scan["home_stats"]["windows"]["5"]["valid"],5)
        self.assertEqual(scan["away_stats"]["season"]["total"],20)
        early=fixture(5)
        self.assertIsNone(estimate(early,rows))
        self.assertEqual(scan_fixture(early,rows,None)["category"],"observe")
        blank=scan_fixture(fixture(21,"X","Y"),rows,None)
        self.assertEqual(blank["category"],"insufficient")
        self.assertIsNone(blank["forecast"])
        self.assertTrue(blank["reasons"])
    def test_daily_scanner_and_no_leakage(self):
        rows=history();f=fixture(21)
        data={"checked_at":f["date"],"matches":{"football":rows},"fixtures":[f,fixture(21,"X","Y"),fixture(22),{**fixture(21,"W","Z"),"status":"UNKNOWN"}]}
        out=generate(data)
        self.assertEqual(len(out["scanner"]),2)
        self.assertEqual(out["eligible"],1)
        self.assertEqual(len(out["picks"]),1)
        self.assertEqual(estimate(f,rows),estimate(f,rows+[row(21,"A","B"),row(22,"A","B")]))
        missing=[{**r,"half_time":""} if r["home"]=="A" and i<6 else r for i,r in enumerate(rows)]
        self.assertIsNone(estimate(f,missing))
    def test_journal_freeze_and_settle(self):
        f=fixture(21);p=estimate(f,history())
        payload={"day":f["date"],"fixture_count":1,"picks":[p]}
        j=journal_update({"schema":1,"days":{}},payload,[],"T1")
        self.assertEqual(j["summary"]["pending"],1)
        direction=p["selected"]
        same=journal_update(j,{**payload,"picks":[{**p,"selected":"2/1" if direction=="1/2" else "1/2"}]},[],"T2")
        self.assertEqual(same["days"][f["date"]]["picks"][0]["selected"],direction)
        self.assertEqual(same["days"][f["date"]]["recorded_at"],"T1")
        result=row(21,"A","B","1:0","1:2") if direction=="1/2" else row(21,"A","B","0:1","2:1")
        self.assertEqual(result_kind(result),direction)
        nextday={"day":fixture(22)["date"],"fixture_count":0,"picks":[]}
        missing=journal_update(same,nextday,[{**result,"half_time":""},row(22,"A","B")],"T3")
        self.assertEqual(missing["summary"]["pending"],1)
        settled=journal_update(same,nextday,[result],"T3")
        self.assertEqual(settled["summary"]["hit"],1)
        self.assertEqual(settled["summary"]["rate"],1)
        self.assertEqual(settled["days"][f["date"]]["picks"][0]["ft"],result["score"])
        conflict=journal_update(settled,nextday,[result,{**result,"half_time":"0:0"}],"T4")
        self.assertEqual(conflict["summary"]["pending"],1)
    def test_journal_loss_draw(self):
        f=fixture(21);p=estimate(f,history());base={"day":f["date"],"fixture_count":1,"picks":[p]}
        j=journal_update({},base,[],"T1")
        draw=row(21,"A","B","0:0","1:1")
        out=journal_update(j,{"day":fixture(22)["date"],"fixture_count":0,"picks":[]},[draw],"T2")
        self.assertEqual(out["summary"]["miss"],1)
if __name__=="__main__":unittest.main()
