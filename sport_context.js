(() => {
"use strict";
const sport=new URLSearchParams(location.search).get("sport");
if(!["football","nba","nhl","dart","tennis"].includes(sport))return;
for(const id of ["sport","type"]){
 const select=document.getElementById(id);
 if(select&&[...select.options].some(o=>o.value===sport))select.value=sport;
}
for(const a of document.querySelectorAll("[data-sport-nav]"))if(a.dataset.sportNav===sport)a.classList.add("sport-context");
})();
