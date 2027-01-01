/* SPORT ANALYTICS 1.8 — PROFILE TOOLS */

(() => {

"use strict";

const $ = id => document.getElementById(id);

const host = $("profile");

if(!host || $("profile-favorites-v18")) return;


const typeNames = {

    football:"Piłka nożna",

    nba:"NBA — drużyny",

    nhl:"NHL — drużyny",

    dart:"Dart — turnieje",

    nba_players:"NBA — zawodnicy",

    nhl_skaters:"NHL — zawodnicy",

    nhl_goalies:"NHL — bramkarze",

    dart_manual:"Dart — wpisy ręczne"
};


const allowedTypes = new Set([...$("type").options].map(o=>o.value));
const storageKey = "sport-analytics-favorites-v1";

let favorites = [];

let compare = [null,null];

let storageOK = true;


try{

    const saved = JSON.parse(

        localStorage.getItem(storageKey) || "[]"
    );


    favorites = Array.isArray(saved)

        ? saved.filter(x =>

            x

            && typeof x.key === "string"

            && typeNames[x.type]

        ).slice(0,100)

        : [];

}catch{

    storageOK = false;
}


const style = document.createElement("style");


style.textContent = `

.profile-tools{
    border:1px solid #303030;
    border-radius:14px;
    background:#141414;
    padding:16px;
    margin:14px 0;
}

.profile-tools h2{
    margin:0 0 10px;
}

.profile-tools h3{
    margin:0 0 8px;
}

.tools-actions,.favorite-list{
    display:flex;
    flex-wrap:wrap;
    gap:8px;
    align-items:center;
    margin:10px 0;
}

.favorite-list{
    max-height:210px;
    overflow:auto;
}

.tools-actions button,
.favorite-list button,
.compare-slot button{
    min-height:40px;
    cursor:pointer;
}

.tools-actions button[aria-pressed=true]{
    color:#facc15;
    border-color:#a88b24;
    background:#292319;
}

.favorite-item{
    display:flex;
    align-items:stretch;
    gap:4px;
    max-width:100%;
}

.favorite-item button:first-child{
    text-align:left;
    overflow-wrap:anywhere;
    color:#facc15;
}

.favorite-item button:last-child{
    padding:8px 12px;
}

.compare-slots{
    display:grid;
    grid-template-columns:repeat(2,minmax(0,1fr));
    gap:10px;
    margin:12px 0;
}

.compare-slot{
    background:#191919;
    border:1px solid #303030;
    border-radius:12px;
    padding:14px;
    min-width:0;
    overflow-wrap:anywhere;
}

.compare-slot select{
    display:block;
    width:100%;
    margin:8px 0;
    font:inherit;
    color:#fff;
    background:#1f1f1f;
    border:1px solid #404040;
    border-radius:8px;
    padding:10px;
    min-width:0;
}

.compare-slot strong{
    display:block;
    font-size:19px;
    color:#f5f5f5;
}

.compare-slot button{
    margin-top:7px;
}

.compare-slot small{
    display:block;
    color:#b0b0b8;
}

.tools-head{
    display:flex;
    align-items:center;
    justify-content:space-between;
    gap:10px;
    flex-wrap:wrap;
}

.compare-grid{
    display:grid;
    gap:5px;
    margin:12px 0;
}

.compare-row{
    display:grid;
    grid-template-columns:
        minmax(0,1fr)
        minmax(0,1.3fr)
        minmax(0,1fr);
    align-items:center;
    gap:8px;
    border-bottom:1px solid #303030;
    padding:10px 5px;
}

.compare-row span{
    text-align:center;
    overflow-wrap:anywhere;
    font-size:13px;
    color:#b0b0b8;
}

.compare-row strong{
    text-align:center;
    font-size:20px;
    font-variant-numeric:tabular-nums;
    overflow-wrap:anywhere;
}

.compare-row.compare-heading{
    font-weight:700;
    color:#e4e0ff;
}

.compare-heading strong{
    font-size:15px;
}

.compare-win{
    color:#57df9b!important;
}

.compare-loss{
    color:#ff8585!important;
}

.compare-neutral{
    color:#aaa!important;
}

.tools-note{
    font-size:13px;
    color:#b0b0b8;
}

.tools-fresh{
    font-size:13px;
    color:#57df9b;
}

.tools-stale{
    color:#facc15;
}

.profile-tools details{
    margin:14px 0;
    padding:10px;
    border:1px solid #303030;
    border-radius:10px;
}

.profile-tools summary{
    cursor:pointer;
    font-weight:650;
}

@media(max-width:600px){

    .profile-tools{
        padding:12px;
    }

    .compare-slot{
        padding:9px;
    }

    .compare-slot strong{
        font-size:15px;
    }

    .compare-row strong{
        font-size:16px;
    }

    .compare-row span{
        font-size:12px;
    }
}

`;


document.head.append(style);


function node(tag,value,cls){

    const e = document.createElement(tag);

    if(value != null){

        e.textContent = String(value);
    }

    if(cls){

        e.className = cls;
    }

    return e;
}


function button(text,fn){

    const b = node("button",text);

    b.type = "button";

    b.onclick = fn;

    return b;
}


function records(type){

    if(type === "football"){

        return db.football || [];
    }

    if(["nba","nhl","dart"].includes(type)){

        return db.teams?.[type] || [];
    }

    if(type === "dart_manual"){

        return db.dart_manual || [];
    }

    return db.players?.[

        type === "nba_players" ? "nba" : type

    ] || [];
}


function ref(type,r){

    if(!r) return null;


    return {

        key:JSON.stringify([

            type,

            r.id || r.player_id || r.club || r.player || "",

            r.league || r.team || "",

            r.window || "",

            r.season || ""
        ]),

        type,

        name:r.club || r.player || "—",

        group:r.league || r.team || "",

        window:r.window || ""
    };
}


function resolve(f){

    return f

        ? records(f.type).find(

            r => ref(f.type,r).key === f.key

        ) || null

        : null;
}


function current(){

    const type = $("type").value;

    const v = $("entity").value;

    const r = v === "" ? null : rows[Number(v)];


    return r

        ? {

            r,

            f:ref(type,r)
        }

        : null;
}


function save(){

    try{

        localStorage.setItem(

            storageKey,

            JSON.stringify(favorites)
        );

    }catch{

        storageOK = false;
    }
}


function openFavorite(f){
    if(!allowedTypes.has(f.type)) return;

    if(!resolve(f)){

        alert(

            "Ten profil nie występuje w aktualnej migawce danych."
        );

        return;
    }


    $("type").value = f.type;

    $("search").value = "";


    setLeagues();


    $("league").value = "";


    filter();


    const i = rows.findIndex(

        r => ref(f.type,r).key === f.key
    );


    if(i !== -1){

        $("entity").value = String(i);

        render();

        host.scrollIntoView({

            block:"start",

            behavior:"smooth"
        });
    }
}


const isTeam = type =>

    ["football","nba","nhl","dart"].includes(type);


function dataFor(type,r){

    if(type === "dart_manual"){

        return {

            avg_3_darts:r.stats?.avg_3_darts?.value,

            checkout_pct:r.stats?.checkout_pct?.value,

            max_180s:r.stats?.max_180s?.value,

            games:r.matches
        };
    }


    if(!isTeam(type)) return r;


    return r.stats?.[

        type === "dart" ? "all" : $("venue").value

    ]?.[

        $("sample").value

    ] || {};
}


function fields(type){

    if(type === "dart_manual"){

        return [

            ["Mecze ręczne","games"],

            ["Śr. 3 lotek","avg_3_darts"],

            ["Śr. checkoutów","checkout_pct","%"],

            ["Śr. 180","max_180s"]
        ];
    }


    if(!isTeam(type)){

        return playerFields[type] || [];
    }


    const f = [...common];


    if(type === "football"){

        f.push(...football);
    }


    if(type === "nba"){

        for(const n of [219.5,229.5,239.5]){

            f.push([

                "Suma > "+n,

                "over_"+n,

                "%"
            ]);
        }
    }


    if(type === "nhl"){

        f.push(

            ["Suma > 4,5","over_45","%"],

            ["Suma > 5,5","over_55","%"],

            ["Suma > 6,5","over_65","%"]
        );
    }


    if(type === "dart"){

        f.push(

            ["Śr. 3 lotek","dart_avg"],

            ["Próbka średniej","dart_avg_n"]
        );
    }


    return f;
}


function display(v,unit=""){

    return v == null

        ? "—"

        : (

            typeof v === "number"

                ? v.toLocaleString("pl-PL",{

                    maximumFractionDigits:2
                })

                : String(v)

        )+unit;
}


function compatible(a,b){

    if(

        a.type !== b.type

        || a.type === "dart_manual"

        || a.key === b.key

    ){

        return false;
    }


    if(isTeam(a.type) && a.group !== b.group){

        return false;
    }


    if(!isTeam(a.type) && a.window !== b.window){

        return false;
    }


    return true;
}


function csvCell(value){

    let v = value == null ? "" : String(value);


    if(

        typeof value !== "number"

        && /^[\s]*[=+@-]/.test(v)
    ){

        v = "'"+v;
    }


    return '"'+v.replace(/"/g,'""')+'"';
}


function exportProfile(){

    const item = current();


    if(!item) return;


    const {r,f} = item;

    const data = dataFor(f.type,r);


    const info = [

        ["Profil",f.name],

        ["Dyscyplina",typeNames[f.type]],

        ["Liga / drużyna",f.group],

        ["Migawka",db.date || ""],

        [

            "Zakres",

            isTeam(f.type)

                ? $("sample").value+" / "+(

                    f.type === "dart"

                        ? "all"

                        : $("venue").value
                )

                : f.window
        ],

        ["Statystyka","Wartość"]
    ];


    for(const [label,key,unit] of fields(f.type)){

        info.push([

            label,

            data[key] == null

                ? ""

                : unit

                    ? String(data[key])+unit

                    : data[key]
        ]);
    }


    const csv = "\ufeff"+info.map(

        line => line.map(csvCell).join(";")

    ).join("\r\n");


    const url = URL.createObjectURL(

        new Blob([csv],{

            type:"text/csv;charset=utf-8"
        })
    );


    const a = node("a");

    a.href = url;

    a.download = "sport-analytics-profil.csv";


    document.body.append(a);

    a.click();

    a.remove();


    setTimeout(

        () => URL.revokeObjectURL(url),

        1000
    );
}


/* ULUBIENI */

const favoritePanel = node(

    "section",

    null,

    "profile-tools"
);


favoritePanel.id = "profile-favorites-v18";


const list = node("div",null,"favorite-list");


const note = node("p",null,"tools-note");


favoritePanel.append(

    node("h2","★ Moje ulubione"),

    list,

    note
);


const profilePanel = host.closest("section.panel");


if(profilePanel){

    profilePanel.after(favoritePanel);

}else{

    host.before(favoritePanel);
}


/* PRZYCISKI PROFILU */

const actionPanel = node(

    "section",

    null,

    "profile-tools"
);


const actions = node("div",null,"tools-actions");


const freshness = node("p",null,"tools-note");


actionPanel.append(actions,freshness);


host.before(actionPanel);


/* PORÓWNYWARKA */

const comparePanel = node(

    "section",

    null,

    "profile-tools"
);


comparePanel.id = "compare-v18";


const heading = node("div",null,"tools-head");


heading.append(

    node("h2","Porównanie drużyn i zawodników"),

    button("Wyczyść",() => {

        compare = [null,null];

        showComparison();
    })
);


const pair = node("div",null,"compare-slots");


const output = node("div");


comparePanel.append(

    heading,

    node(

        "p",

        "Wybierz dwa profile albo użyj przycisków A i B przy bieżącym profilu.",

        "tools-note"
    ),

    pair,

    output
);


if(profilePanel){

    profilePanel.after(comparePanel);

}else{

    host.after(comparePanel);
}


function choices(i){

    const type = $("type").value;

    const group = $("league").value;


    const list = records(type)

        .map(r => ref(type,r))

        .filter(f => !group || f.group === group);


    const map = new Map(

        list.map(f => [f.key,f])
    );


    if(compare[i] && !map.has(compare[i].key)){

        map.set(compare[i].key,compare[i]);
    }


    return [...map.values()].sort((a,b) =>

        a.name.localeCompare(b.name,"pl")

        || a.group.localeCompare(b.group,"pl")
    );
}


let h2hRequest;
function showH2H(where,a,b,ra,rb){
    if(!isTeam(a.type) || !ra.id || !rb.id) return;
    const section = node("section",null,"h2h-section");
    section.style.cssText="margin-top:24px;padding-top:16px;border-top:1px solid #333";
    section.append(node("h3","Mecze bezpośrednie"));
    const status = node("p","Pobieranie historii…","tools-note");
    section.append(status);
    where.append(section);
    if(!h2hRequest) h2hRequest=fetch(document.body.dataset.profileSport?"./sport_data/"+document.body.dataset.profileSport+"/h2h.json":"./h2h.json",{cache:"no-cache"}).then(r=>{
        if(!r.ok) throw Error("Brak archiwum");
        return r.json();
    }).catch(e=>{h2hRequest=null;throw e;});
    h2hRequest.then(data=>{
        if(!section.isConnected) return;
        const matches=(data.matches[a.type]||[]).filter(r=>
            (a.type==="football" || r[1]===a.group) &&
            ((r[2]===ra.id && r[3]===rb.id)||(r[2]===rb.id && r[3]===ra.id)));
        if(!matches.length){status.textContent="Brak potwierdzonych spotkań w dostępnym archiwum.";return;}
        const filter=node("select");
        filter.setAttribute("aria-label","Liczba meczów bezpośrednich");
        for(const [v,t] of [["5","Ostatnie 5"],["10","Ostatnie 10"],["20","Ostatnie 20"],["all","Cała historia"]]){
            const opt=node("option",t);opt.value=v;filter.append(opt);
        }
        filter.value="10";
        const results=node("div");
        section.append(filter,results);
        const render=()=>{
            results.replaceChildren();
            const sample=filter.value==="all"?matches:matches.slice(0,Number(filter.value));
            let wins=0,draws=0,losses=0;
            for(const r of sample){
                const x=r[2]===ra.id?r[6]:r[7],y=r[2]===ra.id?r[7]:r[6];
                if(x>y)wins++;else if(x===y)draws++;else losses++;
            }
            status.textContent=a.name+" — "+wins+" W · "+draws+" R · "+losses+" P ("+sample.length+" z "+matches.length+" meczów)";
            for(const r of sample){
                const x=r[2]===ra.id?r[6]:r[7],y=r[2]===ra.id?r[7]:r[6];
                const line=node("div");
                line.style.cssText="display:grid;grid-template-columns:1fr auto 1fr;gap:8px;align-items:center;padding:10px 0;border-bottom:1px solid #292929";
                const score=node("strong",r[6]+" : "+r[7]);
                score.style.color=x>y?"#58d98a":x<y?"#ff6868":"#aaa";
                line.append(node("span",r[4]),score,node("span",r[5]));
                const date=node("small",r[0]+" · "+r[1]+(r[9]?" · data z terminarza":""));
                date.style.cssText="grid-column:1/-1;color:#aaa";
                if(/^https:\/\//.test(r[8]||"")){
                    const link=node("a"," · źródło");link.href=r[8];link.target="_blank";link.rel="noopener noreferrer";date.append(link);
                }
                line.append(date);results.append(line);
            }
        };
        filter.onchange=render;render();
    }).catch(()=>{status.textContent="Nie udało się odczytać archiwum H2H.";});
}

function showComparison(){

    pair.replaceChildren();

    output.replaceChildren();


    for(let i=0;i<2;i++){

        const f = compare[i];

        const slot = node("div",null,"compare-slot");

        const select = node("select");


        slot.append(

            node("small",i === 0 ? "Profil A" : "Profil B"),

            node("strong",f ? f.name : "Wybierz profil")
        );


        select.setAttribute(

            "aria-label",

            i === 0

                ? "Wybierz profil A"

                : "Wybierz profil B"
        );


        const blank = node("option","Wybierz profil");

        blank.value = "";

        select.append(blank);


        const list = choices(i);


        for(const x of list){

            const o = node(

                "option",

                x.name

                +(x.group ? " · "+x.group : "")

                +(x.window ? " · "+x.window : "")
            );

            o.value = x.key;

            select.append(o);
        }


        select.value = f ? f.key : "";


        select.onchange = () => {

            compare[i] = list.find(

                x => x.key === select.value

            ) || null;


            showComparison();
        };


        slot.append(select);


        if(f){

            slot.append(

                node(

                    "small",

                    [f.group,f.window].filter(Boolean).join(" · ")

                    || typeNames[f.type]
                ),

                button("Usuń",() => {

                    compare[i] = null;

                    showComparison();
                })
            );
        }


        pair.append(slot);
    }


    if(!compare[0] || !compare[1]) return;


    const [a,b] = compare;


    if(!compatible(a,b)){

        output.append(

            node(

                "p",

                "Wybierz dwa różne profile tej samej dyscypliny. Drużyny muszą należeć do tej samej ligi lub turnieju, zawodnicy mieć zgodny zakres danych. Ręczne wpisy darta nie są porównywane."
            )
        );

        return;
    }


    const ra = resolve(a);

    const rb = resolve(b);


    if(!ra || !rb){

        output.append(

            node(

                "p",

                "Brak jednego profilu w aktualnej migawce."
            )
        );

        return;
    }


    const sa = dataFor(a.type,ra);

    const sb = dataFor(b.type,rb);


    const all = fields(a.type);


    const n = isTeam(a.type)

        ? common.length

        : 5;


    const scope = isTeam(a.type)

        ? $("sample").selectedOptions[0].textContent

            +" · "+(

                a.type === "dart"

                    ? "Wszystkie"

                    : $("venue").selectedOptions[0].textContent
            )

        : a.window || "Zakres źródłowy";


    output.append(

        node("p",scope,"tools-note")
    );


    function addRows(where,fs){

        const grid = node("div",null,"compare-grid");


        const head = node(

            "div",

            null,

            "compare-row compare-heading"
        );


        head.append(

            node("strong",a.name),

            node("span","Statystyka"),

            node("strong",b.name)
        );


        grid.append(head);


        for(const [name,key,unit] of fs){

            const row = node(

                "div",

                null,

                "compare-row"
            );


            const cls = key === "wins"

                ? "compare-win"

                : key === "losses"

                ? "compare-loss"

                : key === "draws"

                ? "compare-neutral"

                : "";


            row.append(

                node("strong",display(sa[key],unit),cls),

                node("span",name),

                node("strong",display(sb[key],unit),cls)
            );


            if(Number.isFinite(sa[key])&&Number.isFinite(sb[key])&&sa[key]>=0&&sb[key]>=0&&sa[key]+sb[key]>0){
                const track=node("div",null,"profile43-compare-track");
                const l=node("span",null,"profile43-compare-left"),rr=node("span",null,"profile43-compare-right");
                l.style.width=(100*sa[key]/(sa[key]+sb[key]))+"%";rr.style.width=(100*sb[key]/(sa[key]+sb[key]))+"%";
                track.setAttribute("aria-hidden","true");track.append(l,rr);row.append(track)
            }
            grid.append(row);
        }


        where.append(grid);
    }


    addRows(output,all.slice(0,n));


    if(all.length > n){

        const d = node("details");


        d.append(

            node("summary","Pokaż dodatkowe statystyki")
        );


        addRows(d,all.slice(n));


        output.append(d);
    }


    output.append(

        node(

            "p",

            "Wartości opisują wybrane dane historyczne. Brak danych oznacza „—”.",

            "tools-note"
        )
    );
    showH2H(output,a,b,ra,rb);
}


function refresh(){

    actions.replaceChildren();

    list.replaceChildren();


    const item = current();


    const fav = Boolean(

        item && favorites.some(

            f => f.key === item.f.key
        )
    );


    const toggle = button(

        fav

            ? "★ Usuń z ulubionych"

            : "☆ Dodaj do ulubionych",

        () => {

            if(!item) return;


            if(fav){

                favorites = favorites.filter(

                    f => f.key !== item.f.key
                );

            }else if(favorites.length < 100){

                favorites.push(item.f);

            }else{

                alert("Maksymalnie 100 zapisanych profili.");

                return;
            }


            save();

            refresh();
        }
    );


    toggle.disabled = !item;


    toggle.setAttribute(

        "aria-pressed",

        String(fav)
    );


    actions.append(toggle);


    for(const [i,l] of ["A","B"].entries()){

        const b = button(

            "Ustaw jako "+l,

            () => {

                if(item){

                    compare[i] = item.f;


                    showComparison();


                    comparePanel.scrollIntoView({

                        block:"start",

                        behavior:"smooth"
                    });
                }
            }
        );


        b.disabled = !item;


        actions.append(b);
    }


    const csv = button(

        "Eksport CSV",

        exportProfile
    );


    csv.disabled = !item;


    actions.append(csv);


    for(const f of favorites.filter(f => allowedTypes.has(f.type))){

        const wrapper = node(

            "div",

            null,

            "favorite-item"
        );


        const remove = button(

            "×",

            () => {

                favorites = favorites.filter(

                    x => x.key !== f.key
                );


                save();

                refresh();
            }
        );


        remove.setAttribute(

            "aria-label",

            "Usuń "+f.name+" z ulubionych"
        );


        wrapper.append(

            button(

                "★ "+f.name

                +(f.group ? " · "+f.group : ""),

                () => openFavorite(f)
            ),

            remove
        );


        list.append(wrapper);
    }


    note.textContent = !storageOK

        ? "Zapis w przeglądarce jest niedostępny. Ulubione działają do przeładowania strony."

        : favorites.some(f => allowedTypes.has(f.type))

        ? "Ulubione zapisane w tej przeglądarce."

        : "Dodaj ulubione drużyny lub zawodników przy ich profilu.";


    const local = new Intl.DateTimeFormat("sv-SE",{

        timeZone:"Europe/Warsaw",

        year:"numeric",

        month:"2-digit",

        day:"2-digit"

    }).format(new Date());


    freshness.textContent = db.date

        ? "Data migawki: "+db.date

            +(db.date === local

                ? ""

                : " — starsza od dzisiejszej daty"
            )

        : "Oczekiwanie na dane.";


    freshness.className =

        "tools-fresh"

        +(db.date !== local ? " tools-stale" : "");


    showComparison();
}


new MutationObserver(refresh).observe(host,{

    childList:true,

    subtree:true
});


refresh();


})();

