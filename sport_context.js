(() => {
"use strict";
const sport=new URLSearchParams(location.search).get("sport");
const map={
 football:["football.html","football_archive.html"],
 nba:["nba.html","nba_archive.html"],
 nhl:["nhl.html","nhl_archive.html"],
 dart:["dart.html","dart_archive.html"],
 tennis:["tennis.html","tennis_archive.html"]
};
if(!Object.hasOwn(map,sport))return;
for(const id of ["sport","type"]){
 const select=document.getElementById(id);
 if(select&&[...select.options].some(o=>o.value===sport))select.value=sport;
}
const page=location.pathname.split("/").pop();
if(page==="daily_picks.html")return;
for(const a of document.querySelectorAll("[data-sport-nav]"))if(a.dataset.sportNav===sport)a.classList.add("sport-context");
const main=document.querySelector("main");
if(!main)return;
const links=[[map[sport][0],"Profile i porównywarka"],[map[sport][1],"Archiwum"]];
if(sport!=="tennis"){
 links.push(["match_center.html","Centrum meczowe"],["leagues.html","Ligi i drużyny"]);
}
const nav=document.createElement("nav");
nav.className="sport-links";nav.setAttribute("aria-label","Narzędzia dyscypliny");
for(const [url,label] of links){
 const a=document.createElement("a");
 a.href="./"+url+(url===map[sport][0]||url===map[sport][1]||["lamaki.html","lamaki_dnia.html","lamaki_dziennik.html"].includes(url)?"":"?sport="+sport);
 a.textContent=label;
 if(url===page){a.className="current";a.setAttribute("aria-current","page");}
 nav.append(a);
}
const h=main.querySelector("h1");
if(h)h.after(nav);else main.prepend(nav);
for(const a of main.querySelectorAll('a[href="index.html"],a[href="./index.html"]'))a.href="./"+map[sport][0];
})();
