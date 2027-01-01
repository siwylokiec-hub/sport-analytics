"use strict";
const $=id=>document.getElementById(id);
let db,leagueData,tab="scan",token=0,page=0,matchToken=0;
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const pct=n=>Number.isFinite(n)?(n*100).toFixed(2)+"%":"—";
const val=(r,t)=>r?.[t]?.n? r[t].hits+"/"+r[t].n+" ("+pct(r[t].hits/r[t].n)+")":"brak danych";
const name=t=>t==="HTFT"?"HT/FT":t==="MIXED"?"Mieszany":t;
const table=(heads,rows)=>rows.length?'<div class="scroll"><table><thead><tr>'+heads.map(h=>'<th>'+esc(h)+'</th>').join("")+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(v=>'<td>'+esc(v)+'</td>').join("")+'</tr>').join("")+'</tbody></table></div>':'<p>Brak potwierdzonych danych dla tego zakresu.</p>';
const options=(el,arr)=>{el.replaceChildren(...arr.map(([v,n])=>new Option(n,v)));};
const query=()=> $("search").value.trim().toLowerCase();
const matchQuery=x=>!query()||JSON.stringify(x).toLowerCase().includes(query());
const chosen=()=>db.leagues.find(x=>x.id===$("league").value);
const country=()=>$("country").value;
const countryNames={"England":"Anglia","Germany":"Niemcy","Spain":"Hiszpania","Italy":"Włochy","France":"Francja","Netherlands":"Holandia","Portugal":"Portugalia","Poland":"Polska","Chile":"Chile","Bolivia":"Boliwia","Brazil":"Brazylia","Argentina":"Argentyna","Paraguay":"Paragwaj","Uruguay":"Urugwaj","Ecuador":"Ekwador","Peru":"Peru","Venezuela":"Wenezuela","Colombia":"Kolumbia","Costa Rica":"Kostaryka","International":"Międzynarodowe","Other":"Inne","Austria":"Austria","Scotland":"Szkocja","Belgium":"Belgia","Greece":"Grecja","Turkey":"Turcja","Switzerland":"Szwajcaria","Czech Republic":"Czechy","Denmark":"Dania","Sweden":"Szwecja","Norway":"Norwegia","Finland":"Finlandia","Ireland":"Irlandia","Russia":"Rosja","Romania":"Rumunia","Hungary":"Węgry","Japan":"Japonia","South Korea":"Korea Południowa"};
const cn=x=>countryNames[x]||x;
const allowed=l=>!country()||db.leagues.some(x=>x.league===l&&x.country===country());
const season=()=>$("season").value;
const eligible=r=>!season()||r.season===season();
function cycleCards(rows){return '<div class="cycle-grid">'+rows.slice(0,30).map(r=>{const n=r.chain_names||r.chain;return '<article class="cycle-card"><strong>'+esc(r.season)+' · '+esc(r.types.map(name).join(" + "))+'</strong><div class="cycle-nodes"><div class="cycle-node">'+esc(n[0])+'<div class="cycle-edge">↙ do B · od C ↖</div></div><div class="cycle-node">'+esc(n[1])+'<div class="cycle-edge">→ do C</div></div><div class="cycle-node">'+esc(n[2])+'<div class="cycle-edge">↖ do A</div></div></div><ol>'+r.games.map(g=>'<li>'+esc(g.date+" · "+g.home+" – "+g.away+" · HT "+(g.half_time||"?")+" → FT "+g.score)+'</li>').join("")+'</ol></article>'}).join("")+'</div>'}
async function get(path){const r=await fetch(path,{cache:"no-cache"});if(!r.ok)throw Error("HTTP "+r.status);return r.json();}
const cards=items=>items.map(([a,b])=>'<div class="tri-kpi"><strong>'+esc(a)+'</strong><span>'+esc(b)+'</span></div>').join("");
const chosenType=()=>$("kind").value;
function render(){
 if(!db)return;
 $("profile").hidden=tab!=="profiles"||!leagueData;
 const c=chosen();const k=chosenType(),out=$("body");
 const title=s=>"<h2>"+esc(s)+"</h2>";
 if(tab==="scan"){
  const fs=db.fixtures.filter(r=>allowed(r.fixture.league)&&(!c||r.fixture.league===c.league)&&(!$("matchDay").value||r.fixture.date===$("matchDay").value)&&eligible(r.fixture)&&matchQuery(r)&&(!k||k==="MIXED"?(!k||r.paths.some(p=>p.types.includes("MIXED"))):r.models[k]?.probability!=null||r.paths.some(p=>p.types.includes(k))));
  const open=fs.filter(r=>r.paths.length);
  const summary='<div class="tri-grid">'+cards([[open.length,"Mecze z otwartą ścieżką"],...["HTFT","WFB","MIXED"].map(t=>[open.filter(r=>r.paths.some(p=>p.types.includes(t))).length,name(t)])])+'</div><p>Jeden mecz może mieć kilka rodzajów ścieżek. To zależności historyczne, nie gwarancja.</p>';
  out.innerHTML=title("Skaner potwierdzonych spotkań")+summary+ '<p>14 dni od aktualizacji. Wynik to szacunek dowolnego kierunku, nie kurs ani gwarancja. Brak próby oznacza brak prognozy. Model nieaktywny = średnia ligowa.</p>'+table(["Data","Liga","Mecz","HT/FT","WFB","Otwarte ścieżki"],fs.map(r=>[r.fixture.date,r.fixture.league,r.fixture.home+" – "+r.fixture.away,...["HTFT","WFB"].map(t=>r.models[t]?.probability==null?"brak próby":pct(r.models[t].probability)+(r.models[t].active?"":" · baza")),r.paths.map(p=>p.direction+" przez "+p.middle+" ("+p.types.map(name).join(", ")+")").join("; ")||"—"]))+title("Dowody otwartych ścieżek")+table(["Nadchodzący mecz","Kierunek zamknięcia","Dwa historyczne mecze"],fs.flatMap(r=>r.paths.map(p=>[r.fixture.date+" "+r.fixture.home+" – "+r.fixture.away,p.direction+" · "+p.types.map(name).join(", "),p.games.map(g=>g.date+" "+g.home+" – "+g.away+" HT "+(g.half_time||"?")+" FT "+g.score).join(" · ")])).slice(0,300));
 } else if(tab==="cycles"){
  if(!leagueData){out.innerHTML=title("Trójkąty historyczne")+"<p>Wybierz ligę.</p>";return;}
  const rows=leagueData.cycles.filter(r=>(!k||r.types.includes(k))&&eligible(r)&&matchQuery(r)).slice().sort((a,b)=>b.closed.localeCompare(a.closed));
  const byType='<div class="tri-grid">'+cards(["HTFT","WFB","MIXED"].map(t=>[rows.filter(r=>r.types.includes(t)).length,name(t)]))+'</div>';
  out.innerHTML=title("Trójkąty historyczne · "+rows.length)+byType+ '<p>Jedna liga i sezon. Strzałka biegnie od zwycięzcy odwrócenia do przegranego. Pokazywane jest do 300 najnowszych cykli; każdy ma trzy udokumentowane mecze.</p>'+cycleCards(rows)+table(["Zamknięcie","Sezon","Typ","Cykl","Trzy mecze (HT | FT)"],rows.slice(0,300).map(r=>[r.closed,r.season,r.types.map(name).join(" + "),(r.chain_names||r.chain).join(" → ")+(r.first_two_chronological?" · kolejno":" · kolejność odwrotna"),r.games.map(g=>g.date+" "+g.home+" – "+g.away+" "+(g.half_time||"?")+" | "+g.score).join(" · ")]));
 } else if(tab==="matches"){
  if(!leagueData){out.innerHTML=title("Mecze i statystyki")+"<p>Wybierz kraj, następnie ligę.</p>";return;}
  const rows=(leagueData.matches||[]).filter(r=>eligible(r)&&matchQuery(r)&&(!k||k!=="MIXED"&&r.labels[k])).slice().reverse();
  const max=Math.max(0,Math.ceil(rows.length/200)-1);page=Math.min(page,max);
  const stats=o=>Object.entries(o||{}).map(([a,b])=>a+": "+b).join(" · ")||"brak danych";
  out.innerHTML=title(leagueData.league+" · "+rows.length+" meczów")+'<p>Strona '+(page+1)+' z '+(max+1)+' · wyniki, znane statystyki i źródła.</p><button id="prev" '+(!page?"disabled":"")+'>← Poprzednia</button> <button id="next" '+(page>=max?"disabled":"")+'>Następna →</button>'+table(["Data","Sezon","Mecz","HT","FT","HT/FT","WFB","Stat. domu","Stat. gości","Źródło"],rows.slice(page*200,(page+1)*200).map(r=>[r.date,r.season+(r.season_known===false?" (rok)":"") ,r.home+" – "+r.away,r.half_time||"brak",r.score,r.labels.HTFT===null?"brak":r.labels.HTFT||"nie",r.labels.WFB===null?"brak":r.labels.WFB||"nie",stats(r.stats_home),stats(r.stats_away),r.source]));
  $("prev").onclick=()=>{page--;render()};$("next").onclick=()=>{page++;render()};
 } else if(tab==="profiles"){
  if(!leagueData){out.innerHTML=title("Profile i schematy")+"<p>Wybierz ligę.</p>";return;}
  const part=(title0,obj)=>title(title0)+table(["Grupa","Mecze","HT/FT","WFB (znane)"],Object.entries(obj).sort((a,b)=>a[0].localeCompare(b[0],undefined,{numeric:true})).map(([key,v])=>[key,v.total,val(v,"HTFT"),val(v,"WFB")]));
  out.innerHTML=title(leagueData.league)+part("Sezony",leagueData.years)+part("Miesiące (wszystkie lata)",leagueData.months)+part("Sędziowie (tylko znane dane)",leagueData.referees)+part("Kolejki (tylko znane dane)",leagueData.rounds);
  renderTeam();
 } else if(tab==="model"){
  out.innerHTML=title("Weryfikacja historyczna")+["HTFT","WFB"].map(t=>{const r=db.reports[t];return "<h3>"+name(t)+"</h3><p>"+esc(r.reason)+"</p>"+cards([[r.n,"Obserwacje"],[r.train??"—","Uczenie"],[r.test??"—","Test po "+(r.test_from??"—")],[r.brier?.toFixed(5)??"—","Brier modelu"],[r.baseline_brier?.toFixed(5)??"—","Brier średniej"],[pct(r.relative_gain),"Względna poprawa"],[r.active?"TAK":"NIE","Aktywny model"]])+table(["Ścieżka w chwili prognozy","Próba testowa","Zdarzenia","Częstość"],Object.entries(r.path_rates||{}).map(([k,v])=>[k==="path"?"Tak":"Nie",v.n,v.hits,v.rate==null?"—":pct(v.rate)]))+"<p>Porównanie opisowe, nie dowód wpływu ścieżki.</p>"+table(["Czynnik","Współczynnik","Brier bez czynnika","Brier samego czynnika"],Object.entries(r.criteria||{}).map(([a,b])=>[a,b.coefficient.toFixed(5),b.brier_without.toFixed(5),b.single_brier.toFixed(5)]))}).join("")+title("Archiwum codziennych testów")+table(["Data","Model","Próba testowa","Brier modelu","Brier średniej"],Object.entries(db.report_history||{}).sort((a,b)=>b[0].localeCompare(a[0])).slice(0,30).flatMap(([d,rs])=>Object.entries(rs).map(([t,r])=>[d,name(t),r.test??"—",r.brier?.toFixed(5)??"—",r.baseline_brier?.toFixed(5)??"—"])))+"<p>Mniejszy Brier jest lepszy. Wagi uczone są na wcześniejszych dniach, test na późniejszych. Minimalna forma: 15 znanych wyników z ostatnich 20. WFB wymaga niemal pełnej obserwowalności ligi; brakujące zdarzenia mogą zniekształcać częstotliwość.</p>";
 } else if(tab==="journal"){
  const entries=db.journal.filter(r=>allowed(r.identity[0])&&(!c||r.identity[0]===c.league)&&(!k||k===r.target)&&matchQuery(r));
  const settled=entries.filter(r=>r.actual!==null);
  out.innerHTML=title("Niezmienny dziennik prognoz")+cards([[entries.length,"Zapisane"],[settled.length,"Rozliczone"],[settled.length?(settled.reduce((s,r)=>s+(r.probability-r.actual)**2,0)/settled.length).toFixed(5):"—","Brier prognoz"]])+table(["Wydano","Mecz","Liga","Rodzaj","Szacunek","Rozliczenie"],entries.slice(0,500).map(r=>[r.issued,r.home+" – "+r.away+" · "+r.identity[2],r.identity[0],name(r.target),pct(r.probability),r.actual===null?"oczekuje":r.actual?"wystąpił":"nie wystąpił"]));
 } else {
  out.innerHTML=title("Kompletność danych")+table(["Źródło","Wyniki FT","Sekwencje goli","Terminarz","Data pobrania"],Object.entries(db.source_status).map(([key,v])=>[key,v.rows,v.goal_records??"—",v.fixtures??"—",v.checked]))+table(["Kraj","Liga","Od","Do","Mecze","HT/FT","WFB znane","Statystyki","Sekwencje","Trójkąty","Terminarz"],db.leagues.filter(r=>allowed(r.league)&&(!c||r.id===c.id)&&matchQuery(r)).map(r=>[cn(r.country),r.league,r.first,r.last,r.counts.total,val(r.counts,"HTFT"),val(r.counts,"WFB"),r.counts.detailed??0,r.counts.goal_sequences??0,r.cycles,r.fixtures??0]))+"<p>WFB znane: tylko rekordy, w których pierwszy strzelec drużynowy wynika z danych lub wynik eliminuje możliwość WFB. Odsetek dotyczy znanych rekordów, nie wszystkich meczów.</p>";
 }
}
function renderTeam(){
 if(!leagueData)return;
 const t=$("team").value,o=$("opponent").value,d=$("near").value,prof=leagueData.teams.find(x=>x.id===t);
 let rows=(leagueData.matches||[]).filter(r=>[r.home_id,r.away_id].includes(t)&&(!o||[r.home_id,r.away_id].includes(o)));
 if(d){const md=d.slice(5);const ref=Date.parse("2000-"+md);rows=rows.filter(r=>{const delta=Math.abs(Date.parse("2000-"+r.date.slice(5))-ref)/86400000;return Math.min(delta,366-delta)<=7;});}
 $("teamData").innerHTML=prof?cards([[prof.all.total,"Zapisane mecze – wszystkie sezony"],[prof.all.complete_matches??"—","Z pełnego archiwum"],[prof.all.wins+" / "+prof.all.draws+" / "+prof.all.losses,"Wygrane / remisy / porażki"],[prof.all.goals_for+" : "+prof.all.goals_against,"Bramki w pełnym archiwum"],[val(prof.last15,"HTFT"),"HT/FT ostatnie 15"],[val(prof.last20,"WFB"),"WFB ostatnie 20"]])+table(["Data","Drużyny","HT","FT","HT/FT","WFB"],rows.slice().reverse().slice(0,300).map(r=>[r.date,r.home+" – "+r.away,r.half_time||"brak",r.score,r.labels.HTFT===null?"brak":r.labels.HTFT||"nie",r.labels.WFB===null?"brak":r.labels.WFB||"nie"])):"<p>Wybierz klub.</p>";
}
async function loadMatches(){
 const d=leagueData;if(!d||!d.match_files)return;const my=++matchToken;d.matches=[];const yrs=season()?[season()]:Object.keys(d.match_files);
 if(tab!=="matches"&&tab!=="profiles")return;
 $("body").textContent="Ładowanie wybranych sezonów…";
 const rr=[];for(const y of yrs){if(my!==matchToken||d!==leagueData)return;if(d.match_files[y]){const data=await get("triangle_data/"+d.match_files[y]);rr.push(...data.matches);}}
 if(my!==matchToken||d!==leagueData)return;d.matches=rr;render();
}
async function loadLeague(){
 const id=$("league").value,my=++token;leagueData=null;page=0;options($("season"),[["","Wszystkie"]]);
 if(id){const data=await get("triangle_data/"+id+".json");if(my!==token)return;leagueData=data;const years=Object.keys(data.years).sort().reverse();options($("season"),[["","Wszystkie"],...years.map(y=>[y,y])]);if(years.length&&(tab==="matches"||tab==="profiles"))$("season").value=years[0];const opts=data.teams.map(t=>[t.id,t.name]);options($("team"),opts);options($("opponent"),[["","Wszyscy"],...opts]);await loadMatches();}
 render();
}
async function start(){
 try{db=await get("triangle_data/index.json");$("status").textContent="Stan bazy: "+db.checked+" · "+db.leagues.length+" lig. Niepełne źródła są oznaczone.";
 $("kpis").innerHTML=cards([[db.counts.total.toLocaleString("pl-PL"),"Mecze"],[db.counts.HTFT.n.toLocaleString("pl-PL"),"Potwierdzone HT"],[db.counts.WFB.n.toLocaleString("pl-PL"),"Znane WFB"],[db.cycles.toLocaleString("pl-PL"),"Zamknięte cykle"],[(db.activity?.closed_30??"—"),"Cykle z 30 dni"],[(db.activity?.open_fixtures??"—"),"Nadchodzące mecze ze ścieżką"],[(db.counts.detailed??0).toLocaleString("pl-PL"),"Mecze ze statystykami"],[(db.counts.goal_sequences??0).toLocaleString("pl-PL"),"Sekwencje bramek"]]);
 options($("country"),[["","Wszystkie kraje"],...[...new Set(db.leagues.map(l=>l.country||"Other"))].sort((a,b)=>cn(a).localeCompare(cn(b),"pl")).map(x=>[x,cn(x)])]);
 options($("matchDay"),[["","Wszystkie 14 dni"],...[...new Set(db.fixtures.map(x=>x.fixture.date))].sort().map(x=>[x,x])]);
 countryChange();const arg=new URLSearchParams(location.search).get("tab");const b=$("tabs").querySelectorAll("button");for(const x of b)if(x.dataset.tab===arg)x.click();

 }catch(e){$("status").textContent="Nie udało się odczytać danych: "+e.message;}
}
function countryChange(){const ls=db.leagues.filter(l=>l.country===country());options($("league"),[["","Wybierz ligę"],...ls.map(l=>[l.id,l.league.split(" · ").at(-1)])]);$("league").disabled=!country();loadLeague().catch(e=>{$("status").textContent=e.message;});}
$("country").addEventListener("change",countryChange);
$("tabs").addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;tab=b.dataset.tab;page=0;for(const x of $("tabs").querySelectorAll("button"))x.classList.toggle("active",x===b);if(tab==="matches"||tab==="profiles"){if(leagueData&&!season())$("season").value=Object.keys(leagueData.years).sort().at(-1)||"";loadMatches().catch(e=>{$("status").textContent=e.message;});if(!leagueData)render();}else{matchToken++;if(tab==="scan")$("season").value="";render();}});
$("league").addEventListener("change",()=>loadLeague().catch(e=>{$("status").textContent="Błąd odczytu ligi: "+e.message;}));
for(const id of ["kind","search","matchDay"])$(id).addEventListener("input",()=>{page=0;render()});
$("season").addEventListener("change",()=>{page=0;if(leagueData&&(tab==="matches"||tab==="profiles"))loadMatches().catch(e=>{$("status").textContent=e.message;});else render()});
for(const id of ["team","opponent","near"])$(id).addEventListener("change",renderTeam);
start();

