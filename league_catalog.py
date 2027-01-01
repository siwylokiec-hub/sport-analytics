"""Stable competition labels for merging explicitly identified domestic leagues."""
from update_stats import FOOT_LEAGUES
from football_expand import LEAGUES
COUNTRIES={"en":"England","de":"Germany","es":"Spain","it":"Italy","fr":"France","nl":"Netherlands","pt":"Portugal","at":"Austria","be":"Belgium","gr":"Greece","sco":"Scotland","tr":"Turkey","pl":"Poland","ch":"Switzerland","cz":"Czech Republic","dk":"Denmark","se":"Sweden","no":"Norway","fi":"Finland","ie":"Ireland","is":"Iceland","hu":"Hungary","ro":"Romania","bg":"Bulgaria","rs":"Serbia","si":"Slovenia","hr":"Croatia","sk":"Slovakia","ua":"Ukraine","ru":"Russia","br":"Brazil","ar":"Argentina","cl":"Chile","bo":"Bolivia","py":"Paraguay","uy":"Uruguay","ec":"Ecuador","pe":"Peru","ve":"Venezuela","co":"Colombia","cr":"Costa Rica","mx":"Mexico","jp":"Japan","kr":"South Korea","ee":"Estonia","lv":"Latvia","lt":"Lithuania","au":"Australia","cn":"China","sa":"Saudi Arabia","eg":"Egypt","ma":"Morocco","dz":"Algeria","il":"Israel","ng":"Nigeria","tn":"Tunisia"}
EXTRA={
"eg.1":("Premier League","egypt"),"ma.1":("Botola Pro","morocco"),"dz.1":("Ligue 1","algir1"),"il.1":("Premier League","israel1"),"ng.1":("Premier Football League","nigeria1"),"tn.1":("Ligue Professionnelle 1","tunisia1"),
"en.5":("National League","national"),"en.6.north":("National League North","north"),"en.6.south":("National League South","south"),
"de.3":("3. Liga","germany3"),"fr.3":("National","france3"),"nl.2":("Eerste Divisie","holland2"),"nl.3":("Tweede Divisie","holland3"),
"pl.1":("Ekstraklasa","poland1"),"pl.2":("Division 1","poland2"),"ch.1":("Super League","swiss1"),"ch.2":("Challenge League","swiss2"),
"cz.1":("Chance Liga","czech1"),"cz.2":("ChNL","czech2"),"dk.1":("Superliga","denmark1"),"dk.2":("1st Division","denmark2"),
"se.1":("Allsvenskan","sweden1"),"se.2":("Superettan","sweden2"),"no.1":("Eliteserien","norway"),"fi.1":("Veikkausliiga","finland1"),
"ie.1":("Premier Division","ireland1"),"ie.2":("Division 1","ireland2"),"hu.1":("NB I.","hungary1"),"hu.2":("Merkantil Bank Liga","hungary2"),
"ro.1":("Liga 1","romania1"),"bg.1":("Parva liga","bulgaria1"),"si.1":("Prva liga","slovenia1"),"ru.1":("Premier League","russia"),
"tr.2":("1. Lig","turkey2"),"pt.2":("Liga Portugal 2","portugal2"),"gr.2":("Super League 2","greece2"),
"sco.2":("Championship","scot-champ"),"sco.3":("League One","scot1"),"sco.4":("League Two","scot2"),
"br.1":("Serie A Betano","brazil1"),"br.2":("Serie B Superbet","brazil2"),"jp.1":("J1 League","japan1"),"jp.2":("J2 League","japan2"),
"kr.1":("K League 1","korea1"),"kr.2":("K League 2","korea2"),"ee.1":("Meistriliiga","estonia"),"lv.1":("Virsliga","latvia"),"lt.1":("A Lyga","lithuania"),
"au.1":("A-League","australia"),"cn.1":("Super League","china"),"sa.1":("Saudi Professional League","saudi1"),
}
def league_for(code):
    if code in FOOT_LEAGUES:return FOOT_LEAGUES[code]
    country=COUNTRIES.get(code.split(".")[0])
    if not country:return None
    if code in EXTRA:
        name,src=EXTRA[code]
        return "England · National League" if code=="en.5" else f"{country} · {name} [{src}]"
    # Unknown tier is not guessed from a file label; known top/second tier only.
    if code.split(".")[-1] in ("1","2","3","4") and len(code.split("."))==2:
        return f"{country} · "+("Najwyższa liga" if code.endswith(".1") else f"Liga {code.split('.')[-1]}")
    return None
def country_for(league):
    if " · " in league:return league.split(" · ",1)[0]
    for code,name in FOOT_LEAGUES.items():
        if league==name:return COUNTRIES.get(code.split(".")[0],"Other")
    return {"Champions League":"International","Europa League":"International","La Liga":"Spain"}.get(league,"Other")
def country_top(country):
    for code,c in COUNTRIES.items():
        if c==country:return league_for(code+".1")
    return f"{country} · Najwyższa liga [ODC]"

