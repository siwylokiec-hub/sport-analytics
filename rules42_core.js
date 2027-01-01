"use strict";
(function(root,factory){const c=factory();if(typeof module==="object"&&module.exports)module.exports=c;else root.Rules42=c})(typeof globalThis!=="undefined"?globalThis:this,()=>{
 const ops={">=":(x,y)=>x>=y,"<=":(x,y)=>x<=y,">":(x,y)=>x>y,"<":(x,y)=>x<y,"=":(x,y)=>x===y};
 function valid(r){return Array.isArray(r)&&r.length>0&&r.length<=6&&r.every(c=>typeof c.metric==="string"&&Object.hasOwn(ops,c.op)&&Number.isFinite(c.line))}
 function wilson(k,n){if(!n)return null;const p=k/n,z=1.96;return (p+z*z/(2*n)-z*Math.sqrt((p*(1-p)+z*z/(4*n))/n))/(1+z*z/n)}
 function analyze(games,query){
  if(!valid(query.rules)||!["AND","OR"].includes(query.mode))throw Error("Niepoprawne warunki.");
  const list=games.filter(r=>(!query.venue||r.venue===query.venue)&&(!query.opp||r.opponent_id===query.opp)&&(!query.from||r.date>=query.from)&&(!query.to||r.date<=query.to)).slice().sort((a,b)=>b.date.localeCompare(a.date)).slice(0,query.window||250);
  const rows=list.map(r=>{const values=query.rules.map(c=>Number.isFinite(r.v?.[c.metric])?r.v[c.metric]:null);const known=values.every(x=>x!==null);return {r,values,hit:known?(query.mode==="AND"?values.every((x,i)=>ops[query.rules[i].op](x,query.rules[i].line)):values.some((x,i)=>ops[query.rules[i].op](x,query.rules[i].line))):null}});
  const n=rows.filter(x=>x.hit!==null).length,k=rows.filter(x=>x.hit===true).length;
  let streak=0;for(const x of rows){if(x.hit!==true)break;streak++}
  let longest=0,run=0;for(const x of rows){run=x.hit===true?run+1:0;longest=Math.max(longest,run)}
  return {rows,n,k,missing:rows.length-n,rate:n?k/n:null,lower:wilson(k,n),streak,longest};
 }
 function rank(entities,q,min=15){return entities.map(p=>({p,...analyze(p.games,{...q,opp:""})})).filter(x=>x.n>=min).sort((a,b)=>b.lower-a.lower||b.n-a.n||a.p.name.localeCompare(b.p.name))}
 function csv(rows){return rows.map(r=>r.map(x=>{let s=String(x??"");if(typeof x!=="number"&&/^[\s]*[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replace(/"/g,'""')+'"'}).join(";")).join("\r\n")}
 function parse(text){
  const t=String(text).toLowerCase().trim().replace(/ą/g,"a").replace(/ć/g,"c").replace(/ę/g,"e").replace(/ł/g,"l").replace(/ń/g,"n").replace(/ó/g,"o").replace(/ś/g,"s").replace(/[źż]/g,"z");
  const m=t.match(/^ostatni(?:e|ch)\s+(5|10|15|20|50|100|250)\s+mecz(?:ow|y|e)\s*[,;:]?\s*(.+)$/);if(!m)return null;
  const phrase=m[2];let rule=null;
  if(phrase==="gol w pierwszej polowie")rule={metric:"first_half_goals",op:">=",line:1};
  else if(phrase==="gol w obu polowach")rule={metric:"both_halves_goal",op:"=",line:1};
  else if(phrase==="obie strzela")rule={metric:"btts",op:"=",line:1};
  else if(phrase==="lamak 1/2")return {window:Number(m[1]),rules:[{metric:"home_ht_win",op:"=",line:1},{metric:"away_ft_win",op:"=",line:1}]};
  else {const x=phrase.match(/^(rozne|gole|punkty|zbiorki|asysty|kartki|strzaly)\s+(powyzej|ponizej|minimum)\s+(-?\d+(?:[,.]\d+)?)$/);if(x)rule={metric:{rozne:"corners",gole:"for",punkty:"pts",zbiorki:"reb",asysty:"ast",kartki:"yellow_cards",strzaly:"shots"}[x[1]],op:{powyzej:">",ponizej:"<",minimum:">="}[x[2]],line:Number(x[3].replace(",","."))}}
  return rule?{window:Number(m[1]),rules:[rule]}:null;
 }
 return {valid,analyze,rank,csv,wilson,parse};
});
