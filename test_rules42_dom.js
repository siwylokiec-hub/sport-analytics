const fs=require("fs"),vm=require("vm"),assert=require("node:assert/strict");
class E {constructor(tag){this.tag=tag;this.children=[];this.own="";this._value="";this.checked=false;this.disabled=false;this.attrs={}}
get textContent(){return this.own+this.children.map(x=>x.textContent).join("")}set textContent(v){this.own=String(v);this.children=[]}
get value(){return this._value|| (this.tag==="select"?this.children[0]?.value||"":"")}set value(v){this._value=String(v)}
append(...x){this.children.push(...x)}replaceChildren(...x){this.children=x;this.own="";if(this.tag==="select")this._value=""}setAttribute(k,v){this.attrs[k]=v}}
const els={},selects=["sp","country","league","profile","venue","opp","window","mode"].map(x=>"r-"+x);
const document={getElementById(id){return els[id]??=new E(selects.includes(id)?"select":"div")},createElement(t){return new E(t)}};
const $=id=>document.getElementById("r-"+id);$("window").value="15";$("mode").value="AND";
const games=Array.from({length:20},(_,i)=>({date:"2026-12-"+String(30-i).padStart(2,"0"),opponent:"B",opponent_id:"B",venue:"home",score:"2:1",v:{total:3,corners:6,first_half_goals:1,total_corners:10}}));
const source={"football.json":{files:[{country:"England",league:"Premier League",file:"league.json"}]},"league.json":{entities:[{id:"A",name:"Team A",games}]}};
const store=new Map();const ctx={document,location:{search:""},URLSearchParams,localStorage:{getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)},fetch:async p=>{let v=source[p.split("/").at(-1)];return {ok:!!v,json:async()=>v}},console};
vm.createContext(ctx);for(const path of ["rules42_core.js","rules42.js"])vm.runInContext(fs.readFileSync(path,"utf8"),ctx);
const pause=()=>new Promise(r=>setTimeout(r,20));
(async()=>{await pause();assert.match($("title").textContent,/Team A/);assert.match($("kpis").textContent,/15 \/ 15/);$("command").value="ostatnie 10 meczów, rożne powyżej 8,5";$("command-run").onclick();assert.match($("kpis").textContent,/0 \/ 10/);$("add").onclick();assert.equal($("rules").children.length,2);$("run").onclick();$("name").value="Mój test";$("save").onclick();assert.match($("saved").textContent,/Mój test/);assert.equal(JSON.parse(store.get("sa-rules42")).length,1);$("a-from").value="2026-12-11";$("a-to").value="2026-12-20";$("b-from").value="2026-12-21";$("b-to").value="2026-12-30";$("compare").onclick();assert.match($("periods").textContent,/Okres A/);console.log("Rules42 DOM: load, command, multiple conditions, saved rules, comparison OK")})().catch(e=>{console.error(e);process.exit(1)});
