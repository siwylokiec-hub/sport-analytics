"use strict";
(()=>{
const embed=new URLSearchParams(location.search).get("embed")==="1";
if(embed && window.parent!==window){
 document.documentElement.classList.add("triangle-embedded");
 const init=()=>{const main=document.querySelector("main");if(!main)return;
 let last=0;const report=()=>{const h=Math.ceil(main.getBoundingClientRect().bottom+window.scrollY+12);if(last!==h){last=h;window.parent.postMessage({type:"sa-triangle-size",height:h},location.origin)}};
 new ResizeObserver(report).observe(main);report();window.addEventListener("load",report);window.addEventListener("resize",report);
 };if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
}else{
 const frame=document.getElementById("triangle-frame");if(!frame)return;
 window.addEventListener("message",e=>{if(e.origin!==location.origin||e.source!==frame.contentWindow||e.data?.type!=="sa-triangle-size")return;const h=e.data.height;if(Number.isFinite(h)&&h>0)frame.style.height=Math.min(50000,Math.max(500,h))+"px";});
}
})();
