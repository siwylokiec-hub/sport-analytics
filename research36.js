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
if(document.querySelector("#rankTitle")){
panel.append(el("h2","Skuteczność zapisanego rankingu 3.6"),el("p","Dziennik utrwala pierwszą listę w dniu publikacji. Nie uzupełniamy prognoz wstecz. Wyniki bez danych pozostają nierozliczone."));
const hdr=["Okres / kategoria","Zgodne","Niezgodne","Nierozliczone","Anulowane","Odsetek"], row=(label,v)=>[label,v.hit,v.miss,v.pending,v.void,v.rate==null?"—":v.rate+"%"];
table(panel,hdr,Object.entries(db.journal.periods).map(([k,v])=>row(k==="3650"?"Cały dziennik":k+" dni",v)));
for(const [key,label] of [["sports","Według sportu"],["leagues","Według ligi"],["markets","Według zdarzenia"]]){const d=detail(label);table(d,hdr,db.journal[key].map(v=>row(names[v.label]||v.label,v)))}
const d=detail("Test historyczny · wcześniejsze dni → późniejsze dni");d.append(el("p","Brier: mniej = lepiej. Porównanie estymatora częstości ze średnią ligi dla tych samych meczów. To nie oznacza potwierdzonej przewagi ani zysku."));
table(d,["Sport","Zdarzenie","Próba","Brier próby","Brier ligi","Zgodne / zakwalifikowane"],db.backtest.map(v=>[names[v.sport]||v.sport,v.market,v.n,v.brier,v.baseline,v.hits+" / "+v.qualified]));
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
