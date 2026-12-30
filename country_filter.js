"use strict";
(()=>{
const league=document.getElementById("league");if(!league||document.getElementById("country"))return;
const sport=document.getElementById("sport"), type=document.getElementById("type");
const isFootball=()=>document.body.dataset.profileSport==="football"||document.body.dataset.sport==="football"||(!document.body.dataset.profileSport&&!document.body.dataset.sport&&(sport?sport.value==="football":type?type.value==="football":/lamaki|football_coverage/.test(location.pathname)));
const known={"Premier League":"Anglia","Championship":"Anglia","League One":"Anglia","League Two":"Anglia","Bundesliga":"Niemcy","2. Bundesliga":"Niemcy","La Liga":"Hiszpania","Segunda División":"Hiszpania","Serie A":"Włochy","Serie B":"Włochy","Ligue 1":"Francja","Ligue 2":"Francja","Eredivisie":"Holandia","Primeira Liga":"Portugalia","Austrian Bundesliga":"Austria","Austrian 2. Liga":"Austria","Belgian Pro League":"Belgia","Greek Super League":"Grecja","Scottish Premiership":"Szkocja","Süper Lig":"Turcja"};
const names={"England":"Anglia","Spain":"Hiszpania","Germany":"Niemcy","Italy":"Włochy","France":"Francja","Netherlands":"Holandia","Portugal":"Portugalia","Brazil":"Brazylia","Argentina":"Argentyna","Chile":"Chile","Bolivia":"Boliwia","Poland":"Polska","Scotland":"Szkocja","Belgium":"Belgia","Greece":"Grecja","Turkey":"Turcja","Switzerland":"Szwajcaria","Czech Republic":"Czechy","Denmark":"Dania","Sweden":"Szwecja","Norway":"Norwegia","Finland":"Finlandia","Ireland":"Irlandia","International":"Międzynarodowe"};
const countryOf=o=>{const n=o.textContent.trim();return known[n]||known[o.value]||(n.includes(" · ")?names[n.split(" · ")[0]]||n.split(" · ")[0]:"Inne")};
const selector=document.createElement("select"),label=document.createElement("label");selector.id="country";label.append("Kraj ",selector);label.style.display="none";const parent=league.closest("label")||league;parent.before(label);
const isAll=o=>!o.value||/^(all|wszystkie|all leagues)$/i.test(o.value)||/^wszystkie/i.test(o.textContent.trim());
function apply(user=false){const enabled=isFootball();label.style.display=enabled?"":"none";league.disabled=enabled&&!selector.value;let any=false;
 for(const o of league.options){const show=!enabled||!selector.value||isAll(o)||countryOf(o)===selector.value;o.hidden=!show;o.disabled=!show;if(show&&!isAll(o))any=true}
 if(user&&enabled&&selector.value){const opt=[...league.options].find(o=>!o.hidden&&!isAll(o));if(opt){league.value=opt.value;league.dispatchEvent(new Event("change",{bubbles:true}));}}
 if(league.selectedOptions[0]?.disabled){const opt=[...league.options].find(o=>!o.hidden&&!isAll(o));if(opt){league.value=opt.value;league.dispatchEvent(new Event("change",{bubbles:true}));}}
}
function refresh(){const old=selector.value;const cs=[...new Set([...league.options].filter(o=>!isAll(o)).map(countryOf))].sort((a,b)=>a.localeCompare(b,"pl"));selector.replaceChildren(new Option("Wybierz kraj",""),...cs.map(x=>new Option(x,x)));selector.value=cs.includes(old)?old:"";apply();}
selector.addEventListener("change",()=>apply(true));for(const e of [sport,type])e?.addEventListener("change",()=>{selector.value="";setTimeout(refresh,0)});new MutationObserver(refresh).observe(league,{childList:true,subtree:true});refresh();
})();
