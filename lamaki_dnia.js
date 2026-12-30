(() => {
"use strict";
const $=id=>document.getElementById(id);
const el=(tag,txt,cls)=>{const n=document.createElement(tag);if(txt!==undefined)n.textContent=txt;if(cls)n.className=cls;return n;};
const fmt=v=>v==null?"—":Number(v).toLocaleString("pl-PL",{maximumFractionDigits:2});
const pct=v=>v==null?"—":fmt(v*100)+"%";
const decimal=v=>v==null?"—":Number(v).toLocaleString("pl-PL",{maximumFractionDigits:4});
function today(){const parts=new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Warsaw",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date());return ["year","month","day"].map(k=>parts.find(p=>p.type===k).value).join("-");}
function metric(target,label,value,note){const d=el("div",undefined,"metric");d.append(el("small",label),el("strong",value));if(note)d.append(el("small",note));target.append(d);}
function table(cols,rows){const wrap=el("div",undefined,"scroll"),table=el("table"),head=el("thead"),tr=el("tr");for(const c of cols)tr.append(el("th",c));head.append(tr);table.append(head);const body=el("tbody");for(const r of rows){const line=el("tr");for(const x of r)line.append(el("td",x));body.append(line);}table.append(body);wrap.append(table);return wrap;}
function card(p,index){
 const root=el("article",undefined,"pick"),head=el("div",undefined,"pick-head"),title=el("div"),value=el("div");
 title.append(el("small",p.league+" · "+p.date,"muted"),el("h2",(index+1)+". "+p.home+" – "+p.away),el("span",p.selected,"type"));
 value.append(el("div",pct(p.estimate),"number"),el("small","Oszacowanie modelu","muted"));head.append(title,value);root.append(head);
 root.append(el("p",p.selected==="1/2"?"Gospodarze prowadzą do przerwy, goście wygrywają po 90 minutach.":"Goście prowadzą do przerwy, gospodarze wygrywają po 90 minutach.","muted"));
 const rows=p.models.map(m=>[m.direction,pct(m.empirical),pct(m.conditional),pct(m.league_rate),m.league_hits+"/"+m.league_n]);
 root.append(table(["Kierunek","Model 1","Model 2","Liga¹","Próba ligi"],rows));
 const m=p.models.find(m=>m.direction===p.selected);
 if(m){
  root.append(el("p","Próba gospodarzy: "+m.home_n+"/"+m.home_total+" · odpowiedni zwrot: "+m.home_hits+"; gości: "+m.away_n+"/"+m.away_total+" · odpowiedni zwrot: "+m.away_hits+".","muted"));
  root.append(el("small","¹ Wygładzona częstość w lidze. U drużyn uwzględniamy ostatnie mecze zarówno w domu, jak i na wyjeździe.","muted"));
 }
 if(p.triangle_context?.length)root.append(el("p","Kontekst: ten kierunek domknąłby otwarty układ z "+p.triangle_context.join(", ")+". Nie wpływa na oszacowanie modelu.","muted"));
 if(/^https:\/\//.test(p.source)){const link=el("a","Źródło terminarza");link.href=p.source;link.target="_blank";link.rel="noopener noreferrer";const para=el("p");para.append(link);root.append(para);}
 return root;
}
const labels={qualified:"Pełna analiza",observe:"Do obserwacji",insufficient:"Za mało danych"};
function sample(x){return x.valid+"/"+x.total+" HT · "+x.won+" W / "+x.lost+" P";}
function monthChart(rows){
 const wrap=el("div");if(!rows?.length)return wrap;
 const canvas=el("canvas",undefined,"triangle-graphic");canvas.width=640;canvas.height=170;canvas.setAttribute("role","img");
 const points=rows.map(r=>({name:r.month.slice(5),rate:r.valid?(r.won+r.lost)/r.valid*100:null,valid:r.valid}));
 canvas.setAttribute("aria-label",points.map(p=>p.name+": "+(p.rate==null?"brak danych":fmt(p.rate)+"%")).join("; "));
 const ctx=canvas.getContext("2d");if(!ctx)return wrap;
 const max=Math.max(10,...points.map(p=>p.rate||0)),left=32,right=608,top=22,bottom=124;
 ctx.strokeStyle="#344763";ctx.beginPath();ctx.moveTo(left,top);ctx.lineTo(left,bottom);ctx.lineTo(right,bottom);ctx.stroke();ctx.fillStyle="#a3b0c2";ctx.font="12px system-ui";ctx.fillText(fmt(max)+"%",2,top);ctx.fillText("0%",6,bottom);
 let previous=null;
 for(let i=0;i<points.length;i++){const p=points[i],x=points.length===1?(left+right)/2:left+(right-left)*i/(points.length-1);ctx.fillStyle="#a3b0c2";ctx.textAlign="center";ctx.fillText(p.name,x,bottom+23);if(p.rate==null){previous=null;continue;}const y=bottom-(bottom-top)*p.rate/max;if(previous){ctx.strokeStyle="#60a5fa";ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(previous.x,previous.y);ctx.lineTo(x,y);ctx.stroke();}ctx.fillStyle="#8bc5ff";ctx.beginPath();ctx.arc(x,y,4,0,Math.PI*2);ctx.fill();ctx.fillText(fmt(p.rate)+"%",x,y-9);previous={x,y};}
 wrap.append(el("small","Miesięczna częstość łamaków wśród meczów z HT/FT","muted"),canvas);return wrap;
}
function evidence(p){
 const detail=el("details",undefined,"scan-detail");detail.append(el("summary","Statystyki sezonu, forma i H2H"));
 const grid=el("div",undefined,"scan-evidence");
 for(const [name,x] of [[p.home,p.home_stats],[p.away,p.away_stats]]){
  const block=el("div");block.append(el("strong",name),el("p","Sezon: "+sample(x.season),"muted"));
  block.append(table(["Próba","HT / FT","Łamaki W / P"],[5,10,15,20].map(n=>{const r=x.windows[String(n)];return ["Ostatnie "+n,r.valid+"/"+r.total,r.won+" / "+r.lost];})));
  block.append(monthChart(x.monthly));
  block.append(el("p",x.last_reversal?"Ostatni łamak: "+x.last_reversal+" · od tego dnia "+x.since.valid+" z "+x.since.total+" meczów z HT.":"Brak potwierdzonego łamaka w sezonie.","muted"));grid.append(block);
 }detail.append(grid);
 detail.append(el("h3","Kierunki HT/FT (obserwacje historyczne)"));
 detail.append(table(["Kierunek","Liga","Dom¹","Goście¹"],p.directions.map(d=>[d.direction,d.league_hits+"/"+d.league_n,d.home_hits,d.away_hits])));
 detail.append(el("small","¹ Zdarzenia odpowiadające scenariuszowi danej drużyny w ostatnich 20 meczach; to nie prognoza.","muted"));
 for(const d of p.directions)if(d.triangle.length)detail.append(el("p","Otwarty układ "+d.direction+" z "+d.triangle.join(", ")+" — wyłącznie kontekst historyczny.","muted"));
 detail.append(el("h3","H2H w tej lidze i sezonie"),el("p",p.h2h.valid+"/"+p.h2h.total+" z HT/FT · łamaki "+p.h2h.reversals,"muted"));
 if(p.h2h.recent.length)detail.append(table(["Data","Mecz","HT","FT"],p.h2h.recent.map(r=>[r.date,r.home+" – "+r.away,r.half_time||"—",r.score])));
 return detail;
}
function scanCard(p,rank){
 const root=p.forecast?card(p.forecast,rank??0):el("article",undefined,"pick");
 if(p.forecast&&rank==null){const h=root.querySelector("h2");if(h)h.textContent=p.home+" – "+p.away;}
 if(!p.forecast){
  root.append(el("small",p.league+" · "+p.date,"muted"),el("h2",p.home+" – "+p.away));
  root.append(el("p","Nie wyliczono prawdopodobieństwa: "+(p.reasons.join("; ")||"Niewystarczająca próba."),"muted"));
  const observed=p.directions.filter(d=>d.triangle.length||(d.league_hits&&(d.home_hits||d.away_hits)));
  if(observed.length)root.append(el("p","Zaobserwowane scenariusze: "+observed.map(d=>d.direction).join(" i ")+". Nie są prognozami.","muted"));
 }
 root.prepend(el("span",labels[p.category],"scan-badge "+p.category));
 root.append(evidence(p));return root;
}
async function start(){
 try{
  const response=await fetch("./htft_forecast.json",{cache:"no-store"});if(!response.ok)throw Error();const data=await response.json();
  const current=today(),fresh=data.day===current;const all=data.scanner||[],top=data.picks||[];const m=$("metrics");m.replaceChildren();
  $("status").textContent="Migawka: "+data.checked_at+" · dzisiaj: "+current+(fresh?" · nie jest stanem na żywo.":" · starsza lub niezgodna data, prognozy nie są oznaczane jako aktualne.");
  if(!fresh)$("status").classList.add("warning");
  metric(m,"Mecze dnia",fmt(data.fixture_count));metric(m,"Pełna analiza",fmt(data.eligible));metric(m,"Do obserwacji",fmt(all.filter(p=>p.category==="observe").length));metric(m,"Za mało danych",fmt(all.filter(p=>p.category==="insufficient").length));
  const select=$("league"),mode=$("mode");select.replaceChildren(new Option("Wszystkie",""),...[...new Set(all.map(p=>p.league))].sort().map(l=>new Option(l,l)));select.disabled=mode.disabled=!fresh;
  const key=p=>JSON.stringify([p.date,p.league,p.home_id,p.away_id]);const ranks=new Map(top.map((p,i)=>[key(p),i]));
  function paint(){const out=$("picks");out.replaceChildren();if(!fresh){out.append(el("p","Brak aktualnej migawki na dziś. Poczekaj na poranną aktualizację.","empty"));return;}
   const order={qualified:0,observe:1,insufficient:2};const selected=all.filter(p=>(!select.value||p.league===select.value)&&(mode.value==="all"||(mode.value==="top"?ranks.has(key(p)):p.category===mode.value))).sort((a,b)=>order[a.category]-order[b.category]||(b.forecast?.estimate||0)-(a.forecast?.estimate||0)||a.league.localeCompare(b.league));
   if(!selected.length){out.append(el("p",data.fixture_count?"Brak pozycji w wybranym zakresie. Nie dodajemy prognoz na siłę.":"Brak potwierdzonych nadchodzących meczów w dzisiejszej migawce.","empty"));return;}for(const p of selected)out.append(scanCard(p,ranks.get(key(p))));}
  select.onchange=mode.onchange=paint;paint();
  const back=data.backtest||{},target=$("backtest");target.replaceChildren();metric(target,"Ocenione prognozy",fmt(back.n));metric(target,"Zgodne z wynikiem",fmt(back.hits),pct(back.rate));metric(target,"Średnie oszacowanie",pct(back.mean_estimate));metric(target,"Brier modelu",decimal(back.brier),"niższy = lepiej");metric(target,"Brier średniej ligowej",decimal(back.baseline_brier));
  $("back-note").textContent=back.n?"Test retrospektywny obejmuje wyłącznie wyniki z HT/FT. Wartości Brier porównują błąd kwadratowy z prostą średnią ligową dla tych samych wybranych kierunków.":"Brak wystarczającej próby do testu retrospektywnego.";
 }catch(e){$("status").textContent="Nie udało się odczytać skanera. Poczekaj na zakończenie publikacji.";console.error(e);}
}
start();
})();
