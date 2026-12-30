"""Men's Polish top league: Wikimedia CC BY-SA 4.0, fail closed on missing data."""
from datetime import datetime, date
from zoneinfo import ZoneInfo
from pathlib import Path
from lxml import html
import re
import update_stats as b
import history_stats as h

ROOT=Path(__file__).resolve().parent
def parse_standings(blob):
    fields={'pos':'position','team':'team','pld':'played','w':'won','l':'lost','pts':'points','sw':'sets_for','sl':'sets_against','spw':'points_for','spl':'points_against'}
    groups={}
    for r,table in b.table_rows(html.fromstring(blob),{'pos','team','pld','w','l','pts','sw','sl'}):
        try:
            row={v:(r[k] if k=='team' else int(r[k])) for k,v in fields.items() if k in r and r[k].strip()}
            if not row['team'] or not 1<=row['position']<=20 or row['played']!=row['won']+row['lost']:
                continue
            if min(row[k] for k in ('played','won','lost','points','sets_for','sets_against'))<0:continue
            if not row['won']*3<=row['sets_for']<=row['won']*3+row['lost']*2:continue
            if not row['lost']*3<=row['sets_against']<=row['lost']*3+row['won']*2:continue
            row['win_pct']=round(100*row['won']/row['played'],1) if row['played'] else None
            row['set_ratio']=round(row['sets_for']/row['sets_against'],3) if row['sets_against'] else None
            row['point_ratio']=round(row['points_for']/row['points_against'],3) if row.get('points_against') and 'points_for' in row else None
            groups.setdefault(table,[]).append(row)
        except (KeyError,ValueError,TypeError):continue
    for rows in groups.values():
        rows.sort(key=lambda r:r['position'])
        if 10<=len(rows)<=18 and [r['position'] for r in rows]==list(range(1,len(rows)+1)) and len({r['team'] for r in rows})==len(rows):
            return rows
    raise ValueError('Brak kompletnej kompatybilnej tabeli ligi')

def valid_set_score(value):
    m=re.fullmatch(r'([0-3])\s*[:–-]\s*([0-3])',value.strip())
    if not m:return None
    a,c=map(int,m.groups())
    return f'{a}:{c}' if max(a,c)==3 and min(a,c)<3 else None

def parse_matches(blob,today,year):
    out={}
    for r,_ in b.table_rows(html.fromstring(blob),{'date','home','away','score'}):
        try:
            d=date.fromisoformat(r['date'])
            if not date(year,7,1)<=d<date(year+1,7,1):continue
            a,c=r['home'].strip(),r['away'].strip()
            if not a or not c or a==c:continue
            score=valid_set_score(r['score'])
            if score and d<=today:status='FT'
            elif not r['score'].strip() and d>=today:status='NS'
            else:continue
            k=(d.isoformat(),a,c)
            row={'date':k[0],'home':a,'away':c,'score':score or '', 'status':status}
            if k in out and out[k]!=row:out[k]=None
            elif k not in out:out[k]=row
        except (ValueError,KeyError):continue
    return [r for r in out.values() if r is not None]

def run(root=ROOT,today=None,dl=None):
    today=today or datetime.now(ZoneInfo('Europe/Warsaw')).date()
    dl=dl or b.Downloader()
    year=b.season_start(today);path=root/'volleyball_stats.json';old=h.load(path)
    seasons=old.get('seasons',{});reports=[]
    for yr in range(year-5,year+1):
        key=b.season_label(yr)
        previous=seasons.get(key,{})
        if yr<year and previous.get('standings') and previous.get('checked_at','')>= (today-h.timedelta(days=30)).isoformat():continue
        name='Tauron Liga' if yr>=2026 else 'PlusLiga'
        url=b.wiki_url(f'{yr}–{str(yr+1)[-2:]} {name}')
        try:
            blob=dl.wiki(url)
            standings=parse_standings(blob)
            matches=parse_matches(blob,today,yr)
            if previous.get('standings') and len(standings)<len(previous['standings']):
                raise ValueError('Niepełna tabela')
            if previous.get('standings') and sum(r['played'] for r in standings)<sum(r['played'] for r in previous['standings']):
                raise ValueError('Tabela starsza od zapisanej')
            merged={(r['date'],r['home'],r['away']):r for r in previous.get('matches',[])}
            for row in matches:
                k=(row['date'],row['home'],row['away'])
                prior=merged.get(k)
                if prior and prior['status']=='FT':
                    if row['status']!='FT':continue
                    if row['score']!=prior['score']:
                        merged[k]={**prior,'score':'','status':'CONFLICT'}
                        continue
                merged[k]=row
            seasons[key]={'standings':standings,'matches':sorted(merged.values(),key=lambda r:r['date']),
                'source':url,'checked_at':today.isoformat(),'league':name}
            reports.append({'season':key,'status':'ok'})
        except Exception as exc:
            reports.append({'season':key,'status':'unavailable','error':str(exc)[:180]})
            print(f'::warning::Volleyball {key}: {exc}')
    h.save(path,{'current_season':b.season_label(year),'checked_at':today.isoformat(),'seasons':seasons,
        'reports':reports,'license':'CC BY-SA 4.0','license_url':'https://creativecommons.org/licenses/by-sa/4.0/',
        'note':'Wikipedia contributors; extracted and normalized regular-season statistics; match dates only when explicitly available.'})
if __name__=='__main__':run()
