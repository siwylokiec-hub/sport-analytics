const fs=require("fs"),path=require("path"),vm=require("vm"),assert=require("assert");
class El {
 constructor(tag,txt=""){this.tag=tag;this.own=txt;this.childNodes=[];this.attrs={};this.value="";this.checked=false;this.hidden=false;this.open=false}
 get textContent(){return this.own+this.childNodes.map(x=>typeof x==="string"?x:x.textContent).join("")}
 set textContent(s){this.own=String(s);this.childNodes=[]}
 append(...n){this.childNodes.push(...n)}
 replaceChildren(...n){this.own="";this.childNodes=n}
 setAttribute(k,v){this.attrs[k]=v}
 addEventListener(k,f){this["on"+k]=f}
 showModal(){this.open=true}
 close(){this.open=false;this.onclose?.()}
}
const ids={};const document={body:{dataset:{}},getElementById(id){return ids[id]??=new El("div")},createElement(tag){return new El(tag)}};
const site=path.join(__dirname,"_site"),location={href:"http://local.test/?date=2026-07-10",search:"?date=2026-07-10"},store=new Map();
const ctx={document,location,URL,URLSearchParams,history:{replaceState(){}},localStorage:{getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)},Option:class extends El{constructor(label,value){super("option",label);this.value=value}},fetch:async p=>{const filename=path.join(site,p.split("?")[0]);if(process.env.SA_NO_ARCHIVE==="1"&&p.startsWith("triangle_data/"))return {ok:false,status:503};return {ok:fs.existsSync(filename),status:404,json:async()=>JSON.parse(fs.readFileSync(filename))}},console,Intl,Date,JSON,Map,Set};
vm.createContext(ctx);vm.runInContext(fs.readFileSync(path.join(site,"match_calendar.js"),"utf8"),ctx);
const pause=()=>new Promise(r=>setTimeout(r,40));const $=id=>document.getElementById(id);
function find(n,p){if(typeof n==="string")return null;if(p(n))return n;for(const c of n.childNodes){const v=find(c,p);if(v)return v}return null}
(async()=>{await pause();assert.equal($("cal-date").value,"2026-07-10");assert.equal($("cal-sports").childNodes.length,6);assert($("cal-sports").childNodes[0].attrs["aria-pressed"]==="true");assert(find($("cal-results"),x=>x.className==="league-flag"));let b=find($("cal-results"),x=>x.className==="match-open");assert(b);$("cal-prev").onclick();await pause();assert.equal($("cal-date").value,"2026-07-09");$("cal-next").onclick();await pause();assert.equal($("cal-date").value,"2026-07-10");
b=find($("cal-results"),x=>x.className==="match-open");b.onclick();await pause();assert($("cal-dialog").open);assert($("detail-body").textContent.includes("Do przerwy"));assert($("detail-body").textContent.includes("Porównanie przedmeczowe"));if(process.env.SA_NO_ARCHIVE==="1")assert($("detail-body").textContent.includes("dane zapisane w kalendarzu"));
find($("detail-tabs"),x=>x.tag==="button"&&x.textContent==="Analiza").onclick();await pause();assert($("detail-body").textContent.includes("Porównanie przedmeczowe"));find($("detail-tabs"),x=>x.tag==="button"&&x.textContent==="Forma").onclick();await pause();assert($("detail-body").textContent.includes("wcześniejsze spotkania"));
find($("detail-tabs"),x=>x.tag==="button"&&x.textContent==="H2H").onclick();await pause();assert($("detail-body").textContent.includes("Mecze bezpośrednie"));
$("detail-close").onclick();assert(!$("cal-dialog").open);find($("cal-results"),x=>x.className==="match-star").onclick();$("cal-favonly").checked=true;$("cal-favonly").onchange();assert.equal($("cal-count").textContent,"1 spotkań");$("cal-favonly").checked=false;
$("cal-date").onchange({target:{value:"2027-01-03"}});await pause();assert($("cal-results").textContent.includes("Brak potwierdzonych spotkań"));console.log("Calendar DOM simulation passed: historical/future dates, details, form, H2H, favorites, empty state");})().catch(e=>{console.error(e);process.exit(1)});
