/* Shared pure calculations; executed in worker, or fallback on small shards. */
(function(host){
"use strict";
const num=v=>typeof v==="number"&&Number.isFinite(v);
const mean=a=>a.length?a.reduce((s,v)=>s+v,0)/a.length:null;
const quant=(a,p)=>{if(!a.length)return null;const t=[...a].sort((a,b)=>a-b),k=(t.length-1)*p,i=Math.floor(k);return t[i]+(t[Math.min(i+1,t.length-1)]-t[i])*(k-i)};
const norm=s=>String(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/ł/g,"l");
function filter(rows,q){
 let rs=rows.filter(r=>(!q.venue||r.venue===q.venue)&&(!q.opponent||r.opponent_id===q.opponent)&&(!q.phase||r.game_type===q.phase)&&(!q.from||r.date>=q.from)&&(!q.to||r.date<=q.to));
 return rs.slice(0,Math.max(1,Math.min(250,Number(q.window)||20)));
}
function profile(p,q){
 const rows=filter(p.games,q),known=rows.filter(r=>num(r.v?.[q.metric])),vals=known.map(r=>r.v[q.metric]),avg=mean(vals);
 const hits=vals.filter(v=>q.direction==="under"?v<q.line:v>=q.line).length;
 const sigma=avg===null?null:Math.sqrt(mean(vals.map(v=>(v-avg)**2)));
 const old=rows.slice(5,20).map(r=>r.v?.[q.metric]).filter(num),fresh=rows.slice(0,5).map(r=>r.v?.[q.metric]).filter(num);
 const delta=fresh.length===5&&old.length===15?mean(fresh)-mean(old):null;
 const exact=p.games.filter(r=>!r.date_basis&&r.date).map(r=>r.date);
 const gaps=[];for(let i=1;i<Math.min(exact.length,21);i++){const d=(Date.parse(exact[i-1])-Date.parse(exact[i]))/86400000;if(Number.isFinite(d)&&d>0)gaps.push(d)}
 return {id:p.id,name:p.name,league:p.league,known:vals.length,total:rows.length,hits,rate:vals.length?hits/vals.length:null,mean:avg,median:quant(vals,.5),q1:quant(vals,.25),q3:quant(vals,.75),sd:sigma,delta,last:rows[0]?.date||null,rest:mean(gaps),approx:rows.some(r=>r.date_basis),
 rows:rows.map(r=>({date:r.date,opponent:r.opponent,venue:r.venue,score:r.score,value:num(r.v?.[q.metric])?r.v[q.metric]:null,second:num(r.v?.[q.metric2])?r.v[q.metric2]:null,date_basis:r.date_basis||null}))};
}
function pearson(rows){
 const pair=rows.filter(r=>num(r.value)&&num(r.second));if(pair.length<15)return null;
 const x=mean(pair.map(r=>r.value)),y=mean(pair.map(r=>r.second));let xx=0,yy=0,xy=0;
 for(const p of pair){const a=p.value-x,b=p.second-y;xx+=a*a;yy+=b*b;xy+=a*b}
 return xx>0&&yy>0?{r:Math.max(-1,Math.min(1,xy/Math.sqrt(xx*yy))),n:pair.length}:null;
}
function scan(entities,q){return entities.map(p=>{const x=profile(p,q);delete x.rows;return x}).filter(x=>x.known>=15).sort((a,b)=>b.rate-a.rate||b.known-a.known||a.name.localeCompare(b.name));}
function compute(entities,q){const a=entities.find(x=>x.id===q.a),b=entities.find(x=>x.id===q.b);const main=a?profile(a,q):null,other=b?profile(b,q):null;const ranking=scan(entities,q);
const means=ranking.map(x=>x.mean).filter(num);
for(const v of [main,other])if(v&&v.known>=15&&means.length>=5)v.percentile=100*means.filter(x=>x<=v.mean).length/means.length;
const h2h=a&&b&&a.id!==b.id?filter(a.games,{...q,opponent:b.id,window:20}).map(r=>({date:r.date,score:r.score,venue:r.venue,opponent:r.opponent})):[]; 
return {main,other,ranking:ranking.slice(0,100),count:ranking.length,correlation:main?pearson(main.rows):null,h2h};}
function csv(rows){const esc=v=>{let s=String(v??"");if(/^[=+@-]/.test(s)&&!/^[-+]?[0-9]+(?:\.[0-9]+)?$/.test(s))s="'"+s;return '"'+s.replace(/"/g,'""')+'"'};return ["Data,Rywal,Miejsce,Wynik,Wartość,Druga statystyka,Podstawa daty",...rows.map(r=>[r.date,r.opponent,r.venue,r.score,r.value,r.second,r.date_basis].map(esc).join(","))].join("\r\n");}
const api={filter,profile,pearson,scan,compute,csv,norm};
if(typeof module!=="undefined")module.exports=api;else host.StudioCore=api;
})(typeof self!=="undefined"?self:globalThis);
