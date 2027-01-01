import unittest,json
from datetime import date,timedelta
from daily_insights import team_rank,upcoming_rankings
from update_stats import football_rows, FOOT_LEAGUES
from volleyball_stats import parse_standings,parse_matches,valid_set_score

D=date(2026,12,30)
def row(a,b,day,score='',status='FT'):
    return {'date':day.isoformat(),'league':'Premier League','home':a,'away':b,'score':score,'status':status,'source':'test'}
def empty():return {s:[] for s in ('football','nba','nhl','dart')}
class Expansion(unittest.TestCase):
    def test_new_leagues_and_array_score(self):
        self.assertEqual(len(FOOT_LEAGUES),20)
        payload={'matches':[{'date':D.isoformat(),'team1':'A','team2':'B','score':[2,1]}]}
        self.assertEqual(football_rows(json.dumps(payload),'test','Serie B',D)[0]['score'],'2:1')
    def test_team_rank_future_and_minimum(self):
        h,f=empty(),empty()
        h['football']=[row('A',f'X{i}',D-timedelta(days=i+1),'2:0') for i in range(15)]
        f['football']=[row('A','B',D+timedelta(days=2),'','NS')]
        h['football'].append(row('A','C',D+timedelta(days=1),'0:0'))
        r=team_rank(h,f,D+timedelta(days=2),D)
        self.assertEqual((r[0]['team'],r[0]['sample'],r[0]['average']),('A',15,2))
        self.assertEqual(set(upcoming_rankings(h,f,D)),{str(D)})
        h['football']=h['football'][:14]
        self.assertEqual(team_rank(h,f,D+timedelta(days=2),D),[])
    def test_volleyball(self):
        header='<tr>'+''.join('<th>'+v+'</th>' for v in ['Pos','Team','Pld','W','L','Pts','SW','SL','SPW','SPL'])+'</tr>'
        rows=''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in [i,'Club '+str(i),4,2,2,6,8,8,350,350])+'</tr>' for i in range(1,15))
        self.assertEqual(len(parse_standings(('<table>'+header+rows+'</table>').encode())),14)
        self.assertEqual(valid_set_score('3–2'),'3:2')
        self.assertIsNone(valid_set_score('3:3'))
        data=b'<table><tr><th>Date</th><th>Home</th><th>Away</th><th>Score</th></tr><tr><td>2026-12-29</td><td>A</td><td>B</td><td>3:1</td></tr></table>'
        self.assertEqual(parse_matches(data,D,2026)[0]['score'],'3:1')

