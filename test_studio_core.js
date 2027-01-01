const assert=require("node:assert/strict"),c=require("./studio_core.js");
const games=Array.from({length:20},(_,i)=>({date:"2026-12-"+String(30-i).padStart(2,"0"),opponent:"B",opponent_id:"b",venue:i%2?"home":"away",score:"2:1",v:{x:i===4?undefined:i,y:i*2}}));
const a={id:"a",name:"Łódź",league:"L",games},b={id:"b",name:"B",league:"L",games};
const q={a:"a",b:"b",metric:"x",metric2:"y",window:20,line:10,direction:"over"};
let p=c.profile(a,q);assert.equal(p.known,19);assert.equal(p.hits,10);assert.equal(p.rows[4].value,null);assert.equal(c.profile(a,{...q,direction:"under"}).hits,9);assert.equal(c.pearson(p.rows).r,1);assert.equal(c.compute([a,b],q).h2h.length,20);assert.equal(c.scan([a,b],{...q,window:10}).length,0);assert.equal(c.norm("ŁÓDŹ"),"lodz");assert.ok(c.csv([{opponent:"=BAD"}]).includes("'=BAD"));assert.equal(c.pearson([{value:1,second:1}]),null);console.log("Studio Core: 10 assertions passed");
