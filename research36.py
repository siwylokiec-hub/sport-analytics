"""Sport Analytics 3.6: chronological, local-only evaluation and immutable daily journal."""
from collections import defaultdict, deque, Counter
from datetime import date,datetime,timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import math, json, re
import player_rank38 as pr
import risk39
from daily_insights import wilson, event, MARKETS
from match_calendar import load, save, FINISHED
from research37 import quality, weight, blend, calibration_losses, MIN_CALIBRATION, WEIGHTS

# Existing fixed markets, not bookmaker lines. No outcome-winner market.
MATCH_MARKETS={**MARKETS,"volleyball":[("v_o35","Łącznie minimum 4 sety"),("v_o45","Łącznie 5 setów")],
               "tennis":[("t_o25","Łącznie minimum 3 sety")] }
TEAM_LINES={"football":[("for",1,"Gole"),("for",2,"Gole"),("corners",5,"Rzuty rożne"),("shots",10,"Strzały"),("accurate_shots",4,"Strzały celne"),("yellow_cards",2,"Żółte kartki"),("foul_events",10,"Faule"),("corners",7,"Rzuty rożne"),("shots",13,"Strzały"),("accurate_shots",5,"Strzały celne"),("yellow_cards",3,"Żółte kartki"),("passes",350,"Podania")],
            "nba":[("for",100,"Punkty"),("for",110,"Punkty"),("reb",40,"Zbiórki"),("ast",20,"Asysty"),("fg3m",10,"Trafione trójki"),("reb",45,"Zbiórki"),("ast",25,"Asysty"),("stl",7,"Przechwyty"),("blk",4,"Bloki"),("tov",13,"Straty"),("fg3m",12,"Trafione trójki")],
            "nhl":[("for",2,"Gole"),("for",3,"Gole"),("shots",25,"Strzały na bramkę"),("hits",20,"Uderzenia ciałem"),("shots",30,"Strzały na bramkę"),("shots_blocked",15,"Zablokowane strzały"),("pim",8,"Minuty kar")],
            "volleyball":[("for",2,"Sety")],"dart":[("dart_avg",90,"Średnia z 3 lotek")]}
def score(x):
    return tuple(map(int,x.split(":"))) if isinstance(x,str) and re.fullmatch(r"\d+:\d+",x) else None
def result(r):
    return score(r["score"]) if r["status"] in FINISHED and not r["info"].get("partial_goal_only") else None
def match_event(code,r):
    p=result(r)
    if p is None:return None
    if code.startswith("risk_"):return risk39.event(code,r["sport"],p,r["info"])
    if code.startswith("v_") and (max(p)!=3 or min(p)>2):return None
    if code=="v_o35":return sum(p)>=4
    if code=="v_o45":return sum(p)==5
    if code=="t_o25":
        if r["info"].get("best_of")!=3 or max(p)!=2 or min(p)>1:return None
        return sum(p)>=3
    return event(code,*p)
def team_value(r,tid,field):
    p=result(r)
    if p is None or tid not in (r["hid"],r["aid"]):return None
    side="home" if tid==r["hid"] else "away"
    if field=="for":return p[0 if side=="home" else 1]
    if field in r["info"].get("stats_"+side+"_conflicts",[]):return None
    v=(r["info"].get("stats_"+side) or {}).get(field)
    return v if type(v) in (float,int) and math.isfinite(v) else None
def unpack(m,a,l):
    return {"date":f'{m}-{a[0]:02d}',"lid":a[1],"league":l["name"],"sport":l["sport"],"country":l["country"],"home":a[2],"away":a[3],"score":a[4],"status":a[5],"hid":a[7],"aid":a[8],"info":a[10]}
def identity(r):return (r["date"],r["lid"],r["hid"],r["aid"])
def read_rows(output,idx,today,old):
    # Only read shards needed for evaluation / unresolved journal; no full archive transfer.
    lo=(today-timedelta(days=240)).isoformat();hi=today.isoformat()
    need={x["date"] for day in old.values() for x in day if x.get("status")=="pending"}
    rows=[]
    for month,m in idx["months"].items():
        if month<lo[:7] or month>hi[:7]:
            if not any(d.startswith(month) for d in need):continue
        for part in set(m["parts"].values()):
            for a in load(output/"calendar_data"/part):
                r=unpack(month,a,idx["leagues"][a[1]])
                if lo<=r["date"]<=hi or r["date"] in need:rows.append(r)
    return sorted(rows,key=identity)
def samples(hist,tid,cut,latest):
    lo=(cut-timedelta(days=120)).isoformat()
    return [r for r in reversed(hist.get(tid,[])) if lo<=r["date"]<latest][:20]
def qualified(a,b,latest):
    recent=(date.fromisoformat(latest)-timedelta(days=45)).isoformat()
    return len(a)>=15 and len(b)>=15 and a[0]["date"]>=recent and b[0]["date"]>=recent
def ratio(xs):return sum(xs)/len(xs) if xs else None
def market_candidates(r,a,b,risk=False):
    if not qualified(a,b,r["as_of"]):return []
    unique={identity(x):x for x in a+b}
    opts=[]
    for code,label in (MATCH_MARKETS.get(r["sport"],[])+risk39.events(r["sport"],r["info"]) if risk else MATCH_MARKETS.get(r["sport"],[])):
        if code=="t_o25" and r["info"].get("best_of")!=3:continue
        aa=[v for x in a if (v:=match_event(code,x)) is not None];bb=[v for x in b if (v:=match_event(code,x)) is not None]
        if min(len(aa),len(bb))<15:continue
        vals=[v for x in unique.values() if (v:=match_event(code,x)) is not None]
        hits=sum(vals);n=len(vals);lower=wilson(hits,n)
        opts.append((code,label,hits,n,lower,len(aa),len(bb)))
    return opts
def make_pick(r,code,label,hits,n,lower,an,bn,**kw):
    return {**{k:r[k] for k in ("sport","league","country","date","home","away","lid","hid","aid")},
            "market_code":code,"market":label,"hits":hits,"sample":n,"home_n":an,"away_n":bn,
            "rate":round(100*hits/n,1),"rank_score":round(100*lower,1),"source":r["info"].get("source",""),"status":"pending","method":"3.8",**kw}
def choose(r,a,b):
    options=[make_pick(r,*o) for o in market_candidates(r,a,b) if o[2]/o[3]>=.65 and o[4]>=.50]
    return max(options,key=lambda x:(x["rank_score"],x["rate"],x["sample"],x["market_code"]),default=None)
def team_choose(r,a,b,all_fields=False,risk=False):
    out=[]
    for side,g,tid in (("home",a,r["hid"]),("away",b,r["aid"])):
        if len(g)<15 or g[0]["date"]<(date.fromisoformat(r["as_of"])-timedelta(days=45)).isoformat():continue
        opts=[]
        for field,line,label in TEAM_LINES.get(r["sport"],[]):
            vals=[v for x in g if (v:=team_value(x,tid,field)) is not None]
            if len(vals)<15:continue
            for direction in ("over","under"):
                hits=sum((v>=line) if direction=="over" else (v<line) for v in vals);n=len(vals);lower=wilson(hits,n)
                if not risk and (hits/n<.65 or lower<.50):continue
                text=f'{r[side]} — {label}: '+(f"min. {line}" if direction=="over" else f"poniżej {line}")
                opts.append(make_pick(r,f"team_{field}_{direction}_{line}",text,hits,n,lower,len(a),len(b),scope="team",side=side,team=r[side],field=field,line=line,direction=direction,average=round(sum(vals)/n,2)))
        if opts:
            if risk:out.extend(opts)
            elif all_fields:
                by_field=defaultdict(list)
                for opt in opts:by_field[opt["field"]].append(opt)
                out.extend(max(v,key=lambda x:(x["rank_score"],x["rate"],x["sample"],x["market_code"])) for v in by_field.values())
            else:out.append(max(opts,key=lambda x:(x["rank_score"],x["rate"],x["sample"],x["market_code"])))
    return out
def order(x):return (-x.get("rank_score",0),-x.get("rate",0),-x.get("sample",0),x["league"],x["home"],x["away"],x["market_code"])
def settle(journal,lookup,today,boxes=None):
    checked=datetime.now(ZoneInfo("Europe/Warsaw")).isoformat(timespec="seconds")
    fields={f:label for lines in TEAM_LINES.values() for f,_,label in lines}
    for entries in journal.values():
        for p in entries:
            if p.get("status")!="pending" or p["date"]>str(today):continue
            p["last_checked"]=checked
            # Reconsider every outstanding snapshot, including today's finished games.
            for field in ("result","observed_value","settlement_source"):
                p.pop(field,None)
            r=lookup.get(identity(p))
            if not r:
                p["pending_reason"]="Nie znaleziono meczu w zweryfikowanej bazie.";continue
            if r["status"] in ("CANC","POST","ABD"):
                p["status"]="void";p["settled"]=str(today)
                p.pop("pending_reason",None);continue
            if r["status"]=="CONFLICT":
                p["pending_reason"]="Sprzeczne wyniki w źródłach — oczekiwanie na potwierdzenie.";continue
            if result(r) is None:
                p["pending_reason"]="Oczekiwanie na potwierdzony wynik końcowy.";continue
            p["result"]=r["score"]
            if p.get("scope")=="player":
                v,source,reason=pr.observed(boxes or {},r,p)
                if reason=="Potwierdzone zero minut.":
                    p.update(status="void",settled=str(today),settlement_source=source)
                    p.pop("pending_reason",None);continue
                if reason:
                    p["pending_reason"]=reason;continue
                p["observed_value"]=v
                val=v>=p["line"] if p["direction"]=="over" else v<p["line"]
            elif p.get("scope")=="team":
                side=p["side"];field=p["field"]
                v=team_value(r,r["hid"] if side=="home" else r["aid"],field)
                if v is None:
                    label=fields.get(field,field)
                    prefix="Sprzeczne dane" if field in r["info"].get("stats_"+side+"_conflicts",[]) else "Brak potwierdzonej statystyki"
                    p["pending_reason"]=f"{prefix}: {label}.";continue
                p["observed_value"]=v
                val=v>=p["line"] if p["direction"]=="over" else v<p["line"]
            else:val=match_event(p["market_code"],r)
            if val is None:
                p["pending_reason"]="Wynik nie wystarcza do rozliczenia tego zdarzenia.";continue
            p["status"]="hit" if val else "miss"
            p["settled"]=str(today)
            p["settlement_source"]=source if p.get("scope")=="player" else r["info"].get("player_totals_source") if p.get("field") in r["info"].get("player_totals_fields_"+p.get("side",""),[]) else (r["info"].get("stat_sources_"+p.get("side",""),{}) or {}).get(p.get("field")) or r["info"].get("detail_source") or r["info"].get("source","")
            p.pop("pending_reason",None)
def report(journal,today):
    flat=[p for rs in journal.values() for p in rs]
    def group(xs,keys):
        out=defaultdict(Counter)
        for p in xs:out[keys(p)][p.get("status","pending")]+=1
        return [{"label":k,**summary(v)} for k,v in sorted(out.items())]
    def summary(v):
        h,m=v["hit"],v["miss"]
        return {"hit":h,"miss":m,"pending":v["pending"],"void":v["void"],"unverified":v["unverified"],"n":h+m,"rate":round(h/(h+m)*100,1) if h+m else None}
    def count(xs):return summary(Counter(p.get("status","pending") for p in xs))
    periods={}
    for days in (1,7,30,90):
        xs=[p for p in flat if (today-timedelta(days=days-1)).isoformat()<=p["date"]<=str(today)]
        periods[str(days)]=count(xs)
    periods["all"]=count([p for p in flat if p["date"]<=str(today)])
    yesterday=str(today-timedelta(days=1));ys=[p for p in flat if p["date"]==yesterday]
    # Compare like with like: scope and recorded method are retained.
    return {"periods":periods,"yesterday":{"date":yesterday,**count(ys)},
            "sports":group(flat,lambda p:p["sport"]),"leagues":group(flat,lambda p:p["sport"]+" · "+p["league"]),
            "markets":group(flat,lambda p:p.get("market_code","")),"scopes":group(flat,lambda p:p.get("scope","match")),
            "methods":group(flat,lambda p:p.get("method","unknown"))}
def chronological(rows,today):
    """Sequentially choose the blend from earlier days; never learn from the day being tested."""
    by_day=defaultdict(list)
    for r in rows:
        if r["date"]>=str(today-timedelta(days=240)):by_day[r["date"]].append(r)
    hist=defaultdict(lambda:deque(maxlen=80));lc=defaultdict(Counter)
    train=defaultdict(lambda:[0,[0.]*len(WEIGHTS)])
    test=defaultdict(lambda:[0,0.,0.,0,0,0.,0])
    test_from=str(today-timedelta(days=90))
    for day,rs in sorted(by_day.items()):
        if day>=str(today):break
        daily=[]
        for r in rs:
            if result(r) is None:continue
            rr={**r,"as_of":day};a=samples(hist,(r["lid"],r["hid"]),date.fromisoformat(day),day);b=samples(hist,(r["lid"],r["aid"]),date.fromisoformat(day),day)
            for code,label,hits,n,lower,an,bn in market_candidates(rr,a,b):
                y=match_event(code,r);c=lc[(r["lid"],code)]
                if y is None or c["n"]<50:continue
                base=(c["h"]+.5)/(c["n"]+1);p=(hits+.5)/(n+1)
                k=(r["sport"],code);tn,losses=train[k];w=weight(tn,losses)
                if day>=test_from:
                    z=test[k];z[0]+=1;z[1]+=(p-y)**2;z[2]+=(base-y)**2;z[5]+=(blend(p,base,w)-y)**2;z[6]+=tn>=MIN_CALIBRATION
                    if hits/n>=.65 and lower>=.50:z[3]+=1;z[4]+=bool(y)
                daily.append((k,calibration_losses(p,base,y)))
        for k,losses in daily:
            train[k][0]+=1
            for i,v in enumerate(losses):train[k][1][i]+=v
        for r in rs:
            if result(r) is None:continue
            for tid in (r["hid"],r["aid"]):hist[(r["lid"],tid)].append(r)
            for code,_ in MATCH_MARKETS.get(r["sport"],[]):
                y=match_event(code,r)
                if y is not None:c=lc[(r["lid"],code)];c["n"]+=1;c["h"]+=y
    metrics=[]
    for (sp,code),(n,b1,b2,qn,qh,bc,cal_n) in sorted(test.items()):
        tn,losses=train[(sp,code)]
        # Calibration is displayed only when evaluated on enough unseen days and beats the baseline.
        active=cal_n>=MIN_CALIBRATION and bc<b2 and weight(tn,losses)>0
        metrics.append({"sport":sp,"market":code,"n":n,"brier":round(b1/n,5),"baseline":round(b2/n,5),
                        "calibrated_brier":round(bc/n,5),"calibrated_n":cal_n,"weight":weight(tn,losses),"active":active,
                        "qualified":qn,"hits":qh,"test_from":test_from})
    return hist,metrics

def league_baselines(rows,today):
    lc=defaultdict(Counter)
    for r in rows:
        if r["date"]>=str(today) or r["date"]<str(today-timedelta(days=240)) or result(r) is None:continue
        for code,_ in MATCH_MARKETS.get(r["sport"],[]):
            y=match_event(code,r)
            if y is not None:c=lc[(r["lid"],code)];c["n"]+=1;c["h"]+=y
    return lc

def annotate(p,metrics,lc):
    m=metrics.get((p["sport"],p["market_code"]))
    c=lc[(p["lid"],p["market_code"])]
    if not m or not m.get("active") or c["n"]<50:return
    base=(c["h"]+.5)/(c["n"]+1);raw=(p["hits"]+.5)/(p["sample"]+1)
    p["model_estimate"]=round(100*blend(raw,base,m["weight"]),1)
    p["league_baseline"]=round(100*base,1)
    p["model_test_n"]=m["calibrated_n"]

def scope_rank(items,scope,limit=10):
    # Limit one event per participant for the general ranking, keeping per-field rankings separate.
    seen=set();out=[]
    for p in sorted(items,key=order):
        k=(*identity(p),p.get("player_key") if scope=="player" else p.get("team") if scope=="team" else "")
        if k in seen:continue
        seen.add(k);out.append(p)
        if len(out)==limit:break
    return out

SCOPES=("match","team","player")
def rankings(items):
    output={};by_sport={};by_field={}
    for scope in SCOPES:
        rs=items.get(scope,[])
        output[scope]=scope_rank(rs,scope)
        for sp in sorted({p["sport"] for p in rs}):
            by_sport.setdefault(sp,{})[scope]=scope_rank([p for p in rs if p["sport"]==sp],scope)
        for sp in sorted({p["sport"] for p in rs} | {""}):
            pool=[p for p in rs if not sp or p["sport"]==sp]
            for f in sorted({p["field"] for p in pool if p.get("field")}):
                by_field.setdefault(sp,{}).setdefault(scope,{})[f]=scope_rank([p for p in pool if p.get("field")==f],scope)
    return {**output,"by_sport":by_sport,"by_field":by_field}

def saved_rankings(entries):
    return rankings({s:[p for p in entries if p.get("scope","match")==s] for s in SCOPES})

def build(root,output,idx,today=None):
    from journal45 import clean,public
    today=today or date.fromisoformat(idx["checked"])
    old=load(root/"insights.json");journal=old.get("research36_journal",{})
    risk_journal=old.get("risk39_journal",{})
    journal,invalid=clean(journal,today)
    risk_journal,invalid_risk=clean(risk_journal,today)
    # Quarantine old forward-dated / malformed entries; never promote them later.
    for key,rejected in (("journal45_rejected",invalid),("risk45_rejected",invalid_risk)):
        dst=old.setdefault(key,{})
        for d,ps in rejected.items():dst.setdefault(d,[]).extend(ps)
    relevant={k:journal.get(k,[])+risk_journal.get(k,[]) for k in journal.keys()|risk_journal.keys()}
    rows=read_rows(output,idx,today,relevant);lookup={identity(r):r for r in rows};boxes=pr.player_boxes(root,rows,today);players=pr.history(boxes,today);settle(journal,lookup,today,boxes);settle(risk_journal,lookup,today,boxes)
    hist,backtest=chronological(rows,today)
    day=str(today)
    models={(v["sport"],v["market"]):v for v in backtest};lc=league_baselines(rows,today)
    # First successful issue is immutable for a day; a repeat run only settles it.
    # Empty days may be retried if the open sources later provide fixtures.
    new_regular=not journal.get(day)
    prior_risk=risk_journal.get(day,[])
    already_excluded={risk39.match_key(p) for p in journal.get(day,[])}
    risk_duplicates=len({risk39.match_key(p) for p in prior_risk})!=len(prior_risk)
    new_risk=not prior_risk or new_regular or risk_duplicates or any(risk39.match_key(p) in already_excluded for p in prior_risk)
    matches=[];teams=[];player=[];experimental=[]
    if new_regular or new_risk:
        for r in rows:
            if r["date"]!=day or r["status"]!="NS" or r["info"].get("fixture_precision")=="round":continue
            rr={**r,"as_of":day}
            a=samples(hist,(r["lid"],r["hid"]),today,day);b=samples(hist,(r["lid"],r["aid"]),today,day)
            if new_regular:
                pick=choose(rr,a,b)
                if pick:
                    annotate(pick,models,lc);matches.append(pick)
                teams+=team_choose(rr,a,b,all_fields=True)
                player+=pr.candidates(rr,players,today,make_pick)
            if new_risk:
                experimental.extend(make_pick(rr,*o) for o in market_candidates(rr,a,b,risk=True))
                experimental.extend(team_choose(rr,a,b,risk=True))
                experimental.extend(pr.candidates(rr,players,today,make_pick,risk=True))
    if new_regular:
        ranked=rankings({"match":matches,"team":teams,"player":player})
        issued={}
        views=[ranked,*ranked["by_sport"].values()]
        for view in views:
            for scope in SCOPES:
                for p in view.get(scope,[]):
                    k=(*identity(p),scope,p.get("player_key"),p.get("side"),p["market_code"])
                    issued[k]={**p,"issued":day,"pending_reason":"Oczekiwanie na potwierdzony wynik końcowy."}
        # Retain today's per-statistic rankings too, rather than a mutable preview.
        for scopes in ranked["by_field"].values():
            for scope,fields in scopes.items():
                for ps in fields.values():
                    for p in ps:
                        k=(*identity(p),scope,p.get("player_key"),p.get("side"),p["market_code"])
                        issued[k]={**p,"issued":day,"pending_reason":"Oczekiwanie na potwierdzony wynik końcowy."}
        if issued:journal[day]=list(issued.values())
    # Give every saved regular view priority (match, team, player and field filters).
    excluded={risk39.match_key(p) for p in journal.get(day,[])}
    if new_risk:
        retained=[p for xs in risk39.select([],excluded,prior_risk).values() for p in xs]
        removed=[p for p in prior_risk if p not in retained]
        if removed:
            old.setdefault("risk46_excluded",{}).setdefault(day,[]).extend(removed)
        # Existing valid entries are frozen; fill vacant places only from other events.
        selected=risk39.select(experimental,excluded,retained)
        published=[p if p in retained else {**p,"issued":day,"pending_reason":"Oczekiwanie na wynik."} for xs in selected.values() for p in xs]
        if published:risk_journal[day]=published
        else:risk_journal.pop(day,None)
    public_journal=public(journal,today)
    public_risk=public(risk_journal,today)
    saved=saved_rankings(public_journal.get(day,[]))
    days={day:saved}
    risk_days={day:risk39.grouped(public_risk.get(day,[]))}
    save(output/"risk39.json",{"date":day,"days":risk_days,"journal":public_risk,"summary":risk39.summary(public_risk),"daily_only":True,"separate_matches":True,"excluded_regular_matches":len(excluded)})
    # Preserve the versioned journal and legacy snapshots. Remove obsolete preview data.
    old["research36_journal"]=journal
    old["risk39_journal"]=risk_journal
    old["upcoming_rankings"]=days
    old.pop("current_preview",None)
    save(root/"insights.36.tmp",old)
    (root/"insights.36.tmp").replace(root/"insights.json")
    publish={**{k:v for k,v in old.items() if k not in ("journal45_rejected","risk45_rejected","risk46_excluded")},"date":day,"today_picks":saved["match"],"upcoming_rankings":days,
             "daily_only":True,"settlements_checked_at":datetime.now(ZoneInfo("Europe/Warsaw")).isoformat(timespec="seconds"),
             "research36_journal":public_journal,"risk39_journal":public_risk,
             "pick_history":public_journal,"legacy_pick_history":{k:v for k,v in clean(old.get("pick_history",{}),today)[0].items()},
             "research36_report":report(public_journal,today),"research36_backtest":backtest,"research36_coverage":idx.get("coverage",{}),
             "method":"4.6: wyłącznie bieżący dzień; min. 15 wyników, deduplikacja, próba 120 dni, Wilson. Linie własne, nie kursy."}
    save(output/"insights.json",publish)
    diagnostics=quality(rows,idx,public_journal,today,{sp:sorted({f for f,_,_ in lines if f!="for"}) for sp,lines in TEAM_LINES.items()})
    diagnostics["sources"]=[]
    poland=load(root/"poland38_report.json")
    if poland:
        diagnostics["sources"].append({"label":"Ekstraklasa / dodatkowe zdarzenia","checked":poland.get("checked"),"warnings":sum(x.get("state")=="unavailable" for x in poland.get("sources",[])),"available":True})
    for label,path in (("Statystyki meczowe",root/"match_details.json"),("Protokoły zawodników",root/"player_logs/index.json")):
        d=load(path)
        diagnostics["sources"].append({"label":label,"checked":d.get("checked_at") or None,
            "warnings":len(d.get("warnings",[])),"available":bool(d)})
    save(output/"research36_report.json",{"date":str(today),"diagnostics":diagnostics,"journal":publish["research36_report"],"backtest":backtest,"sports":idx.get("coverage",{}),"leagues":[{"name":v["name"],"sport":v["sport"],**v["coverage"]} for v in idx["leagues"].values() if "coverage" in v]})
    print("Research 4.6:",len(rows),"recent records,",len(publish["today_picks"]),"daily picks,",len(backtest),"walk-forward comparisons")
    return publish


