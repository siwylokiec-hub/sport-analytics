(async()=>{
const el=(tag,t)=>{const a=document.createElement(tag);if(t!=null)a.textContent=t;return a};
const main=document.querySelector("main")||document.body, panel=el("section");panel.className="r36";
const names={football:"⚽ Piłka nożna",nba:"🏀 NBA",nhl:"🏒 NHL",dart:"🎯 Dart",tennis:"🎾 Tenis",volleyball:"🏐 Siatkówka",nba_players:"🏀 Zawodnicy NBA",nhl_players:"🏒 Zawodnicy NHL"};
function table(target,keys,rows){const sc=el("div");sc.className="r36-scroll";const t=el("table"),h=el("thead"),tr=el("tr");keys.forEach(k=>tr.append(el("th",k)));h.append(tr);t.append(h);const b=el("tbody");for(const row of rows){const r=el("tr");for(const v of row)r.append(el("td",v??"—"));b.append(r)}t.append(b);sc.append(t);target.append(sc)}
function detail(label){const d=el("details");d.append(el("summary",label));panel.append(d);return d}
function percent(n,d){return d?(100*n/d).toFixed(1)+"%":"—"}
try{
const r=await fetch("./research36_report.json",{cache:"no-cache"});if(!r.ok)throw Error();const db=await r.json();
panel.append(el("h2","Aktualność i jakość danych"),el("p","Stan z "+db.date+" · Daty i wyniki po scaleniu potwierdzonych źródeł. Szczegóły = co najmniej jedna statystyka, nie pełny protokół."));
const headers=["Dyscyplina / liga","Wyniki","Ostatni wynik","Szczegóły","Ostatnie szczegóły","Mecze +14 dni","Ostatni termin","Konflikty","Bez daty"];
const coverage=(name,v)=>[name,v.finished,v.last_result||"brak",percent(v.detailed,v.finished),v.last_detail||"brak",v.upcoming,v.last_fixture||"brak",v.conflicts,v.undated??"—"];
table(panel,headers,Object.entries(db.sports).map(([s,v])=>coverage(names[s]||s,v)));
const d=detail("Pokrycie każdej ligi");table(d,headers,db.leagues.map(v=>coverage((names[v.sport]||v.sport)+" · "+v.name,v)));
if(db.diagnostics){
const q=db.diagnostics;const d=detail("Centrum aktualizacji · ostatnie 30 dni");
d.append(el("p","Stan "+q.from+" – "+q.to+". Starsza data nie musi oznaczać awarii: liga może mieć przerwę. Szczegóły = odczyty obu drużyn, bez konfliktów."));
table(d,["Źródło","Data sprawdzenia","Ostrzeżenia"],(q.sources||[]).map(v=>[v.label,v.checked||"brak osobnej daty",v.available?v.warnings:"brak pliku"]));
d.append(el("h3","Nierozliczone wcześniejsze zdarzenia: "+q.overdue));
table(d,["Powód","Liczba"],q.pending_reasons.map(v=>[v.reason,v.count]));
const query=el("input");query.type="search";query.placeholder="Szukaj kraju, ligi lub sportu";query.setAttribute("aria-label","Szukaj w raporcie lig");query.className="r37-search";
const dest=el("div");d.append(query,dest);
const aliases={corners:"Rożne",shots:"Strzały",accurate_shots:"Celne",yellow_cards:"Żółte kartki",foul_events:"Faule",fg3m:"Trójki",reb:"Zbiórki",ast:"Asysty",hits:"Uderzenia ciałem"};
function filterQuality(){const term=query.value.trim().toLocaleLowerCase("pl");const rows=q.leagues.filter(v=>((names[v.sport]||v.sport)+" "+v.country+" "+v.name).toLocaleLowerCase("pl").includes(term));dest.replaceChildren();
table(dest,["Sport / kraj / liga","Najstarszy wynik","Lata z wynikami / luki","Wynik (dni temu)","Statystyki (dni temu)","Wyniki 30 dni","Statystyki obu stron","Konflikty / nieznane","Terminarz +14","Uwagi"],rows.map(v=>[(names[v.sport]||v.sport)+" · "+v.country+" · "+v.name,v.first_result,Object.keys(v.year_counts||{}).length+" / "+(v.year_gaps||[]).join(", "),v.result_age,v.detail_age,v.finished,Object.entries(v.fields).map(([k,n])=>(aliases[k]||k)+": "+n+"/"+v.finished).join(" · ")||"—",v.conflicts+" / "+v.unknown,v.upcoming,v.flags.join(" · ")||"Brak wykrytych opóźnień"]));}
query.addEventListener("input",filterQuality);filterQuality();
}
if(document.querySelector("#rankTitle")){
const full=detail("Pełny raport wszystkich zapisanych propozycji (również dodatkowych filtrów)");
full.append(el("p","Raport obejmuje wszystkie zarchiwizowane propozycje, nie tylko TOP 10 dnia. Brak danych nie jest porażką."));
const hdr=["Okres / kategoria","Zgodne","Niezgodne","Oczekujące","Brak danych","Anulowane","Odsetek"], row=(label,v)=>[label,v.hit,v.miss,v.pending,v.unverified??0,v.void,v.rate==null?"—":v.rate+"%"];
table(full,hdr,Object.entries(db.journal.periods).map(([k,v])=>row(k==="3650"||k==="all"?"Cały dziennik":k+" dni",v)));
for(const [key,label] of [["sports","Według sportu"],["leagues","Według ligi"],["markets","Według zdarzenia"],["scopes","Cały mecz / drużyna / zawodnik"],["methods","Wersje metod"]]){const d=detail(label);table(d,hdr,(db.journal[key]||[]).map(v=>row(({team:"Pojedyncza drużyna",player:"Zawodnik",match:"Cały mecz"})[v.label]||names[v.label]||v.label,v)))}
if(db.journal.yesterday){const y=db.journal.yesterday;full.append(el("h3","Wczoraj · "+y.date));table(full,hdr,[row("Wyniki",y)]);}
const d=detail("Test historyczny · wcześniejsze dni → późniejsze dni");d.append(el("p","Brier: mniej = lepiej. Porównanie estymatora częstości ze średnią ligi dla tych samych meczów. Kalibracja wybiera udział średniej ligi i częstości próbki wyłącznie na podstawie wcześniejszych dni. Aktywacja wymaga min. 100 zweryfikowanych obserwacji i niższego Brier niż baza. To retrospekcja na obecnej bazie, nie dowód zysku."));
table(d,["Sport","Zdarzenie","Próba","Brier próby","Brier ligi","Brier kalibracji","Próba z kalibracją","Model aktywny","Zgodne / zakwalifikowane"],db.backtest.map(v=>[names[v.sport]||v.sport,v.market,v.n,v.brier,v.baseline,v.calibrated_brier??"—",v.calibrated_n??"—",v.active?"Tak":"Nie",v.hits+" / "+v.qualified]));
}
}catch(e){panel.append(el("p","Raport jakości jest jeszcze niedostępny. Poczekaj na publikację danych."))}
if(location.pathname.endsWith("trends.html")){
try{const t=await fetch("./trend_data/index.json");if(!t.ok)throw Error();const v=await t.json();const d=detail("Zaobserwowane zmiany formy zawodników NBA i NHL");
d.append(el("p","Ostatnie 5 występów względem poprzednich 15. Wyłącznie kompletne próbki, udział w przyszłym meczu niepotwierdzony. Duża zmiana nie oznacza przewidywanej skuteczności."));
const metrics={pts:"Punkty",reb:"Zbiórki",ast:"Asysty",pra:"PRA",pts_reb:"Punkty + zbiórki",pts_ast:"Punkty + asysty",reb_ast:"Zbiórki + asysty",sog:"Strzały na bramkę",goals:"Gole",assists:"Asysty",saves:"Obrony",double_double:"Double-double"};
for(const [sport,rows] of Object.entries(v.observed||{})){d.append(el("h3",names[sport]||sport));table(d,["Zawodnik","Drużyna z historii","Statystyka","Ost. 5","Poprz. 15","Zmiana","Ostatni występ"],rows.map(x=>[x.name,x.team,metrics[x.metric]||x.metric,x.last5,x.prior15,x.change+"%",x.last_date]));}
}catch(e){}
}
main.append(panel);
})();


