"use strict";
(()=>{
const $=id=>document.getElementById("rr-"+id),el=(tag,txt,c)=>{const a=document.createElement(tag);if(txt!=null)a.textContent=txt;if(c)a.className=c;return a};
if(!$("list"))return;
const countries={England:"Anglia",Spain:"Hiszpania",Germany:"Niemcy",Italy:"Włochy",France:"Francja",Netherlands:"Holandia",Poland:"Polska",Chile:"Chile",Bolivia:"Boliwia",Brazil:"Brazylia",Argentina:"Argentyna",Peru:"Peru",Paraguay:"Paragwaj",Uruguay:"Urugwaj",Venezuela:"Wenezuela",Ecuador:"Ekwador",Colombia:"Kolumbia",Portugal:"Portugalia",Austria:"Austria",Belgium:"Belgia",Scotland:"Szkocja",Other:"Inne",International:"Międzynarodowe"};
const country=x=>countries[x]||x;
const norm=x=>String(x||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const offset=(d,n)=>{const x=new Date(d+"T12:00:00Z");x.setUTCDate(x.getUTCDate()+n);return x.toISOString().slice(0,10)};
const dateText=x=>x?x.split("-").reverse().join("."):"brak";
let db,limit=30;
function options(node,rows,label){const old=node.value;node.replaceChildren(new Option(label,""),...rows.map(([k,v])=>new Option(v,k)));node.value=rows.some(([k])=>k===old)?old:""}
function leagues(){const data=db.events.filter(r=>!$("country").value||r.country===$("country").value);options($("league"),[...new Set(data.map(r=>r.league))].sort((a,b)=>a.localeCompare(b,"pl")).map(x=>[x,x]),"Wszystkie ligi")}
function render(){
if(!db)return;const period=$("period").value,k=$("kind").value,d=$("direction").value,q=norm($("search").value);
const rows=db.events.filter(r=>(period==="all"||r.date>=offset(db.checked,-Number(period)+1))&&(!$("country").value||r.country===$("country").value)&&(!$("league").value||r.league===$("league").value)&&(!q||norm(r.home+" "+r.away).includes(q))&&(!k||k==="both"&&r.labels.HTFT&&r.labels.WFB||k!=="both"&&r.labels[k])&&(!d||(k&&k!=="both"?r.labels[k]===d:Object.values(r.labels).includes(d))));
$("count").textContent=rows.length+" spotkań w wybranym zakresie"+(rows.length>limit?" · pokazano "+limit:"");
const root=$("list");root.replaceChildren();let lastDate="";
for(const r of rows.slice(0,limit)){
 if(lastDate!==r.date){lastDate=r.date;root.append(el("h3",dateText(r.date)))}
 const box=el("article",null,"rr-row"),h=el("div",null,"rr-head");h.append(el("span",country(r.country)+" · "+r.league),el("span","Zakończony"));box.append(h);
 const line=el("div",null,"match-line"),s=el("div");s.append(el("div",r.score,"score rr-result"),el("div","HT: "+(r.half_time||"brak danych"),"ht"));
 line.append(el("span",r.home,"team-home "+(r.winner===r.home?"win":"")),s,el("span",r.away,"team-away "+(r.winner===r.away?"win":"")));box.append(line);
 const badges=el("div",null,"rr-badges");for(const [type,dir] of Object.entries(r.labels))badges.append(el("span",(type==="HTFT"?"HT/FT":"WFB")+" "+dir,"rr-badge "+(type==="WFB"?"wfb":"")));box.append(badges);
 const foot=el("div",null,"rr-foot");foot.append(el("span","Wygrał: "+r.winner));const seen=new Set();for(const [type,url] of Object.entries(r.sources||{})){if(!url||seen.has(url))continue;seen.add(url);if(/^https:\/\//.test(url)){const a=el("a","Źródło "+(type==="HTFT"?"HT/FT":type));a.href=url;a.target="_blank";a.rel="noopener noreferrer";foot.append(a)}else foot.append(el("span"," · "+url))}
 const a=el("a","Mecze z tego dnia");a.href="./index.html?sport=football&date="+encodeURIComponent(r.date);foot.append(a);box.append(foot);root.append(box)
}
if(!rows.length)root.append(el("p","Brak potwierdzonych łamaków dla wybranych filtrów. Zmień zakres lub sprawdź kompletność źródeł.","muted"));
$("more").hidden=rows.length<=limit
}
async function start(){try{const r=await fetch("./recent_reversals.json",{cache:"no-cache"});if(!r.ok)throw Error();db=await r.json();$("status").textContent="Stan bazy: "+dateText(db.checked)+" · ostatni znany łamak: "+dateText(db.last_event)+" · ostatni znany wynik ligowy: "+dateText(db.last_result)+" · "+db.recent_count+" potwierdzonych w 90 dniach. Lista obejmuje 90 dni i maksymalnie 200 starszych zdarzeń.";options($("country"),[...new Set(db.events.map(r=>r.country))].sort((a,b)=>country(a).localeCompare(country(b),"pl")).map(x=>[x,country(x)]),"Wszystkie kraje");leagues();render()}catch(e){$("status").textContent="Nie udało się wczytać listy. Sprawdź najnowszą publikację GitHub Actions."}}
$("country").onchange=()=>{limit=30;if(db){leagues();render()}};for(const id of ["period","kind","direction","league","search"])$(id).oninput=()=>{limit=30;render()};$("more").onclick=()=>{limit+=30;render()};start()
})();
