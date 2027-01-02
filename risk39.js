(async()=>{
"use strict";
const $=id=>document.getElementById(id);
const bands=[["raised","🟡 Podwyższone","2,00 – poniżej 3,00","Zdarzenia występowały w przybliżeniu w 33–50% prób."],["high","🟠 Wysokie","3,00 – poniżej 5,00","Zdarzenia rzadsze: modelowa częstość około 20–33%."],["very_high","🔴 Bardzo wysokie","5,00 i więcej","Modelowa częstość do 20%; mała próba szczególnie zwiększa niepewność."]];
const states={hit:"Trafiony",miss:"Nietrafiony",void:"Anulowany",pending:"Oczekujący",unverified:"Brak danych do rozliczenia"};
const sports={football:"⚽ Piłka nożna",nba:"🏀 NBA",nhl:"🏒 NHL",dart:"🎯 Dart",tennis:"🎾 Tenis",volleyball:"🏐 Siatkówka"};
const el=(tag,txt,cls)=>{let n=document.createElement(tag);if(txt!==undefined)n.textContent=txt;if(cls)n.className=cls;return n};
const fmt=(n,d=1)=>Number.isFinite(n)?n.toLocaleString("pl-PL",{minimumFractionDigits:d,maximumFractionDigits:d}):"—";
function card(p){
 const a=el("article",undefined,"risk-card");
 a.append(el("div",(sports[p.sport]||p.sport)+" · "+p.league,"risk-meta"),el("h3",p.home+" – "+p.away),el("strong",p.market));
 const odds=el("div",undefined,"risk-info");
 odds.append(el("span",fmt(p.model_odds,2),"risk-odds"),el("span","Kurs modelowy","risk-meta"));a.append(odds);
 a.append(el("p","Historia: "+p.hits+" z "+p.sample+" pomiarów ("+fmt(p.rate)+"%)."),el("p","Szacunek modelowy: "+fmt(p.model_probability)+"%."));
 if(p.scope==="player"){a.append(el("p","Drużyna: "+p.team+" · średnio "+fmt(p.minutes_avg)+" min. Udział niepotwierdzony.","risk-meta"))}
 if(Number.isFinite(p.average))a.append(el("p","Średnia statystyki: "+fmt(p.average,2),"risk-meta"));
 const state=el("span",states[p.status]||"Oczekujący","risk-state");state.dataset.status=p.status;a.append(state);
 if(p.result)a.append(el("p","Wynik: "+p.result+(Number.isFinite(p.observed_value)?" · statystyka: "+p.observed_value:"")));
 if(p.pending_reason)a.append(el("p",p.pending_reason,"risk-meta"));
 return a;
}
try{
 const res=await fetch("./risk39.json",{cache:"no-store"});if(!res.ok)throw Error("Brak danych");const db=await res.json();
 const today=()=>new Intl.DateTimeFormat("sv-SE",{timeZone:"Europe/Warsaw",year:"numeric",month:"2-digit",day:"2-digit"}).format(new Date());
 const current=today();
 const past=n=>{const d=new Date(current+"T12:00:00Z");d.setUTCDate(d.getUTCDate()-n);return d.toISOString().slice(0,10)};
 function issued(day){
   return (db.journal?.[day]||[]).filter(p=>p.date===day&&(!p.issued||p.issued===day)&&day<=current).map(p=>p.status==="pending"&&day<=past(3)?{...p,status:"unverified"}:p);
 }
 function groups(list){
   return bands.map(([key,title,range,desc])=>{
     const sec=el("section",undefined,"risk-group");sec.dataset.band=key;
     const head=el("div",undefined,"risk-heading");head.append(el("h2",title),el("strong",range+" · kurs modelowy"));sec.append(head,el("p",desc));
     const cards=el("div",undefined,"risk-cards");const rows=list.filter(p=>p.risk_band===key);
     if(rows.length)cards.append(...rows.slice(0,3).map(card));else cards.append(el("p","Brak innych kwalifikujących się spotkań."));sec.append(cards);return sec;
   });
 }
 const fresh=db.date===current;
 $("risk-status").textContent=fresh?"Typy na "+current+" · bez powtórzeń ze zwykłymi typami dnia":"Oczekiwanie na aktualizację "+current+" (09:00, Warszawa)";
 $("risk-categories").replaceChildren(...groups(fresh?issued(current):[]));
 $("risk-history").replaceChildren(...Array.from({length:7},(_,i)=>{
   const day=past(i+1),ps=issued(day),details=el("details",undefined,"risk-archive");
   details.append(el("summary",day+" · "+ps.length+" zapisanych · "+ps.filter(p=>p.status==="hit").length+" zgodnych"));
   if(ps.length)details.append(...groups(ps));else details.append(el("p","Brak zapisanych propozycji tego dnia."));
   return details;
 }));
 $("risk-journal").replaceChildren(...bands.map(([key,title])=>{const ps=Array.from({length:7},(_,i)=>issued(past(i+1))).flat().filter(p=>p.risk_band===key),c=s=>ps.filter(p=>p.status===s).length,h=c("hit"),m=c("miss"),a=el("article",undefined,"risk-card");a.append(el("h3",title),el("p","Trafione: "+h+" · nietrafione: "+m),el("p","Oczekujące: "+c("pending")+" · brak danych: "+c("unverified")+" · anulowane: "+c("void")),el("strong","Skuteczność: "+(h+m?fmt(100*h/(h+m))+"%":"—")));return a}));
 setInterval(()=>{if(today()!==current||db.date!==today()&&!document.hidden)location.reload()},600000);
}catch(e){$("risk-status").textContent="Dane dostępne po udanej aktualizacji workflow."}
})();
