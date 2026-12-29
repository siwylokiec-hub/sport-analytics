/* SPORT ANALYTICS 1.6 — PROFILE TOOLS */

(() => {

    "use strict";

    const host = document.getElementById("profile");

    if (!host) return;


    const typeNames = {

        football: "Piłka nożna",

        nba: "NBA — drużyny",

        nhl: "NHL — drużyny",

        dart: "Dart — turnieje",

        nba_players: "NBA — zawodnicy",

        nhl_skaters: "NHL — zawodnicy",

        nhl_goalies: "NHL — bramkarze",

        dart_manual: "Dart — wpisy ręczne"

    };


    const storageKey = "sport-analytics-favorites-v1";

    let favorites = [];

    let compare = [null, null];

    let storageOK = true;


    try {

        const saved = JSON.parse(

            localStorage.getItem(storageKey) || "[]"

        );

        favorites = Array.isArray(saved)

            ? saved.filter(

                x => x

                && typeof x.key === "string"

                && typeNames[x.type]

            ).slice(0, 100)

            : [];

    } catch {

        storageOK = false;

    }


    const style = document.createElement("style");

    style.textContent = `

        .profile-tools {
            border: 1px solid #303030;
            border-radius: 12px;
            padding: 14px;
            margin: 12px 0 20px;
            background: #101010;
        }

        .tools-actions,
        .favorite-list {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            align-items: center;
            margin: 10px 0;
        }

        .tools-actions button,
        .favorite-list button {
            cursor: pointer;
            min-height: 44px;
        }

        .tools-actions button[aria-pressed=true] {
            color: #b7adff;
            border-color: #8b7cff;
            background: #261f40;
        }

        .favorite-item {
            display: flex;
            align-items: stretch;
            gap: 4px;
            max-width: 100%;
        }

        .favorite-item button:first-child {
            text-align: left;
            overflow-wrap: anywhere;
        }

        .favorite-item button:last-child {
            padding: 10px;
        }

        .compare-slots {
            display: grid;
            grid-template-columns:
                repeat(2, minmax(0, 1fr));
            gap: 10px;
            margin: 10px 0;
        }

        .compare-slot {
            background: #191919;
            border: 1px solid #303030;
            border-radius: 9px;
            padding: 12px;
            min-width: 0;
            overflow-wrap: anywhere;
        }

        .compare-slot button {
            display: block;
            margin-top: 8px;
            cursor: pointer;
        }

        .tools-table {
            width: 100%;
            min-width: 0;
            table-layout: fixed;
            border-collapse: collapse;
        }

        .tools-table th,
        .tools-table td {
            white-space: normal;
            overflow-wrap: anywhere;
            padding: 10px;
            border-bottom: 1px solid #303030;
        }

        .tools-table th:first-child {
            width: 44%;
        }

        .tools-table th:not(:first-child),
        .tools-table td:not(:first-child) {
            text-align: center;
            font-variant-numeric: tabular-nums;
        }

        .tools-note {
            font-size: 12px;
            color: #a3a3a3;
        }

        .tools-fresh {
            font-size: 12px;
            color: #4ade80;
        }

        .tools-stale {
            color: #facc15;
        }

        @media(max-width:600px) {

            .profile-tools {
                padding: 10px;
            }

            .tools-table td,
            .tools-table th {
                padding: 8px 4px;
                font-size: 12px;
            }

        }

    `;

    document.head.append(style);


    function node(tag, value, cls) {

        const e = document.createElement(tag);

        if (value != null) {
            e.textContent = String(value);
        }

        if (cls) {
            e.className = cls;
        }

        return e;

    }


    function button(text, fn) {

        const b = node("button", text);

        b.type = "button";

        b.onclick = fn;

        return b;

    }


    function records(type) {

        if (type === "football") {

            return db.football || [];

        }

        if (["nba", "nhl", "dart"].includes(type)) {

            return db.teams?.[type] || [];

        }

        if (type === "dart_manual") {

            return db.dart_manual || [];

        }

        return db.players?.[

            type === "nba_players" ? "nba" : type

        ] || [];

    }


    function ref(type, r) {

        if (!r) return null;

        const key = JSON.stringify([

            type,

            r.id || r.player_id || r.club || r.player || "",

            r.league || r.team || "",

            r.window || "",

            r.season || ""

        ]);

        return {

            key,

            type,

            name: r.club || r.player || "—",

            group: r.league || r.team || "",

            window: r.window || ""

        };

    }


    function resolve(f) {

        if (!f) return null;

        return records(f.type).find(

            r => ref(f.type, r).key === f.key

        ) || null;

    }


    function current() {

        const type = document.getElementById("type").value;

        const r = rows[

            Number(document.getElementById("entity").value)

        ];

        return r ? {

            r,

            f: ref(type, r)

        } : null;

    }


    function save() {

        try {

            localStorage.setItem(

                storageKey,

                JSON.stringify(favorites)

            );

        } catch {

            storageOK = false;

        }

    }


    function openFavorite(f) {

        const record = resolve(f);

        if (!record) {

            alert(

                "Ten profil nie występuje w aktualnej migawce danych."

            );

            return;

        }


        document.getElementById("type").value = f.type;

        document.getElementById("search").value = "";

        setLeagues();

        document.getElementById("league").value = "";

        filter();


        const i = rows.findIndex(

            r => ref(f.type, r).key === f.key

        );


        if (i !== -1) {

            document.getElementById("entity").value = String(i);

            render();

        }

    }


    function isTeam(type) {

        return ["football", "nba", "nhl", "dart"].includes(type);

    }


    function dataFor(type, r) {

        if (type === "dart_manual") {

            return {

                avg_3_darts:
                    r.stats?.avg_3_darts?.value,

                checkout_pct:
                    r.stats?.checkout_pct?.value,

                max_180s:
                    r.stats?.max_180s?.value,

                games: r.matches

            };

        }


        if (!isTeam(type)) return r;


        const venue = type === "dart"

            ? "all"

            : document.getElementById("venue").value;


        const sample = document.getElementById("sample").value;


        return r.stats?.[venue]?.[sample] || {};

    }


    function fields(type) {

        if (type === "dart_manual") {

            return [

                ["Mecze ręczne", "games"],

                ["Śr. 3 lotek", "avg_3_darts"],

                ["Śr. checkoutów", "checkout_pct", "%"],

                ["Śr. 180", "max_180s"]

            ];

        }


        if (!isTeam(type)) {

            return playerFields[type] || [];

        }


        const f = [...common];


        if (type === "football") {

            f.push(...football);

        }


        if (type === "nba") {

            for (const n of [219.5, 229.5, 239.5]) {

                f.push([

                    "Suma > " + n,

                    "over_" + n,

                    "%"

                ]);

            }

        }


        if (type === "nhl") {

            f.push(

                ["Suma > 4,5", "over_45", "%"],

                ["Suma > 5,5", "over_55", "%"],

                ["Suma > 6,5", "over_65", "%"]

            );

        }


        if (type === "dart") {

            f.push(

                ["Śr. 3 lotek", "dart_avg"],

                ["Próbka średniej", "dart_avg_n"]

            );

        }


        return f;

    }


    function display(v, unit) {

        return v == null

            ? "—"

            : String(v) + (unit || "");

    }


    function compatible(a, b) {

        if (a.type !== b.type) return false;

        if (isTeam(a.type) && a.group !== b.group) return false;

        if (a.type === "dart_manual") return false;

        if (!isTeam(a.type) && a.window !== b.window) return false;

        return true;

    }


    function csvCell(value) {

        let v = value == null ? "" : String(value);

        if (

            typeof value !== "number"

            && /^[\s]*[=+@-]/.test(v)

        ) {

            v = "'" + v;

        }

        return '"' + v.replace(/"/g, '""') + '"';

    }


    function exportProfile() {

        const item = current();

        if (!item) return;

        const {r, f} = item;

        const data = dataFor(f.type, r);

        const info = [

            ["Profil", f.name],

            ["Dyscyplina", typeNames[f.type]],

            ["Liga / drużyna", f.group],

            ["Migawka", db.date || ""],

            [

                "Zakres",

                isTeam(f.type)

                    ? document.getElementById("sample").value

                        + " / "

                        + (

                            f.type === "dart"

                                ? "all"

                                : document.getElementById("venue").value

                        )

                    : f.window

            ],

            ["Statystyka", "Wartość"]

        ];


        for (const [label, key, unit] of fields(f.type)) {

            info.push([

                label,

                data[key] == null

                    ? ""

                    : unit

                        ? display(data[key], unit)

                        : data[key]

            ]);

        }


        const csv = "\ufeff"

            + info.map(

                line => line.map(csvCell).join(";")

            ).join("\r\n");


        const url = URL.createObjectURL(

            new Blob(

                [csv],

                {type: "text/csv;charset=utf-8"}

            )

        );


        const a = document.createElement("a");

        a.href = url;

        a.download = "sport-analytics-profil.csv";

        a.click();


        setTimeout(

            () => URL.revokeObjectURL(url),

            1000

        );

    }


    const panel = node("section", null, "profile-tools");

    panel.append(node("h2", "Moje profile"));

    const freshness = node("p", null, "tools-note");

    const actions = node("div", null, "tools-actions");

    const list = node("div", null, "favorite-list");

    const note = node("p", null, "tools-note");

    const pair = node("div", null, "compare-slots");

    const output = node("div");


    panel.append(

        freshness,

        actions,

        list,

        note,

        node("h3", "Porównanie A / B"),

        pair,

        output

    );


    host.before(panel);


    function showComparison() {

        pair.replaceChildren();

        output.replaceChildren();


        for (let i = 0; i < 2; i++) {

            const f = compare[i];

            const slot = node(

                "div",

                null,

                "compare-slot"

            );


            slot.append(

                node("strong", i === 0 ? "A" : "B")

            );


            slot.append(

                node(

                    "p",

                    f

                        ? f.name + " · " + (

                            f.group || typeNames[f.type]

                        )

                        : "Wybierz profil"

                )

            );


            if (f) {

                slot.append(

                    button("Usuń", () => {

                        compare[i] = null;

                        showComparison();

                    })

                );

            }

            pair.append(slot);

        }


        if (!compare[0] || !compare[1]) return;


        const [a, b] = compare;


        if (!compatible(a, b)) {

            output.append(

                node(

                    "p",

                    "Wybierz dwa profile tej samej dyscypliny, "

                    + "ligi lub turnieju i zgodnego okna statystyk. "

                    + "Ręczne wpisy darta nie są porównywane."

                )

            );

            return;

        }


        const ra = resolve(a);

        const rb = resolve(b);


        if (!ra || !rb) {

            output.append(

                node(

                    "p",

                    "Brak jednego profilu w aktualnej migawce."

                )

            );

            return;

        }


        const sa = dataFor(a.type, ra);

        const sb = dataFor(b.type, rb);


        const table = node(

            "table",

            null,

            "tools-table"

        );


        const header = node("tr");


        for (const text of [

            "Statystyka",

            a.name,

            b.name

        ]) {

            header.append(node("th", text));

        }

        table.append(header);


        for (const [name, key, unit] of fields(a.type)) {

            const tr = node("tr");

            tr.append(

                node("td", name),

                node("td", display(sa[key], unit)),

                node("td", display(sb[key], unit))

            );

            table.append(tr);

        }


        output.append(table);

    }


    function refresh() {

        actions.replaceChildren();

        list.replaceChildren();


        const item = current();


        const isFavorite = item && favorites.some(

            f => f.key === item.f.key

        );


        const toggle = button(

            isFavorite

                ? "★ Usuń z ulubionych"

                : "☆ Dodaj do ulubionych",

            () => {

                if (!item) return;


                if (isFavorite) {

                    favorites = favorites.filter(

                        f => f.key !== item.f.key

                    );

                } else if (favorites.length < 100) {

                    favorites.push(item.f);

                } else {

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

            String(Boolean(isFavorite))

        );


        actions.append(toggle);


        ["A", "B"].forEach((label, i) => {

            const b = button(

                "Porównaj jako " + label,

                () => {

                    if (item) compare[i] = item.f;

                    showComparison();

                }

            );

            b.disabled = !item;

            actions.append(b);

        });


        const csv = button(

            "Eksport CSV",

            exportProfile

        );

        csv.disabled = !item;

        actions.append(csv);


        for (const f of favorites) {

            const wrapper = node(

                "div",

                null,

                "favorite-item"

            );


            wrapper.append(

                button(

                    "★ " + f.name

                    + (f.group ? " · " + f.group : ""),

                    () => openFavorite(f)

                ),

                button("×", () => {

                    favorites = favorites.filter(

                        x => x.key !== f.key

                    );

                    save();

                    refresh();

                })

            );


            wrapper.lastChild.setAttribute(

                "aria-label",

                "Usuń " + f.name + " z ulubionych"

            );


            list.append(wrapper);

        }


        note.textContent = !storageOK

            ? "Zapis w przeglądarce jest niedostępny. "

                + "Ulubione działają tylko do przeładowania strony."

            : favorites.length

                ? "Ulubione zapisane w tej przeglądarce."

                : "Dodaj ulubione zespoły lub zawodników. "

                    + "Zapis jest lokalny, bez konta.";


        const local = new Intl.DateTimeFormat(

            "sv-SE",

            {

                timeZone: "Europe/Warsaw",

                year: "numeric",

                month: "2-digit",

                day: "2-digit"

            }

        ).format(new Date());


        freshness.textContent = db.date

            ? "Data migawki: " + db.date

                + (db.date === local

                    ? ""

                    : " — starsza od dzisiejszej daty")

            : "Oczekiwanie na dane.";


        freshness.className =

            "tools-fresh"

            + (db.date !== local ? " tools-stale" : "");


        showComparison();

    }


    new MutationObserver(refresh).observe(host, {

        childList: true,

        subtree: true

    });


    refresh();

})();
