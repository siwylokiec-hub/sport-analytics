"""Publish a small HT/FT index from already reconciled results and existing sources."""
from update_stats import FOOT_LEAGUES
import json
import re
import unicodedata
from collections import defaultdict
from datetime import date
from pathlib import Path

DOMESTIC = set(FOOT_LEAGUES.values())
ALIASES = {"tsg hoffenheim":"tsg 1899 hoffenheim","az alkmaar":"az",
           "excelsior rotterdam":"sbv excelsior","twente enschede":"twente 65",
           "nec nijmegen":"nec","psv eindhoven":"psv","cambuur":"cambuur leeuwarden",
           "telstar":"telstar 1963","willem ii":"willem ii tilburg"}

def norm(name):
    s = unicodedata.normalize("NFKD", str(name or "")).encode("ascii","ignore").decode().lower()
    s = re.sub(r"\b(f\s*\.\s*c\s*\.?|a\s*\.\s*f\s*\.\s*c\s*\.?)\b", " ", s)
    words = re.findall(r"[a-z0-9]+",s)
    while words and words[0] in ("fc","afc","sc","cf","sv"): words.pop(0)
    while words and words[-1] in ("fc","afc","sc","cf","sv"): words.pop()
    s = " ".join(words)
    return ALIASES.get(s,s)

def pair(s):
    if not isinstance(s,str) or not re.fullmatch(r"\d+:\d+",s): return None
    return tuple(map(int,s.split(":")))

def day(s):
    try: return date.fromisoformat(s)
    except (ValueError,TypeError): return None

def season(d): return d.year - (d.month<7)

def valid_ht(ht,ft): return ht is not None and ft is not None and all(a<=b for a,b in zip(ht,ft))

def key(r):
    d=day(r.get("date")); league=r.get("league")
    h=r.get("home_id") or norm(r.get("home"))
    a=r.get("away_id") or norm(r.get("away"))
    if not d or not league or not h or not a or h==a: return None
    return (league, season(d) if league in DOMESTIC else d.isoformat(), h,a)

def read(root,name):
    return json.loads((root/name).read_text(encoding="utf-8"))

def collect(core,sources,extra):
    checked=day(core.get("checked_at")) or date.today()
    confirmed=defaultdict(list); supplements=defaultdict(list)
    for r in core.get("matches",{}).get("football",[]):
        k=key(r); d=day(r.get("date"))
        if k and d<=checked:
            confirmed[k].append(r)
    for source in sources:
        for r in source:
            k=key(r); d=day(r.get("date"))
            if k and d<=checked and k in confirmed and r.get("status")=="FT" and pair(r.get("score")):
                supplements[k].append(r)
    out=[]; enriched=0; conflicts=0
    for k,group in confirmed.items():
        # Only reconciled 90-minute results define the match universe; source
        # records can fill an HT score but cannot add a rejected FT result.
        if any(r.get("status")!="FT" for r in group): continue
        scores={pair(r.get("score")) for r in group}
        if len(scores)!=1 or None in scores: continue
        ft=next(iter(scores)); row=group[0]
        allrows=group+supplements[k]
        conflicting_ft=any(pair(r.get("score"))!=ft for r in allrows)
        candidates=[r for r in allrows if pair(r.get("score"))==ft and valid_ht(pair(r.get("half_time")),ft)]
        hts={pair(r["half_time"]) for r in candidates}
        ht=""; ht_source=""
        if not conflicting_ft and len(hts)==1:
            ht=":".join(map(str,next(iter(hts))))
            first=candidates[0]; ht_source=first.get("result_source") or first.get("source","")
            if not any(valid_ht(pair(r.get("half_time")),ft) for r in group): enriched+=1
        elif conflicting_ft or len(hts)>1: conflicts+=1
        out.append({"date":row["date"],"league":row["league"],"home":row["home"],"away":row["away"],
                    "home_id":k[2],"away_id":k[3],"score":":".join(map(str,ft)),"status":"FT",
                    "half_time":ht,"source":ht_source or row.get("source","")})
    fixtures=[]; seen=set()
    for r in extra.get("matches",{}).get("football",[]):
        k=key(r);d=day(r.get("date"))
        if not k or d<checked or k in confirmed or r.get("status")!="NS" or k in seen: continue
        seen.add(k)
        fixtures.append({"date":r["date"],"league":r["league"],"home":r["home"],"away":r["away"],
                         "home_id":k[2],"away_id":k[3],"status":"NS","source":r.get("source",""),"date_basis":r.get("date_basis","league-local"),
                         **{f:r[f] for f in ("time","kickoff_utc","fixture_precision","fixture_checked","attribution") if r.get(f)}})
    return {"checked_at":checked.isoformat(),"matches":{"football":out},"fixtures":fixtures,
            "ht_enriched":enriched,"source_conflicts":conflicts}

def build_htft(root,output):
    core=read(root,"match_details.json")
    sources=[read(root,"football_openligadb.json").get("matches",[]),
             read(root,"football_wiki_results.json").get("matches",[]),
             read(root,"extras.json").get("laliga",[])]
    payload=collect(core,sources,read(root,"archive_extra.json"))
    (output/"htft_data.json").write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    print("HT/FT:",len(payload["matches"]["football"]),"matches,",payload["ht_enriched"],"HT enriched,",payload["source_conflicts"],"conflicts")

