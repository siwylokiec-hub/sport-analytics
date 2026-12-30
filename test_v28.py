import unittest
from datetime import date, datetime, timezone, timedelta
from football_expand import parse_csv,parse_txt,merge_archive,standings
from volleyball_stats import profiles,parse_grid
from odds_panel import quotes,event_match,evaluate
D=date(2026,12,30)
class V28(unittest.TestCase):
    def test_csv_fields_and_bad_ht(self):
        raw=b'league,season,match_date,kickoff_utc,home_team,away_team,ft_result,ht_result,home_goals,away_goals,all_goal_times\npremier,2025-2026,2025-08-10,2025-08-10T18:00:00Z,A,B,2:1,1:0,2,1,"12,35,90"\npremier,2025-2026,2025-08-11,,C,D,1:0,2:0,1,0,22\n'
        r=parse_csv(raw,D)
        self.assertEqual(len(r),2)
        self.assertEqual(r[0]['goal_minutes'],[12,35,90])
        self.assertEqual(r[0]['half_time'],'1:0')
        self.assertFalse(r[1].get('half_time'))
    def test_current_txt(self):
        r=parse_txt('▪ Matchday 1\nFri Aug 21 2026\n20:00 Arsenal FC v Coventry City FC 3-0 (2-0)\nFri Jan 1\nArsenal FC v Chelsea FC'.encode(),'en.1',2026,D,'test')
        self.assertEqual(r[0]['score'],'3:0')
        self.assertEqual(r[0]['half_time'],'2:0')
        self.assertEqual(r[1]['date'],'2027-01-01')
        self.assertEqual(r[1]['status'],'NS')
    def test_no_conflict_and_no_duplicate(self):
        r={'league':'Premier League','date':'2025-08-10','home':'A','away':'B','status':'FT','score':'2:1','source':'test','license':'CC BY 4.0'}
        out,report=merge_archive([dict(r)],[{**r,'half_time':'1:0'}])
        self.assertEqual(report['enriched'],1)
        self.assertEqual(out[0]['half_time'],'1:0')
        out,report=merge_archive([dict(r)],[{**r,'date':'2025-08-12'}])
        self.assertEqual(len(out),1)
        self.assertEqual(report['skipped'],1)
    def test_volley_team_profile(self):
        t={'team':'A','played':2,'won':1,'lost':1,'points':3,'sets_for':4,'sets_against':3,'points_for':140,'points_against':130}
        p=profiles([t],[{'home':'A','away':'B','score':'3:0','status':'FT'}])[0]
        self.assertEqual(p['sets_for_avg'],2)
        self.assertEqual(p['point_diff_avg'],5)
        self.assertEqual(p['known_matches'],1)
        self.assertEqual(p['home']['wins'],1)
        self.assertNotIn('away',p)
    def test_quote_conversion_and_stale(self):
        now=datetime(2026,12,30,9,tzinfo=timezone.utc)
        m={'key':'totals','last_update':now.isoformat(),'outcomes':[{'name':'Over','point':2.5,'price':-125},{'name':'Over','point':2,'price':100}]}
        ev={'bookmakers':[{'key':'sts','markets':[m,{**m,'team':'A'}, {**m,'last_update':(now-timedelta(hours=3)).isoformat()}]}]}
        q=quotes(ev,now)
        self.assertEqual(len(q),1)
        self.assertAlmostEqual(q[('totals','over',2.5)]['sts'][0],1.8)
        f={'league':'Premier League','date':'2026-12-30','home':'A','away':'B','status':'NS'}
        e={'home_team':'A','away_team':'B','commence_time':'2026-12-30T15:00:00Z'}
        self.assertEqual(event_match(e,[f],'football','Premier League',now),f)
        self.assertIsNone(event_match({**e,'away_team':'C'},[f],'football','Premier League',now))
        self.assertEqual(evaluate([{'score':'3:1','status':'FT'}],('totals','over',2.5))[:2],(1,1))
    def test_standings(self):
        header='<tr>'+''.join('<th>'+v+'</th>' for v in ['Pos','Team','Pld','W','D','L','GF','GA','Pts'])+'</tr>'
        rows=''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in [i,'Club '+str(i),4,2,1,1,8,4,7])+'</tr>' for i in range(1,11))
        self.assertEqual(standings(('<table>'+header+rows+'</table>').encode())[0]['goals_avg'],2)

    def test_grid_only_labeled_matches(self):
        names=[f"Team {i}" for i in range(10)]
        header="<tr><th></th>"+"".join("<th>"+n+"</th>" for n in names)+"</tr>"
        body="".join("<tr><th>"+n+"</th>"+"".join("<td>"+("3:1" if i==0 and j==1 else "")+"</td>" for j in range(10))+"</tr>" for i,n in enumerate(names))
        r=parse_grid(("<table>"+header+body+"</table>").encode(),[{"team":n} for n in names])
        self.assertEqual(len(r),1);self.assertIsNone(r[0]["date"])
        self.assertEqual(r[0]["score"],"3:1")
    def test_full_details_exact_match(self):
        import json
        from match_details import football_full
        row={"league":"Premier League","date":"2025-08-15","home":"Liverpool","away":"Bournemouth","score":"4:2","stats_home":{},"stats_away":{}}
        source={"matches":[{"team1":"Liverpool","team2":"Bournemouth","date":"2025-08-15","score":{"ft":[4,2]},"bookings":[[{"type":"Y"}],[]],"ground":"Anfield"}]}
        class Download:
            def raw(self,url):return json.dumps(source).encode()
        football_full([row],{},Download(),[])
        self.assertEqual(row["stats_home"]["yellow_cards"],1)
        self.assertEqual(row["stats_away"]["red_cards"],0)
        self.assertEqual(row["venue"],"Anfield")
