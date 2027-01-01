const fs=require("fs"),path=require("path"),vm=require("vm"),assert=require("node:assert/strict");
class El{
 constructor(tag,txt=""){this.tag=tag;this.own=txt;this.childNodes=[];this.attrs={};this.dataset={};this.value="";this.checked=false;this.hidden=false}
 get textContent(){return this.own+this.childNodes.map(n=>typeof n==="string"?n:n.textContent).join("")}
 set textContent(t){this.own=String(t);this.childNodes=[]}
 append(...n){this.childNodes.push(...n)}
 replaceChildren(...n){this.own="";this.childNodes=n;if(n.length&&n.every(x=>x.tag==="option"))this.value=n[0].value}
 setAttribute(k,v){this.attrs[k]=String(v)}
 click(){this.onclick?.()}
}
const $=id=>ids[id]??=new El("div"),ids={},views=["explore","anomalies","ratings","models","tri","health"].map(v=>{const b=new El("button");b.dataset.view=v;return b});
const document={getElementById:$,createElement:t=>new El(t),createElementNS:(_,t)=>new El(t),querySelectorAll:s=>s==="[data-view]"?views:[]};
$("window").value="20";$("line").value="5";$("direction").value="over";$("model-n").value="30";
const site=process.argv[2];const games=Array.from({length:20},(_,i)=>({date:"2026-12-"+String(30-i).padStart(2,"0"),opponent:i%2?"B":"A",opponent_id:i%2?"b":"a",venue:i%2?"home":"away",score:"2:1",v:{corners:i,shots:i+10}}));
const data={
 "studio_data/index.json":{date:"2027-01-01",leagues:[{id:"l",name:"L",sport:"football"}],profiles:2,coverage:{football:{finished:20}},journal:{periods:{}},sources:[]},
 "trend_data/football.json":{files:[{league:"L",country:"England",file:"football-000.json"},{league:"La Liga",country:"Spain",file:"football-001.json"}]},
 "trend_data/football-000.json":{entities:[{id:"a",name:"A",league:"L",games},{id:"b",name:"B",league:"L",games}]},
 "trend_data/football-001.json":{entities:[{id:"s",name:"Spanish",league:"La Liga",games}]},
 "studio_data/search.json":[{id:"a",name:"Alicja",sport:"football",league:"L",n:20}],
 "studio_data/l.json":[{name:"A",rating:1600,games:20,trend:[["2026-12",1600]],last:"2026-12-30"}],
 "studio_data/models.json":["history","weighted","context"].map(model=>({sport:"football",scope:"mecz",field:"f_o25",n:100,model,brier:.24,bins:[{bin:5,n:100,predicted:.5,actual:.5}]})),
 "studio_data/anomalies.json":{"football":[{sport:"football",league:"L",name:"A",id:"a",field:"corners",recent5:5,prior15:2,delta:3,score:2}]},
 "triangle_data/index.json":{leagues:[{id:"l",league:"L",cycles:1}]},
 "triangle_data/l.json":{cycles:[{closed:"2026-12-30",types:["HTFT"],chain_names:["A","B","C"],games:[{date:"2026-12-01",home:"A",away:"B",score:"2:1"}]}]}
};
let downloaded=false;const ctx={document,window:null,self:null,Node:El,Option:class extends El{constructor(label,value){super("option",label);this.value=value}},location:{search:""},URL,URLSearchParams,Blob,console,Intl,Date,JSON,Map,Set,setTimeout,clearTimeout,localStorage:{getItem:()=>null,setItem(){}},fetch:async p=>{let key=p.replace(/^\.\//,"");let v=site?JSON.parse(fs.readFileSync(path.join(site,key),"utf8")):data[key];return {ok:v!==undefined,json:async()=>v}}};
ctx.window=ctx;ctx.self=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(__dirname,"studio_core.js"),"utf8"),ctx);
vm.runInContext(fs.readFileSync(path.join(__dirname,"studio40.js"),"utf8"),ctx);
const pause=(n=50)=>new Promise(r=>setTimeout(r,n));
(async()=>{await pause();assert($("profile-cards").textContent.includes("Średnia"));if(!site){assert.equal($("country-studio").childNodes.length,2);$("country-studio").value="Spain";$("country-studio").onchange();await pause();assert.equal($("lg").value,"La Liga");assert($("profile-cards").textContent.includes("Spanish"));$("country-studio").value="England";$("country-studio").onchange();await pause();assert.equal($("lg").value,"L");}$("metric").value="corners";$("metric").onchange();$("advanced").checked=true;$("advanced").onchange();$("metric2").value="shots";$("metric2").onchange();assert($("charts").textContent.includes("Korelacja Pearsona"));assert(!$("export").disabled);
$("global-search").value="Alicja";$("global-search").oninput();await pause(250);assert($("search-out").textContent.includes("Alicja"));
views.find(b=>b.dataset.view==="ratings").click();await pause();assert($("elo-table").textContent.includes("ELO"));
views.find(b=>b.dataset.view==="models").click();await pause();assert($("models-table").textContent.includes("Brier")||$("models-table").textContent.includes("Kontekst"));assert($("model-cal").textContent.includes("Śr. szacunek"));
views.find(b=>b.dataset.view==="health").click();assert($("health-table").textContent.includes("Ostatni wynik"));
views.find(b=>b.dataset.view==="anomalies").click();await pause();assert($("anomaly-table").textContent.includes("Statystyka"));
if(!site){views.find(b=>b.dataset.view==="tri").click();await pause();assert($("tri-list").textContent.includes("HTFT"));assert($("network").childNodes[0].tag==="svg")}
console.log("Studio DOM: explorer, correlation, search, Elo, models, health, changes and network passed (simulation).")})().catch(e=>{console.error(e);process.exit(1)});
