"use strict";
const $=id=>document.getElementById(id), C=window.TrendCore;
const labels={for:"Zdobyte gole / punkty / sety",against:"Stracone gole / punkty / sety",total:"Łącznie gole / punkty / sety",margin:"Różnica wyniku",won:"Wygrana (0/1)",btts:"Obie strzelą (0/1)",clean_sheet:"Czyste konto (0/1)",htft_reversal:"Łamak HT/FT (0/1)",comeback:"Odrobił przegraną połowę (0/1)",lost_lead:"Przegrał pomimo prowadzenia (0/1)",first_half_goals:"Gole w 1. połowie",second_half_goals:"Gole w 2. połowie",ht_total:"Gole 1. połowa łącznie",second_half_total:"Gole 2. połowa łącznie",corners:"Rzuty rożne",foul_events:"Zdarzenia faulowe",yellow_cards:"Żółte kartki",second_yellows:"Drugie żółte kartki",red_cards:"Czerwone kartki",shots:"Strzały",accurate_shots:"Celne strzały",passes:"Podania",accurate_passes:"Celne podania",pts:"Punkty zawodnika",reb:"Zbiórki",oreb:"Zbiórki ofensywne",dreb:"Zbiórki defensywne",ast:"Asysty",stl:"Przechwyty",blk:"Bloki",tov:"Straty",pf:"Faule",fgm:"Trafione rzuty",fga:"Próby rzutów",fg3m:"Trafione trójki",fg3a:"Próby za trzy",ftm:"Trafione wolne",fta:"Próby wolnych",fg_pct:"Skuteczność rzutów (%)",fg3_pct:"Skuteczność trójek (%)",ft_pct:"Skuteczność wolnych (%)",pra:"Punkty + zbiórki + asysty",pts_reb:"Punkty + zbiórki",pts_ast:"Punkty + asysty",reb_ast:"Zbiórki + asysty",double_double:"Double-double (0/1)",minutes:"Minuty",plus_minus:"+/-",goals:"Gole zawodnika",assists:"Asysty",points:"Punkty kanadyjskie",hits:"Uderzenia ciałem",sog:"Strzały na bramkę",blocked_shots:"Zablokowane strzały",shots_blocked:"Zablokowane strzały",goals_pp:"Gole w przewadze",pim:"Minuty kar",takeaways:"Przejęcia",giveaways:"Straty krążka",faceoff_win_pct:"Wygrane wznowienia (format źródła)",faceoff_pct:"Wygrane wznowienia (%)",saves:"Obrony",shots_against:"Strzały przeciwnika",save_pct:"Skuteczność obron",toi_minutes:"Czas na lodzie (min)",dart_avg:"Średnia z 3 lotek",five_sets:"Pięć setów (0/1)",aces:"Asy serwisowe",double_faults:"Podwójne błędy",first_serve_pct:"Pierwszy serwis (%)",serve_points_won_pct:"Wygrane punkty serwisowe (%)",break_points_saved_pct:"Obronione break pointy (%)",first_serve_won_pct:"Skuteczność pierwszego serwisu (%)",second_serve_won_pct:"Skuteczność drugiego serwisu (%)",serve_points:"Punkty serwisowe",service_games:"Gemy serwisowe",break_points_saved:"Obronione break pointy",break_points_faced:"Break pointy przeciwnika"};
const human=k=>labels[k]||(k.startsWith("total_")?"Łącznie: "+(labels[k.slice(6)]||k.slice(6)):k);
const displaySport={football:"Piłka nożna",nba:"NBA",nhl:"NHL",dart:"Dart",volleyball:"Siatkówka",tennis:"Tenis",nba_players:"NBA zawodnicy",nhl_players:"NHL zawodnicy"};
const site=new URLSearchParams(location.search);
const preferenceKey="sport-analytics-trends-3.7";
let prefs={};try{prefs=JSON.parse(localStorage.getItem(preferenceKey)||"{}")}catch{}
function remember(){try{const p={};for(const id of ["sport","window","period","phase","direction","lineMode","line"])p[id]=$(id).value;localStorage.setItem(preferenceKey,JSON.stringify(p))}catch{}}

const fmt=x=>C.finite(x)?x.toLocaleString("pl-PL",{maximumFractionDigits:2}):"—";
const pct=x=>C.finite(x)?(100*x).toLocaleString("pl-PL",{maximumFractionDigits:1})+"%":"—";
const el=(tag,t,cl)=>{const a=document.createElement(tag);if(t!==undefined)a.textContent=t;if(cl)a.className=cl;return a};
const opts=(id,arr,defaultValue)=>{let select=$(id);select.replaceChildren();for(const [v,t] of arr){let a=el("option",t);a.value=v;select.append(a)}if(arr.some(a=>a[0]===defaultValue))select.value=defaultValue;};
const values=(a)=>[...new Set(a)].sort((x,y)=>x.localeCompare(y,"pl"));
const row=(target,arr,cl)=>{let tr=el("tr");arr.forEach((v,i)=>tr.append(el("td",v,i===arr.length-1?cl:undefined)));$(target).append(tr)};
const kpi=(target,label,value,note)=>{let a=el("div",undefined,"lab-kpi");a.append(el("span",label),el("strong",value));if(note)a.append(el("small",note));$(target).append(a)};
const statusMap={hit:"Trafienie",miss:"Nietrafienie",push:"Równy progowi",missing:"Brak danych"};
const venueName=x=>({home:"Dom",away:"Wyjazd",Unknown:"Nieznana"})[x]||x;
let db={},index={},chosen=null,serial=0,leagueSerial=0,leagueRows=[];
async function read(path){let r=await fetch(path,{cache:"no-store"});if(!r.ok)throw Error("Brak danych");return r.json()}
function reset(){$("phaseLabel").hidden=!["nba","nhl","nba_players","nhl_players"].includes($("sport").value);leagueSerial++;leagueRows=[];for(let k of ["league","entity","metric","venue","opponent","format"])opts(k,[]);chosen=null;clearStats()}
function clearStats(){for(let id of ["kpis","games","backtest","venueForm"])$(id).replaceChildren();$("sampleNote").textContent="Brak danych dla wybranego zakresu.";$("backtestNote").textContent=""}
async function load(){
 let sport=$("sport").value,id=++serial;reset();$("status").textContent="Wczytywanie…";
 try{let x=await read("trend_data/"+sport+".json");if(id!==serial)return;db=x;
 let list=db.files||[];$("coverage").textContent=list.reduce((n,r)=>n+r.entities,0)+" profili • "+(db.checked_at||"brak daty");
 if(!list.length){$("status").textContent=sport==="volleyball"?"Brak potwierdzonych datowanych meczów. Statystyki sezonowe pozostają w zakładce siatkówki.":"Brak zweryfikowanych rekordów.";return}
 opts("league",list.map(r=>[r.league,r.league]),site.get("league"));await changeLeague();
 }catch(e){if(id===serial)$("status").textContent="Nie udało się odczytać archiwum. Uruchom aktualizację."}
}
async function changeLeague(){
 let id=++leagueSerial,sport=$("sport").value;leagueRows=[];chosen=null;opts("entity",[]);clearStats();
 const entry=(db.files||[]).find(x=>x.league===$("league").value);
 if(!entry||!new RegExp("^"+sport+"-[0-9]+[.]json$").test(entry.file))return;
 $("status").textContent="Wczytywanie ligi…";
 try{let payload=await read("trend_data/"+entry.file);if(id!==leagueSerial||sport!==$("sport").value)return;
 leagueRows=payload.entities||[];opts("entity",leagueRows.map(r=>[r.id,r.name]),site.get("entity"));changeEntity()
 }catch(e){if(id===leagueSerial)$("status").textContent="Nie udało się odczytać danych ligi."}
}
function changeEntity(){chosen=leagueRows.find(r=>r.league===$("league").value&&r.id===$("entity").value);if(!chosen){clearStats();return}
 let rows=chosen.games,prev=$("metric").value;
 let metrics=values(rows.flatMap(r=>Object.keys(r.v)));opts("metric",metrics.map(x=>[x,human(x)]),site.get("metric")||prev||"for");
 opts("venue",[["","Wszystkie"],...values(rows.map(r=>r.venue||"Unknown")).map(v=>[v,venueName(v)])],"");
 const opp=new Map(rows.map(r=>[r.opponent_id,r.opponent]));opts("opponent",[["","Wszyscy"],...[...opp].sort((a,b)=>a[1].localeCompare(b[1],"pl"))],"");
 let fm=values(rows.map(r=>r.format).filter(Boolean));$("formatLabel").hidden=$("sport").value!=="tennis";
 opts("format",fm.length?fm.map(x=>[x,"Maks. "+x+" sety (best of)"]):[["","Brak formatu"]],fm[0]);render();
}
function rowsFiltered(ignoreVenue=false){let rows=[...chosen.games],venue=$("venue").value,opp=$("opponent").value,format=$("format").value,period=$("period").value;
 if(!$("phaseLabel").hidden&&$("phase").value!=="all")rows=rows.filter(r=>r.game_type===$("phase").value);
 if(venue&&!ignoreVenue)rows=rows.filter(r=>r.venue===venue);if(opp)rows=rows.filter(r=>r.opponent_id===opp);if($("sport").value==="tennis"&&format)rows=rows.filter(r=>r.format===format);
 if(period!=="all"){let cut=new Date((index.date||db.checked_at)+"T00:00:00Z");cut.setUTCDate(cut.getUTCDate()-Number(period));rows=rows.filter(r=>r.date>=cut.toISOString().slice(0,10))}
 return rows
}
function render(){clearStats();if(!chosen)return;let rows=rowsFiltered(),metric=$("metric").value,w=Number($("window").value),dir=$("direction").value,auto=$("lineMode").value==="auto";
 if(auto){let value=C.lineAuto(rows.slice(0,w),metric);$("line").value=value??"";$("line").disabled=true}else $("line").disabled=false;
 let line=$("line").value===""?NaN:Number($("line").value);
 $("status").textContent=chosen.name+" · "+chosen.league+" · "+rows.length+" meczów po filtrach · ostatni: "+(rows[0]?.date||"brak")+(rows[0]?.date_basis==="tournament_start"?" (data startu turnieju)":"")+(rows.some(r=>r.archive)?" · zawiera dane historyczne":"");
 if(!C.finite(line)||!rows.length)return;let s=C.stats(rows,metric,line,dir,w);
 let venues=rowsFiltered(true), types=[["","Wszystkie"],...values(venues.map(r=>r.venue||"Unknown")).map(v=>[v,venueName(v)])];
 for(const [v,label] of types){let group=venues.filter(r=>!v||(r.venue||"Unknown")===v);
  for(const n of [5,10,15,20]){const sample=group.slice(0,n),z=C.stats(sample,metric,line,dir,n);
   row("venueForm",[label+" · "+n,sample.length,z.known,fmt(z.mean),fmt(z.median),fmt(z.min),fmt(z.max)]);
  }
 }
 kpi("kpis","Trafienia",s.hits+"/"+s.n,"Rozstrzygnięte obserwacje");
 kpi("kpis","Częstość historyczna",pct(s.raw),"Nie jest prognozą");
 kpi("kpis","Wygładzona częstość",pct(s.shrunk),"Neutralny prior 4/4");
 kpi("kpis","Średnia",fmt(s.mean),"Mediana "+fmt(s.median));
 kpi("kpis","Aktualna seria",s.streak,"Kolejne trafienia; brak danych przerywa serię");
 kpi("kpis","Niepełne / równe",s.missing+" / "+s.push,"Wyłączone z mianownika");
 if(s.interval)kpi("kpis","Przedział Wilsona 95%",pct(s.interval[0])+"–"+pct(s.interval[1]),"Niepewność próby");
 kpi("kpis","Zakres",fmt(s.min)+"–"+fmt(s.max),"Z dostępnych odczytów");
 $("sampleNote").textContent=s.n<15?"Mała próba: poniżej 15 rozstrzygniętych meczów. Nie używamy jej w skanerze.":"Próba zawiera "+s.n+" rozstrzygniętych meczów. Wynik historyczny nie gwarantuje następnego wyniku.";
 for(let x of s.records){let r=x.r;row("games",[r.date+(r.date_basis?"*":""),r.opponent,venueName(r.venue),r.score,fmt(x.value),statusMap[x.status]],x.status)}
 // Tennis archives use tournament-start dates, so strict held-out day grouping avoids same-tournament leakage.
 let b=C.backtest(rows,metric,line,dir,w,auto);kpi("backtest","Sprawdzone wyniki",b.count);
 if(b.count){kpi("backtest","Brier surowy",fmt(b.brierRaw));kpi("backtest","Brier wygładzony",fmt(b.brierShrink));kpi("backtest","Brier 50/50",fmt(b.brierNeutral));kpi("backtest","Gdy historia ≥80%",b.highN?b.highHit+"/"+b.highN:"—","Wyniki następnych testowanych meczów");}
 $("backtestNote").textContent=b.count<30?"Zbyt mało testów do rzetelnej oceny. Wybierz 15/20 meczów i dłuższy zakres.":"Test retrospektywny na wybranym progu i danych. Nie jest niezależnym dowodem przewagi; wybór progu po obejrzeniu historii może zafałszować ocenę.";
}
function scanRender(){let rows=index.daily?.[$("scanDate").value]||[];$("scan").replaceChildren();if(!rows.length){row("scan",["Brak danych spełniających warunki","—","—","—","—","—"]);return}for(let r of rows)row("scan",[(displaySport[r.sport]||r.sport)+" · "+r.league,r.name,r.opponent,human(r.metric),(r.direction==="over"?"> ":"< ")+r.line,r.hits+"/"+r.n+" · "+pct(r.hits/r.n)])}
$("sport").addEventListener("change",load);$("league").addEventListener("change",changeLeague);$("entity").addEventListener("change",changeEntity);for(let id of ["metric","window","venue","opponent","format","phase","period","direction","line","lineMode"])$(id).addEventListener("change",render);$("scanDate").addEventListener("change",scanRender);
for(const id of ["sport","window","period","phase","direction","lineMode"]){const v=id==="sport"?(site.get("sport")||prefs[id]):prefs[id];if([...$(id).options].some(o=>o.value===v))$(id).value=v}
if(prefs.lineMode==="manual"&&prefs.line!==undefined&&Number.isFinite(Number(prefs.line)))$("line").value=prefs.line;
for(const id of ["sport","window","period","phase","direction","lineMode","line"])$(id).addEventListener("change",remember);
read("trend_data/index.json").then(x=>{index=x;let days=Array.from({length:7},(_,i)=>{let d=new Date(x.date+"T00:00:00Z");d.setUTCDate(d.getUTCDate()+i);return d.toISOString().slice(0,10)});opts("scanDate",days.map(d=>[d,d]),x.date);scanRender();}).catch(()=>{});
load();

