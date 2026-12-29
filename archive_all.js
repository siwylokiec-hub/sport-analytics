(() => {
"use strict";
const $=id=>document.getElementById(id);
const el=(tag,txt,cls)=>{const n=document.createElement(tag);if(txt!==undefined)n.textContent=txt;if(cls)n.className=cls;return n;};
const labels={first_half_goals:"Gole w pierwszej połowie",second_half_goals:"Gole w drugiej połowie",corners:"Rzuty rożne",foul_events:"Zdarzenia faulowe",yellow_cards:"Żółte kartki",second_yellows:"Drugie żółte kartki",red_cards:"Czerwone kartki",shots:"Strzały",accurate_shots:"Celne strzały (tagi Wyscout)",passes:"Podania",accurate_passes:"Celne podania",reb:"Zbiórki",oreb:"Zbiórki ofensywne",dreb:"Zbiórki defensywne",ast:"Asysty",stl:"Przechwyty",blk:"Bloki",tov:"Straty",pf:"Faule",fgm:"Trafione rzuty z gry",fga:"Próby rzutów z gry",fg3m:"Trafione trójki",fg3a:"Próby za trzy",ftm:"Trafione wolne",fta:"Próby wolnych",fg_pct:"Skuteczność z gry (%)",fg3_pct:"Skuteczność za trzy (%)",ft_pct:"Skuteczność wolnych (%)",hits:"Uderzenia ciałem",shots_blocked:"Zablokowane strzały",goals_pp:"Gole w przewadze",pim:"Minuty kar",takeaways:"Przejęcia krążka",giveaways:"Straty krążka",faceoff_win_pct:"Wygrane wznowienia (%)",dart_avg:"Średnia z 3 lotek"};
Object.assign(labels,{pass_accuracy_pct:"Celność podań (%)",shot_accuracy_pct:"Celność strzałów (%)",aces:"Asy",double_faults:"Podwójne błędy",first_serve_pct:"Pierwszy serwis (%)",serve_points_won_pct:"Wygrane punkty serwisowe (%)",break_points_saved_pct:"Obronione break pointy (%)",minutes:"Minuty",rank:"Ranking zawodnika",rank_points:"Punkty rankingowe",serve_points:"Punkty serwisowe",first_serve_in:"Trafione pierwsze serwisy",first_serve_won:"Wygrane po pierwszym serwisie",second_serve_won:"Wygrane po drugim serwisie",service_games:"Gemy serwisowe",break_points_saved:"Obronione break pointy",break_points_faced:"Break pointy przeciwnika",first_serve_won_pct:"Wygrane po pierwszym serwisie (%)",second_serve_won_pct:"Wygrane po drugim serwisie (%)",pts:"Punkty",plus_minus:"+/-",toi:"Czas na lodzie",goals:"Gole",assists:"Asysty",points:"Punkty",sog:"Strzały na bramkę",blocked_shots:"Bloki",faceoff_pct:"Wznowienia (%)",saves:"Obrony",shots_against:"Strzały przeciw",save_pct:"Skuteczność obron"});
const names={football:"Piłka nożna",nba:"NBA",nhl:"NHL",dart:"Dart",tennis:"Tenis"};
const fmt=v=>v==null?"—":typeof v==="number"?v.toLocaleString("pl-PL",{maximumFractionDigits:2}):String(v);
const norm=x=>String(x||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const finished=r=>["FT","AOT","AP"].includes(r.status)&&!!r.score;
const rich=r=>Object.keys(r.stats_home||{}).length+Object.keys(r.stats_away||{}).length>0||!!r.goal_events?.length;
const seasonYear=r=>Number(r.date.slice(0,4))-(Number(r.date.slice(5,7))<7?1:0);
function season(r){if(r.sport==="tennis"||(r.sport==="dart"&&r.league!=="PDC World Championship"))return r.date.slice(0,4);if(r.sport==="dart")return String(Number(r.date.slice(0,4))+(Number(r.date.slice(5,7))>=11?1:0));const y=seasonYear(r);return y+"/"+String(y+1).slice(-2);}
function table(head,rows){const t=el("table"),thead=el("thead"),tr=el("tr");head.forEach(x=>tr.append(el("th",x)));thead.append(tr);t.append(thead);const body=el("tbody");for(const row of rows){const tr=el("tr");row.forEach(x=>tr.append(el("td",fmt(x))));body.append(tr);}t.append(body);return t;}
function link(url,txt){if(!/^https:\/\//.test(url||""))return el("span","");const a=el("a",txt);a.href=url;a.target="_blank";a.rel="noopener noreferrer";return a;}
const cache=new Map();
async function playerData(r,where,button){
 button.disabled=true;where.textContent="Wczytywanie danych zawodników…";
 try{
  const path="./player_logs/"+r.sport+"-"+seasonYear(r)+".json";
  if(!cache.has(path))cache.set(path,fetch(path).then(x=>{if(!x.ok)throw Error();return x.json();}).catch(e=>{cache.delete(path);throw e;}));
  const d=await cache.get(path),key=JSON.stringify([r.date,r.league,r.home,r.away,r.score]),rows=d.games[key]||[];
  where.replaceChildren();if(!rows.length){where.textContent="Brak potwierdzonego zestawienia zawodników dla tego meczu.";return;}
  for(const team of [r.home,r.away]){where.append(el("h3",team));const wrap=el("div",undefined,"scroll");wrap.append(table(d.columns.map(k=>({player:"Zawodnik",team:"Drużyna",position:"Pozycja"}[k]||labels[k]||k)),rows.filter(x=>x[1]===team)));where.append(wrap);}
  where.append(link(d.source,"Źródło danych zawodników"));
 }catch{where.textContent="Dane zawodników niedostępne dla tego sezonu lub chwilowy błąd pobierania.";button.disabled=false;}
}
function matchRow(r){
 const root=el("details",undefined,"match"),summary=el("summary"),line=el("div",undefined,"line"),meta=el("div",undefined,"metadata");
 const home=el("span",r.home,"name"),away=el("span",r.away,"name"),score=el("span",r.score?r.score.replace(":"," : "):"—","score");
 if(r.sport!=="tennis"&&finished(r)&&/^\d+:\d+$/.test(r.score)){const [a,b]=r.score.split(":").map(Number);home.classList.add(a>b?"good":a<b?"bad":"draw");away.classList.add(b>a?"good":b<a?"bad":"draw");}else if(r.sport==="tennis"&&finished(r)){home.classList.add("good");away.classList.add("bad");}
 line.append(home,score,away);meta.textContent=r.date+" · "+r.league+(r.tournament?" · "+r.tournament:"")+(r.archive?" · Wyscout 2017/18":"")+" · "+(finished(r)?(rich(r)?"statystyki":"sam wynik"):({NS:"nadchodzący",POST:"przełożony",CONFLICT:"sprzeczne wyniki"}[r.status]||"brak potwierdzenia"));
 summary.append(line,meta);root.append(summary);
 root.addEventListener("toggle",()=>{
  if(!root.open||root.children.length>1)return;
  const detail=el("div",undefined,"detail");
  const info=[r.sport==="tennis"?"Zwycięzca po lewej · data startu turnieju":null,r.half_time?"Do przerwy: "+r.half_time:null,r.round?"Runda: "+r.round:null,r.surface?"Nawierzchnia: "+r.surface:null,r.best_of?"Maks. setów: "+r.best_of:null,r.venue?"Stadion: "+r.venue:null,r.city?"Miasto: "+r.city:null,r.attendance?"Frekwencja: "+fmt(r.attendance):null,r.kickoff_utc?"Czas UTC: "+r.kickoff_utc:null,r.date_basis&&r.sport!=="tennis"?"Podstawa daty: "+r.date_basis:null].filter(Boolean);
  if(info.length)detail.append(el("p",info.join(" · "),"muted"));
  if(finished(r)&&r.sport!=="tennis"&&/^\d+:\d+$/.test(r.score)){const [a,b]=r.score.split(":").map(Number);detail.append(el("p","Suma: "+(a+b)+" · różnica: "+Math.abs(a-b)+(r.sport==="football"?" · obie strzeliły: "+(a&&b?"tak":"nie"):"")));}
  if(r.goal_events?.length){detail.append(el("h3","Bramki"+(r.goals_complete?"":" · niepełna lista")));for(const g of r.goal_events){detail.append(el("p",(g.minute?g.minute+"′ · ":"")+g.score+" · "+(g.scorer||"Strzelec nieznany")+(g.penalty?" · karny":"")+(g.own_goal?" · samobój":"")));}}
  const keys=[...new Set([...Object.keys(r.stats_home||{}),...Object.keys(r.stats_away||{})])];
  if(keys.length){const wrap=el("div",undefined,"scroll");wrap.append(table(["Statystyka",r.home,r.away],keys.map(k=>[labels[k]||k,r.stats_home?.[k],r.stats_away?.[k]])));detail.append(wrap);}
  else detail.append(el("p","Brak szczegółowych pomiarów; nie zastąpiono ich zerami.","muted"));
  if(["nba","nhl"].includes(r.sport)&&finished(r)){const btn=el("button","Pokaż statystyki zawodników"),out=el("div");btn.onclick=()=>playerData(r,out,btn);detail.append(btn,out);}
  const sources=el("p");sources.append(link(r.source,"Źródło wyniku"));if(r.detail_source&&r.detail_source!==r.source){sources.append(document.createTextNode(" · "),link(r.detail_source,"Źródło statystyk"));}if(r.license)sources.append(document.createTextNode(" · "+r.license));detail.append(sources);root.append(detail);
 });return root;
}
function choices(id,values,label){
 const select=$(id),selected=select.value;select.replaceChildren();const all=el("option",label);all.value="";select.append(all);
 for(const v of values){const o=el("option",v);o.value=v;select.append(o);}if(values.includes(selected))select.value=selected;
}
Promise.all([fetch("./match_details.json",{cache:"no-store"}).then(r=>{if(!r.ok)throw Error();return r.json();}),fetch("./archive_extra.json",{cache:"no-store"}).then(r=>{if(!r.ok)throw Error();return r.json();})]).then(([core,extra])=>{
 const all=[];for(const x of [core,extra])for(const [sport,rows] of Object.entries(x.matches||{}))for(const r of rows)all.push({...r,sport,season:season({...r,sport})});
 $("status").textContent="Kontrola: "+core.checked_at+" · "+all.length.toLocaleString("pl-PL")+" rekordów · wybierz filtry i rozwiń spotkanie.";
 let page=0,filtered=[],size=40;
 function refreshOptions(){const selected=all.filter(r=>$("sport").value==="all"||r.sport===$("sport").value);choices("season",[...new Set(selected.map(r=>r.season))].sort().reverse(),"Wszystkie sezony");const v=$("season").value;choices("league",[...new Set(selected.filter(r=>!v||r.season===v).map(r=>r.league))].sort(),"Wszystkie ligi");}
 function calc(){
  const sport=$("sport").value,q=norm($("query").value),scope=$("scope").value;
  filtered=all.filter(r=>(sport==="all"||r.sport===sport)&&(!$("season").value||r.season===$("season").value)&&(!$("league").value||r.league===$("league").value)&&(!$("from").value||r.date>=$("from").value)&&(!$("to").value||r.date<=$("to").value)&&(!q||norm([r.home,r.away,r.league,r.tournament].join(" ")).includes(q))&&(scope==="all"||(scope==="finished"&&finished(r))||(scope==="rich"&&finished(r)&&rich(r))||(scope==="pending"&&!finished(r))));
  filtered.sort((a,b)=>$("sort").value==="new"?b.date.localeCompare(a.date):a.date.localeCompare(b.date));page=0;render();
  const metrics=$("metrics");metrics.replaceChildren();
  for(const [label,val] of [["Spotkania",filtered.length],["Potwierdzone",filtered.filter(finished).length],["Ze statystykami",filtered.filter(r=>finished(r)&&rich(r)).length],["Bez wyniku",filtered.filter(r=>!finished(r)).length]]){const box=el("div",undefined,"metric");box.append(el("span",label,"muted"),el("strong",val.toLocaleString("pl-PL")));metrics.append(box);}
  const target=$("averages");target.replaceChildren();if(sport==="all"){target.append(el("p","Wybierz jedną dyscyplinę, aby porównać statystyki."));return;}
  const vals={};for(const r of filtered.filter(finished)){for(const side of ["stats_home","stats_away"])for(const [k,v] of Object.entries(r[side]||{})){if(typeof v!=="number"||!Number.isFinite(v))continue;const a=vals[k]||[0,0];a[0]+=v;a[1]++;vals[k]=a;}}
  if(Object.keys(vals).length)target.append(table(["Statystyka","Średnia na stronę","Liczba pomiarów"],Object.entries(vals).map(([k,[sum,n]])=>[labels[k]||k,Math.round(sum/n*100)/100,n])));else target.append(el("p","Brak pomiarów w tej próbie."));
 }
 function render(){const out=$("matches");out.replaceChildren();for(const r of filtered.slice(page*size,(page+1)*size))out.append(matchRow(r));if(!filtered.length)out.append(el("p","Brak spotkań dla tych filtrów."));$("page").textContent="Strona "+(page+1)+" / "+Math.max(1,Math.ceil(filtered.length/size));$("prev").disabled=page===0;$("next").disabled=(page+1)*size>=filtered.length;}
 $("sport").onchange=()=>{refreshOptions();calc();};$("season").onchange=()=>{refreshOptions();calc();};
 for(const id of ["league","from","to","scope","sort"])$(id).onchange=calc;
 $("query").oninput=calc;$("prev").onclick=()=>{if(page>0){page--;render();}};$("next").onclick=()=>{if((page+1)*size<filtered.length){page++;render();}};
 $("reset").onclick=()=>{$("sport").value="football";for(const id of ["season","league","query","from","to"])$(id).value="";$("scope").value="finished";$("sort").value="new";refreshOptions();calc();};
 const warnings=$("warnings");for(const w of core.warnings||[])warnings.append(el("p",w,"warn"));
 refreshOptions();calc();
}).catch(()=>{$("status").textContent="Nie udało się odczytać wspólnego archiwum. Wróć po kolejnej aktualizacji.";});
})();
