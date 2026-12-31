"""Small discipline-specific snapshots and inline coverage panels."""
from pathlib import Path
from html import escape
import json
SPORTS=("football","nba","nhl","dart","tennis","volleyball")
NAMES={"nba":"NBA","nhl":"NHL"}
def read(p):return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
def write(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,separators=(",",":"),allow_nan=False),encoding="utf-8")
def split(root,output):
    # All fields other than the large keyed match lists are preserved.
    for file in ("match_details.json","archive_extra.json","h2h.json"):
        x=read(root/file)
        matches=x.get("matches",{})
        meta={k:v for k,v in x.items() if k!="matches"}
        for s in SPORTS:write(output/"sport_data"/s/file,{**meta,"matches":{s:matches.get(s,[])}})
    x=read(root/"advanced_stats.json")
    common={k:v for k,v in x.items() if k not in ("football","teams","players","dart_manual")}
    for s in SPORTS:
        p={**common,"football":x.get("football",[]) if s=="football" else [],"teams":{s:x.get("teams",{}).get(s,[])},"players":{},"dart_manual":x.get("dart_manual",[]) if s=="dart" else []}
        for k in (("nba",) if s=="nba" else ("nhl_skaters","nhl_goalies") if s=="nhl" else ()):
            p["players"][k]=x.get("players",{}).get(k,[])
        write(output/"sport_data"/s/"advanced_stats.json",p)

def coverage_block(db,s):
    if s not in NAMES:return ""
    n=NAMES[s];r=db.get("sports",{}).get(s,{})
    def fmt(x):return escape(f"{x:,}".replace(","," ") if isinstance(x,int) else str(x) if x is not None else "—")
    cards="".join(f'<div class="coverage-kpi"><strong>{fmt(v)}</strong><small>{label}</small></div>' for v,label in [(r.get("total"),"Zakończone mecze"),(r.get("boxes"),"Statystyki drużyn"),(r.get("player_games"),"Logi zawodników"),(len(r.get("seasons",{})),"Sezony")])
    body=""
    for y,x in sorted(r.get("seasons",{}).items(),reverse=True):
        year=f"{y}/{str(int(y)+1)[-2:]}" if str(y).isdigit() else y
        body+="<tr>"+"".join(f"<td>{fmt(v)}</td>" for v in (year,x.get("matches"),x.get("boxes"),x.get("player_games"),x.get("first"),x.get("last")))+"</tr>"
    if not body:body='<tr><td colspan="6">Brak zweryfikowanych danych sezonowych.</td></tr>'
    source=('<a href="https://github.com/NocturneBear/NBA-Data-2010-2024">NocturneBear NBA (MIT repozytorium)</a> · <a href="https://huggingface.co/datasets/cbratkovics/nba-game-logs">NBA Game Logs</a>' if s=="nba" else '<a href="https://huggingface.co/datasets/jjerlee/nhl-analytics">NHL Analytics (MIT repozytorium)</a> · <a href="https://github.com/sportsdataverse/fastRhockey-nhl-data">SportsDataverse (CC BY 4.0)</a>')
    return f'''<section id="baza" class="sport-coverage" data-coverage-sport="{s}"><div class="coverage-head"><h2>Baza danych {n}</h2><small>Aktualizacja: {fmt(db.get("checked"))} · ostatni wynik: {fmt(r.get("last"))}</small></div><div class="coverage-kpis">{cards}</div><details><summary>Kompletność sezonów i źródła</summary><div class="table-wrap"><table><thead><tr><th>Sezon</th><th>Mecze</th><th>Statystyki drużyn</th><th>Logi zawodników</th><th>Pierwszy wynik</th><th>Ostatni wynik</th></tr></thead><tbody>{body}</tbody></table></div><p>{source}. Liczby odnoszą się do zapisanych, zweryfikowanych spotkań. Prawa lig i dostawców danych pozostają bez zmian.</p></details></section>'''
