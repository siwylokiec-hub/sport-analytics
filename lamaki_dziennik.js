(() => {
"use strict";
const $=id=>document.getElementById(id);
const el=(tag,txt,cls)=>{const n=document.createElement(tag);if(txt!==undefined)n.textContent=txt;if(cls)n.className=cls;return n;};
const pct=x=>x==null?"—":(x*100).toLocaleString("pl-PL",{maximumFractionDigits:2})+"%";
const names={hit:"Zgodny",miss:"Niezgodny",pending:"Oczekuje"};
function metric(label,value){const d=el("div",undefined,"metric");d.append(el("small",label),el("strong",String(value)));$("metrics").append(d);}
function render(data){
 const rows=Object.entries(data.days||{}).sort((a,b)=>b[0].localeCompare(a[0]));const state=$("state").value,since=$("since").value;
 const out=$("days");out.replaceChildren();
 for(const [date,entry] of rows){
  if(since&&date<since)continue;const picks=entry.picks.filter(p=>!state||p.status===state);if(state&&!picks.length)continue;
  const section=el("details",undefined,"journal-day");section.open=date===rows[0]?.[0];section.append(el("summary",date+" · "+picks.length+" prognoz"));
  section.append(el("p","Pierwszy zapis: "+entry.recorded_at+" · mecze w migawce: "+entry.fixture_count,"muted"));
  for(const p of picks){const line=el("div",undefined,"panel");line.append(el("strong",p.home+" – "+p.away),el("p",p.league+" · "+p.selected+" · ocena "+pct(p.estimate),"muted"),el("span",names[p.status]||"Oczekuje","journal-outcome "+(p.status==="hit"?"hit":p.status==="miss"?"miss":"muted")));if(p.ft)line.append(el("p","HT "+p.ht+" · FT "+p.ft));section.append(line);}
  if(!picks.length)section.append(el("p","Brak pełnych prognoz w pierwszej migawce dnia.","muted"));out.append(section);
 }
 if(!out.children.length)out.append(el("p","Brak zapisów dla wybranych filtrów.","empty"));
}
fetch("./htft_journal.json",{cache:"no-store"}).then(r=>{if(!r.ok)throw Error();return r.json();}).then(data=>{
 $("status").textContent="Rozliczenie według bazy z "+data.updated_at;const s=data.summary||{};
 metric("Zgodne",s.hit||0);metric("Niezgodne",s.miss||0);metric("Oczekujące",s.pending||0);metric("Odsetek zgodnych",pct(s.rate));
 render(data);$("state").onchange=$("since").onchange=()=>render(data);
}).catch(()=>$("status").textContent="Brak opublikowanego dziennika.");
})();
