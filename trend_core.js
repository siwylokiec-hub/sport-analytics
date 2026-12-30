/* Descriptive statistics and chronological validation, independent of bookmakers. */
(function(root){
"use strict";
const finite=x=>typeof x==="number"&&Number.isFinite(x);
const mean=x=>x.length?x.reduce((a,b)=>a+b,0)/x.length:null;
function median(x){let a=[...x].sort((a,b)=>a-b),i=Math.floor(a.length/2);return a.length?(a.length%2?a[i]:(a[i-1]+a[i])/2):null}
function outcome(v,line,dir){return !finite(v)?null:v===line?null:dir==="over"?Number(v>line):Number(v<line)}
function lineAuto(rows,metric){let v=rows.map(r=>r.v[metric]).filter(finite);if(!v.length)return null;return Math.floor(median(v))+.5}
function wilson(h,n){if(!n)return null;let p=h/n,z=1.96,d=1+z*z/n,c=(p+z*z/(2*n))/d,w=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d;return [Math.max(0,c-w),Math.min(1,c+w)]}
function stats(rows,metric,line,dir,window){
  let sample=rows.slice(0,window), vals=sample.map(r=>r.v[metric]).filter(finite),hits=0,misses=0,push=0,streak=0,open=true;
  let records=sample.map(r=>{
    let v=r.v[metric],x=outcome(v,line,dir),status=!finite(v)?"missing":v===line?"push":x?"hit":"miss";
    if(status==="hit"){hits++;if(open)streak++}else if(status==="miss"){misses++;open=false}else if(status==="missing"){open=false}else{push++}
    return {r,value:finite(v)?v:null,status}
  });
  const n=hits+misses,raw=n?hits/n:null;
  // Neutral shrinkage prior is explicit and not a market prediction.
  return {sample:sample.length,known:vals.length,hits,misses,push,missing:sample.length-vals.length,streak,n,mean:mean(vals),median:median(vals),min:vals.length?Math.min(...vals):null,max:vals.length?Math.max(...vals):null,raw,shrunk:n?(hits+4)/(n+8):null,interval:wilson(hits,n),records}
}
function backtest(rows,metric,line,dir,window,auto=false){
  const chrono=[...rows].sort((a,b)=>a.date.localeCompare(b.date));
  let history=[],count=0,rawLoss=0,shrinkLoss=0,neutralLoss=0,actual=0,sumEstimated=0,highN=0,highHit=0;
  // All games on the same day are held out together, including tennis tournament starts.
  for(let i=0;i<chrono.length;){
    let j=i+1;while(j<chrono.length&&chrono[j].date===chrono[i].date)j++;
    let previous=history.slice(-window).reverse(), l=auto?lineAuto(previous,metric):line;
    if(finite(l)&&previous.length>=window){
      let s=stats(previous,metric,l,dir,window);
      if(s.n>=15){
        for(let r of chrono.slice(i,j)){
          let o=outcome(r.v[metric],l,dir);if(o===null)continue;
          count++;actual+=o;sumEstimated+=s.shrunk;
          rawLoss+=(s.raw-o)**2;shrinkLoss+=(s.shrunk-o)**2;neutralLoss+=(.5-o)**2;
          if(s.raw>=.8){highN++;highHit+=o}
        }
      }
    }
    history.push(...chrono.slice(i,j));i=j;
  }
  return {count,actual,averageEstimate:count?sumEstimated/count:null,brierRaw:count?rawLoss/count:null,brierShrink:count?shrinkLoss/count:null,brierNeutral:count?neutralLoss/count:null,highN,highHit}
}
const api={finite,mean,median,lineAuto,outcome,wilson,stats,backtest};
if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.TrendCore=api;
})(typeof window!=="undefined"?window:globalThis);
