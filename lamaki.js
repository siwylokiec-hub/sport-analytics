(() => {
"use strict";
const aliases={"tsg hoffenheim":"tsg 1899 hoffenheim","az alkmaar":"az","excelsior rotterdam":"sbv excelsior","twente enschede":"twente 65","nec nijmegen":"nec","psv eindhoven":"psv","cambuur":"cambuur leeuwarden","telstar":"telstar 1963","willem ii":"willem ii tilburg"};
function clubId(name){
 const words=(String(name||"").normalize("NFKD").replace(/[^\x00-\x7F]/g,"").toLowerCase().replace(/\b(f\s*\.\s*c\s*\.?|a\s*\.\s*f\s*\.\s*c\s*\.?)\b/g," ").match(/[a-z0-9]+/g)||[]);
 while(words.length&&["fc","afc","sc","cf","sv"].includes(words[0]))words.shift();
 while(words.length&&["fc","afc","sc","cf","sv"].includes(words.at(-1)))words.pop();
 const raw=words.join(" ");return Object.hasOwn(aliases,raw)?aliases[raw]:raw;
}
function pair(value){
 if(typeof value!=="string"||!/^\d+:\d+$/.test(value))return null;
 const n=value.split(":").map(Number);return n.every(Number.isSafeInteger)?n:null;
}
function validHT(ht,ft){return !!ht&&!!ft&&ht.every((n,i)=>n<=ft[i]);}
function reversal(ht,ft){
 if(!validHT(ht,ft))return "";
 if(ht[0]>ht[1]&&ft[0]<ft[1])return "1/2";
 if(ht[0]<ht[1]&&ft[0]>ft[1])return "2/1";
 return "";
}
function season(date){const y=Number(date.slice(0,4))-(Number(date.slice(5,7))<7?1:0);return y+"/"+String(y+1).slice(-2);}
function prepare(raw){
 const groups=new Map();
 for(const x of raw||[]){
  if(x.status!=="FT"||!pair(x.score)||!/^\d{4}-\d{2}-\d{2}$/.test(x.date||"")||!x.league||!x.home||!x.away)continue;
  const h=x.home_id||clubId(x.home),a=x.away_id||clubId(x.away);
  if(!h||!a||h===a)continue;
  const key=JSON.stringify([x.date,x.league,h,a]);
  if(!groups.has(key))groups.set(key,{rows:[],h,a});
  groups.get(key).rows.push(x);
 }
 const rows=[];
 for(const {rows:items,h,a} of groups.values()){
  const scores=new Set(items.map(x=>pair(x.score).join(":")));
  const valid=items.filter(x=>validHT(pair(x.half_time),pair(x.score)));
  const htScores=new Set(valid.map(x=>pair(x.half_time).join(":")));
  const known=scores.size===1&&htScores.size===1;
  const x=known?valid[0]:items[0], ft=pair(x.score), ht=known?pair(x.half_time):null;
  rows.push({date:x.date,season:season(x.date),league:x.league,home:x.home,away:x.away,h,a,score:scores.size===1?ft.join(":"):"",ht:ht?ht.join(":"):"",known,kind:reversal(ht,ft),source:x.source||""});
 }
 return rows.sort((a,b)=>a.date.localeCompare(b.date)||a.league.localeCompare(b.league)||a.h.localeCompare(b.h)||a.a.localeCompare(b.a));
}
function selectRows(rows,f){
 return rows.filter(r=>(!f.league||r.league===f.league)&&(!f.season||r.season===f.season)&&(!f.from||r.date>=f.from)&&(!f.to||r.date<=f.to)&&(!f.team||r.h===f.team||r.a===f.team)&&(!f.team||!f.venue||(f.venue==="home"?r.h===f.team:r.a===f.team))&&(!f.opponent||!f.team||(r.h===f.team?r.a===f.opponent:r.h===f.opponent)));
}
const event=(r,kind)=>r.known&&!!r.kind&&(!kind||r.kind===kind);
function summarize(rows,kind="",team=""){
 const valid=rows.filter(r=>r.known), hits=valid.filter(r=>event(r,kind));
 const one=valid.filter(r=>r.kind==="1/2").length,two=valid.filter(r=>r.kind==="2/1").length;
 let won=0,lost=0,previous=-1,gaps=[];
 if(team)valid.forEach((r,i)=>{if(!event(r,kind))return;const winner=r.kind==="1/2"?r.a:r.h;if(winner===team)won++;else lost++;if(previous!==-1)gaps.push(i-previous-1);previous=i;});
 return {total:rows.length,valid:valid.length,hits:hits.length,one,two,won,lost,rate:valid.length?hits.length/valid.length*100:null,coverage:rows.length?valid.length/rows.length*100:null,gap:gaps.length?gaps.reduce((a,b)=>a+b,0)/gaps.length:null};
}
function ranking(rows,kind,mode,min){
 const groups=new Map();
 function add(key,label,r){if(!groups.has(key))groups.set(key,{key,label,n:0,hits:0,won:0,lost:0});const x=groups.get(key);x.label=label;if(!r.known)return;x.n++;if(event(r,kind)){x.hits++;if(mode==="team"){if((r.kind==="1/2"?r.a:r.h)===key)x.won++;else x.lost++;}}}
 for(const r of rows){if(mode==="team"){add(r.h,r.home,r);add(r.a,r.away,r);}else add(r.league,r.league,r);}
 return [...groups.values()].filter(x=>x.n>=min).map(x=>({...x,rate:x.hits/x.n*100})).sort((a,b)=>b.rate-a.rate||b.hits-a.hits||a.label.localeCompare(b.label,"pl"));
}
function triangleScan(rows,fixtures=[],checked=""){
 const groups=new Map(),fixtureMap=new Map();
 const pairKey=(a,b)=>JSON.stringify([a,b].sort());
 const groupKey=(league,y)=>JSON.stringify([league,y]);
 for(const x of fixtures){
  if(x.status!=="NS"||!/^\d{4}-\d{2}-\d{2}$/.test(x.date||"")||x.date<checked||!x.league)continue;
  const h=x.home_id||clubId(x.home),a=x.away_id||clubId(x.away);
  if(!h||!a||h===a)continue;
  const k=JSON.stringify([groupKey(x.league,season(x.date)),pairKey(h,a)]);
  if(!fixtureMap.has(k))fixtureMap.set(k,[]);
  fixtureMap.get(k).push({...x,h,a});
 }
 for(const r of rows){
  const k=groupKey(r.league,r.season);
  if(!groups.has(k))groups.set(k,{league:r.league,season:r.season,edges:new Map(),names:new Map(),pairs:new Map()});
  const g=groups.get(k);g.names.set(r.h,r.home);g.names.set(r.a,r.away);
  const pk=pairKey(r.h,r.a);
  if(!g.pairs.has(pk))g.pairs.set(pk,[]);
  g.pairs.get(pk).push(r);
  if(!event(r,""))continue;
  const winner=r.kind==="1/2"?r.a:r.h,loser=winner===r.h?r.a:r.h;
  if(!g.edges.has(winner))g.edges.set(winner,new Map());
  const edges=g.edges.get(winner);
  if(!edges.has(loser)||edges.get(loser).date<=r.date)edges.set(loser,r);
 }
 const closed=[],open=[];
 for(const [k,g] of groups){
  for(const [a,edges] of g.edges)for(const [b,r1] of edges){
   for(const [c,r2] of g.edges.get(b)||[]){
    if(a===c)continue;
    const r3=g.edges.get(c)?.get(a);
    const item={league:g.league,season:g.season,a,b,c,names:[a,b,c].map(x=>g.names.get(x)||x),edges:[r1,r2]};
    if(r3){
     // A→B→C→A and its rotations are one directed cycle.
     if(a<b&&a<c)closed.push({...item,edges:[r1,r2,r3]});
    }else{
     const edgeDate=[r1.date,r2.date].sort().at(-1);
     const future=(fixtureMap.get(JSON.stringify([k,pairKey(c,a)]))||[]).filter(f=>f.date>=edgeDate).sort((a,b)=>a.date.localeCompare(b.date))[0]||null;
     const played=g.pairs.get(pairKey(c,a))||[];
     const htCount=played.filter(r=>r.known).length;
     open.push({...item,future,played:played.length,htCount});
    }
   }
  }
 }
 const newest=x=>x.edges.map(r=>r.date).sort().at(-1);
 closed.sort((a,b)=>newest(b).localeCompare(newest(a)));
 open.sort((a,b)=>Number(!!b.future)-Number(!!a.future)||(a.future&&b.future?a.future.date.localeCompare(b.future.date):newest(b).localeCompare(newest(a))));
 return {closed,open};
}
if(typeof module!=="undefined"&&module.exports){module.exports={pair,validHT,reversal,prepare,selectRows,summarize,ranking,clubId,triangleScan,season};return;}
const $=id=>document.getElementById(id);
const el=(tag,txt,cls)=>{const n=document.createElement(tag);if(txt!==undefined)n.textContent=txt;if(cls)n.className=cls;return n;};
const fmt=v=>v==null?"—":Number(v).toLocaleString("pl-PL",{maximumFractionDigits:1});
const pct=v=>v==null?"—":fmt(v)+"%";
const filters=()=>Object.fromEntries(["league","season","team","opponent","venue","kind","from","to","minimum","sort"].map(id=>[id,$(id).value]));
function choices(id,entries,label){const node=$(id),old=node.value;node.replaceChildren(new Option(label,""),...entries.map(([value,name])=>new Option(name,value)));node.value=entries.some(([v])=>v===old)?old:"";}
const ordered=values=>[...new Set(values)].sort((a,b)=>a.localeCompare(b,"pl")).map(v=>[v,v]);
function teams(rows,except=""){const map=new Map();for(const r of rows){if(r.h!==except)map.set(r.h,r.home);if(r.a!==except)map.set(r.a,r.away);}return [...map.entries()].sort((a,b)=>a[1].localeCompare(b[1],"pl"));}
function metric(out,title,value,note){const d=el("div",undefined,"metric");d.append(el("small",title),el("strong",value));if(note)d.append(el("small",note));out.append(d);}
function table(parent,header,rows){parent.replaceChildren();if(!rows.length){parent.append(el("p","Brak danych przy wybranym minimum.","muted"));return;}const t=el("table"),head=el("thead"),tr=el("tr");for(const h of header)tr.append(el("th",h));head.append(tr);t.append(head);const body=el("tbody");for(const row of rows){const tr=el("tr");for(const x of row)tr.append(el("td",x));body.append(tr);}t.append(body);parent.append(t);}
function match(r,team){const root=el("div",undefined,"match"),line=el("div",undefined,"match-line"),center=el("div"),meta=el("div",undefined,"info");let winner=r.kind==="1/2"?r.a:r.h;
 const home=el("span",r.home,"team-home"),away=el("span",r.away,"team-away");
 if(team===r.h)home.classList.add(winner===team?"win":"loss");if(team===r.a)away.classList.add(winner===team?"win":"loss");
 center.append(el("div","HT "+r.ht,"ht"),el("div","FT "+r.score,"score"),el("span",r.kind,"type"));line.append(home,center,away);
 meta.append(el("span",r.date+" · "+r.league));if(/^https:\/\//.test(r.source)){const a=el("a"," · źródło");a.href=r.source;a.target="_blank";a.rel="noopener noreferrer";meta.append(a);}root.append(line,meta);return root;}
function triangleGraphic(names,closed){
 const canvas=el("canvas",undefined,"triangle-graphic");canvas.width=700;canvas.height=285;canvas.setAttribute("role","img");canvas.setAttribute("aria-label",names[0]+" → "+names[1]+" → "+names[2]+(closed?" → "+names[0]:"; brak trzeciej krawędzi"));
 const c=canvas.getContext("2d");if(!c)return canvas;
 const nodes=[[350,67],[125,211],[575,211]];
 function arrow(a,b,color,dashed){const [x,y]=nodes[a],[u,v]=nodes[b],dx=u-x,dy=v-y,len=Math.hypot(dx,dy),nx=dx/len,ny=dy/len;const sx=x+47*nx,sy=y+47*ny,ex=u-47*nx,ey=v-47*ny;c.strokeStyle=color;c.fillStyle=color;c.lineWidth=4;c.setLineDash(dashed?[10,8]:[]);c.beginPath();c.moveTo(sx,sy);c.lineTo(ex,ey);c.stroke();c.setLineDash([]);c.beginPath();c.moveTo(ex,ey);c.lineTo(ex-17*nx-8*ny,ey-17*ny+8*nx);c.lineTo(ex-17*nx+8*ny,ey-17*ny-8*nx);c.closePath();c.fill();}
 arrow(0,1,"#50d79a",false);arrow(1,2,"#50d79a",false);arrow(2,0,closed?"#50d79a":"#f5bd61",!closed);
 for(let i=0;i<3;i++){const [x,y]=nodes[i];c.fillStyle="#182b44";c.strokeStyle="#60a5fa";c.lineWidth=2;c.beginPath();c.arc(x,y,42,0,Math.PI*2);c.fill();c.stroke();c.fillStyle="#eaf3ff";c.font="bold 23px system-ui";c.textAlign="center";c.fillText("ABC"[i],x,y+8);c.font="bold 15px system-ui";const name=names[i];c.fillText(name.length>27?name.slice(0,24)+"…":name,x,y+62,210);}
 return canvas;
}
async function start(){
 try{
  const response=await fetch("./htft_data.json",{cache:"no-store"});if(!response.ok)throw Error("HTTP "+response.status);const data=await response.json();
  const all=prepare(data.matches?.football||[]);
  const currentSeason=season(data.checked_at||new Date().toISOString().slice(0,10));
  $("status").textContent="Kontrola bazy: "+(data.checked_at||"—")+" · "+fmt(all.length)+" zakończonych spotkań w archiwum (90 minut). Odzyskane HT: "+fmt(data.ht_enriched||0)+" · sprzeczne źródła: "+fmt(data.source_conflicts||0)+".";
  choices("league",ordered(all.map(r=>r.league)),"Wszystkie ligi");
  choices("season",ordered([...all.map(r=>r.season),currentSeason]).reverse(),"Wszystkie sezony");
  $("season").value=currentSeason;
  let page=0,display=[],size=40;
  function refreshTeams(){const f=filters(),base=selectRows(all,{...f,team:"",opponent:"",venue:""});choices("team",teams(base),"Wszystkie drużyny");refreshOpponents();}
  function refreshOpponents(){const f=filters();$("opponent").disabled=!f.team;$("venue").disabled=!f.team;if(!f.team){$("opponent").value="";$("venue").value="";}const base=selectRows(all,{...f,opponent:"",venue:""});choices("opponent",f.team?teams(base,f.team):[],"Wszyscy przeciwnicy");}
  function renderMatches(){const out=$("matches");out.replaceChildren();for(const r of display.slice(page*size,(page+1)*size))out.append(match(r,$("team").value));if(!display.length)out.append(el("p","Brak potwierdzonych łamaków w wybranym zakresie.","muted"));$("page").textContent="Strona "+(page+1)+" / "+Math.max(1,Math.ceil(display.length/size));$("prev").disabled=page===0;$("next").disabled=(page+1)*size>=display.length;}
  function renderTriangles(f){
   const scoped=selectRows(all,{league:f.league,season:f.season,from:f.from,to:f.to});
   const scan=triangleScan(scoped,data.fixtures||[],data.checked_at||"");
   const hasTeam=x=>(!f.team||[x.a,x.b,x.c].includes(f.team))&&(!f.opponent||[x.a,x.b,x.c].includes(f.opponent));
   const closed=scan.closed.filter(hasTeam),open=scan.open.filter(hasTeam);
   const scheduled=open.filter(x=>x.future);
   const m=$("triangle-metrics");m.replaceChildren();metric(m,"Zamknięte cykle",fmt(closed.length));metric(m,"Otwarte układy",fmt(open.length));metric(m,"Z zaplanowanym meczem",fmt(scheduled.length));
   const mode=$("triangle-mode").value;
   const items=mode==="closed"?closed:mode==="scheduled"?scheduled:open;
   $("triangle-count").textContent=fmt(items.length)+" układów · pokazano "+fmt(Math.min(items.length,100))+" z "+fmt(items.length);
   const target=$("triangle-list");target.replaceChildren();
   if(!items.length){target.append(el("p","Brak układów w wybranym zakresie danych.","muted"));return;}
   for(const x of items.slice(0,100)){
    const card=el("article",undefined,"triangle-card"),[a,b,c]=x.names;
    const line=el("div",undefined,"triangle-line");line.append(el("strong",a),el("span","→"),el("strong",b),el("span","→"),el("strong",c),el("span",x.edges.length===3?"→ "+a:"· brak krawędzi do "+a));
    card.append(el("small",x.league+" · "+x.season,"muted"),triangleGraphic(x.names,x.edges.length===3),line);
    for(const r of x.edges){const detail=el("p",r.date+" · "+r.home+" "+r.score+" "+r.away+" · HT "+r.ht+" · "+r.kind);if(/^https:\/\//.test(r.source)){const link=el("a"," · źródło");link.href=r.source;link.target="_blank";link.rel="noopener noreferrer";detail.append(link);}card.append(detail);}
    if(x.edges.length<3){
     if(x.future){const r=x.future;const info=el("p","Zaplanowano: "+r.date+" · "+r.home+" – "+r.away+". Brak rozstrzygnięcia HT/FT.","muted");if(/^https:\/\//.test(r.source)){const a=el("a"," · źródło");a.href=r.source;a.target="_blank";a.rel="noopener noreferrer";info.append(a);}card.append(info);}
     else card.append(el("p","Brak potwierdzonego przyszłego terminu w bazie.","muted"));
     card.append(el("small","Bezpośrednie zakończone spotkania pary "+c+" – "+a+": "+x.played+", z HT/FT: "+x.htCount+".","muted"));
    }
    target.append(card);
   }
  }
  function renderCoverage(rows){
   const groups=new Map();for(const r of rows){const key=r.league;if(!groups.has(key))groups.set(key,[]);groups.get(key).push(r);}
   table($("coverage-leagues"),["Liga","FT","HT/FT","Pokrycie","1/2","2/1","Łamaki"],[...groups.entries()].sort((a,b)=>a[0].localeCompare(b[0],"pl")).map(([league,rs])=>{const x=summarize(rs);return [league,fmt(x.total),fmt(x.valid),pct(x.coverage),fmt(x.one),fmt(x.two),fmt(x.hits)];}));
  }
  function render(){
   const f=filters(),rows=selectRows(all,f),summary=summarize(rows,f.kind,f.team);
   const m=$("metrics");m.replaceChildren();metric(m,"Mecze z HT/FT",fmt(summary.valid), "z "+fmt(summary.total)+" zakończonych");metric(m,"Kompletność HT",pct(summary.coverage));metric(m,"Łamaki "+(f.kind||"razem"),fmt(summary.hits),pct(summary.rate)+" z potwierdzonej próby");metric(m,"1/2",fmt(summary.one));metric(m,"2/1",fmt(summary.two));
   const c=$("club-metrics");c.replaceChildren();c.hidden=!f.team;if(f.team){metric(c,"Wygrane łamaki",fmt(summary.won));metric(c,"Przegrane łamaki",fmt(summary.lost));metric(c,"Średnia przerwa",fmt(summary.gap), "innych zweryfikowanych meczów");}
   display=rows.filter(r=>event(r,f.kind));if(f.sort==="new")display.reverse();page=0;$("count").textContent=fmt(display.length)+" potwierdzonych spotkań · "+(f.kind||"1/2 i 2/1");
   renderMatches();renderTriangles(f);renderCoverage(rows);
   const min=Number(f.minimum);table($("team-rank"),["Drużyna","Mecze HT","Łamaki","W / P","%"],ranking(rows,f.kind,"team",min).slice(0,50).map(r=>[r.label,fmt(r.n),fmt(r.hits),r.won+" / "+r.lost,pct(r.rate)]));
   table($("league-rank"),["Liga","Mecze HT","Łamaki","%"],ranking(rows,f.kind,"league",min).map(r=>[r.label,fmt(r.n),fmt(r.hits),pct(r.rate)]));
  }
  for(const id of ["league","season","from","to"]){$(id).onchange=()=>{refreshTeams();render();};}
  $("team").onchange=()=>{refreshOpponents();render();};for(const id of ["opponent","venue","kind","minimum","sort","triangle-mode"])$(id).onchange=render;
  $("prev").onclick=()=>{if(page>0){page--;renderMatches();}};$("next").onclick=()=>{if((page+1)*size<display.length){page++;renderMatches();}};
  $("reset").onclick=()=>{for(const id of ["league","season","team","opponent","venue","kind","from","to"])$(id).value="";$("season").value=currentSeason;$("minimum").value="15";$("sort").value="new";$("triangle-mode").value="open";refreshTeams();render();};
  refreshTeams();render();
 }catch(e){$("status").textContent="Nie udało się odczytać danych HT/FT. Spróbuj po kolejnej aktualizacji.";console.error(e);}
}
start();
})();
