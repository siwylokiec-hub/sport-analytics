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

def explicit_date(raw):
    raw=raw.strip()
    for fmt in ("%Y-%m-%d","%d.%m.%Y","%d %B %Y","%d %b %Y"):
        try:return datetime.strptime(raw,fmt).date()
        except ValueError:pass
    raise ValueError("Date without verified year")

def parse_matches(blob,today,year):
    out={}
    for r,_ in b.table_rows(html.fromstring(blob),{'date','home','away','score'}):
        try:
            d=explicit_date(r['date'])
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

def profiles(standing, matches):
    out=[]
    for row in standing:
        n=row["played"];sets=row["sets_for"]+row["sets_against"]
        def per(v):return round(v/n,2) if n and v is not None else None
        name=row["team"]
        match_rows=[r for r in matches if r.get("status")=="FT" and name in (r["home"],r["away"])]
        r={**row,"league_points_per_match":per(row["points"]),"sets_for_avg":per(row["sets_for"]),
           "sets_against_avg":per(row["sets_against"]),"sets_total_avg":per(sets),
           "set_win_pct":round(100*row["sets_for"]/sets,1) if sets else None,
           "points_for_avg":per(row.get("points_for")),"points_against_avg":per(row.get("points_against")),
           "point_diff_avg":per(row["points_for"]-row["points_against"]) if "points_for" in row and "points_against" in row else None,
           "set_diff":row["sets_for"]-row["sets_against"],"known_matches":len(match_rows)}
        for label,venue in (("home","home"),("away","away")):
            g=[m for m in match_rows if m[venue]==name]
            if g:
                scores=[tuple(map(int,m["score"].split(":"))) for m in g]
                gf=[a if venue=="home" else c for a,c in scores];ga=[c if venue=="home" else a for a,c in scores]
                r[label]={"n":len(g),"wins":sum(x>y for x,y in zip(gf,ga)),"sets_for_avg":round(sum(gf)/len(g),2),"sets_against_avg":round(sum(ga)/len(g),2),"five_set_pct":round(100*sum(x+y==5 for x,y in zip(gf,ga))/len(g),1)}
        out.append(r)
    return out

def parse_grid(blob,standing):
    # Only use matrices whose complete row and column labels identify every team.
    names={b.norm(r["team"]):r["team"] for r in standing};n=len(names)
    if n<10:return []
    def team(cell):
        candidates=[b.clean_cell(cell),*cell.xpath(".//a/@title")]
        resolved={names[b.norm(x)] for x in candidates if b.norm(x) in names}
        return next(iter(resolved)) if len(resolved)==1 else None
    for table in html.fromstring(blob).xpath("//table"):
        cells=[r.xpath("./th|./td") for r in table.xpath("./tr|./tbody/tr|./thead/tr")]
        for i,header in enumerate(cells):
            if len(header)!=n+1:continue
            columns=[team(c) for c in header[1:]]
            if None in columns or len(set(columns))!=n:continue
            found=[];seen=set()
            for row in cells[i+1:]:
                if len(row)!=n+1:continue
                home=team(row[0])
                if not home or home in seen:continue
                seen.add(home)
                for away,cell in zip(columns,row[1:]):
                    sc=valid_set_score(b.clean_cell(cell))
                    if sc and home!=away:found.append({"date":None,"home":home,"away":away,"score":sc,"status":"FT","date_basis":"unknown"})
            if len(seen)==n and found:return found
    return []

def run(root=ROOT,today=None,dl=None):
    today=today or datetime.now(ZoneInfo('Europe/Warsaw')).date()
    dl=dl or b.Downloader()
    year=b.season_start(today);path=root/'volleyball_stats.json';old=h.load(path)
    seasons=old.get('seasons',{});reports=[]
    checked=old.get("historical_attempts",{})
    older=[yr for yr in range(2010,year-5) if not seasons.get(b.season_label(yr),{}).get("profiles") and checked.get(str(yr),"")<(today-h.timedelta(days=30)).isoformat()][:2]
    for yr in list(range(year-5,year+1))+older:
        if yr in older:checked[str(yr)]=today.isoformat()
        key=b.season_label(yr)
        previous=seasons.get(key,{})
        if yr<year and previous.get('profiles') and previous.get('checked_at','')>= (today-h.timedelta(days=30)).isoformat():continue
        name='Tauron Liga' if yr>=2026 else 'PlusLiga'
        url=b.wiki_url(f'{yr}–{str(yr+1)[-2:]} {name}')
        try:
            blob=dl.wiki(url)
            matches=parse_matches(blob,today,yr)
            try:standings=parse_standings(blob)
            except ValueError:
                standings=previous.get("standings",[])
                if not standings and not matches:raise
            grid=parse_grid(blob,standings)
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
                'source':url,'checked_at':today.isoformat(),'league':name,'undated_matches':grid or previous.get('undated_matches',[])}
            reports.append({'season':key,'status':'ok'})
        except Exception as exc:
            reports.append({'season':key,'status':'unavailable','error':str(exc)[:180]})
            print(f'::warning::Volleyball {key}: {exc}')
    for item in seasons.values():
        dated=item.get("matches",[])
        pairs={(m["home"],m["away"]) for m in dated if m.get("status") in ("FT","CONFLICT")}
        undated=[m for m in item.get("undated_matches",[]) if (m["home"],m["away"]) not in pairs]
        item["profiles"]=profiles(item.get("standings",[]),dated+undated)
    h.save(path,{'current_season':b.season_label(year),'checked_at':today.isoformat(),'seasons':seasons,
        'reports':reports,'historical_attempts':checked,'license':'CC BY-SA 4.0','license_url':'https://creativecommons.org/licenses/by-sa/4.0/',
        'note':'Wikipedia contributors; extracted and normalized regular-season statistics; match dates only when explicitly available.'})
if __name__=='__main__':run()
