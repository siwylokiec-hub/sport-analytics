"use strict";
(()=>{
const $=id=>document.getElementById(id);
const el=(tag,txt,cls)=>{const a=document.createElement(tag);if(txt!=null)a.textContent=String(txt);if(cls)a.className=cls;return a;};
const btn=(txt,fn,cls)=>{const b=el("button",txt,cls);b.type="button";b.onclick=fn;return b;};
const sportNames={football:"⚽ Piłka nożna",nba:"🏀 NBA",nhl:"🏒 NHL",dart:"🎯 Dart",volleyball:"🏐 Siatkówka",tennis:"🎾 Tenis"};
const countries={England:"Anglia",Germany:"Niemcy",Spain:"Hiszpania",Italy:"Włochy",France:"Francja",Netherlands:"Holandia",Portugal:"Portugalia",Poland:"Polska",Chile:"Chile",Bolivia:"Boliwia",Brazil:"Brazylia",Argentina:"Argentyna",Paraguay:"Paragwaj",Uruguay:"Urugwaj",Ecuador:"Ekwador",Peru:"Peru",Venezuela:"Wenezuela",Colombia:"Kolumbia","Costa Rica":"Kostaryka",International:"Międzynarodowe",Other:"Inne",Austria:"Austria",Scotland:"Szkocja",Belgium:"Belgia",Greece:"Grecja",Turkey:"Turcja",Switzerland:"Szwajcaria","Czech Republic":"Czechy",Denmark:"Dania",Sweden:"Szwecja",Norway:"Norwegia",Finland:"Finlandia",Ireland:"Irlandia",Russia:"Rosja",Romania:"Rumunia",Hungary:"Węgry",Japan:"Japonia","South Korea":"Korea Południowa","USA / Canada":"USA / Kanada"};
Object.assign(countries,{Iceland:"Islandia",Bulgaria:"Bułgaria",Serbia:"Serbia",Slovenia:"Słowenia",Croatia:"Chorwacja",Slovakia:"Słowacja",Ukraine:"Ukraina",Estonia:"Estonia",Latvia:"Łotwa",Lithuania:"Litwa",Australia:"Australia",China:"Chiny","Saudi Arabia":"Arabia Saudyjska",Mexico:"Meksyk","South Africa":"RPA",Israel:"Izrael",Cyprus:"Cypr",Georgia:"Gruzja",Armenia:"Armenia",Azerbaijan:"Azerbejdżan",Kazakhstan:"Kazachstan",Belarus:"Białoruś",Moldova:"Mołdawia",Malta:"Malta",Luxembourg:"Luksemburg",Albania:"Albania","Bosnia and Herzegovina":"Bośnia i Hercegowina","North Macedonia":"Macedonia Północna",Montenegro:"Czarnogóra",Kosovo:"Kosowo",Wales:"Walia","Northern Ireland":"Irlandia Północna","New Zealand":"Nowa Zelandia",Indonesia:"Indonezja",Malaysia:"Malezja",Singapore:"Singapur",Thailand:"Tajlandia",Vietnam:"Wietnam",India:"Indie",Iran:"Iran",Iraq:"Irak",Qatar:"Katar","United Arab Emirates":"ZEA",Egypt:"Egipt",Morocco:"Maroko",Algeria:"Algieria",Tunisia:"Tunezja",Nigeria:"Nigeria",Ghana:"Ghana",Kenya:"Kenia",Cameroon:"Kamerun",Senegal:"Senegal"});
const cn=x=>countries[x]||x;
const codes={England:"GB",Germany:"DE",Spain:"ES",Italy:"IT",France:"FR",Netherlands:"NL",Portugal:"PT",Poland:"PL",Chile:"CL",Bolivia:"BO",Brazil:"BR",Argentina:"AR",Paraguay:"PY",Uruguay:"UY",Ecuador:"EC",Peru:"PE",Venezuela:"VE",Colombia:"CO","Costa Rica":"CR",Austria:"AT",Belgium:"BE",Greece:"GR",Turkey:"TR",Switzerland:"CH","Czech Republic":"CZ",Denmark:"DK",Sweden:"SE",Norway:"NO",Finland:"FI",Ireland:"IE",Russia:"RU",Romania:"RO",Hungary:"HU",Japan:"JP","South Korea":"KR",Iceland:"IS",Bulgaria:"BG",Serbia:"RS",Slovenia:"SI",Croatia:"HR",Slovakia:"SK",Ukraine:"UA",Estonia:"EE",Latvia:"LV",Lithuania:"LT",Australia:"AU",China:"CN","Saudi Arabia":"SA",Mexico:"MX","South Africa":"ZA",Israel:"IL",Cyprus:"CY",Georgia:"GE",Armenia:"AM",Azerbaijan:"AZ",Kazakhstan:"KZ",Belarus:"BY",Moldova:"MD",Malta:"MT",Luxembourg:"LU",Albania:"AL","Bosnia and Herzegovina":"BA","North Macedonia":"MK",Montenegro:"ME",Kosovo:"XK",Wales:"GB","Northern Ireland":"GB","New Zealand":"NZ",Indonesia:"ID",Malaysia:"MY",Singapore:"SG",Thailand:"TH",Vietnam:"VN",India:"IN",Iran:"IR",Iraq:"IQ",Qatar:"QA","United Arab Emirates":"AE",Egypt:"EG",Morocco:"MA",Algeria:"DZ",Tunisia:"TN",Nigeria:"NG",Ghana:"GH",Kenya:"KE",Cameroon:"CM",Senegal:"SN"};
function flagCodes(country){const subdivision={England:"gbeng",Scotland:"gbsct",Wales:"gbwls"}[country];if(subdivision)return [subdivision];if(country==="USA / Canada")return ["us","ca"];return Object.hasOwn(codes,country)?[codes[country].toLowerCase()]:[]}
function flagNode(country){const box=el("span",null,"league-flag");box.setAttribute("aria-hidden","true");const list=flagCodes(country);if(!list.length){box.append(el("span","🌍","flag-disc flag-fallback"));return box}for(const code of list){const ring=el("span",null,"flag-disc"),img=el("img");img.src="./flags/"+code+".png";img.alt="";img.width=48;img.height=48;img.decoding="async";img.loading="lazy";img.onerror=()=>ring.replaceChildren(el("span","🌍","flag-fallback"));ring.append(img);box.append(ring)}return box}
const metric={reported_yellow_cards:"Zarejestrowane żółte kartki",reported_red_cards:"Zarejestrowane czerwone kartki",reported_substitutions:"Zarejestrowane zmiany",first_half_goals:"Gole w pierwszej połowie",second_half_goals:"Gole w drugiej połowie",corners:"Rzuty rożne",foul_events:"Faule",yellow_cards:"Żółte kartki",second_yellows:"Drugie żółte kartki",red_cards:"Czerwone kartki",shots:"Strzały",accurate_shots:"Strzały celne",passes:"Podania",accurate_passes:"Celne podania",possession:"Posiadanie piłki (%)",pass_accuracy_pct:"Celność podań (%)",shot_accuracy_pct:"Celność strzałów (%)",offsides:"Spalone",xg:"Oczekiwane gole (xG)",pts:"Punkty",reb:"Zbiórki",oreb:"Zbiórki ofensywne",dreb:"Zbiórki defensywne",ast:"Asysty",stl:"Przechwyty",blk:"Bloki",tov:"Straty",pf:"Faule",fgm:"Trafione rzuty z gry",fga:"Próby rzutów z gry",fg3m:"Trafione trójki",fg3a:"Próby za trzy",ftm:"Trafione wolne",fta:"Próby wolnych",fg_pct:"Skuteczność z gry (%)",fg3_pct:"Skuteczność za trzy (%)",ft_pct:"Skuteczność wolnych (%)",plus_minus:"+/-",minutes:"Minuty",goals:"Gole",assists:"Asysty",points:"Punkty",hits:"Uderzenia ciałem",shots_blocked:"Zablokowane strzały",blocked_shots:"Zablokowane strzały",goals_pp:"Gole w przewadze",pim:"Minuty kar",takeaways:"Przejęcia krążka",giveaways:"Straty krążka",faceoff_win_pct:"Wygrane wznowienia (%)",faceoff_pct:"Wygrane wznowienia (ułamek)",sog:"Strzały na bramkę",saves:"Obrony",shots_against:"Strzały przeciwko",save_pct:"Skuteczność obron (ułamek)",toi:"Czas na lodzie",dart_avg:"Średnia z 3 lotek",aces:"Asy",double_faults:"Podwójne błędy",first_serve_pct:"Pierwszy serwis (%)",serve_points_won_pct:"Wygrane punkty serwisowe (%)",break_points_saved_pct:"Obronione break pointy (%)",rank:"Ranking",rank_points:"Punkty rankingowe",serve_points:"Punkty serwisowe",first_serve_in:"Celny pierwszy serwis",first_serve_won:"Wygrane po pierwszym serwisie",second_serve_won:"Wygrane po drugim serwisie",service_games:"Gemy serwisowe",break_points_saved:"Obronione break pointy",break_points_faced:"Break pointy rywala",player:"Zawodnik",team:"Drużyna",position:"Pozycja"};
const fmt=x=>x==null?"—":typeof x==="number"?x.toLocaleString("pl-PL",{maximumFractionDigits:2}):typeof x==="string"?x:JSON.stringify(x);
const normal=x=>String(x||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const dt=s=>new Date(s+"T12:00:00Z");
const valid=s=>/^\d{4}-\d{2}-\d{2}$/.test(s||"")&&!Number.isNaN(dt(s).getTime())&&dt(s).toISOString().slice(0,10)===s;
const shift=(s,n)=>{const d=dt(s);d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10)};
const longDate=s=>dt(s).toLocaleDateString("pl-PL",{timeZone:"UTC",weekday:"long",day:"numeric",month:"long",year:"numeric"});
const today=()=>new Intl.DateTimeFormat("sv-SE",{timeZone:"Europe/Warsaw",year:"numeric",month:"2-digit",day:"2-digit"}).format(new Date());
const scorePair=s=>/^\d+:\d+$/.test(s||"")?s.split(":").map(Number):null;
const done=r=>["FT","AOT","AP"].includes(r.status);
const statusText=r=>r.status==="NS"&&r.info?.fixture_precision==="round"?"Termin orientacyjny":({FT:"Koniec",AOT:"Po dogrywce",AP:"Po karnych",NS:"Planowany",POST:"Przełożony",CANC:"Odwołany",ABD:"Przerwany",CONFLICT:"Sprzeczne dane",UNKNOWN:"Niepotwierdzony"})[r.status]||"Niepotwierdzony";
const sideClass=(r,i)=>{const p=done(r)&&scorePair(r.score);return !p?"":p[0]===p[1]?"cal-draw":p[i]>p[1-i]?"cal-win":"cal-loss"};
const resKey=r=>JSON.stringify([r.date,r.lid,r.hid,r.aid]);
const teamKey=(r,i)=>JSON.stringify([r.sport,r.lid,i?r.aid:r.hid]);
const storage="sport-analytics-calendar-favorites-v1";
let fav={matches:[],teams:[]},oldFav=[],storageOK=true;
try{const f=JSON.parse(localStorage.getItem(storage)||"{}");fav={matches:Array.isArray(f.matches)?f.matches:[],teams:Array.isArray(f.teams)?f.teams:[]};const o=JSON.parse(localStorage.getItem("sport-analytics-favorites-v1")||"[]");if(Array.isArray(o))oldFav=o.filter(x=>x&&typeof x.name==="string");}catch{storageOK=false}
function toggle(k,kind){const a=fav[kind];if(a.includes(k))fav[kind]=a.filter(x=>x!==k);else fav[kind]=[...a,k].slice(-1000);try{localStorage.setItem(storage,JSON.stringify(fav));}catch{storageOK=false}}
const favorite=r=>fav.matches.includes(resKey(r))||[0,1].some(i=>fav.teams.includes(teamKey(r,i)))||oldFav.some(f=>f.type===r.sport&&(!f.group||f.group===r.league)&&[r.home,r.away].map(normal).includes(normal(f.name)));
let idx,selected=today(),sport="football",rows=[],limit=100,loadToken=0,detailToken=0,activeMatch=null,activeTab="stats",sample=15,venue="all",h2hSample=20;
const analysisHome=document.body?.dataset?.analysisHome==="true",pageSize=analysisHome?12:100;
let cardGeneration=0;
const expandedLeagues=new Set();
const cardCache=new Map();
const cache=new Map();
async function get(path){if(cache.has(path))return cache.get(path);const p=fetch(path,{cache:path.includes("?v=")?"default":"no-cache"}).then(r=>{if(!r.ok)throw Error("HTTP "+r.status);return r.json()});cache.set(path,p);if(cache.size>22)cache.delete(cache.keys().next().value);try{return await p}catch(e){cache.delete(path);throw e}}
const opt=(v,n)=>new Option(n,v);
function selectOptions(node,values,first){const old=node.value;node.replaceChildren(opt("",first),...values.map(([k,n])=>opt(k,n)));node.value=values.some(x=>x[0]===old)?old:""}
function unpack(a,m){const l=idx.leagues[a[1]];if(!l)return null;return {date:m+"-"+String(a[0]).padStart(2,"0"),lid:a[1],sport:l.sport,league:l.name,country:l.country,home:a[2],away:a[3],score:a[4],status:a[5],season:a[6],hid:a[7],aid:a[8],time:a[9],info:a[10]||{}}}
function timeOf(r){if(r.displayTime!==undefined)return r.displayTime;if(r.info.kickoff_utc&&/([zZ]|[+-]\d\d:\d\d)$/.test(r.info.kickoff_utc)){const d=new Date(r.info.kickoff_utc);if(!isNaN(d))return r.displayTime=d.toLocaleTimeString("pl-PL",{timeZone:"Europe/Warsaw",hour:"2-digit",minute:"2-digit"})+" PL"}return r.displayTime=/^\d{1,2}:\d{2}$/.test(r.time)?r.time+" lok.":""}
function refreshDays(){const strip=$("cal-days");strip.replaceChildren();for(let i=-3;i<=3;i++){const d=shift(selected,i),b=btn("",()=>chooseDate(d));b.append(el("small",d===today()?"Dzisiaj":dt(d).toLocaleDateString("pl-PL",{weekday:"short",timeZone:"UTC"})),el("strong",d.slice(8)+"."+d.slice(5,7)));b.setAttribute("aria-pressed",String(d===selected));b.setAttribute("aria-label",longDate(d));strip.append(b)}}
function sports(){const box=$("cal-sports");box.replaceChildren();for(const [id,n] of Object.entries(analysisHome?{"":"Wszystkie sporty",...sportNames}:sportNames)){const nrows=rows.filter(r=>!id||id===r.sport).length;const b=btn(n+" · "+nrows,()=>{sport=id;const u=new URL(location.href);u.searchParams.set("sport",id);history.replaceState(null,"",u);limit=pageSize;$("cal-country").value="";$("cal-league").value="";sports();selectors();render();});b.setAttribute("aria-pressed",String(sport===id));box.append(b)}}
function selectors(){const a=rows.filter(r=>!sport||sport===r.sport);const cs=new Set(a.map(r=>r.country));selectOptions($("cal-country"),[...cs].sort((a,b)=>cn(a).localeCompare(cn(b),"pl")).map(x=>[x,cn(x)]),"Wszystkie kraje");const lids=[...new Set(a.filter(r=>!$("cal-country").value||r.country===$("cal-country").value).map(r=>r.lid))];selectOptions($("cal-league"),lids.sort((a,b)=>idx.leagues[a].name.localeCompare(idx.leagues[b].name,"pl")).map(id=>[id,idx.leagues[id].name]),"Wszystkie ligi")}
function empty(msg,extra){const a=el("div",null,"cal-empty");a.append(el("p",msg));if(extra)a.append(el("small",extra));return a}
function nearest(direction){const ds=[];for(const [m,v] of Object.entries(idx.months)){for(const day of Object.keys(v.days||{})){const d=m+"-"+day.padStart(2,"0");if(direction<0?d<selected:d>selected)ds.push(d)}}ds.sort();return direction<0?ds.at(-1):ds[0]}
// Calendar and dashboard use only confirmed calendar-index records.
let month43="";
function calendar43(reset=false){
 const root=$("cal43-month");if(analysisHome||!root||!idx)return;
 if(reset||!month43)month43=selected.slice(0,7);
 const [year,month]=month43.split("-").map(Number),first=new Date(Date.UTC(year,month-1,1)),end=new Date(Date.UTC(year,month,0)).getUTCDate();
 $("cal43-month-label").textContent=first.toLocaleDateString("pl-PL",{month:"long",year:"numeric",timeZone:"UTC"});
 root.replaceChildren(...["Pn","Wt","Śr","Cz","Pt","So","Nd"].map(x=>el("small",x,"cal43-weekday")));
 for(let i=0;i<(first.getUTCDay()+6)%7;i++)root.append(el("span","","cal43-blank"));
 for(let n=1;n<=end;n++){
  const d=month43+"-"+String(n).padStart(2,"0"),count=idx.months?.[month43]?.days?.[n]||0;
  const b=btn(String(n),()=>chooseDate(d),"cal43-day");b.setAttribute("aria-label",longDate(d)+" · "+count+" zapisanych spotkań");b.setAttribute("aria-pressed",String(d===selected));
  if(count)b.setAttribute("data-has-games","true");if(d===today())b.setAttribute("data-today","true");
  root.append(b)
 }
}
function moveMonth43(delta){if(!idx)return;const [y,m]=(month43||selected.slice(0,7)).split("-").map(Number);const d=new Date(Date.UTC(y,m-1+delta,1));month43=d.toISOString().slice(0,7);calendar43()}
function sharedStat43(r,key){if(!done(r)||r.info?.partial_goal_only)return null;const a=r.info?.stats_home?.[key],b=r.info?.stats_away?.[key];if(r.info?.stats_home_conflicts?.includes(key)||r.info?.stats_away_conflicts?.includes(key))return null;return Number.isFinite(a)&&Number.isFinite(b)?a+b:null}
function matchMetrics43(r){
 if(r.sport==="football")return [["HT",done(r)&&!r.info.ht_conflict?r.info.half_time:null],["Rożne",sharedStat43(r,"corners")],["Kartki żółte",sharedStat43(r,"yellow_cards")]];
 if(r.sport==="nba")return [["Zbiórki",sharedStat43(r,"reb")],["Asysty",sharedStat43(r,"ast")],["Trójki",sharedStat43(r,"fg3m")]];
 if(r.sport==="nhl")return [["Strzały",sharedStat43(r,"shots")],["Hity",sharedStat43(r,"hits")],["Min. kar",sharedStat43(r,"pim")]];
 if(r.sport==="dart")return [["180",sharedStat43(r,"180s")]];
 return [];
}
function matchExtras43(r){const extra=el("div",null,"match43-extras");for(const [name,value] of matchMetrics43(r)){const cell=el("div",null,"match43-stat");cell.append(el("small",name),el("strong",value==null?"—":fmt(value)));extra.append(cell)}return extra}
function dash42(){
 if(analysisHome||!$("dash42-kpis"))return;
 const day=rows.filter(r=>!sport||r.sport===sport),finished=day.filter(done),next=day.filter(r=>r.status==="NS"),rich=day.filter(r=>r.info?.rich||Object.keys(r.info?.stats_home||{}).length||Object.keys(r.info?.stats_away||{}).length);
 const kpi=(title,value,sub,kind)=>{const a=el("article",null,"dash42-kpi");a.setAttribute("data-kind",kind);const text=el("div",null,"dash43-kpi-text");text.append(el("small",title),el("strong",value),el("span",sub));a.append(text);if(day.length&&kind!=="total"){const visual=el("div",null,"dash43-kpi-meter");visual.setAttribute("style","--pct:"+Math.min(100,100*value/day.length)+"%");visual.setAttribute("aria-label",fmt(100*value/day.length)+"% spotkań wybranego dnia");visual.setAttribute("role","img");a.append(visual)}return a};
 $("dash42-kpis").replaceChildren(kpi("Spotkania",day.length,"Wybrany sport i dzień","total"),kpi("Zakończone",finished.length,"Potwierdzone wyniki","finished"),kpi("Nadchodzące",next.length,"Opublikowany terminarz","upcoming"),kpi("Ze statystykami",rich.length,"Dostępne szczegóły","rich"));
 const favorites=$("dash42-favorites"),mine=day.filter(favorite);favorites.replaceChildren();
 if(!mine.length)favorites.append(el("p","Brak zapisanych spotkań lub drużyn w tym dniu."));
 for(const r of mine.slice(0,6))favorites.append(btn(r.home+" – "+r.away+" · "+(done(r)?r.score:timeOf(r)||"—"),()=>openMatch(r)));
 const week=$("dash42-week");if(week){const days=Array.from({length:7},(_,i)=>{const d=new Date(selected+"T12:00:00Z");d.setUTCDate(d.getUTCDate()+i-3);const day=d.toISOString().slice(0,10),num=idx?.months?.[day.slice(0,7)]?.days?.[Number(day.slice(8))]||0;return {day,num}}),max=Math.max(1,...days.map(x=>x.num));week.replaceChildren();for(const x of days){const b=btn("",()=>chooseDate(x.day),"dash42-week-row");b.setAttribute("aria-label",x.day+" · "+x.num+" spotkań");b.setAttribute("aria-pressed",String(x.day===selected));const track=el("span",null,"dash42-week-track"),bar=el("span",null,"dash42-week-bar");bar.setAttribute("style","width:"+(100*x.num/max)+"%");track.append(bar);b.append(el("small",x.day.slice(5)),track,el("strong",x.num));week.append(b)}}
 const cov=idx?.coverage?.[sport]||{},data=$("dash42-data");
 data.replaceChildren(el("p","Sprawdzenie bazy: "+(idx?.checked||"brak daty")),el("p","Ostatni wynik: "+(cov.last_result||"brak daty")),el("p","Ostatnie statystyki: "+(cov.last_detail||"brak daty")));
}
function render(){++cardGeneration;dash42();const q=normal($("cal-search").value),filter=$("cal-filter").value,country=$("cal-country").value,lid=$("cal-league").value;
const list=rows.filter(r=>(!sport||r.sport===sport)&&(!country||country===r.country)&&(!lid||lid===r.lid)&&(!q||normal(r.home+" "+r.away+" "+r.league).includes(q))&&(!$("cal-favonly").checked||favorite(r))&&(!$("cal-rich").checked||r.info.rich||Object.keys(r.info.stats_home||{}).length||Object.keys(r.info.stats_away||{}).length)&&(!filter||(filter==="finished"?done(r):filter==="upcoming"?r.status==="NS":!done(r)&&r.status!=="NS")));
$("cal-title").textContent=longDate(selected);$("cal-count").textContent=list.length+" spotkań · "+new Set(list.map(r=>r.lid)).size+" lig"+(list.some(r=>r.info.fixture_precision==="round")?" · "+list.filter(r=>r.info.fixture_precision==="round").length+" orientacyjnych":"");const root=$("cal-results");root.replaceChildren();
if(!list.length){const a=empty(rows.length?"Brak spotkań pasujących do filtrów.":"Brak potwierdzonych spotkań w bazie dla tej daty.",rows.length?"Zmień filtry lub dyscyplinę.":selected>idx.checked?"Terminarze obejmują tylko opublikowane daty.":"Nie oznacza to, że tego dnia na pewno nie było meczów.");if(!rows.length){for(const [dir,lab] of [[-1,"Poprzedni dzień z danymi"],[1,"Następny dzień z danymi"]]){const n=nearest(dir);if(n)a.append(btn(lab+" · "+n,()=>chooseDate(n)))}}root.append(a)}
list.sort((a,b)=>Object.keys(sportNames).indexOf(a.sport)-Object.keys(sportNames).indexOf(b.sport)||cn(a.country).localeCompare(cn(b.country),"pl")||a.league.localeCompare(b.league,"pl")||(timeOf(a)||"99").localeCompare(timeOf(b)||"99")||a.home.localeCompare(b.home,"pl"));if(analysisHome){renderAnalysisCards(list,root);$("cal-more").hidden=list.length<=limit;return}const totalByLeague=new Map();for(const r of list)totalByLeague.set(r.lid,(totalByLeague.get(r.lid)||0)+1);const groups=new Map();for(const r of list){if(!groups.has(r.lid))groups.set(r.lid,[]);groups.get(r.lid).push(r)}
let lastSport="";
for(const [id,items] of [...groups].sort(([a],[b])=>Object.keys(sportNames).indexOf(idx.leagues[a].sport)-Object.keys(sportNames).indexOf(idx.leagues[b].sport)||cn(idx.leagues[a].country).localeCompare(cn(idx.leagues[b].country),"pl")||idx.leagues[a].name.localeCompare(idx.leagues[b].name,"pl"))){
const l=idx.leagues[id];if(lastSport!==l.sport){root.append(el("div",sportNames[l.sport],"cal-sport-title"));lastSport=l.sport}
const box=el("section",null,"cal-group");const hd=el("h3",null,"league-heading");const fl=flagNode(l.country);const tl=el("div",null,"league-name");tl.append(el("small",cn(l.country),"league-country"),el("strong",l.name));hd.append(fl,tl,el("span",String(totalByLeague.get(id)),"league-count"));box.append(hd);
const sorted=items.sort((a,b)=>(timeOf(a)||"99").localeCompare(timeOf(b)||"99")||a.home.localeCompare(b.home,"pl"));const cap=limit>=pageSize*2||expandedLeagues.has(id)?items.length:12;for(const r of sorted.slice(0,cap)){const line=el("div",null,"match-line"),b=btn("",()=>openMatch(r),"match-open");b.setAttribute("aria-label","Szczegóły: "+r.home+" – "+r.away);const meta=el("div",null,"match-meta");meta.append(el("strong",statusText(r)));if(timeOf(r))meta.append(el("span",timeOf(r)));const teams=el("div",null,"match-teams");teams.append(el("span",r.home),el("span",r.away));const sc=el("div",null,"match-score"),p=done(r)&&scorePair(r.score);if(p){sc.append(el("span",p[0],sideClass(r,0)),el("span",p[1],sideClass(r,1)))}else sc.append(el("span",done(r)?r.score:"—"));b.append(meta,teams,sc,matchExtras43(r),el("span","›","match43-chevron"));const star=btn(fav.matches.includes(resKey(r))?"★":"☆",()=>{toggle(resKey(r),"matches");render()},"match-star");star.setAttribute("aria-label","Zapisz lub usuń mecz z ulubionych");star.setAttribute("aria-pressed",String(fav.matches.includes(resKey(r))));line.append(b,star);box.append(line)}
if(items.length>cap)box.append(btn("Pokaż pozostałe "+(items.length-cap)+" spotkań tej ligi",()=>{expandedLeagues.add(id);render()}));root.append(box)}
$("cal-more").hidden=limit>=pageSize*2||![...groups.values()].some(xs=>xs.length>12)
}
async function chooseDate(d,updateURL=true){if(!valid(d)||!idx)return;++cardGeneration;selected=d;expandedLeagues.clear();$("cal-date").value=d;$("cal-country").value="";$("cal-league").value="";refreshDays();calendar43(true);limit=pageSize;const token=++loadToken;rows=[];if(!analysisHome&&$("dash42-kpis")){$("dash42-kpis").replaceChildren(el("p","Wczytywanie podsumowania…"));$("dash42-favorites").replaceChildren();$("dash42-data").replaceChildren();if($("dash42-week"))$("dash42-week").replaceChildren()}$("cal-title").textContent=longDate(d);$("cal-count").textContent="";$("cal-results").replaceChildren(empty("Wczytywanie spotkań…"));$("cal-more").hidden=true;
if(updateURL){const u=new URL(location.href);u.searchParams.set("date",d);history.replaceState(null,"",u)}
try{const m=d.slice(0,7);const info=idx.months[m],part=info?.parts?.[Number(d.slice(8))]||(idx.version===1&&info?m+".json":null);const a=part?await get("calendar_data/"+part+"?v="+encodeURIComponent(idx.checked)):[];if(token!==loadToken)return;rows=a.filter(r=>r[0]===Number(d.slice(8))).map(r=>unpack(r,m)).filter(Boolean);sports();selectors();render()}catch(e){if(token!==loadToken)return;$("cal-results").replaceChildren(empty("Nie udało się odczytać danych wybranego dnia.",e.message));$("cal-count").textContent="Błąd odczytu"}}
if($("cal43-month-prev"))$("cal43-month-prev").onclick=()=>moveMonth43(-1);
if($("cal43-month-next"))$("cal43-month-next").onclick=()=>moveMonth43(1);
function table(headers,vals){const wrap=el("div",null,"detail-table"),t=el("table"),head=el("thead"),tr=el("tr");headers.forEach(h=>tr.append(el("th",h)));head.append(tr);t.append(head);const tbody=el("tbody");vals.forEach(row=>{const tr=el("tr");row.forEach(v=>tr.append(el("td",fmt(v))));tbody.append(tr)});t.append(tbody);wrap.append(t);return wrap}
function link(url,label){if(!/^https:\/\//.test(url||""))return null;const a=el("a",label);a.href=url;a.target="_blank";a.rel="noopener noreferrer";return a}
function addSources(out,info){const div=el("p");const seen=new Set();for(const [k,n] of [["source","Źródło wyniku"],["detail_source","Źródło statystyk"],["supplement_source","Źródło dodatkowe"]]){const a=link(info[k],n);if(a&&!seen.has(info[k])){if(seen.size)div.append(" · ");div.append(a);seen.add(info[k])}}if(seen.size)out.append(div);if(info.license||info.detail_license)out.append(el("p",[info.license,info.detail_license].filter(Boolean).join(" · ")))}
async function triangleMeta(r){const id=idx.leagues[r.lid].triangle_id;return id?get("triangle_data/"+id+".json"):null}
async function archiveDetail(r){
 if(!r.info.triangle||!r.season)return r.info;
 const m=await triangleMeta(r),file=m?.match_files?.[r.season];if(!file)return r.info;
 const rows=(await get("triangle_data/"+file)).matches||[],ids=r.info.archive_ids||[r.hid,r.aid];
 const x=rows.find(x=>x.date===r.date&&x.home_id===ids[0]&&x.away_id===ids[1]&&x.score===r.score)
 ||rows.find(x=>x.date===r.date&&x.home===r.home&&x.away===r.away&&x.score===r.score);
 if(!x)return r.info;
 const a={...x,...r.info};for(const k of ["stats_home","stats_away"]){const left=x[k]||{},right=r.info[k]||{};a[k]={...left,...right};for(const name of Object.keys(left))if(name in right&&left[name]!==right[name])delete a[k][name];for(const name of r.info[k+"_conflicts"]||[])delete a[k][name]}
 if(r.info.ht_conflict||x.half_time&&r.info.half_time&&x.half_time!==r.info.half_time){delete a.half_time;a.labels={...a.labels,HTFT:null}}
 return a
}
function hero(r){const root=$("detail-score");root.replaceChildren();const h=el("div",null,"score-hero");h.append(el("strong",r.home,sideClass(r,0)),el("div",r.score?r.score.replace(":"," : "):timeOf(r)||"—","big-score"),el("strong",r.away,sideClass(r,1)));root.append(h,el("p",statusText(r)+" · "+longDate(r.date),"score-status"));const acts=el("div",null,"detail-actions");
for(const [kind,k,n] of [["matches",resKey(r),"mecz"],["teams",teamKey(r,0),r.home],["teams",teamKey(r,1),r.away]]){const b=btn((fav[kind].includes(k)?"★ ":"☆ ")+n,()=>{toggle(k,kind);hero(r);render()});b.setAttribute("aria-pressed",String(fav[kind].includes(k)));acts.append(b)}root.append(acts)}
function goalDistribution(out,r,info){
 if(r.sport!=="football"||!done(r))return;
 const score=scorePair(r.score);if(!score)return;
 const bin=m=>{const s=String(m??"").trim().replace(/[′']/g,"");const p=s.match(/^(\d{1,3})(?:\s*\+\s*(\d{1,2}))?$/);if(!p)return -1;const n=Number(p[1]);if(n<1||n>120)return -1;return n>90?6:Math.min(5,Math.floor((n-1)/15))};
 const groups=Array.isArray(info.scorer_list)&&info.scorer_list.length===2&&info.scorer_list.every((x,i)=>Array.isArray(x)&&x.length===score[i])?info.scorer_list.map(x=>x.map(g=>g.minute)):null;
 const all=Array.isArray(info.goal_minutes)&&info.goal_minutes.length===score[0]+score[1]?info.goal_minutes:null;
 const values=groups&&groups.flat().every(m=>bin(m)>=0)?groups:all&&all.every(m=>bin(m)>=0)?[all]:null;if(!values)return;
 const box=el("div",null,"r42-goalmap");box.append(el("h3","Rozkład bramek · minuty"));const grid=el("div",null,"r42-goalgrid");for(const v of ["Drużyna","1–15","16–30","31–45+","46–60","61–75","76–90+","Dogrywka"])grid.append(el("span",v,"r42-goalhead"));
 values.forEach((v,i)=>{const counts=Array(7).fill(0);v.forEach(m=>counts[bin(m)]++);grid.append(el("span",values.length===2?(i?r.away:r.home):"Cały mecz"));for(const n of counts)grid.append(el("span",n,n?"r42-goalhot":"r42-goalzero"))});box.append(grid,el("p","Pełna liczba minut zgodna z wynikiem. Doliczony czas przypisany do połowy; bez przypisania drużyn, jeśli źródło ich nie wskazuje."));out.append(box)
}
function pair43(name,a,b,note=""){
 const row=el("div",null,"pair43");const head=el("div",null,"pair43-head");
 head.append(el("strong",fmt(a),"pair43-a"),el("span",name),el("strong",fmt(b),"pair43-b"));row.append(head);
 if(Number.isFinite(a)&&Number.isFinite(b)&&a>=0&&b>=0&&a+b>0){const line=el("div",null,"pair43-line"),left=el("span",null,"pair43-left"),right=el("span",null,"pair43-right");left.setAttribute("style","width:"+(100*a/(a+b))+"%");right.setAttribute("style","width:"+(100*b/(a+b))+"%");line.append(left,right);line.setAttribute("aria-hidden","true");row.append(line)}
 if(note)row.append(el("small",note));return row
}
function gauge43(name,z){
 const card=el("div",null,"gauge43-card"),value=z.n?100*z.w/z.n:null,ring=el("div",null,"gauge43-ring");
 if(value!==null)ring.setAttribute("style","--value:"+value+"%");ring.append(el("strong",value===null?"—":fmt(value)+"%"));
 card.append(el("small",name),ring,el("span","Wygrane historycznie"),el("small",z.n?z.w+" z "+z.n+" meczów":"Brak próby"));return card
}
function stats(out,r,info){if(r.status==="CONFLICT"){out.append(empty("Sprzeczne wyniki w źródłach — nie pokazujemy niezweryfikowanych statystyk."));return}if(done(r)&&info.half_time)out.append(el("h3","Do przerwy: "+info.half_time));const a=done(r)?info.stats_home||{}:{},b=done(r)?info.stats_away||{}:{},keys=[...new Set([...Object.keys(a),...Object.keys(b)])].filter(k=>a[k]!=null||b[k]!=null);if(keys.length){
 const card=el("section",null,"compare43-panel");card.append(el("h3","Statystyki meczu"));
 const hdr=el("div",null,"compare43-teams");hdr.append(el("strong",r.home),el("strong",r.away));card.append(hdr);
 for(const k of keys)card.append(pair43(metric[k]||k,a[k],b[k]));
 out.append(card)
 }else out.append(el("p",done(r)?"Brak szczegółowych statystyk w potwierdzonych źródłach.":"Statystyki z tego spotkania pojawią się, gdy źródła opublikują zweryfikowane dane."));
const more=[["Sędzia",info.referee],["Kolejka / runda",info.round],["Stadion",info.venue],["Miasto",info.city],["Frekwencja",info.attendance],["Nawierzchnia",info.surface],["Turniej",info.tournament],["Podstawa daty",info.date_basis]].filter(x=>x[1]!=null&&x[1]!=="");if(more.length)out.append(table(["Informacja","Wartość"],more));
if(info.goal_events?.length){out.append(el("h3","Bramki"+(info.goals_complete?"":" · dostępne zdarzenia")),table(["Minuta","Wynik","Strzelec"],info.goal_events.map(g=>[g.minute??"—",g.score,g.scorer??"—"])))}else if(info.scorer_list?.length){out.append(el("h3","Strzelcy"));info.scorer_list.forEach((g,i)=>out.append(el("p",(i?r.away:r.home)+": "+g.map(x=>(x.minute??"")+"′ "+(x.name||x.scorer||"")).join(" · "))))}else if(info.goal_minutes?.length)out.append(el("p","Minuty bramek: "+info.goal_minutes.join(", ")));
goalDistribution(out,r,info);
if(info.lineups?.length){out.append(el("h3","Dostępne składy"));info.lineups.forEach((g,i)=>out.append(el("p",(i?r.away:r.home)+": "+(Array.isArray(g)?g.join(", "):fmt(g)))))}
addSources(out,info)}
const histCache=new Map();
async function historyRows(r,all=false){
 const key=JSON.stringify([r.date,r.lid,r.hid,r.aid,all]);
 if(histCache.has(key))return histCache.get(key);
 const promise=historyRowsInner(r,all);histCache.set(key,promise);
 if(histCache.size>30)histCache.delete(histCache.keys().next().value);
 try{const rows=await promise;if(rows.errors?.length)histCache.delete(key);return rows}catch(e){histCache.delete(key);throw e}
}
async function historyRowsInner(r,all=false){const l=idx.leagues[r.lid],seen=new Map(),errors=[];const push=x=>{if(x.date>=r.date||!scorePair(x.score)||x.partial_goal_only)return;const k=[x.date,x.home_id,x.away_id].join("|");if(!seen.has(k))seen.set(k,x);else if(seen.get(k)&&seen.get(k).score!==x.score)seen.set(k,null)};
if(l.triangle_id)try{const m=await triangleMeta(r);let yrs=Object.keys(m?.match_files||{}).filter(y=>Number(y.slice(0,4))<=Number(r.date.slice(0,4))).sort().reverse();if(!all)yrs=yrs.slice(0,4);for(const y of yrs)try{const d=await get("triangle_data/"+m.match_files[y]);for(const x of d.matches||[])if([x.home_id,x.away_id].some(k=>k===r.hid||k===r.aid))push(x)}catch(e){errors.push(y)}}catch(e){errors.push("indeks sezonów")}
if(l.history)try{const data=await get("calendar_data/history/"+r.lid+".json");for(const [date,home,away,score,home_id,away_id,stats_home,stats_away,half_time] of data)if([home_id,away_id].some(k=>k===r.hid||k===r.aid))push({date,home,away,score,home_id,away_id,stats_home,stats_away,half_time})}catch(e){errors.push("historia ligi")}
const result=[...seen.values()].filter(Boolean).sort((a,b)=>b.date.localeCompare(a.date));result.errors=errors;return result}
function matchRows(rows){return rows.map(x=>[x.date,x.home+" – "+x.away,x.score,x.half_time||"—"])}
function form(out,r,hs){out.append(el("p","Tylko wcześniejsze spotkania w tej samej lidze. Piłka: maksymalnie 4 dostępne sezony. Dzień meczu nie jest wliczany."));
const control=el("div",null,"detail-actions");for(const n of [5,10,15,20,50,100]){const b=btn(String(n),()=>{sample=n;drawDetail()});b.setAttribute("aria-pressed",String(sample===n));control.append(b)}out.append(control);const vc=el("div",null,"detail-actions");for(const [v,title] of [["all","Wszystkie"],["home","Dom"],["away","Wyjazd"]]){const b=btn(title,()=>{venue=v;drawDetail()});b.setAttribute("aria-pressed",String(venue===v));vc.append(b)}out.append(vc);
for(const [id,name] of [[r.hid,r.home],[r.aid,r.away]]){const games=hs.filter(x=>(venue==="all"&&(x.home_id===id||x.away_id===id))||(venue==="home"&&x.home_id===id)||(venue==="away"&&x.away_id===id)).slice(0,sample);out.append(el("h3",name+" · "+games.length+"/"+sample));if(!games.length){out.append(el("p","Brak wcześniejszych potwierdzonych wyników."));continue}let w=0,d=0,l=0,sc=0,ag=0;const marks=el("div",null,"cal-form");
for(const x of games){const p=scorePair(x.score),home=x.home_id===id,a=p[home?0:1],b=p[home?1:0];sc+=a;ag+=b;if(a>b){w++;marks.append(el("span","W","cal-win"))}else if(a<b){l++;marks.append(el("span","P","cal-loss"))}else{d++;marks.append(el("span","R","cal-draw"))}}
out.append(marks,table(["Próba","Wygrane","Remisy","Przegrane","Śr. zdobyte","Śr. stracone"],[[games.length,w,d,l,sc/games.length,ag/games.length]]),table(["Data","Mecz","Wynik","HT"],matchRows(games)));
const ms=new Map();for(const x of games){for(const [key,val] of Object.entries((x.home_id===id?x.stats_home:x.stats_away)||{})){if(typeof val==="number"&&Number.isFinite(val)){if(!ms.has(key))ms.set(key,[]);ms.get(key).push(val)}}}if(ms.size)out.append(table(["Statystyka","Średnia","Próba"],[...ms].map(([key,v])=>[metric[key]||key,v.reduce((s,n)=>s+n,0)/v.length,v.length+"/"+games.length])))}}
async function players(out,r){if(!["nba","nhl"].includes(r.sport)){out.append(el("p","Szczegółowe tabele zawodników w obecnej bazie są dostępne dla NBA i NHL. W pozostałych sportach dostępne składy i strzelcy są w zakładce Statystyki."));return}
if(!done(r)){out.append(el("p","Brak rozliczonych danych zawodników dla nadchodzącego spotkania."));return}
const yr=Number(r.date.slice(0,4))-(Number(r.date.slice(5,7))<7?1:0);let ix;try{ix=await get("player_logs/index.json")}catch{out.append(el("p","Archiwum zawodników nie jest dostępne."));return}
const f=ix.files?.[r.sport+"-"+yr]?.file;if(!f){out.append(el("p","Brak logów zawodników dla tego sezonu."));return}const data=await get("player_logs/"+f),k=JSON.stringify([r.date,r.league,r.home,r.away,r.score]),rs=data.games?.[k]||[];if(!rs.length){out.append(el("p","Brak zweryfikowanej tabeli zawodników dla tego meczu."));return}
for(const t of [r.home,r.away]){const arr=rs.filter(x=>x[1]===t);if(arr.length)out.append(el("h3",t),table(data.columns.map(x=>metric[x]||x),arr))}addSources(out,{source:data.source,detail_source:data.additional_source})}
function summarizeHistory(hs,id,place="all",size=15){
 const games=hs.filter(x=>place==="home"?x.home_id===id:place==="away"?x.away_id===id:x.home_id===id||x.away_id===id).slice(0,size);
 let w=0,d=0,l=0,sc=0,ag=0,btts=0,over25=0;const metrics=new Map(),marks=[];
 for(const x of games){const p=scorePair(x.score);if(!p)continue;const home=x.home_id===id,a=p[home?0:1],b=p[home?1:0];sc+=a;ag+=b;if(a>b){w++;marks.push("W")}else if(a<b){l++;marks.push("P")}else{d++;marks.push("R")}if(a>0&&b>0)btts++;if(a+b>2.5)over25++;
  for(const [k,v] of Object.entries((home?x.stats_home:x.stats_away)||{})){if(typeof v!=="number"||!Number.isFinite(v))continue;const z=metrics.get(k)||[0,0];z[0]+=v;z[1]++;metrics.set(k,z)}
 }
 return {n:games.length,w,d,l,sc,ag,btts,over25,metrics,marks,latest:games[0]?.date,oldest:games.at(-1)?.date};
}
const cardUnits={football:"bramki",nba:"punkty",nhl:"gole",dart:"jednostki wyniku",tennis:"sety",volleyball:"sety"};
const cardMetrics={football:["corners","shots","accurate_shots","foul_events","yellow_cards","xg"],nba:["reb","ast","fg3m","tov","fg_pct"],nhl:["sog","shots","hits","pim","faceoff_win_pct"],dart:["dart_avg"],tennis:["aces","double_faults","first_serve_pct"],volleyball:[]};
function analyzeCard(r,hs){
 const a=summarizeHistory(hs,r.hid),b=summarizeHistory(hs,r.aid),h=summarizeHistory(hs,r.hid,"home"),v=summarizeHistory(hs,r.aid,"away");
 const h2h=hs.filter(x=>[x.home_id,x.away_id].includes(r.hid)&&[x.home_id,x.away_id].includes(r.aid)).slice(0,5);
 return {a,b,h,v,h2h,errors:hs.errors||[]};
}
async function cardData(r){
 const k=resKey(r);if(cardCache.has(k))return cardCache.get(k);
 const promise=historyRows(r).then(h=>analyzeCard(r,h));cardCache.set(k,promise);
 if(cardCache.size>72)cardCache.delete(cardCache.keys().next().value);
 try{const x=await promise;if(x.errors.length)cardCache.delete(k);return x}catch(e){cardCache.delete(k);throw e}
}
function analysisCardContent(out,r,data){
 const {a,b,h,v,h2h,errors}=data;const units=cardUnits[r.sport]||"wynik";
 const rate=(t,k)=>t.n?fmt(t[k]/t.n):"—",win=t=>t.n?t.w+"/"+t.n:"—";
 const main=el("div",null,"analysis-summary");
 if(errors.length)main.append(el("small","Niepełna historia: część plików niedostępna.","analysis-warning"));
 if(!a.n&&!b.n){main.append(el("p","Brak wcześniejszych potwierdzonych wyników w tej lidze. Nie tworzymy analizy z nieistniejących danych."));out.replaceChildren(main);return}
 const quality=a.n>=15&&b.n>=15?"Pełna próba wyników: 15/15 obu stron":"Ograniczona próba: "+a.n+"/15 · "+b.n+"/15";
 main.append(el("small",quality,"analysis-sample"));
 const formBox=el("div",null,"analysis-form-grid");
 for(const [name,t] of [[r.home,a],[r.away,b]]){
  const block=el("div",null,"analysis-team-form");block.append(el("strong",name),el("small",t.n?"Wygrane "+win(t)+" · ostatni wynik "+t.latest:"Brak historii"));
  const marks=el("div",null,"analysis-marks");for(const m of t.marks.slice(0,5))marks.append(el("span",m,m==="W"?"cal-win":m==="P"?"cal-loss":"cal-draw"));block.append(marks);formBox.append(block);
 }
 main.append(formBox);
 const vals=[["Śr. zdobyte ("+units+")",rate(a,"sc"),rate(b,"sc")],["Śr. stracone",rate(a,"ag"),rate(b,"ag")]];
 if(r.sport==="football")vals.push(["Obie strzelają",a.n?a.btts+"/"+a.n:"—",b.n?b.btts+"/"+b.n:"—"],["Powyżej 2,5 goli",a.n?a.over25+"/"+a.n:"—",b.n?b.over25+"/"+b.n:"—"]);
 if(!["dart","tennis"].includes(r.sport))vals.push(["Śr. zdobyte: dom / wyjazd",rate(h,"sc")+" ("+h.n+")",rate(v,"sc")+" ("+v.n+")"]);
 const keys=(cardMetrics[r.sport]||[]).filter(k=>a.metrics.has(k)||b.metrics.has(k)).slice(0,3);
 const m=(t,k)=>{const x=t.metrics.get(k);return x?fmt(x[0]/x[1])+" ("+x[1]+")":"—"};
 for(const k of keys)vals.push([(metric[k]||k)+" (n)",m(a,k),m(b,k)]);
 main.append(table(["Ostatnia forma",r.home,r.away],vals));
 if(a.n>=15&&b.n>=15){
   const diff=a.w/a.n-b.w/b.n,netA=(a.sc-a.ag)/a.n,netB=(b.sc-b.ag)/b.n;
   const note=el("div",null,"analysis-conclusion");note.append(el("strong","Wnioski z danych"));
   note.append(el("p",Math.abs(diff)<1e-8?"Obie strony miały taki sam odsetek zwycięstw w ostatnich 15 meczach.":(diff>0?r.home:r.away)+" miała/miał wyższy odsetek zwycięstw w ostatnich 15 spotkaniach ("+fmt(Math.max(a.w/a.n,b.w/b.n)*100)+"% wobec "+fmt(Math.min(a.w/a.n,b.w/b.n)*100)+"%)."));
   note.append(el("p","Średni bilans wyniku: "+r.home+" "+(netA>0?"+":"")+fmt(netA)+"; "+r.away+" "+(netB>0?"+":"")+fmt(netB)+"."));
   if(r.sport==="football")note.append(el("p","Łącznie obie drużyny strzelały w "+(a.btts+b.btts)+"/"+(a.n+b.n)+" obserwacjach osobnych serii. Mecze wspólne mogą wystąpić w obu próbach."));
   else if(r.sport==="nba"||r.sport==="nhl")note.append(el("p","Średnia suma wyniku w meczach: "+fmt((a.sc+a.ag)/a.n)+" oraz "+fmt((b.sc+b.ag)/b.n)+"."));
   if(errors.length)note.append(el("small","Niepełny odczyt archiwum — porównanie dostępnych rekordów."));
   main.append(note);
 }else main.append(el("p","Za mała próba do porównawczych wniosków z 15 meczów. Pokazujemy dostępne średnie."));
 if(h2h.length){const x=h2h[0];main.append(el("p","Ostatni H2H: "+x.date+" · "+x.home+" "+x.score+" "+x.away,"analysis-h2h"))}
 else main.append(el("small","Brak H2H w pobranym zakresie."));
 if(r.status==="NS"&&r.info.analysis){const p=el("div",null,"analysis-model");analysis(p,r,r.info);main.append(p)}
 out.replaceChildren(main);
}
function renderAnalysisCards(list,root){
 if(!list.length)return;
 const generation=cardGeneration,grid=el("div",null,"analysis-card-grid"),tasks=[];root.append(grid);
 for(const r of list.slice(0,limit)){
  const card=el("article",null,"analysis-card"),top=el("div",null,"analysis-card-top");
  top.append(flagNode(r.country),el("small",sportNames[r.sport]+" · "+cn(r.country)+" · "+r.league));
  const title=el("h3",r.home+" – "+r.away);
  const sub=el("p",[statusText(r),timeOf(r),done(r)?r.score:""].filter(Boolean).join(" · "),"analysis-status");
  const content=el("div",null,"analysis-card-content");content.append(el("p","Wczytywanie danych z wcześniejszych spotkań…"));
  const actions=el("div",null,"analysis-card-actions");actions.append(btn("Pełna analiza",()=>openMatch(r,"analysis")),btn("Statystyki meczu",()=>openMatch(r,"stats")));
  card.append(top,title,sub,content,actions);grid.append(card);tasks.push({r,content});
 }
 let next=0;
 const worker=async()=>{while(generation===cardGeneration&&next<tasks.length){const {r,content}=tasks[next++];try{const d=await cardData(r);if(generation===cardGeneration)analysisCardContent(content,r,d)}catch(e){if(generation===cardGeneration)content.replaceChildren(el("p","Nie udało się odczytać historii spotkania."),btn("Spróbuj ponownie",()=>{render()}))}}};
 for(let i=0;i<Math.min(3,tasks.length);i++)worker();
}
function historicalSummary(out,r,hs){
 out.append(el("h3","Porównanie przedmeczowe · ostatnie 15 spotkań"));
 out.append(el("p","Wyłącznie wyniki sprzed daty wybranego meczu w tej samej lidze. Średnie nie są statystykami wybranego spotkania."));
 if(hs.errors?.length)out.append(el("p","Nie udało się odczytać części historii ("+hs.errors.length+"). Pokazujemy dostępne wyniki; próba może być niepełna."));
 const summarize=(id,place="all")=>summarizeHistory(hs,id,place);
 const a=summarize(r.hid),b=summarize(r.aid),h=summarize(r.hid,"home"),v=summarize(r.aid,"away");
 if(!a.n&&!b.n){out.append(el("p","Brak wcześniejszych potwierdzonych wyników dla tych uczestników."));return}
 const rate=(o,k)=>o.n?fmt(o[k]/o.n):"—",count=o=>o.n?o.n+"/15":"0/15",wdl=o=>o.n?[o.w,o.d,o.l].join(" / "):"—";
 const visual=el("div",null,"r42-compare");for(const [name,z] of [[r.home,a],[r.away,b]]){const card=el("div"),marks=el("div",null,"r42-form");card.append(el("small",name),el("strong",rate(z,"sc")),el("small","Średnio zdobyte · "+count(z)));for(const m of z.marks)marks.append(el("span",m,"r42-form-"+m.toLowerCase()));card.append(marks);visual.append(card)}out.append(visual);
 const units={football:"bramki",nba:"punkty",nhl:"gole",dart:"legi / sety",tennis:"sety",volleyball:"sety"}[r.sport]||"wynik";
 const grid=el("div",null,"compare43-dashboard"),rates=el("section",null,"compare43-panel compare43-gauges");rates.append(el("h3","Odsetek wygranych · forma historyczna"));const gauges=el("div",null,"gauge43-grid");gauges.append(gauge43(r.home,a),gauge43(r.away,b));rates.append(gauges,el("small","Dwie odrębne próby po maks. 15 spotkań. To nie prawdopodobieństwo wyniku meczu."));
 const keypanel=el("section",null,"compare43-panel");keypanel.append(el("h3","Porównanie średnich"));const names=el("div",null,"compare43-teams");names.append(el("strong",r.home),el("strong",r.away));keypanel.append(names,pair43("Zdobyte "+units,a.n?a.sc/a.n:null,b.n?b.sc/b.n:null),pair43("Stracone "+units,a.n?a.ag/a.n:null,b.n?b.ag/b.n:null));
 for(const k of cardMetrics[r.sport]||[]){const av=a.metrics.get(k),bv=b.metrics.get(k);if(av||bv)keypanel.append(pair43(metric[k]||k,av?av[0]/av[1]:null,bv?bv[0]/bv[1]:null,"Pomiary: "+(av?.[1]||0)+" / "+(bv?.[1]||0)))}
 grid.append(rates,keypanel);out.append(grid);

 out.append(table(["Forma",r.home,r.away],[["Liczba meczów",count(a),count(b)],["Wygrane / remisy / przegrane",wdl(a),wdl(b)],["Śr. zdobyte ("+units+")",rate(a,"sc"),rate(b,"sc")],["Śr. stracone ("+units+")",rate(a,"ag"),rate(b,"ag")]]));
 out.append(el("h3","Gospodarz u siebie / gość na wyjeździe"),table(["Forma",r.home,r.away],[["Liczba meczów",count(h),count(v)],["W / R / P",wdl(h),wdl(v)],["Śr. zdobyte",rate(h,"sc"),rate(v,"sc")],["Śr. stracone",rate(h,"ag"),rate(v,"ag")]]));
 const keys=[...new Set([...a.metrics.keys(),...b.metrics.keys()])],m=(o,k)=>{const x=o.metrics.get(k);return x?fmt(x[0]/x[1])+" ("+x[1]+"/"+o.n+")":"—"};
 if(keys.length)out.append(el("h3","Średnie szczegółowe · średnia (liczba meczów z danymi)"),table(["Statystyka",r.home,r.away],keys.map(k=>[metric[k]||k,m(a,k),m(b,k)])));
 const h2h=hs.filter(x=>[x.home_id,x.away_id].includes(r.hid)&&[x.home_id,x.away_id].includes(r.aid)).slice(0,5);
 out.append(el("h3","Ostatnie mecze bezpośrednie"),h2h.length?table(["Data","Mecz","Wynik","HT"],matchRows(h2h)):el("p","Brak H2H w pobranym zakresie historii."));
}
function analysis(out,r,info){if(r.sport!=="football"){const a=el("a","Więcej statystyk w profilu dyscypliny");a.href="./"+r.sport+".html";out.append(a);return}
const labels=info.labels||{};if(done(r)){out.append(table(["Zdarzenie","Wynik"],[["HT/FT",labels.HTFT===null||labels.HTFT===undefined?"Brak potwierdzonego HT":labels.HTFT||"Nie"],["WFB",labels.WFB===null||labels.WFB===undefined?"Brak pełnej sekwencji":labels.WFB||"Nie"]]))}
const pred=info.analysis;if(pred&&r.status==="NS"){out.append(el("h3","Model historyczny"));for(const [k,v] of Object.entries(pred.models||{})){out.append(el("p",(k==="HTFT"?"HT/FT":k)+": "+(v.probability==null?"brak próby":fmt(v.probability*100)+"%"+(v.active?" · model":" · średnia ligowa"))))}out.append(el("p","To szacunki z danych historycznych, nie gwarancja. Brak danych nie jest zerem."));if(pred.paths?.length){out.append(el("h3","Możliwe trójkąty"),table(["Kierunek","Drużyna pośrednia","Rodzaj"],pred.paths.map(p=>[p.direction,p.middle,(p.types||[]).join(", ")])))}}
const a=el("a","Pełne laboratorium trójkątów i HT/FT");a.href="./lamaki.html#triangle-lab";out.append(a)}
const tabs=[["stats","Statystyki"],["form","Forma"],["h2h","H2H"],["players","Zawodnicy"],["analysis","Analiza"]];
function tabButtons(){const t=$("detail-tabs");t.replaceChildren(...tabs.map(([k,n])=>{const b=btn(n,()=>{activeTab=k;tabButtons();drawDetail()});b.setAttribute("aria-pressed",String(activeTab===k));return b}))}
async function drawDetail(){const r=activeMatch;if(!r)return;const token=++detailToken,tab=activeTab,out=$("detail-body"),temp=el("div");const current=()=>token===detailToken&&activeMatch===r;
 out.replaceChildren(el("p","Wczytywanie danych…"));
 try{
 if(tab==="stats"||tab==="analysis"){
   if(tab==="stats"){const first=el("div");stats(first,r,r.info);out.replaceChildren(...first.childNodes,el("p","Wczytywanie rozszerzonych danych i wcześniejszej formy…"))}
   else out.replaceChildren(el("p","Wczytywanie porównania przedmeczowego…"));
   let info=r.info,warning="";try{info=await archiveDetail(r)}catch(e){warning="Nie udało się pobrać dodatkowych szczegółów sezonu. Wyświetlamy dane zapisane w kalendarzu."}
   if(!current())return;
   if(tab==="stats")stats(temp,r,info);else analysis(temp,r,info);
   if(warning)temp.append(el("p",warning));
   const base=[...temp.childNodes];out.replaceChildren(...base,el("p","Wczytywanie wcześniejszej formy…"));
   const comparison=el("div");try{historicalSummary(comparison,r,await historyRows(r))}catch(e){comparison.append(el("p","Nie udało się wczytać historii wcześniejszych meczów."))}
   if(current())out.replaceChildren(...base,...comparison.childNodes);
   return;
 }
 else if(tab==="form"){const hs=await historyRows(r);if(hs.errors?.length)temp.append(el("p","Niepełna historia — nie udało się wczytać części sezonów."));form(temp,r,hs)}
 else if(tab==="h2h"){const all=await historyRows(r,true);const h=all.filter(x=>[x.home_id,x.away_id].includes(r.hid)&&[x.home_id,x.away_id].includes(r.aid));temp.append(el("h3","Mecze bezpośrednie · "+h.length),el("p","Wszystkie znane wcześniejsze mecze bezpośrednie w tej lidze. Wybierz zakres poniżej."));if(all.errors?.length)temp.append(el("p","Niepełna historia — część sezonów niedostępna."));if(h.length){const controls=el("div",null,"detail-actions");for(const n of [5,10,20,50,100]){const b=btn(String(n),()=>{h2hSample=n;drawDetail()});b.setAttribute("aria-pressed",String(h2hSample===n));controls.append(b)}temp.append(controls,table(["Data","Mecz","Wynik","HT"],matchRows(h.slice(0,h2hSample))))}else temp.append(el("p","Brak potwierdzonej historii H2H."))}
 else if(tab==="players")await players(temp,r);
 if(current())out.replaceChildren(...temp.childNodes)
 }catch(e){if(current())out.append(empty("Nie udało się pobrać części danych.",e.message))}}
function openMatch(r,tab=analysisHome?"analysis":"stats"){activeMatch=r;activeTab=tab;sample=15;h2hSample=20;venue="all";$("detail-context").textContent=sportNames[r.sport]+" · "+cn(r.country)+" · "+r.league;hero(r);tabButtons();$("cal-dialog").showModal();drawDetail()}
$("detail-close").onclick=()=>$("cal-dialog").close();$("cal-dialog").addEventListener("close",()=>{detailToken++;activeMatch=null});
$("cal-dialog").addEventListener("click",e=>{if(e.target===$("cal-dialog")&&(e.offsetX<0||e.offsetY<0||e.offsetX>$("cal-dialog").clientWidth||e.offsetY>$("cal-dialog").clientHeight))$("cal-dialog").close()});
$("cal-date").onchange=e=>chooseDate(e.target.value);$("cal-prev").onclick=()=>chooseDate(shift(selected,-1));$("cal-next").onclick=()=>chooseDate(shift(selected,1));$("cal-today").onclick=()=>chooseDate(today());
$("cal-country").onchange=()=>{limit=pageSize;selectors();render()};for(const id of ["cal-league","cal-filter","cal-favonly","cal-rich"])$(id).onchange=()=>{limit=pageSize;render()};$("cal-search").oninput=()=>{limit=pageSize;render()};$("cal-more").onclick=()=>{limit+=pageSize;render()};
(async()=>{try{idx=await get("calendar_data/index.json");if(![1,2].includes(idx.version))throw Error("Nieobsługiwany format danych");const q=new URLSearchParams(location.search);const d=q.get("date");selected=valid(d)?d:today();sport=Object.hasOwn(sportNames,q.get("sport"))?q.get("sport"):analysisHome?"":"football";$("cal-status").textContent="Aktualizacja: "+idx.checked+" · "+Object.values(idx.counts).reduce((a,b)=>a+b,0).toLocaleString("pl-PL")+" spotkań z datą"+(!storageOK?" · zapis ulubionych niedostępny":"");$("cal-coverage").textContent=idx.first?"Zakres znanych dat: "+idx.first+" – "+idx.last+". W tenisie pomijamy niepotwierdzone daty poszczególnych meczów ("+(idx.undated.tennis||0)+"); w siatkówce wyniki bez dat ("+(idx.undated.volleyball||0)+").":"Brak potwierdzonych dat.";await chooseDate(selected,false)}catch(e){$("cal-status").textContent="Nie udało się otworzyć kalendarza: "+e.message;$("cal-results").replaceChildren(empty("Brak dostępu do danych. Spróbuj odświeżyć stronę."))}})();
})();

