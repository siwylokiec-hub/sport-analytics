(() => {
"use strict";
const $=id=>document.getElementById(id);
const el=(tag,txt,cls)=>{const n=document.createElement(tag);if(txt!==undefined)n.textContent=txt;if(cls)n.className=cls;return n;};
const labels={first_half_goals:"Gole w pierwszej połowie",second_half_goals:"Gole w drugiej połowie",corners:"Rzuty rożne",foul_events:"Zdarzenia faulowe",yellow_cards:"Żółte kartki",second_yellows:"Drugie żółte kartki",red_cards:"Czerwone kartki",shots:"Strzały",accurate_shots:"Celne strzały (tagi Wyscout)",passes:"Podania",accurate_passes:"Celne podania",reb:"Zbiórki",oreb:"Zbiórki ofensywne",dreb:"Zbiórki defensywne",ast:"Asysty",stl:"Przechwyty",blk:"Bloki",tov:"Straty",pf:"Faule",fgm:"Trafione rzuty z gry",fga:"Próby rzutów z gry",fg3m:"Trafione trójki",fg3a:"Próby za trzy",ftm:"Trafione wolne",fta:"Próby wolnych",fg_pct:"Skuteczność z gry (%)",fg3_pct:"Skuteczność za trzy (%)",ft_pct:"Skuteczność wolnych (%)",hits:"Uderzenia ciałem",shots_blocked:"Zablokowane strzały",goals_pp:"Gole w przewadze",pim:"Minuty kar",takeaways:"Przejęcia krążka",giveaways:"Straty krążka",faceoff_win_pct:"Wygrane wznowienia (%)",dart_avg:"Średnia z 3 lotek"};
Object.assign(labels,{pass_accuracy_pct:"Celność podań (%)",shot_accuracy_pct:"Celność strzałów (%)"});
const sports={football:"Piłka nożna",nba:"NBA",nhl:"NHL",dart:"Dart"};
const fmt=v=>v==null?"—":Number(v).toLocaleString("pl-PL",{maximumFractionDigits:2});
const nrm=x=>String(x||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const css=el("style",`
.details20{padding:18px;border:1px solid #333;border-radius:12px;background:#111;margin:20px 0;color:#eee}
.details20 h2{margin:0 0 8px;font-size:20px}.details20 p{color:#aaa;line-height:1.55}.details20 label{display:block;color:#bbb}.details20 select,.details20 input{background:#181818;color:#eee;border:1px solid #444;border-radius:7px;padding:10px;width:100%;margin:4px 0 12px}.details20 .controls20{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px}.details20 details{border-bottom:1px solid #333;padding:10px 0}.details20 summary{cursor:pointer;line-height:1.6}.details20 table{width:100%;border-collapse:collapse;font-size:14px}.details20 td,.details20 th{text-align:right;padding:8px 4px;border-bottom:1px solid #262626}.details20 td:first-child,.details20 th:first-child{text-align:left;color:#bbb}.details20 a{color:#b7adff}.details20 .sc20{font-weight:bold;color:#eee}.details20 small{color:#aaa}.details20 button{background:#211c35;color:#ddd;border:1px solid #6d5aa9;border-radius:8px;padding:10px;margin-top:8px;cursor:pointer}
`);document.head.append(css);
function table(headers,vals){const t=el("table"),head=el("thead"),tr=el("tr");headers.forEach(x=>tr.append(el("th",x)));head.append(tr);t.append(head);const body=el("tbody");vals.forEach(row=>{const tr=el("tr");row.forEach(x=>tr.append(el("td",x)));body.append(tr);});t.append(body);return t;}
function link(url,txt){if(!/^https:\/\//.test(url||""))return el("span","");const a=el("a",txt);a.href=url;a.target="_blank";a.rel="noopener noreferrer";return a;}
function openMatch(r){
 const box=el("details"),sum=el("summary");
 sum.append(el("strong",r.home+"  "+r.score.replace(":"," : ")+"  "+r.away,"sc20"),el("small"," · "+r.date+" · "+r.league+(r.archive?" · archiwum 2017/18":"")));
 box.append(sum);
 box.addEventListener("toggle",()=>{
  if(!box.open||box.children.length>1)return;
  if(r.half_time)box.append(el("p","Do przerwy: "+r.half_time));
  const info=[r.venue?"Stadion: "+r.venue:null,r.city?"Miasto: "+r.city:null,r.attendance?"Frekwencja: "+fmt(r.attendance):null,r.round?"Kolejka: "+r.round:null].filter(Boolean);
  if(info.length)box.append(el("p",info.join(" · ")));
  if(r.goal_minutes?.length&&!r.goal_events?.length)box.append(el("p","Minuty bramek (obie drużyny): "+r.goal_minutes.join(", ")));
  if(r.supplement_source){const p=el("p");p.append(link(r.supplement_source,"Źródło dodatkowych danych · "+(r.supplement_license||"")));box.append(p);}
  if(r.goal_events?.length){box.append(el("p","Bramki"+(r.goals_complete?"":" · niepełna lista")));for(const g of r.goal_events)box.append(el("p",(g.minute?g.minute+"′ · ":"")+g.score+" · "+(g.scorer||"Strzelec nieznany")+(g.penalty?" · karny":"")+(g.own_goal?" · samobój":"")));}
  if(r.referee)box.append(el("p","Sędzia: "+r.referee));
  if(r.scorer_list?.length&&!r.goal_events?.length){for(let i=0;i<2;i++)if(r.scorer_list[i].length)box.append(el("p",(i===0?r.home:r.away)+": "+r.scorer_list[i].map(g=>g.minute+"′ "+g.name).join(" · ")))}
  if(r.lineups?.length){box.append(el("p","Wyjściowe składy"));for(let i=0;i<2;i++)box.append(el("p",(i===0?r.home:r.away)+": "+r.lineups[i].join(", ")))}
  const keys=Object.keys(labels).filter(k=>r.stats_home[k]!=null||r.stats_away[k]!=null);
  if(keys.length)box.append(table(["Statystyka","Gospodarze","Goście"],keys.map(k=>[labels[k],fmt(r.stats_home[k]),fmt(r.stats_away[k])])))
  else box.append(el("p","Brak szczegółowych danych. Dostępny tylko potwierdzony wynik."));
  const sources=el("p");sources.append(link(r.source,"Źródło wyniku"));if(r.detail_source&&r.detail_source!==r.source){sources.append(document.createTextNode(" · "),link(r.detail_source,"Źródło statystyk"+(r.detail_license?" · "+r.detail_license:"")));}box.append(sources);
 });
 return box;
}
function center(data){
 const panel=el("section",undefined,"details20");
 panel.append(el("h2","Szczegółowe statystyki zakończonych meczów"),el("p","Wybierz dyscyplinę i wyszukaj drużynę. Kliknij mecz, aby rozwinąć statystyki. Aktualizacja: "+data.checked_at+"."));
 const controls=el("div",undefined,"controls20"),sport=el("select"),search=el("input"),mode=el("select"),out=el("div"),more=el("button","Pokaż więcej");
 for(const [k,v] of Object.entries(sports)){const o=el("option",v);o.value=k;sport.append(o);}
 for(const [k,v] of [["all","Wszystkie wyniki"],["rich","Tylko mecze ze statystykami"],["archive","Piłka – archiwum 2017/18"]]){const o=el("option",v);o.value=k;mode.append(o);}
 const requestedSport=new URLSearchParams(location.search).get("sport");
 if([...sport.options].some(o=>o.value===requestedSport))sport.value=requestedSport;
 search.placeholder="Np. Real Madrid";search.type="search";
 for(const [name,input] of [["Dyscyplina",sport],["Drużyna / liga",search],["Zakres",mode]]){const l=el("label",name);l.append(input);controls.append(l);}
 panel.append(controls,out,more);
 const target=$("detail");if(target)target.after(panel);else document.querySelector("main").append(panel);
 let limit=20;
 function draw(){const q=nrm(search.value);let matches=(data.matches[sport.value]||[]).filter(r=>nrm(r.home+" "+r.away+" "+r.league).includes(q));
 if(mode.value==="archive")matches=matches.filter(r=>r.archive);
 else if(mode.value==="rich")matches=matches.filter(r=>!r.archive&&(Object.keys(r.stats_home).length||Object.keys(r.stats_away).length));
 else matches=matches.filter(r=>!r.archive);
 out.replaceChildren(el("p",matches.length.toLocaleString("pl-PL")+" spotkań"));
 for(const r of matches.slice(0,limit))out.append(openMatch(r));more.hidden=matches.length<=limit;}
 function reset(){limit=20;draw();}
 mode.onchange=()=>{if(mode.value==="archive")sport.value="football";reset();};sport.onchange=()=>{if(mode.value==="archive")mode.value="all";reset();};search.oninput=reset;more.onclick=()=>{limit+=20;draw();};draw();
 if(data.warnings?.length){const w=el("details");w.append(el("summary","Ostrzeżenia źródeł ("+data.warnings.length+")"));for(const msg of data.warnings)w.append(el("p",msg));panel.append(w);}
}
function profiles(data){
 const host=$("profile");if(!host)return;
 const panel=el("section",undefined,"details20");host.after(panel);
 function draw(){
  panel.replaceChildren();
  if(typeof rows==="undefined"||!$("type")||!$("entity")||$("entity").value===""){panel.hidden=true;return;}
  const type=$("type").value,r=rows[Number($("entity").value)];
  if(!r||(!sports[type]&&type!=="nba_players")){panel.hidden=true;return;}panel.hidden=false;
  if(type==="nba_players"){
   panel.append(el("h2","Rozszerzone statystyki zawodnika"),el("p",r.window+" · "+r.games+" występów"));
   const keys=["oreb","dreb","pf","fgm","fga","fg3a","ftm","fta","fg_pct","fg3_pct","ft_pct"];
   panel.append(table(["Statystyka","Średnia / skuteczność","Próba"],keys.map(k=>[labels[k],fmt(r[k]),fmt(r[k+"_n"])])));return;
  }
  const name=r.club, id=r.id, venue=$("venue")?.value||"all", sample=$("sample")?.value||"10";
  let all=(data.matches[type]||[]).filter(x=>!x.archive&&x.league===r.league);
  let selected=[];
  for(const x of all){
    let home=id!=null?x.home_id===id:nrm(x.home)===nrm(name);
    let away=id!=null?x.away_id===id:nrm(x.away)===nrm(name);
    if(!home&&!away)continue;
    if(type!=="dart"&&((venue==="home"&&!home)||(venue==="away"&&!away)))continue;
    selected.push({stats:home?x.stats_home:x.stats_away,match:x});
  }
  if(sample!=="all"&&Number(sample)>0)selected=selected.slice(0,Number(sample));
  panel.append(el("h2","Dodatkowe statystyki meczowe"),el("p","Wybrana próba: "+selected.length+" spotkań. Każda statystyka pokazuje własną liczbę dostępnych pomiarów; brak nie jest zerem. Skuteczność drużyn to średnia meczowa."));
  const vals=[];
  for(const [k,label] of Object.entries(labels)){
   const v=selected.map(x=>x.stats[k]).filter(x=>x!=null&&Number.isFinite(x));
   if(v.length)vals.push([label,fmt(v.reduce((a,b)=>a+b,0)/v.length),v.length+" / "+selected.length]);
  }
  if(vals.length)panel.append(table(["Statystyka","Średnia","Próba"],vals));
  else panel.append(el("p","Brak szczegółowych pomiarów dla tego zakresu."));
  const recent=el("details");recent.append(el("summary","Statystyki poszczególnych spotkań"));
  for(const x of selected.slice(0,20))recent.append(openMatch(x.match));panel.append(recent);
 }
 for(const id of ["type","entity","sample","venue"]){$(id)?.addEventListener("change",()=>setTimeout(draw,0));}
 new MutationObserver(draw).observe(host,{childList:true});
 draw();
}
fetch(document.body.dataset.profileSport?"./sport_data/"+document.body.dataset.profileSport+"/match_details.json":"./match_details.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error();return r.json();}).then(data=>{if($("profile"))profiles(data);else if($("detail"))center(data);}).catch(()=>{const panel=el("p","Nie udało się odczytać szczegółowych statystyk. Spróbuj po aktualizacji.","details20");($("profile")||$("detail"))?.after(panel);});
})();
