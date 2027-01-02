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
const ids={};const document={body:{dataset:process.env.SA_ANALYSIS_HOME?{analysisHome:"true"}:{}},getElementById(id){return ids[id]??=new El("div")},createElement(tag){return new El(tag)}};
const site=path.join(__dirname,"_site"),location={href:"http://local.test/?date=2026-07-10",search:"?date=2026-07-10"},store=new Map();
// Synthetic test-only records reproduce the reported day with zero football fixtures.
const noFootball=process.env.SA_ANALYSIS_HOME==="2";
const mockDay="2026-07-10",mockMonth="2026-07";
const mockLeagues={nba:{sport:"nba",name:"NBA",country:"USA",history:true},nhl:{sport:"nhl",name:"NHL",country:"USA",history:true}};
const mockIndex={version:2,checked:mockDay,first:"2026-06-01",last:mockDay,counts:{nba:1,nhl:1},undated:{},months:{[mockMonth]:{days:{10:2},parts:{10:"mock.json"}}},leagues:mockLeagues};
const mockMatches=Object.keys(mockLeagues).map(id=>[10,id,id+" A",id+" B","","NS","",id+"a",id+"b","",{}]);
function mockHistory(id){return Array.from({length:15},(_,i)=>["2026-06-"+String(i+1).padStart(2,"0"),id+" A",id+" B",id==="nba"?"110:100":"3:2",id+"a",id+"b",id==="nba"?{reb:40}:{sog:30},id==="nba"?{reb:35}:{sog:25},""])}
const ctx={document,location,URL,URLSearchParams,history:{replaceState(){}},localStorage:{getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)},Option:class extends El{constructor(label,value){super("option",label);this.value=value}},fetch:async p=>{if(noFootball){const file=p.split("?")[0];const data=file==="calendar_data/index.json"?mockIndex:file==="calendar_data/mock.json"?mockMatches:file==="calendar_data/history/nba.json"?mockHistory("nba"):file==="calendar_data/history/nhl.json"?mockHistory("nhl"):undefined;return {ok:data!==undefined,status:404,json:async()=>data}}const filename=path.join(site,p.split("?")[0]);if(process.env.SA_NO_ARCHIVE==="1"&&p.startsWith("triangle_data/"))return {ok:false,status:503};return {ok:fs.existsSync(filename),status:404,json:async()=>JSON.parse(fs.readFileSync(filename))}},console,Intl,Date,JSON,Map,Set};
vm.createContext(ctx);vm.runInContext(fs.readFileSync(path.join(site,"match_calendar.js"),"utf8"),ctx);
const pause=()=>new Promise(r=>setTimeout(r,40));const $=id=>document.getElementById(id);
function find(n,p){if(typeof n==="string")return null;if(p(n))return n;for(const c of n.childNodes){const v=find(c,p);if(v)return v}return null}
(async()=>{await pause();
if(noFootball){
 assert($("cal-sports").childNodes[0].attrs["aria-pressed"]==="true");
 assert($("cal-sports").textContent.includes("Piłka nożna · 0"));
 assert($("cal-results").textContent.includes("nba A – nba B"));
 assert($("cal-results").textContent.includes("nhl A – nhl B"));
 assert($("cal-results").textContent.includes("Zbiórki"));
 assert($("cal-results").textContent.includes("Strzały na bramkę"));
 assert($("cal-results").textContent.includes("Wnioski z danych"));
 assert(!$("cal-dialog").open);
 console.log("Zero football matches: NBA and NHL analyses are visible automatically");return;
}
if(process.env.SA_ANALYSIS_HOME==="1"){
 assert.equal($("cal-sports").childNodes.length,7);
 assert($("cal-sports").childNodes[0].attrs["aria-pressed"]==="true");
 assert($("cal-sports").childNodes[0].textContent.includes("Wszystkie sporty"));
 assert(find($("cal-results"),x=>x.className==="analysis-card"));
 assert($("cal-results").textContent.includes("Śr. zdobyte"));
 assert(!$("cal-dialog").open);
 $("cal-date").onchange({target:{value:"2026-07-22"}});await pause();
 assert($("cal-results").textContent.includes("Wnioski z danych"));
 assert($("cal-results").textContent.includes("Pełna próba wyników"));
 find($("cal-results"),x=>x.tag==="button"&&x.textContent==="Pełna analiza").onclick();await pause();
 assert($("cal-dialog").open);
 assert(find($("detail-tabs"),x=>x.textContent==="Analiza").attrs["aria-pressed"]==="true");
 assert($("detail-body").textContent.includes("Porównanie przedmeczowe"));
 $("detail-close").onclick();
 find($("cal-results"),x=>x.tag==="button"&&x.textContent==="Statystyki meczu").onclick();await pause();
 assert(find($("detail-tabs"),x=>x.textContent==="Statystyki").attrs["aria-pressed"]==="true");
 $("detail-close").onclick();
 $("cal-date").onchange({target:{value:"2027-06-03"}});await pause();
 assert($("cal-results").textContent.includes("Brak potwierdzonych spotkań"));
 console.log("Automatic analysis cards: all sports default, data present without clicking, full sample, modal and empty date OK");return;
}
assert.equal($("cal-date").value,"2026-07-10");
assert.equal($("cal43-month").childNodes.filter(x=>x.tag==="button").length,31);
assert($("cal43-month-label").textContent.includes("lipiec"));
$("cal43-month-next").onclick();assert($("cal43-month-label").textContent.includes("sierpień"));$("cal43-month-prev").onclick();
assert(find($("cal-results"),x=>x.className==="match43-extras"));
assert.equal($("cal-sports").childNodes.length,6);assert($("cal-sports").childNodes[0].attrs["aria-pressed"]==="true");assert(find($("cal-results"),x=>x.className==="league-flag"));let b=find($("cal-results"),x=>x.className==="match-open");assert(b);$("cal-prev").onclick();await pause();assert.equal($("cal-date").value,"2026-07-09");$("cal-next").onclick();await pause();assert.equal($("cal-date").value,"2026-07-10");
b=find($("cal-results"),x=>x.className==="match-open");b.onclick();await pause();assert($("cal-dialog").open);assert($("detail-body").textContent.includes("Do przerwy"));assert($("detail-body").textContent.includes("Porównanie przedmeczowe"));if(process.env.SA_NO_ARCHIVE==="1")assert($("detail-body").textContent.includes("dane zapisane w kalendarzu"));
find($("detail-tabs"),x=>x.tag==="button"&&x.textContent==="Analiza").onclick();await pause();assert($("detail-body").textContent.includes("Porównanie przedmeczowe"));find($("detail-tabs"),x=>x.tag==="button"&&x.textContent==="Forma").onclick();await pause();assert($("detail-body").textContent.includes("wcześniejsze spotkania"));
find($("detail-tabs"),x=>x.tag==="button"&&x.textContent==="H2H").onclick();await pause();assert($("detail-body").textContent.includes("Mecze bezpośrednie"));
$("detail-close").onclick();assert(!$("cal-dialog").open);find($("cal-results"),x=>x.className==="match-star").onclick();$("cal-favonly").checked=true;$("cal-favonly").onchange();assert.equal($("cal-count").textContent,"1 spotkań · 1 lig");$("cal-favonly").checked=false;
$("cal-date").onchange({target:{value:"2027-06-03"}});await pause();assert($("cal-results").textContent.includes("Brak potwierdzonych spotkań"));console.log("Calendar DOM simulation passed: historical/future dates, details, form, H2H, favorites, empty state");})().catch(e=>{console.error(e);process.exit(1)});

