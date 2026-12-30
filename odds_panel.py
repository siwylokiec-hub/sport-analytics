"""Optional quoted market comparison, no raw odds archive or fabricated quotes."""
import os,json,math
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
from html import escape
from urllib.request import Request,urlopen
from urllib.parse import urlencode
import advanced_stats as adv
import daily_insights as di
import update_stats as b

BOOKS={"superbet_pl":"Superbet","sts":"STS","fortuna_pl":"Fortuna"}
CODES={"en.1":"soccer_epl","en.2":"soccer_efl_champ","de.1":"soccer_germany_bundesliga","de.2":"soccer_germany_bundesliga2","es.1":"soccer_spain_la_liga","es.2":"soccer_spain_segunda_division","it.1":"soccer_italy_serie_a","it.2":"soccer_italy_serie_b","fr.1":"soccer_france_ligue_one","fr.2":"soccer_france_ligue_two","nl.1":"soccer_netherlands_eredivisie","pt.1":"soccer_portugal_primeira_liga","at.1":"soccer_austria_bundesliga","be.1":"soccer_belgium_first_div","gr.1":"soccer_greece_super_league","sco.1":"soccer_spl","tr.1":"soccer_turkey_super_league"}
WARSAW=ZoneInfo("Europe/Warsaw")
def stamp(x):
    try:
        dt=datetime.fromisoformat(x.replace("Z","+00:00"))
        return dt if dt.tzinfo else None
    except (ValueError,TypeError,AttributeError):return None
def fetch(key,sport):
    q=urlencode({"markets":"totals,btts" if sport.startswith("soccer") else "totals","bookmakers":",".join(BOOKS),"line_type":"main","max_age":3600})
    req=Request("https://api.prop-line.com/v1/sports/"+sport+"/odds?"+q,headers={"X-API-Key":key,"Accept":"application/json"})
    with urlopen(req,timeout=20) as res:
        data=json.loads(res.read(6_000_000))
    if isinstance(data,dict):data=data.get("data",data.get("events",[]))
    return data if isinstance(data,list) else []
def same(sport,league,a,c):return di.club_id(sport,league,a)==di.club_id(sport,league,c)
def event_match(e,fixtures,sport,league,now):
    kickoff=stamp(e.get("commence_time"))
    if not kickoff or kickoff<=now or kickoff.astimezone(WARSAW).date()!=now.astimezone(WARSAW).date():return None
    day=kickoff.astimezone(WARSAW).date()
    matches=[r for r in fixtures if r.get("status")=="NS" and r.get("league")==league and r.get("date") in {(day+timedelta(days=x)).isoformat() for x in (-1,0,1)} and same(sport,league,r["home"],e.get("home_team","")) and same(sport,league,r["away"],e.get("away_team",""))]
    return matches[0] if len(matches)==1 else None
def quotes(e,now):
    out={}
    for book in e.get("bookmakers",[]):
        bk=book.get("key")
        if bk not in BOOKS:continue
        for market in book.get("markets",[]):
            mk=market.get("key")
            if mk not in ("totals","btts") or market.get("team") or market.get("suspended_at") or market.get("period") not in (None,"","full","game"):continue
            updated=stamp(market.get("last_update") or book.get("last_update"))
            if not updated or not -timedelta(minutes=5)<=now-updated<=timedelta(hours=1):continue
            for o in market.get("outcomes",[]):
                try:
                    side=o["name"].lower();american=float(o["price"]);point=float(o["point"]) if mk=="totals" else None
                    if not math.isfinite(american) or abs(american)<100:continue
                    price=1+american/100 if american>0 else 1+100/abs(american)
                    seen=stamp(o.get("last_seen_at"))
                    if seen and seen<updated-timedelta(minutes=2):continue
                    if o.get("suspended_at") or o.get("restricted"):continue
                    if not 1<price<=100:continue
                    if mk=="totals" and (side not in ("over","under") or not math.isfinite(point) or point<=0 or point%1!=.5):continue
                    if mk=="btts" and side not in ("yes","no"):continue
                    out.setdefault((mk,side,point),{})[bk]=(price,updated)
                except (KeyError,ValueError,TypeError,AttributeError):continue
    return out
def samples(hist,fixture,sport,now):
    ends=now.astimezone(WARSAW).date().isoformat()
    start=(now.astimezone(WARSAW).date()-timedelta(days=120)).isoformat()
    sets=[]
    for team in (fixture["home"],fixture["away"]):
        rows=[r for r in hist if r.get("league")==fixture["league"] and start<=r["date"]<ends and (same(sport,fixture["league"],r["home"],team) or same(sport,fixture["league"],r["away"],team)) and di.score(r)]
        # minimum 15 actual games per team; one match may appear in both samples.
        rows=sorted(rows,key=lambda r:r["date"],reverse=True)[:20]
        if len(rows)<15:return []
        sets.append(rows)
    return list({(r["date"],r["home"],r["away"]):r for rows in sets for r in rows}.values())
def evaluate(rows,market):
    mk,side,line=market
    ss=[di.score(r) for r in rows]; n=len(ss)
    if not n:return None
    hits=sum((sum(s)>line if side=="over" else sum(s)<line) if mk=="totals" else ((min(s)>0)==(side=="yes")) for s in ss)
    p=hits/n;z=1.96;lower=(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
    return hits,n,lower
def render(root,now=None,fetcher=fetch):
    now=now or datetime.now(timezone.utc)
    token=os.environ.get("PROPLINE_API_KEY","").strip()
    title='<section class="card" style="padding:18px;margin:18px 0"><h2>Porównanie ofert · STS / Superbet / Fortuna</h2>'
    note='<p>Porównanie aktualnych linii z częstością historyczną. To nie jest skalibrowane prawdopodobieństwo przyszłego wyniku. Kursy zmieniają się; brak oferty oznacza brak zweryfikowanych danych.</p>'
    if not token:return title+note+'<p>Brak klucza źródła kursów. Statystyki działają niezależnie.</p></section>'
    hist,data,_,_=adv.matches(root);candidate=[];errors=0
    sources=[("football",b.FOOT_LEAGUES[c],k) for c,k in CODES.items() if c in b.FOOT_LEAGUES]
    for sport,default,key in (("nba","NBA","basketball_nba"),("nhl","NHL","icehockey_nhl")):
        for league in {r["league"] for r in data.get(sport,[])} or {default}:sources.append((sport,league,key))
    days={(now.astimezone(WARSAW).date()+timedelta(days=i)).isoformat() for i in (-1,0,1)}
    for sport,league,key in sources:
        fixtures=[r for r in data.get(sport,[]) if r.get("status")=="NS" and r.get("league")==league and r.get("date") in days]
        if not fixtures:continue
        try:
            for e in fetcher(token,key):
                f=event_match(e,fixtures,sport,league,now)
                if f is None:continue
                rows=samples(hist[sport],f,sport,now)
                if not rows:continue
                for m,books in quotes(e,now).items():
                    result=evaluate(rows,m)
                    if result:
                        hits,n,lower=result
                        candidate.append((lower,f,m,books,hits,n))
        except Exception:
            errors+=1
    selected=[];seen=set()
    for lower,f,m,books,hits,n in sorted(candidate,key=lambda c:c[0],reverse=True):
        k=(f["league"],f["date"],f["home"],f["away"])
        if k in seen:continue
        seen.add(k);selected.append((f,m,books,hits,n))
        if len(selected)==10:break
    body=""
    for f,m,books,hits,n in selected:
        mk,side,line=m;label=("Powyżej" if side=="over" else "Poniżej")+f" {line:g} łącznie" if mk=="totals" else "Obie drużyny strzelą: "+("tak" if side=="yes" else "nie")
        offers=" · ".join(f"{BOOKS[bk]}: {p:.2f} ({dt.astimezone(WARSAW):%H:%M})" for bk,(p,dt) in sorted(books.items()))
        body+=f'<article style="border-top:1px solid #444;padding:12px 0"><strong>{escape(f["home"]+" – "+f["away"])}</strong><p>{escape(f["league"]+" · "+label)} | historycznie {hits}/{n} ({hits/n:.0%})</p><p>{escape(offers)}</p></article>'
    if not body:body="<p>Brak zweryfikowanych ofert z wystarczającą próbą meczów.</p>"
    return title+note+f'<p>Stan: {now.astimezone(WARSAW):%d.%m.%Y %H:%M} · Źródło: PropLine · pominięte błędne zapytania: {errors}</p>'+body+'</section>'
