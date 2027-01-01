"""Static research centre: exact-dated records, chronological models, search and league Elo.
No external services, odds, or future data as training observations.
"""
from collections import defaultdict,deque,Counter
from datetime import date,timedelta
import statistics,math,re
from match_calendar import load,save
from research36 import unpack,result,identity,team_value,TEAM_LINES,market_candidates,match_event
from player_rank38 import player_boxes
from trend_lab import SPORTS
from itertools import groupby

def calendar_rows(out,idx,start,end):
    for month,m in sorted(idx["months"].items()):
        if not start[:7]<=month<=end[:7]:continue
        rows=[]
        for f in sorted(set(m["parts"].values())):
            for a in load(out/"calendar_data"/f):
                r=unpack(month,a,idx["leagues"][a[1]])
                if start<=r["date"]<=end:rows.append(r)
        yield from sorted(rows,key=identity)

def elo(rows,today):
    # League-local rating, not a worldwide ranking. All matches of a day use pre-day ratings.
    ratings=defaultdict(lambda:1500.);games=Counter();last={};names={};trail=defaultdict(lambda:deque(maxlen=12));lastday={}
    for d,rs in groupby(rows,key=lambda r:r["date"]):
        if d>=str(today):break
        diff=Counter();played=Counter();names_day={}
        for r in rs:
            p=result(r)
            if p is None or r["sport"] not in ("football","nba","nhl","volleyball"):continue
            if r["sport"]!="football" and p[0]==p[1]:continue
            h=(r["lid"],r["hid"]);a=(r["lid"],r["aid"])
            if h==a:continue
            # 55-point home adjustment; fixed K, descriptive rather than calibrated.
            expected=1/(1+10**((ratings[a]-ratings[h]-55)/400))
            y=(1 if p[0]>p[1] else 0 if p[0]<p[1] else .5)
            delta=24*(y-expected);diff[h]+=delta;diff[a]-=delta;played[h]+=1;played[a]+=1
            names_day[h]=r["home"];names_day[a]=r["away"]
        for k,v in diff.items():
            ratings[k]+=v;games[k]+=played[k];last[k]=d;names[k]=names_day[k]
            if lastday.get(k)!=d[:7]:trail[k].append([d[:7],round(ratings[k])]);lastday[k]=d[:7]
            else:trail[k][-1][1]=round(ratings[k])
    grouped=defaultdict(list)
    for (lid,tid),rating in ratings.items():
        key=lid,tid
        if games[key]<15 or last[key]<str(today-timedelta(days=365)):continue
        grouped[lid].append({"id":tid,"name":names[key],"rating":round(rating),"games":games[key],"last":last[key],"trend":list(trail[key])})
    return {lid:sorted(rs,key=lambda r:(-r["rating"],r["name"])) for lid,rs in grouped.items()}

class Metrics:
    def __init__(self):self.data={}
    def add(self,k,y,predictions):
        for name,p in predictions.items():
            if p is None or not 0<=p<=1:continue
            v=self.data.setdefault((*k,name),{"n":0,"loss":0.,"bins":defaultdict(lambda:[0,0.,0]),"rare":[0,0.,0.]})
            v["n"]+=1;v["loss"]+=(p-y)**2
            b=v["bins"][min(9,int(p*10))];b[0]+=1;b[1]+=p;b[2]+=int(y)
            if p<=.5:
                v["rare"][0]+=1;v["rare"][1]+=(p-y)**2;v["rare"][2]+=int(y)
    def export(self):
        out=[]
        for (sp,scope,field,model),v in sorted(self.data.items()):
            n=v["n"];rare=v["rare"]
            out.append({"sport":sp,"scope":scope,"field":field,"model":model,"n":n,"brier":round(v["loss"]/n,5),"rare_n":rare[0],"rare_brier":round(rare[1]/rare[0],5) if rare[0] else None,
                        "bins":[{"bin":k,"n":b[0],"predicted":round(b[1]/b[0],4),"actual":round(b[2]/b[0],4)} for k,b in sorted(v["bins"].items())]})
        return out

def estimate(vals):
    if not vals:return None
    return (sum(vals)+.5)/(len(vals)+1)
def weighted(vals):
    w=[.90**i for i in range(len(vals))]
    return (sum(a*b for a,b in zip(w,vals))+.5)/(sum(w)+1)
def earlier(history,today):
    lo=str(date.fromisoformat(today)-timedelta(days=120))
    return [x for x in reversed(history) if lo<=x["date"]<today][:20]
def with_context(base,contexts):
    # Fixed shrinkage toward ordinary recent frequency, not optimized on test days.
    xs=[v for v in contexts if v is not None]
    return (2*base+sum(xs))/(2+len(xs)) if base is not None else None
def sample(r,tid,field,line,allowed=False):
    if allowed:tid=r["aid"] if tid==r["hid"] else r["hid"]
    v=team_value(r,tid,field)
    return int(v>=line) if v is not None else None
def known(items,fn):return [v for x in items if (v:=fn(x)) is not None]
def rest_history(own,today,fn):
    # Exact calendar dates, compare at most two days since previous appearance vs longer.
    days=sorted({x["date"] for x in own},reverse=True)
    if len(days)<2:return []
    gap=(date.fromisoformat(today)-date.fromisoformat(days[0])).days
    if gap<=0:return []
    prior={d:(date.fromisoformat(d)-date.fromisoformat(p)).days for d,p in zip(days,days[1:])}
    return known([x for x in own if x["date"] in prior and (prior[x["date"]]<=2)==(gap<=2)],fn)

def test_models(rows,today,boxes):
    start=str(today-timedelta(days=90));till=str(today)
    hist=defaultdict(lambda:deque(maxlen=80));lc=defaultdict(Counter);m=Metrics()
    # Deduplicated exact calendar rows only, chronological by whole day.
    for d,group in groupby(rows,key=lambda r:r["date"]):
        if d>=till:break
        rs=[r for r in group if result(r) is not None]
        for r in rs:
            if d<start:continue
            h,a=(r["lid"],r["hid"]),(r["lid"],r["aid"])
            g1,g2=earlier(hist[h],d),earlier(hist[a],d)
            if len(g1)>=15 and len(g2)>=15:
                rr={**r,"as_of":d}
                for code,_,hits,n,lower,an,bn in market_candidates(rr,g1,g2,risk=True):
                    y=match_event(code,r)
                    if y is None:continue
                    combined=sorted({identity(x):x for x in g1+g2}.values(),key=identity,reverse=True)
                    vals=known(combined,lambda x:match_event(code,x));base=estimate(vals)
                    at_home=known([x for x in g1 if x["hid"]==r["hid"]],lambda x:match_event(code,x))
                    at_away=known([x for x in g2 if x["aid"]==r["aid"]],lambda x:match_event(code,x))
                    ctx=estimate(at_home+at_away) if min(len(at_home),len(at_away))>=5 else None
                    m.add((r["sport"],"mecz",code),y,{"history":base,"weighted":weighted(vals),"context":with_context(base,[ctx])})
            for side,own,opp,tid,oid in (("home",g1,g2,r["hid"],r["aid"]),("away",g2,g1,r["aid"],r["hid"])):
                if len(own)<15:continue
                for field,line,_ in TEAM_LINES.get(r["sport"],[]):
                    y=sample(r,tid,field,line)
                    vals=known(own,lambda x:sample(x,tid,field,line))
                    if y is None or len(vals)<15:continue
                    side_vals=known([x for x in own if x["hid" if side=="home" else "aid"]==tid],lambda x:sample(x,tid,field,line))
                    allowed=known(opp,lambda x:sample(x,oid,field,line,True))
                    base=estimate(vals)
                    rest=rest_history(own,d,lambda x:sample(x,tid,field,line))
                    ctx=with_context(base,[estimate(side_vals) if len(side_vals)>=5 else None,estimate(allowed) if len(allowed)>=15 else None,estimate(rest) if len(rest)>=5 else None])
                    m.add((r["sport"],"drużyna",field+" ≥ "+str(line)),y,{"history":base,"weighted":weighted(vals),"context":ctx})
        for r in rs:
            for tid in (r["hid"],r["aid"]):hist[(r["lid"],tid)].append(r)
    # Exact NBA boxes, same club only, fixed lines; no inferred opponent player positions.
    from player_rank38 import LINES
    ph=defaultdict(lambda:deque(maxlen=60))
    for day,bs in groupby(sorted(boxes.items()),key=lambda x:x[0][0]):
        if day>=till:break
        pending=[]
        for k,b in bs:
            for (team,p),x in b["players"].items():
                if x["minutes"]<=0:continue
                key=(team,p);venue="home" if team==k[2] else "away";histories=[v for v in reversed(ph[key]) if v[0]>=str(date.fromisoformat(day)-timedelta(days=120))][:20]
                if day>=start and len(histories)>=15 and statistics.mean(t[2]["minutes"] for t in histories)>=12:
                    for field,(_,lines) in LINES.items():
                        if field not in x["v"]:continue
                        for line in lines:
                            vals=[int(v[2]["v"][field]>=line) for v in histories if field in v[2]["v"]]
                            if len(vals)<15:continue
                            loc=[int(v[2]["v"][field]>=line) for v in histories if v[1]==venue and field in v[2]["v"]]
                            base=estimate(vals);y=int(x["v"][field]>=line)
                            m.add(("nba","zawodnik",field+" ≥ "+str(line)),y,{"history":base,"weighted":weighted(vals),"context":with_context(base,[estimate(loc) if len(loc)>=5 else None])})
                pending.append((key,(day,venue,x)))
        for key,x in pending:ph[key].append(x)
    return m.export()

def search_index(out,today=None):
    data=[]; anomalies=defaultdict(list)
    for sp in SPORTS:
        idx=load(out/"trend_data"/(sp+".json"))
        for f in idx.get("files",[]):
            for e in load(out/"trend_data"/f["file"]).get("entities",[]):
                data.append({"sport":sp,"country":f.get("country","Other"),"league":e["league"],"name":e["name"],"id":e["id"],"n":e["total"],"last":e["games"][0]["date"]})
                rs=e["games"][:20]
                if today is None or len(rs)<20 or rs[0]["date"]<str(today-timedelta(days=45)) or any(r.get("date_basis") for r in rs):continue
                for field in set.intersection(*(set(r["v"]) for r in rs)):
                    values=[r["v"][field] for r in rs]
                    if any(type(v) not in (int,float) or not math.isfinite(v) for v in values):continue
                    a=statistics.mean(values[:5]);b=statistics.mean(values[5:]);sd=statistics.pstdev(values[5:])
                    if sd<=0 or abs(a-b)<sd:continue
                    anomalies[sp].append({"sport":sp,"country":f.get("country","Other"),"league":e["league"],"name":e["name"],"id":e["id"],"field":field,"recent5":round(a,2),"prior15":round(b,2),"delta":round(a-b,2),"score":round(abs(a-b)/sd,2),"last":rs[0]["date"]})
    return data,{s:sorted(rs,key=lambda r:-r["score"])[:30] for s,rs in anomalies.items()}

def build(root,out,idx,today=None):
    today=today or date.fromisoformat(idx["checked"])
    folder=out/"studio_data";folder.mkdir(exist_ok=True)
    start=str(today-timedelta(days=1095));end=str(today+timedelta(days=14))
    ratings=elo(calendar_rows(out,idx,start,str(today)),today)
    leagues=[]
    for lid,rs in ratings.items():
        l=idx["leagues"][lid];save(folder/(lid+".json"),rs);leagues.append({"id":lid,"name":l["name"],"sport":l["sport"],"country":l.get("country","Other"),"n":len(rs)})
    recent=list(calendar_rows(out,idx,str(today-timedelta(days=240)),end))
    boxes=player_boxes(root,recent,today)
    benchmarks=test_models(recent,today,boxes)
    search,anomalies=search_index(out,today);save(folder/"search.json",search);save(folder/"anomalies.json",anomalies)
    save(folder/"models.json",benchmarks)
    # One report for each data source and daily forecast state; no fabricated quotas.
    tri=load(out/"triangle_data/index.json")
    research=load(out/"research36_report.json")
    risk=load(out/"risk39.json")
    risk_periods={}
    for days in (7,30,90):
        days_rows=[p for d,ps in risk.get("journal",{}).items() if str(today-timedelta(days=days-1))<=d<=str(today) for p in ps]
        risk_periods[str(days)]=dict(Counter(p.get("status","pending") for p in days_rows))
    quality=[{"name":l["name"],"sport":l["sport"],"country":l.get("country","Other"),**{k:l.get("coverage",{}).get(k) for k in ("finished","detailed","upcoming","first_result","last_result","last_detail","last_fixture","conflicts")}} for l in idx["leagues"].values()]
    save(folder/"index.json",{"date":str(today),"elo_from":start,"leagues":sorted(leagues,key=lambda v:(v["sport"],v["name"])),
        "profiles":len(search),"coverage":idx.get("coverage",{}),"league_quality":quality,"models":len(benchmarks),"test_from":str(today-timedelta(days=90)),
        "risk_summary":risk.get("summary",{}),"risk_periods":risk_periods,"journal":research.get("journal",{}),"triangle_reports":tri.get("reports",{}),
        "sources":research.get("diagnostics",{}).get("sources",[]),"pending":research.get("diagnostics",{}).get("overdue",0)})
    print("Studio 4.0:",len(search),"profiles,",len(leagues),"rating leagues,",len(benchmarks),"model comparisons")
