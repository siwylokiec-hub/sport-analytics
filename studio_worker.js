"use strict";
importScripts("./studio_core.js?v=400");
let entities=[];
self.onmessage=e=>{const {type,id,data,q}=e.data;try{if(type==="load"){entities=data;return}if(type==="compute")self.postMessage({id,result:StudioCore.compute(entities,q)});}catch(err){self.postMessage({id,error:String(err.message||err)})}};
