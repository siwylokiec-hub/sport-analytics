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
async function start(){
 try{
  const response=await fetch("./htft_forecast.json",{cache:"no-store"});if(!response.ok)throw Error();const data=await response.json();
  const current=today(),fresh=data.day===current;const all=data.picks||[];const m=$("metrics");m.replaceChildren();
  $("status").textContent="Migawka: "+data.checked_at+" · dzisiaj: "+current+(fresh?" · nie jest stanem na żywo.":" · starsza lub niezgodna data, prognozy nie są oznaczane jako aktualne.");
  if(!fresh)$("status").classList.add("warning");
  metric(m,"Mecze dnia w migawce",fmt(data.fixture_count));metric(m,"Spełniają kryteria",fmt(data.eligible));metric(m,"Pozycje w rankingu",fmt(fresh?all.length:0),"maks. 10");
  const select=$("league");select.replaceChildren(new Option("Wszystkie",""),...[...new Set(all.map(p=>p.league))].sort().map(l=>new Option(l,l)));select.disabled=!fresh;
  function paint(){const out=$("picks");out.replaceChildren();if(!fresh){out.append(el("p","Brak aktualnej migawki na dziś. Poczekaj na poranną aktualizację.","empty"));return;}const selected=all.map((p,i)=>({p,i})).filter(x=>!select.value||x.p.league===select.value);if(!selected.length){out.append(el("p",data.fixture_count?"Brak pozycji spełniających wymagania w tym zakresie. Nie dodajemy typów na siłę.":"Brak potwierdzonych nadchodzących meczów w dzisiejszej migawce.","empty"));return;}for(const x of selected)out.append(card(x.p,x.i));}
  select.onchange=paint;paint();
  const back=data.backtest||{},target=$("backtest");target.replaceChildren();metric(target,"Ocenione prognozy",fmt(back.n));metric(target,"Zgodne z wynikiem",fmt(back.hits),pct(back.rate));metric(target,"Średnie oszacowanie",pct(back.mean_estimate));metric(target,"Brier modelu",decimal(back.brier),"niższy = lepiej");metric(target,"Brier średniej ligowej",decimal(back.baseline_brier));
  $("back-note").textContent=back.n?"Test retrospektywny obejmuje wyłącznie wyniki z HT/FT. Wartości Brier porównują błąd kwadratowy z prostą średnią ligową dla tych samych wybranych kierunków.":"Brak wystarczającej próby do testu retrospektywnego.";
 }catch(e){$("status").textContent="Nie udało się odczytać rankingu. Poczekaj na zakończenie publikacji.";console.error(e);}
}
start();
})();
