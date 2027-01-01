"""Directed triangle archive and chronological, held-out statistical evaluation."""
import re, json, hashlib, math
from collections import defaultdict, Counter, deque
from datetime import date, datetime, timedelta
from itertools import groupby
from zoneinfo import ZoneInfo
from pathlib import Path
from htft_data import pair, valid_ht
from triangle_sources import collect, refresh, save, read, CREDITS, identity
from league_catalog import country_for
from football_deep import CREDITS as DEEP_CREDITS
ROOT=Path(__file__).resolve().parent
FEATURES=["form_home","form_away","h2h","month","near_date","annual","referee","round","triangle"]
TARGETS=("HTFT","WFB")
def minute(s):
    m=re.fullmatch(r"(\d+)(?:\+(\d+))?",str(s))
    if not m:return None
    a,b=int(m[1]),int(m[2] or 0)
    return (a,b) if 0<a<=120 and b<=30 else None
def labels(r):
    ft=pair(r.get("score"));ht=pair(r.get("half_time"))
    if ft is None:return {"HTFT":None,"WFB":None}
    win=0 if ft[0]>ft[1] else 1 if ft[1]>ft[0] else None
    half=0 if ht and ht[0]>ht[1] else 1 if ht and ht[1]>ht[0] else None
    htlabel=("" if win is None or half is None or win==half else ("2/1" if win==0 else "1/2")) if valid_ht(ht,ft) else None
    first=None
    groups=r.get("scorer_list")
    if isinstance(groups,list) and len(groups)==2 and all(isinstance(g,list) and len(g)==n and all(isinstance(x,dict) and minute(x.get("minute")) is not None for x in g) for g,n in zip(groups,ft)):
        events=sorted((minute(x["minute"]),i) for i,g in enumerate(groups) for x in g)
        # Match halftime counts when available; reject contradictory logs.
        actual_ht=tuple(sum(i==j and t[0]<=45 for t,i in events) for j in (0,1))
        if events and (not valid_ht(ht,ft) or actual_ht==ht):
            earliest={side for tm,side in events if tm==events[0][0]}
            if len(earliest)==1:first=next(iter(earliest))
    # OpenLigaDB records the running score, a stronger source than timestamps.
    events=r.get("goal_events")
    if r.get("goals_complete") is True and isinstance(events,list) and len(events)==sum(ft) and events:
        scores=[pair(x.get("score")) if isinstance(x,dict) else None for x in events]
        if all(x is not None for x in scores) and scores[-1]==ft and all((b[0]-a[0],b[1]-a[1]) in ((1,0),(0,1)) for a,b in zip([(0,0)]+scores,scores)):
            first=0 if scores[0]==(1,0) else 1
    if first is None:
        if ft[0] and not ft[1]:first=0
        elif ft[1] and not ft[0]:first=1
        elif valid_ht(ht,ft) and ht[0] and not ht[1]:first=0
        elif valid_ht(ht,ft) and ht[1] and not ht[0]:first=1
    wfb="" if win is None else None if first is None else "" if win==first else ("2/1" if win==0 else "1/2")
    return {"HTFT":htlabel,"WFB":wfb}
def edge(r):
    if r.get("season_known") is False:return None
    labs=r["labels"]
    kinds=[t for t in TARGETS if labs[t]]
    if not kinds:return None
    winner,loser=(r["home_id"],r["away_id"]) if labs[kinds[0]]=="2/1" else (r["away_id"],r["home_id"])
    return winner,loser,kinds
def compact(r):
    return {**{k:r.get(k) for k in ("date","home","away","score","half_time","labels","source","detail_source","round","referee","stats_home","stats_away","season_known","partial_goal_only")},**{k:r[k] for k in ("goal_events","goal_minutes","scorer_list","goals_complete","date_basis","venue","city","attendance","attribution","license","kickoff_utc") if k in r and r[k] is not None}}
def paths(graph,winner,loser):
    # Existing loser -> third -> winner; fixture winner -> loser closes it.
    for middle in graph.get(loser,{}):
        if middle in (winner,loser):continue
        for e1 in graph[loser][middle]:
            for e2 in graph.get(middle,{}).get(winner,[]):
                yield middle,e1,e2
def classify(edges):
    kinds=[set(edge(r)[2]) for r in edges]
    result=[t for t in TARGETS if all(t in k for k in kinds)]
    if not result and all(kinds):result.append("MIXED")
    return result
def cycles_and_graph(rows):
    graph=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    cycles=[]
    for _,dayrows in groupby(rows,key=lambda r:r["date"]):
        dayrows=list(dayrows)
        for r in dayrows:
            e=edge(r)
            if not e:continue
            w,l,_=e;g=graph[(r["league"],r["season"])]
            for middle,a,b in paths(g,w,l):
                # chronological closure; ordering of first two edges is
                # explicitly recorded (both existed before closure).
                if a["date"]==b["date"]:continue
                cycles.append({"league":r["league"],"season":r["season"],"types":classify([a,b,r]),"chain":[l,middle,w,l],"chain_names":[a["home"] if a["home_id"]==l else a["away"],a["home"] if a["home_id"]==middle else a["away"],r["home"] if r["home_id"]==w else r["away"],a["home"] if a["home_id"]==l else a["away"]],"games":[compact(a),compact(b),compact(r)],"closed":r["date"],"first_two_chronological":a["date"]<b["date"]})
        for r in dayrows:
            e=edge(r)
            if e:graph[(r["league"],r["season"])][e[0]][e[1]].append(r)
    return cycles,graph
def rates(rows):
    result={"detailed":sum(bool(r.get("stats_home") and r.get("stats_away") and any(k in r["stats_home"] and k in r["stats_away"] for k in ("shots","corners","foul_events","yellow_cards","xg"))) for r in rows),"goal_sequences":sum(bool(r.get("goals_complete") or r.get("scorer_list")) for r in rows),"total":len(rows),"goals":sum(sum(pair(r["score"]) or (0,0)) for r in rows),"both_score":sum(bool(a and b) for r in rows if (p:=pair(r["score"])) for a,b in [p]),"complete_matches":sum(not r.get("partial_goal_only") for r in rows)}
    for t in TARGETS:
        values=[r["labels"][t] for r in rows if r["labels"][t] is not None]
        result[t]={"coverage":len(values)/len(rows) if rows else 0,"n":len(values),"hits":sum(bool(v) for v in values),"1/2":values.count("1/2"),"2/1":values.count("2/1")}
    return result
def sample_rate(rs,t,base):
    vals=[r["labels"][t] for r in rs if r["labels"][t] is not None]
    return (sum(bool(x) for x in vals)+20*base)/(len(vals)+20),len(vals)
def model_features(rows,fixtures):
    """Compute each feature before ingesting the entire match day."""
    data={t:[] for t in TARGETS}; predictions=[]
    leagues=defaultdict(list); teams=defaultdict(lambda:deque(maxlen=20)); pairs=defaultdict(list)
    months=defaultdict(list); dates=defaultdict(list); referees=defaultdict(list); rounds=defaultdict(list)
    graph=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    lc=defaultdict(Counter)
    def features(r,t):
        league=r["league"];h,a=r["home_id"],r["away_id"];d=date.fromisoformat(r["date"])
        counts=lc[(league,r["season"],t)] if t=="WFB" else lc[(league,t)];n=counts["n"]
        if r.get("season_known") is False or r.get("partial_goal_only"):return None
        if n<50 or (t=="WFB" and n/max(1,counts["total"])<.98):return None
        base=(counts["hit"]+.5)/(n+1)
        home,hn=sample_rate(teams[(league,h)],t,base);away,an=sample_rate(teams[(league,a)],t,base)
        if min(hn,an)<15:return None
        near=[]
        for delta in range(-7,8):
            md=(date(2000,d.month,d.day)+timedelta(days=delta)).strftime("%m-%d")
            near+=dates[(league,md)]
        g=graph[(league,r["season"])]
        pth=any(t in edge(x)[2] and t in edge(y)[2] for w,l in ((h,a),(a,h)) for _,x,y in paths(g,w,l))
        annual=[z for z in near if z["date"][:4]!=str(d.year) and (h in (z["home_id"],z["away_id"]) or a in (z["home_id"],z["away_id"]))]
        series=[pairs[(league,*sorted((h,a)))],months[(league,d.month)],near,annual,
                referees[(league,r.get("referee"))] if r.get("referee") else [],
                rounds[(league,str(r.get("round")))] if r.get("round") else []]
        vals=[home,away]+[sample_rate(s,t,base)[0] for s in series]+[float(pth)]
        # Feature rates centered on league base; missing rates equal baseline.
        x=[v-base for v in vals[:-1]]+[vals[-1]]
        return {"x":x,"base":base,"n":n,"form":[hn,an],"triangle":pth,"league":league}
    def ingest(r):
        if r.get("season_known") is False or r.get("partial_goal_only"):return
        league=r["league"];h,a=r["home_id"],r["away_id"];d=date.fromisoformat(r["date"])
        for t in TARGETS:
            c=lc[(league,r["season"],t)] if t=="WFB" else lc[(league,t)];c["total"]+=1
            if r["labels"][t] is not None:
                c["n"]+=1;c["hit"]+=bool(r["labels"][t])
        teams[(league,h)].append(r);teams[(league,a)].append(r)
        pairs[(league,*sorted((h,a)))].append(r);months[(league,d.month)].append(r);dates[(league,d.strftime("%m-%d"))].append(r)
        if r.get("referee"):referees[(league,r["referee"])].append(r)
        if r.get("round"):rounds[(league,str(r["round"]))].append(r)
        e=edge(r)
        if e:graph[(league,r["season"])][e[0]][e[1]].append(r)
    for d,rr in groupby(rows,key=lambda r:r["date"]):
        rr=list(rr)
        for r in rr:
            for t in TARGETS:
                if r.get("partial_goal_only") or r["labels"][t] is None:continue
                f=features(r,t)
                if f:data[t].append((d,f,int(bool(r["labels"][t]))))
        for r in rr:ingest(r)
    for r in fixtures:
        g=graph[(r["league"],r["season"])]
        candidates=[]
        for w,l,direction in ((r["home_id"],r["away_id"],"2/1"),(r["away_id"],r["home_id"],"1/2")):
            for middle,a,b in paths(g,w,l):
                if a["date"]==b["date"]:continue
                candidates.append({"direction":direction,"middle":middle,"first_two_chronological":a["date"]<b["date"],"games":[compact(a),compact(b)],"types":sorted(set(edge(a)[2])&set(edge(b)[2])) or ["MIXED"]})
        predictions.append({"fixture":r,"paths":candidates,"features":{t:features(r,t) for t in TARGETS}})
    return data,predictions
def fit(train,cols):
    import numpy as np
    x=np.array([[f["x"][i] for i in cols] for _,f,_ in train],dtype=float)
    y=np.array([v for _,_,v in train],dtype=float)
    o=np.array([math.log(f["base"]/(1-f["base"])) for _,f,_ in train])
    # Penalized logistic regression with league rate as an offset; no preassigned signal weights.
    w=np.zeros(len(cols))
    for _ in range(35):
        p=1/(1+np.exp(-np.clip(o+x@w,-30,30)))
        grad=x.T@(p-y)+2*w
        hessian=x.T@((p*(1-p))[:,None]*x)+2*np.eye(len(cols))
        step=np.linalg.solve(hessian,grad);w-=step
        if np.max(np.abs(step))<1e-6:break
    return [float(v) for v in w]
def prob(f,w,cols):
    z=math.log(f["base"]/(1-f["base"]))+sum(f["x"][i]*a for i,a in zip(cols,w))
    return 1/(1+math.exp(-max(-30,min(30,z))))
def evaluate(data):
    cols=list(range(len(FEATURES)))
    if len(data)<1000:return {"active":False,"n":len(data),"reason":"Za mało obserwacji (minimum 1000)."}
    cutoff=data[int(len(data)*.7)][0]
    train=[x for x in data if x[0]<cutoff];test=[x for x in data if x[0]>=cutoff]
    if len(test)<200 or sum(x[2] for x in train)<30 or sum(x[2] for x in test)<10:
        return {"active":False,"n":len(data),"reason":"Za mało zdarzeń w rozdzielonych próbach."}
    def brier(w,cs):return sum((prob(f,w,cs)-y)**2 for _,f,y in test)/len(test)
    baseline=sum((f["base"]-y)**2 for _,f,y in test)/len(test)
    weights=fit(train,cols);score=brier(weights,cols)
    criteria={}
    for i,name in enumerate(FEATURES):
        reduced=[j for j in cols if j!=i]
        criteria[name]={"coefficient":weights[i],"brier_without":brier(fit(train,reduced),reduced),"single_brier":brier(fit(train,[i]),[i])}
    # Paired, day-block bootstrap; require both meaningful relative gain
    # and positive lower bound. Tiny differences are not evidence of improvement.
    import numpy as np
    by_day=defaultdict(list)
    for d,f,y in test:by_day[d].append((f["base"]-y)**2-(prob(f,weights,cols)-y)**2)
    arr=np.array([[sum(v),len(v)] for v in by_day.values()],dtype=float)
    rng=np.random.default_rng(31)
    samples=[]
    for _ in range(500):
        block=arr[rng.integers(len(arr),size=len(arr))].sum(axis=0)
        samples.append(float(block[0]/block[1]))
    lower=float(np.quantile(samples,.025));gain=(baseline-score)/baseline if baseline else 0
    active=gain>=.001 and lower>0
    path_rates={}
    for key,flag in (("path",True),("no_path",False)):
        group=[y for _,f,y in test if bool(f.get("triangle"))==flag]
        path_rates[key]={"n":len(group),"hits":sum(group),"rate":sum(group)/len(group) if group else None}
    return {"active":active,"relative_gain":gain,"gain_ci_low":lower,"n":len(data),"train":len(train),"test":len(test),"test_from":cutoff,"test_hits":sum(y for _,_,y in test),
            "brier":score,"baseline_brier":baseline,"criteria":criteria,"path_rates":path_rates,"weights":weights,"reason":"Model eksperymentalny; poprawa w chronologicznej próbie." if active else "Brak dostatecznie wiarygodnej poprawy względem średniej ligowej."}
def journal(root,preds,rows,today):
    p=root/"triangle_journal.json";db=read(p);entries=db.get("entries",{})
    look={identity(r):r for r in rows}
    for r in entries.values():
        ix=tuple(r["identity"])
        actual=look.get(ix)
        if actual and actual["date"]>=r["issued"] and r["actual"] is None and actual["labels"][r["target"]] is not None:r["actual"]=int(bool(actual["labels"][r["target"]]))
    for p0 in preds:
        r=p0["fixture"]
        for t,m in p0["models"].items():
            if m.get("probability") is None:continue
            ix=identity(r)
            key=hashlib.sha256(json.dumps([str(today),ix,t],ensure_ascii=False).encode()).hexdigest()[:24]
            entries.setdefault(key,{"issued":str(today),"identity":ix,"home":r["home"],"away":r["away"],"target":t,"probability":m["probability"],"baseline":m["baseline"],"active":m["active"],"features":m.get("features",{}),"actual":None})
    save(p,{"entries":entries})
    return sorted(entries.values(),key=lambda x:(x["issued"],x["identity"][2]),reverse=True)
def recent_reversals(rows,today):
    """Deduplicate by league, actual date and teams, independent of season labels.
    Only positive, non-contradictory confirmed events enter this descriptive feed."""
    lower=str(today-timedelta(days=89)); upper=str(today)
    events=[];older_count=0
    # The complete archive can have hundreds of thousands of records. Process
    # a single date at a time; stop when the historical preview is filled.
    sorted_rows=sorted(rows,key=lambda r:r["date"],reverse=True)
    for day,day_rows in groupby(sorted_rows,key=lambda r:r["date"]):
        if day>upper:continue
        if day<lower and older_count>=200:break
        grouped=defaultdict(list)
        for r in day_rows:
            grouped[(r["league"],r["home_id"],r["away_id"])].append(r)
        for group in grouped.values():
            if len({r.get("score") for r in group})!=1:continue
            confirmed={}
            for t in TARGETS:
                known={r["labels"][t] for r in group if r["labels"][t] is not None}
                if len(known)==1 and next(iter(known)) in ("1/2","2/1"):confirmed[t]=next(iter(known))
            if not confirmed:continue
            # Both event definitions must agree on final winner.
            if len(set(confirmed.values()))!=1:continue
            r=max(group,key=lambda r:(sum(r["labels"].get(t)==v for t,v in confirmed.items()),not r.get("partial_goal_only"),bool(r.get("half_time"))))
            ft=pair(r["score"]);direction=next(iter(confirmed.values()))
            if not ft or (direction=="1/2" and ft[0]>=ft[1]) or (direction=="2/1" and ft[0]<=ft[1]):continue
            hts={x["half_time"] for x in group if valid_ht(pair(x.get("half_time")),ft)}
            if len(hts)>1:confirmed.pop("HTFT",None)
            if not confirmed:continue
            sources={}
            for t,v in confirmed.items():
                src=next((x for x in group if x["labels"].get(t)==v and (x.get("detail_source") or x.get("source"))),r)
                sources[t]=(src.get("source") or src.get("detail_source") or "") if t=="HTFT" else (src.get("detail_source") or src.get("source") or "")
            events.append({"date":r["date"],"country":country_for(r["league"]),"league":r["league"],"home":r["home"],"away":r["away"],"score":r["score"],"half_time":next(iter(hts)) if len(hts)==1 else None,"labels":confirmed,"winner":r["away"] if direction=="1/2" else r["home"],"sources":sources})
            if day<lower:older_count+=1
    events.sort(key=lambda r:(r["date"],r["league"],r["home"],r["away"]),reverse=True)
    in_window=[r for r in events if r["date"]>=lower]
    older=[r for r in events if r["date"]<lower][:200]
    return {"checked":upper,"from":lower,"last_event":events[0]["date"] if events else None,"last_result":max((r["date"] for r in rows if r["date"]<=upper and not r.get("partial_goal_only")),default=None),"recent_count":len(in_window),"published_count":len(in_window)+len(older),"events":in_window+older}

def build(root,output,today=None):
    today=today or datetime.now(ZoneInfo("Europe/Warsaw")).date()
    rows,fixtures,sources=collect(root,output,today)
    for r in rows:r["labels"]=labels(r)
    cycles,graph=cycles_and_graph(rows)
    data,preds=model_features([r for r in rows if r["date"]<str(today)],fixtures)
    reports={t:evaluate(data[t]) for t in TARGETS}
    for p in preds:
        models={}
        for t,f in p.pop("features").items():
            if not f:models[t]={"probability":None};continue
            report=reports[t];active=report["active"]
            models[t]={"probability":prob(f,report["weights"],list(range(len(FEATURES)))) if active else f["base"],"baseline":f["base"],"active":active,"form":f["form"],"n":f["n"],"features":dict(zip(FEATURES,f["x"]))}
        p["models"]=models
    archive=journal(root,preds,rows,today)
    # Counts of fixtures, not paths; one fixture may contain multiple path types.
    tri_summary={"open_fixtures":sum(bool(p["paths"]) for p in preds),
        "open_by_type":{t:sum(any(t in path["types"] for path in p["paths"]) for p in preds) for t in ("HTFT","WFB","MIXED")},
        "closed_30":sum(str(today-timedelta(days=29))<=c["closed"]<=str(today) for c in cycles)}
    report_path=root/"triangle_backtests.json"; report_history=read(report_path)
    report_history.setdefault(str(today)+" · 3.7",reports);save(report_path,report_history)
    save(output/"recent_reversals.json",recent_reversals(rows,today))
    folder=output/"triangle_data";folder.mkdir()
    leagues=defaultdict(list);cl=defaultdict(list)
    for r in rows:leagues[r["league"]].append(r)
    for r in fixtures:leagues.setdefault(r["league"],[])
    for c in cycles:cl[c["league"]].append(c)
    index=[]
    for league,rr in sorted(leagues.items()):
        key=hashlib.sha256(league.encode()).hexdigest()[:16]
        teams=defaultdict(list);years=defaultdict(list);months=defaultdict(list);refs=defaultdict(list);rounds=defaultdict(list)
        for r in rr:
            for team in (r["home_id"],r["away_id"]):teams[team].append(r)
            years[r["season"]].append(r);months[r["date"][5:7]].append(r)
            if r.get("referee"):refs[r["referee"]].append(r)
            if r.get("round"):rounds[str(r["round"])].append(r)
        def team_rates(team,g):
            totals=rates(g);scores=[(r["score"],r["home_id"]==team) for r in g if not r.get("partial_goal_only")]
            ss=[p if home else p[::-1] for v,home in scores if (p:=pair(v))]
            totals.update(wins=sum(a>b for a,b in ss),draws=sum(a==b for a,b in ss),losses=sum(a<b for a,b in ss),goals_for=sum(a for a,b in ss),goals_against=sum(b for a,b in ss))
            return totals
        prof=[{"id":team,"name":next(r["home"] if r["home_id"]==team else r["away"] for r in reversed(g)),"all":team_rates(team,g),"last15":team_rates(team,g[-15:]),"last20":team_rates(team,g[-20:])} for team,g in teams.items()]
        save(folder/(key+".json"),{"league":league,"teams":sorted(prof,key=lambda x:x["name"]),"cycles":cl[league],"years":{k:rates(v) for k,v in years.items()},"months":{k:rates(v) for k,v in months.items()},"referees":{k:rates(v) for k,v in refs.items()},"rounds":{k:rates(v) for k,v in rounds.items()},"match_files":{yr:key+"-"+hashlib.sha256(yr.encode()).hexdigest()[:10]+".json" for yr in years}})
        for yr,rs in years.items():
            save(folder/(key+"-"+hashlib.sha256(yr.encode()).hexdigest()[:10]+".json"),{"matches":[{**compact(r),"home_id":r["home_id"],"away_id":r["away_id"],"season":r["season"]} for r in rs]})
        # league metadata stays small; results are loaded on demand
        index.append({"league":league,"country":country_for(league),"id":key,"first":rr[0]["date"] if rr else None,"last":rr[-1]["date"] if rr else None,"counts":rates(rr),"cycles":len(cl[league]),"fixtures":sum(f["league"]==league for f in fixtures)})
    save(folder/"index.json",{"checked":str(today),"counts":rates(rows),"leagues":index,"cycles":len(cycles),"activity":tri_summary,"source_status":sources,"credits":CREDITS+DEEP_CREDITS,"reports":reports,"report_history":report_history,"fixtures":preds,"journal":archive})
    from sports_coverage import build as coverage_build
    coverage_build(root,output,today)
    print("Triangle lab:",len(rows),"matches",len(index),"leagues",len(cycles),"cycles",len(fixtures),"future fixtures")
if __name__=="__main__":
    refresh(ROOT,datetime.now(ZoneInfo("Europe/Warsaw")).date())


