(async()=>{
"use strict";
const $=id=>document.getElementById(id);
const bands=[["raised","🟡 Podwyższone","2,00 – poniżej 3,00","Zdarzenia występowały w przybliżeniu w 33–50% prób."],["high","🟠 Wysokie","3,00 – poniżej 5,00","Zdarzenia rzadsze: modelowa częstość około 20–33%."],["very_high","🔴 Bardzo wysokie","5,00 i więcej","Modelowa częstość do 20%; mała próba szczególnie zwiększa niepewność."]];
const states={hit:"Trafiony",miss:"Nietrafiony",void:"Anulowany",pending:"Oczekujący"};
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
 const dates=[...new Set([today(),...Object.keys(db.journal||{}).filter(d=>d<=today())])].sort();
 $("risk-date").replaceChildren(...dates.map(d=>new Option(d,d)));$("risk-date").value=today();
 function render(){const day=$("risk-date").value;const current=today();const fresh=db.date===current;const issued=day<current||(day===current&&fresh)?db.journal?.[day]:null;
 $("risk-status").textContent=day===current&&!fresh?"Oczekiwanie na dzisiejszą aktualizację (09:00, Warszawa)":issued?(day===current?"Zapisane prognozy dnia":"Archiwum · zapisane prognozy"):"Brak zapisanych prognoz";
 $("risk-categories").replaceChildren(...bands.map(([key,title,range,desc])=>{
   const sec=el("section",undefined,"risk-group");sec.dataset.band=key;
   const head=el("div",undefined,"risk-heading");head.append(el("h2",title),el("strong",range+" · kurs modelowy"));sec.append(head,el("p",desc));
   const cards=el("div",undefined,"risk-cards");const rows=issued?issued.filter(p=>p.date===day&&p.risk_band===key):[];
   if(rows.length)cards.append(...rows.slice(0,3).map(card));else cards.append(el("p","Brak zdarzeń z odpowiednią próbą danych."));sec.append(cards);return sec;
 }));
 }
 $("risk-date").onchange=render;render();
 const loadedDay=today();setInterval(()=>{if(today()!==loadedDay||db.date!==today()&&!document.hidden)location.reload()},600000);
 $("risk-journal").replaceChildren(...bands.map(([key,title])=>{const x=db.summary?.[key]||{},h=x.hit||0,m=x.miss||0,a=el("article",undefined,"risk-card");a.append(el("h3",title),el("p","Trafione: "+h+" · nietrafione: "+m),el("p","Oczekujące: "+(x.pending||0)+" · anulowane: "+(x.void||0)),el("strong","Skuteczność: "+(h+m?fmt(100*h/(h+m))+"%":"—")));return a}));
}catch(e){$("risk-status").textContent="Dane dostępne po udanej aktualizacji workflow."}
})();
