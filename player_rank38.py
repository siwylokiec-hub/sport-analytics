"""Chronological NBA player event preview and exact-box settlement (no external calls)."""
from collections import defaultdict
from datetime import date,timedelta
import math,json
from match_calendar import load
from daily_insights import wilson

LINES={
    "pts":("Punkty",(10,15,20,25,30,35)),
    "reb":("Zbiórki",(3,5,7,10,12)),
    "ast":("Asysty",(3,5,7,10)),
    "fg3m":("Trafione trójki",(1,2,3,4)),
    "stl":("Przechwyty",(1,2)),
    "blk":("Bloki",(1,2)),
    "pra":("Punkty + zbiórki + asysty",(15,20,25,30,35,40)),
    "pts_reb":("Punkty + zbiórki",(15,20,25,30)),
    "pts_ast":("Punkty + asysty",(15,20,25,30)),
    "reb_ast":("Zbiórki + asysty",(5,8,10,15)),
}
def valid(v):
    return type(v) in (int,float) and math.isfinite(v) and v>=0
def match_key(r):
    return (r["date"],r["league"],r["home"],r["away"],r["score"])
def player_boxes(root,rows,today):
    """Match only exact league/date/teams/score. Validate complete team points and minutes."""
    known={match_key(r):r for r in rows if r["sport"]=="nba" and r["status"] in ("FT","AOT","AP") and r["score"]}
    out={};ambiguous=set()
    years={date.fromisoformat(k[0]).year-(date.fromisoformat(k[0]).month<7) for k in known}
    for year in sorted(years):
        db=load(root/"player_logs"/f"nba-{year}.json")
        cols=db.get("columns",[])
        if not {"team","player","pts","minutes"}<=set(cols) or len(cols)!=len(set(cols)):continue
        for key,raw in db.get("games",{}).items():
            try:k=tuple(json.loads(key))
            except (TypeError,ValueError):continue
            if k not in known or k[0]>str(today) or k in ambiguous or not isinstance(raw,list):continue
            if not raw or any(not isinstance(x,list) or len(x)!=len(cols) for x in raw):continue
            box=[dict(zip(cols,x)) for x in raw]
            if any(not isinstance(x["player"],str) or not x["player"].strip() or x["team"] not in k[2:4] for x in box):continue
            if len({(x["player"].casefold(),x["team"]) for x in box})!=len(box):continue
            try:scores=tuple(map(int,k[4].split(":")))
            except ValueError:continue
            if len(scores)!=2:continue
            good=True;minutes=[]
            for team,score in zip(k[2:4],scores):
                part=[x for x in box if x["team"]==team]
                if not part or any(not valid(x["pts"]) or not valid(x["minutes"]) for x in part):good=False;break
                mn=sum(x["minutes"] for x in part);minutes.append(mn)
                if sum(x["pts"] for x in part)!=score or mn<238 or abs(mn-240-25*round((mn-240)/25))>2:good=False;break
            if not good or abs(minutes[0]-minutes[1])>2:continue
            players={}
            for x in box:
                v={f:x[f] for f in LINES if valid(x.get(f)) and float(x[f]).is_integer()}
                for name,fs in (("pra",("pts","reb","ast")),("pts_reb",("pts","reb")),("pts_ast",("pts","ast")),("reb_ast",("reb","ast"))):
                    if all(f in v for f in fs):v[name]=sum(v[f] for f in fs)
                players[(x["team"],x["player"].casefold())]={"name":x["player"],"minutes":x["minutes"],"v":v}
            if k in out and out[k]["players"]!=players:out.pop(k);ambiguous.add(k);continue
            out[k]={"players":players,"source":db.get("source") or db.get("additional_source") or ""}
    return out

def history(boxes,today):
    g=defaultdict(list)
    lo=str(today-timedelta(days=120))
    for k,b in sorted(boxes.items()):
        if not lo<=k[0]<str(today):continue
        for (team,p),x in b["players"].items():
            if x["minutes"]>0:g[p].append((k[0],team,x))
    return g

def candidates(r,groups,today,make_pick,risk=False):
    """Same-team last 20 appearances, min 15 measured, recent observed team.
    No lineup, injury, or guaranteed participation claim."""
    if r["sport"]!="nba":return []
    out=[]
    for p,g in groups.items():
        last=g[-1];team=last[1]
        if team not in (r["home"],r["away"]) or last[0]<str(today-timedelta(days=7)):continue
        recent=g[-20:]
        if len(recent)<15 or any(x[1]!=team for x in recent):continue
        if sum(x[2]["minutes"] for x in recent)/len(recent)<12:continue
        side="home" if team==r["home"] else "away";name=last[2]["name"]
        for field,(label,lines) in LINES.items():
            vals=[x[2]["v"][field] for x in recent if field in x[2]["v"]]
            if len(vals)<15:continue
            opts=[]
            for line in lines:
                for direction in ("over","under"):
                    hits=sum(v>=line if direction=="over" else v<line for v in vals);n=len(vals);lower=wilson(hits,n)
                    if not risk and (hits/n<.65 or lower<.50):continue
                    txt=f"{name} — {label}: "+(f"min. {line}" if direction=="over" else f"poniżej {line}")
                    opts.append(make_pick(r,f"player_{field}_{direction}_{line}",txt,hits,n,lower,0,0,scope="player",player=name,player_key=p,team=team,side=side,field=field,line=line,direction=direction,average=round(sum(vals)/n,2),last_seen=last[0],minutes_avg=round(sum(x[2]["minutes"] for x in recent)/len(recent),1),participation="Drużyna z ostatnich występów; skład i udział niepotwierdzone."))
            if risk:out.extend(opts)
            elif opts:out.append(max(opts,key=lambda x:(x["rank_score"],x["rate"],x["sample"],x["market_code"])))
    return out

def observed(boxes,r,p):
    box=boxes.get(match_key(r))
    if not box:return None,None,"Brak kompletnego protokołu zawodników."
    player=box["players"].get((p.get("team"),p.get("player_key")))
    if not player:return None,None,"Brak zawodnika w potwierdzonym protokole; udział niepotwierdzony."
    if player["minutes"]<=0:return None,box["source"],"Potwierdzone zero minut."
    v=player["v"].get(p["field"])
    if v is None:return None,None,"Brak potwierdzonej statystyki zawodnika."
    return v,box["source"],None
