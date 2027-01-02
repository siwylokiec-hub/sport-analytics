"""Build the current Sport Analytics GitHub Pages site."""
import re
import base64
from sport_views import split as split_sport_views, coverage_block, read as read_view
from htft_data import build_htft
from htft_forecast import build_forecasts
import shutil
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parent

SPORTS = {
    "football": ("football.html", "football_archive.html", "⚽ Piłka nożna", ("football",)),
    "nba": ("nba.html", "nba_archive.html", "🏀 NBA", ("nba", "nba_players")),
    "nhl": ("nhl.html", "nhl_archive.html", "🏒 NHL", ("nhl", "nhl_skaters", "nhl_goalies")),
    "dart": ("dart.html", "dart_archive.html", "🎯 Dart", ("dart", "dart_manual")),
    "tennis": ("tennis.html", "tennis_archive.html", "🎾 Tenis", ()),
}
SPORT_PAGES = {page: sport for sport, (main, archive, _, _) in SPORTS.items()
               for page in (main, archive)}
PROFILE_PAGES = {main for sport, (main, _, _, _) in SPORTS.items() if sport != "tennis"}

PAGES = [
    ("matches_home.html", "index.html", "Mecze"),
    ("analyses_home.html", "analysis.html", "Analizy"),
    ("sports_coverage.html", "sports_coverage.html", "🏀🏒 Baza NBA / NHL"),
    ("triangles.html", "triangles.html", "🔺 Trójkąty"),
    ("trends.html", "trends.html", "📈 Laboratorium statystyk"),
    ("football_coverage.html", "football_coverage.html", "⚽ Baza lig i kompletność"),
    ("volleyball.html", "volleyball.html", "🏐 Siatkówka"),
    ("lamaki.html", "lamaki.html", "🔄 Łamaki HT/FT"),
    ("lamaki_dnia.html", "lamaki_dnia.html", "📊 Łamaki dnia"),
    ("lamaki_dziennik.html", "lamaki_dziennik.html", "Dziennik HT/FT"),
    ("daily_picks.html", "daily_picks.html", "Typy dnia · TOP 10"),
    ("risk_picks.html", "risk_picks.html", "Typy ryzykowne"),
    ("studio40.html", "studio40.html", "Studio"),
    ("rules42.html", "rules42.html", "Kreator zależności"),
    ("insights.html", "leagues.html", "Ligi i kluby"),
    ("match_center.html", "match_center.html", "Centrum meczowe"),
    ("football_events.html", "football_events.html", "Archiwum wszystkich sportów"),
    ("data_quality.html", "data_quality.html", "Dane i jakość"),
    ("ekstraklasa.html", "ekstraklasa.html", "Ekstraklasa"),
]

ASSETS = [
    "ekstraklasa.js",
    "risk39.js",
    "studio40.css",
    "layout41.css",
    "layout42.css",
    "layout43.css",
    "rules42_core.js",
    "rules42.js",
    "studio40.js",
    "studio_core.js",
    "studio_worker.js",
    "sport_dashboard.css",
    "recent_reversals.js",
    "research36.js",
    "research36.css",
    "triangle_embed.js",
    "match_calendar.js",
    "match_calendar.css",
    "country-flags-LICENSE.txt",
    "triangles.js",
    "country_filter.js",
    "trends.js",
    "trend_core.js",
    "volleyball_stats.json",
    "football_coverage.json",
    "theme.css",
    "profile_tools.js",
    "data.json",
    "history.json",
    "football_openligadb.json",
    "extras.json",
    "dart_openligadb.json",
    "insights.json",
    "football_profiles.json",
    "advanced_stats.json",
    "match_center.json",
    "tennis_stats.json",
    "football_events.json",
    "football_wiki_results.json",
    "h2h.json",
    "data_quality.json",
    "match_details.json",
    "match_details.js",
    "archive_all.js",
    "archive_extra.json",
    "sport_context.js",
    "lamaki.js",
    "lamaki_dnia.js",
    "lamaki_dziennik.js",
    "dashboard26.css",
]

CSS = """
<style id="unified-navigation">
.unified-nav {
    display:flex;
    flex-wrap:wrap;
    align-items:center;
    gap:8px;
}
.unified-nav .sports-nav,.unified-nav .tools-nav {
    display:flex;
    flex-wrap:wrap;
    gap:6px;
    flex:1 1 100%;
}
.unified-nav .sports-nav a {font-weight:700; padding:11px 15px; white-space:nowrap}
.sport-links{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 18px}
.sport-links a{border:1px solid #444;border-radius:8px;background:#141414;color:#ddd;text-decoration:none;padding:9px 13px}
.sport-links a.current{color:#c4b8ff;border-color:#8572e1;background:#26203b}
.unified-nav .tools-nav a {font-size:13px}
.unified-nav a.sport-context {border-color:#8b7cff;color:#c4b8ff}
.unified-nav a {
    display:inline-block;
    padding:9px 12px;
    text-decoration:none;
    border-radius:9px;
    background:#141414;
    border:1px solid #303030;
    color:#d4d4d4;
}
.unified-nav a[data-sport-nav="football"]{--sport-accent:#71caa4}
.unified-nav a[data-sport-nav="nba"]{--sport-accent:#f0a36d}
.unified-nav a[data-sport-nav="nhl"]{--sport-accent:#8bbaf0}
.unified-nav a[data-sport-nav="tennis"]{--sport-accent:#c2d66c}
.unified-nav a[data-sport-nav="dart"]{--sport-accent:#e99599}
.unified-nav a[data-sport-nav]{border-bottom-color:var(--sport-accent,#494949)}
.unified-nav a[data-sport-nav].active{color:var(--sport-accent,#d4d4d4);background:#1b2227;border-color:var(--sport-accent,#494949)}
.unified-nav a.active {
    background:#261f40;
    color:#b7adff;
    border-color:#8b7cff;
    font-weight:700;
}
.unified-nav a:hover,
.unified-nav a:focus-visible {
    border-color:#8b7cff;
}
.R,.draw {
    color:#aaa !important;
}
.R {
    background:#262626 !important;
    border-color:#404040 !important;
}
@media(max-width:600px){
    .unified-nav {width:100%;}
    .unified-nav a {
        flex:1;
        text-align:center;
        font-size:12px;
    }
}
</style>
"""

REDIRECT = """
<!doctype html>
<html lang="pl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="0; url=./index.html">
<link rel="canonical" href="./index.html">
<title>Sport Analytics</title>
</head>
<body style="background:#000;color:#fff;font-family:Arial">
<p>Przekierowanie do najnowszej wersji aplikacji...</p>
<a href="./index.html" style="color:#a99cff">Otwórz Sport Analytics</a>
</body>
</html>
"""


HTFT_PAGES = {"lamaki.html","lamaki_dnia.html","lamaki_dziennik.html"}
def navigation(current):
    current_sport = SPORT_PAGES.get(current)
    def item(url, label, sport=None, section=False, parent_active=False):
        classes = []
        if url == current or (sport and sport == current_sport) or parent_active: classes.append("active")
        if section: classes.append("primary-tab")
        attr = (' class="' + " ".join(classes) + '"') if classes else ""
        if url == current: attr += ' aria-current="page"'
        elif (sport and sport == current_sport) or parent_active: attr += ' aria-current="true"'
        if sport: attr += f' data-sport-nav="{sport}"'
        icons = {"index.html":"▦","analysis.html":"◫","studio40.html":"⌁","rules42.html":"⌘","daily_picks.html":"◎","risk_picks.html":"◇","lamaki.html":"⇄","lamaki_dnia.html":"△","data_quality.html":"▤"}
        glyph = icons.get(url, label.split(" ",1)[0])
        title = label.split(" ",1)[1] if label and not label[0].isascii() and " " in label else label
        return f'<a href="./{url}"{attr} title="{title}" aria-label="{title}"><span class="rail43-icon" aria-hidden="true">{glyph}</span><span class="rail43-label">{title}</span></a>' 
    overview = item("index.html","📅 Mecze",section=True) + item("analysis.html","📊 Analizy",section=True)
    overview += item("studio40.html","🔬 Studio",section=True,parent_active=current=="trends.html")
    overview += item("rules42.html","🧩 Kreator",section=True)
    sports = "".join(item(main,label,sport) for sport,(main,_,label,_) in SPORTS.items())
    sports += item("volleyball.html","🏐 Siatkówka",sport="volleyball")
    reports = item("daily_picks.html","🎯 Typy dnia",section=True)
    reports += item("risk_picks.html","🎲 Typy ryzykowne",section=True)
    reports += item("lamaki.html","🔄 Łamaki",section=True,parent_active=current in ("lamaki_dziennik.html","triangles.html"))
    reports += item("lamaki_dnia.html","📊 Łamaki dnia",section=True)
    data = item("data_quality.html","Jakość danych",section=True)
    def group(title,contents):
        return f'<div class="nav-group"><span class="nav-caption">{title}</span><div class="nav-items">{contents}</div></div>'
    return ('<nav class="unified-nav workspace-nav" aria-label="Menu główne">'
            '<a class="workspace-brand" href="./index.html" aria-label="Sport Analytics – Mecze"><span class="rail43-logo">SA<span>↗</span></span><span class="rail43-brandname">SPORT<br>ANALYTICS</span></a>'
            + group("Przegląd",overview) + group("Dyscypliny",sports)
            + group("Prognozy i łamaki",reports) + group("Baza",data) + '</nav>')



def sport_tools(sport, current):
    main, archive, _, _ = SPORTS[sport]
    links = [(main+"#dashboard-profile", "Profil"), (main+("#dashboard-compare" if sport=="tennis" else "#compare-v18"), "Porównywarka / H2H"), (main+("#dashboard-favorites" if sport=="tennis" else "#profile-favorites-v18"), "Ulubione"), (archive, "Archiwum"), (f"analysis.html?sport={sport}", "Analizy"), (f"trends.html?sport={sport}", "Laboratorium statystyk"), (f"studio40.html?sport={sport}", "Studio 4.3"), (f"rules42.html?sport={sport}", "Kreator zależności")]
    if sport == "football":links.extend([("ekstraklasa.html","🇵🇱 Ekstraklasa"),("triangles.html?tab=matches","Baza wszystkich lig"),("triangles.html","Trójkąty"),("football_coverage.html","Kompletność lig")])
    if sport in ("nba","nhl"):links.append((main+"#baza","Baza i sezony"))
    if sport != "tennis":
        links.extend([(f"index.html?sport={sport}", "Mecze"),
                      (f"leagues.html?sport={sport}", "Ligi i drużyny")])
    return '<nav class="sport-links" aria-label="Narzędzia dyscypliny">' + "".join(
        f'<a href="./{url}"' + (' class="current" aria-current="page"' if url == current else '') +
        f'>{label}</a>' for url, label in links) + '</nav>'


def sport_archive(template, sport):
    _, archive, label, _ = SPORTS[sport]
    html = template.replace("<body>", f'<body data-sport="{sport}">', 1)
    html = html.replace("Sport Analytics — Archiwum meczów", "Sport Analytics — " + label + " — archiwum", 1)
    html = html.replace("<h1>Archiwum meczów</h1>", f"<h1>{label} — archiwum</h1>", 1)
    return html.replace('<div id="sport-tools"></div>', sport_tools(sport, archive), 1)


def sport_profile(template, sport, coverage=None):
    main, _, label, allowed = SPORTS[sport]
    html = template.replace("<body>", f'<body data-profile-sport="{sport}">', 1)
    intro = {"football":"Kluby, forma i statystyki ligowe", "nba":"Drużyny i zawodnicy · punkty, zbiórki, asysty", "nhl":"Drużyny, skaterzy i bramkarze", "dart":"Zawodnicy, turnieje i wyniki", "tennis":"ATP i WTA · forma, nawierzchnia i serwis"}[sport]
    mast = f'<div class="sport-mast"><h1>{label}</h1><p>{intro}</p></div>' + sport_tools(sport,main)
    if sport == "tennis":
        html = html.replace("<h1>Tenis · ATP i WTA</h1>",mast,1)
        # Keep the existing IDs and listeners; move favorites and comparison below the profile.
        fav = re.search(r'<section class="panel">\s*<h2>Ulubieni zawodnicy</h2>.*?</section>',html,re.S)
        if fav:
            block = fav[0].replace('<section class="panel">','<section class="panel" id="dashboard-favorites">',1)
            html = html[:fav.start()]+html[fav.end():]
            html = html.replace("</main>",block+"</main>",1)
        html = html.replace('<section class="panel">\n\n<h2>Wybierz zawodnika</h2>','<section class="panel dashboard-workspace" id="dashboard-profile"><aside class="dashboard-select"><h2>Wybierz zawodnika</h2>',1)
        html = html.replace('</div>\n\n<div class="toolbar">','</div></aside><div class="dashboard-content"><div class="toolbar">',1)
        html = html.replace('</details>\n\n</section>','</details></div>\n\n</section>',1)
        html = html.replace('<section class="panel compare">','<section class="panel compare" id="dashboard-compare">',1)
        html = html.replace('<option value="10" selected>Ostatnie 10</option>','<option value="10">Ostatnie 10</option><option value="15" selected>Ostatnie 15</option>',1)
        return html
    html = html.replace("<h1>Statystyki sportowe</h1>", mast, 1)
    html=html.replace('fetch("./advanced_stats.json",', f'fetch("./sport_data/{sport}/advanced_stats.json",',1).replace('cache:"no-store"','cache:"no-cache"',1)
    html = re.sub(r'<title>.*?</title>', f'<title>Sport Analytics — {label}</title>', html, count=1, flags=re.S)
    # Keep only the profile types belonging to this sport; all original rendering
    # and player/team selection code stays intact.
    def restrict(m):
        return m[1] + "".join(o[0] for o in re.finditer(
            r'<option value="([^"]+)">.*?</option>', m[2], re.S) if o[1] in allowed) + m[3]
    html, n = re.subn(r'(<select id="type">)(.*?)(</select>)', restrict, html, count=1, flags=re.S)
    if n != 1 or not all(f'value="{t}"' in html for t in allowed):
        raise ValueError(f"Brak typów profili {sport}")
    html = html.replace("Dyscyplina\n\n<select", "Rodzaj profilu\n\n<select", 1)
    # The per-sport aggregate exists, while daily counts are shared. Label those
    # explicitly so the global daily totals are never mistaken for a sport.
    html = html.replace('const b = db.backtest || {};', 'const global = db.backtest || {};\n    const b = global.by_sport?.[document.body.dataset.profileSport] || {};', 1)
    html = html.replace('$("backnote").textContent = b.note || "Brak testu.";','$("backnote").textContent = (global.note || "Brak testu.") + " Wyniki dotyczą tej dyscypliny; zestawienie dzienne niżej łączy wszystkie sporty.";')
    html = html.replace('metric(g,"Liczba dni",b.days);','metric(g,"Okno testu (dni)",global.days);')
    html = html.replace('Object.entries(b.by_sport || {})','Object.entries(global.by_sport || {}).filter(([k]) => k === document.body.dataset.profileSport)')
    html = html.replace('detail(root,"Wyniki według dat")','detail(root,"Wyniki według dat — wszystkie sporty")')
    html = html.replace('...(b.daily || [])','...(global.daily || [])')
    html = html.replace('<section class="panel">\n\n<h2>Wybierz drużynę lub zawodnika</h2>', '<section class="panel dashboard-workspace" id="dashboard-profile"><aside class="dashboard-select"><h2>Wybierz profil</h2>',1)
    html = html.replace('<p id="count"></p>','<p id="count"></p></aside><div class="dashboard-content">',1)
    html = html.replace('<div id="profile"></div>','<div id="profile"></div></div>',1)

    html = html.replace('</main>',coverage_block(coverage or {},sport)+'</main>',1)
    return html


def home_redirect():
    return REDIRECT.replace(
        '</head>', """<script>
const targets = {football:'football.html',nba:'nba.html',nhl:'nhl.html',dart:'dart.html',tennis:'tennis.html'};
const sport = new URLSearchParams(location.search).get('sport');
if (Object.hasOwn(targets,sport)) location.replace('./'+targets[sport]);
else location.replace('./index.html');
</script>
</head>""", 1)


def inject(html, page):
    if "</head>" not in html or "</body>" not in html:
        raise ValueError(f"Brak sekcji head lub body: {page}")

    if page not in ("tennis.html", "football_events.html"):
        if 'href="./theme.css"' not in html:
            html = html.replace(
                "</head>",
                '<link rel="stylesheet" href="./theme.css">\n</head>',
                1
            )

    html = html.replace("</head>", CSS + '\n<link rel="stylesheet" href="./dashboard26.css">\n<link rel="stylesheet" href="./layout41.css?v=410">\n<link rel="stylesheet" href="./layout42.css?v=420">\n</head>', 1)

    m = re.search(
        r"<header\b[^>]*>.*?</header>",
        html,
        re.I | re.S
    )

    if not m:
        raise ValueError(f"Brak nagłówka: {page}")

    header = m.group()
    nav = navigation(page)

    if re.search(r"<nav\b", header, re.I):
        header = re.sub(
            r"<nav\b[^>]*>.*?</nav>",
            lambda _: nav,
            header,
            count=1,
            flags=re.I | re.S
        )
    else:
        header, n = re.subn(
            r"</div>\s*</header>",
            lambda _: nav + "</div></header>",
            header,
            count=1,
            flags=re.I | re.S
        )
        if n != 1:
            raise ValueError(f"Nie udało się dodać menu: {page}")

    title = next((name for _, dest, name in PAGES if dest == page), None)
    if not title:
        title = next((label for main, archive, label, _ in SPORTS.values() if page in (main,archive)), "Sport Analytics")
    topbar = f'<div class="top43"><div class="top43-brand"><span class="top43-mark">SA</span><strong>SPORT<span> ANALYTICS</span></strong><span class="top43-sep"></span><span class="top43-title">{title}</span></div><div class="top43-actions"><a href="./studio40.html" title="Szukaj drużyny, ligi lub zawodnika">⌕ <span>Szukaj globalnie</span></a><a href="./data_quality.html" class="top43-status"><span aria-hidden="true">●</span> Stan danych</a></div></div>'
    header = header.replace("</header>",topbar+"</header>",1)
    html = html[:m.start()] + header + html[m.end():]
    html = re.sub(r"<body\b", '<body data-layout="41"', html, count=1)

    if page in PROFILE_PAGES or page in ("tennis.html","lamaki.html","triangles.html"):
        html=html.replace("</head>",'<link rel="stylesheet" href="./sport_dashboard.css?v=380"></head>',1)
    if page == "triangles.html":
        html=html.replace("</head>",'<script src="./triangle_embed.js?v=380"></script></head>',1)
    if page == "lamaki.html":
        html=html.replace("</body>",'<script src="./triangle_embed.js?v=380"></script></body>',1)
    if page in PROFILE_PAGES:
        if 'src="./profile_tools.js"' not in html:
            html = html.replace(
                "</body>",
                '<script src="./profile_tools.js"></script>\n</body>',
                1
            )

    if page in ("daily_picks.html","analysis.html","data_quality.html","trends.html"):
        html=html.replace("</head>",'<link rel="stylesheet" href="./research36.css?v=380"></head>',1)
        html=html.replace("</body>",'<script src="./research36.js?v=460"></script></body>',1)
    if page == "analysis.html":
        html = re.sub(
            r'<p>\s*<a\s+href="legacy\.html"[^>]*>.*?</a>\s*·\s*'
            r'<a\s+href="history-legacy\.html"[^>]*>.*?</a>\s*</p>',
            "",
            html,
            count=1,
            flags=re.I | re.S
        )

    if page == "match_center.html":
        html = html.replace(
            '<a href="leagues.html">Ranking dnia</a>',
            '<a href="daily_picks.html">Ranking dnia</a>'
        )

    if page in PROFILE_PAGES or page == "match_center.html":
        html = html.replace("</body>", '<script src="./match_details.js"></script>\n</body>', 1)

    if page in ("match_center.html", "leagues.html", "daily_picks.html"):
        html = html.replace("<script>", '<script src="./sport_context.js"></script>\n<script>', 1)


    if page not in ("index.html","analysis.html","triangles.html","sports_coverage.html"):
        html=html.replace("</body>",'<script src="./country_filter.js"></script>\n</body>',1)
    html = html.replace("</head>",'<link rel="stylesheet" href="./layout43.css?v=430"></head>',1)
    for asset in ("match_calendar.js","match_calendar.css","dashboard26.css","profile_tools.js","match_details.js","archive_all.js"):
        html=html.replace(f"./{asset}\"",f"./{asset}?v=460\"")
    return html


class LocalLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key not in ("href", "src") or not value:
                continue
            url = urlsplit(value)
            if not url.scheme and not url.netloc and url.path:
                self.links.append(unquote(url.path))


def validate(output):
    for path in output.glob("*.html"):
        parser = LocalLinks()
        parser.feed(path.read_text(encoding="utf-8"))

        for link in parser.links:
            if not (path.parent / link).is_file():
                raise RuntimeError(f"Brak pliku: {path.name} -> {link}")

    for dest in [dest for _, dest, _ in PAGES] + list(SPORT_PAGES):
        html = (output / dest).read_text(encoding="utf-8")
        if navigation(dest) not in html:
            raise RuntimeError(f"Nieprawidłowe menu: {dest}")

    print("Sprawdzono lokalne odnośniki i menu wszystkich stron.")


def publish_flags(root,output):
    """Unpack original licensed flag glyph PNGs; no external image requests."""
    flags=read_view(root/"country-flags.json")
    target=output/"flags"
    target.mkdir(exist_ok=True)
    for code, encoded in flags.items():
        if not re.fullmatch(r"[a-z]{2}|gb(?:eng|sct|wls)",code):raise ValueError("Invalid flag code")
        data=base64.b64decode(encoded,validate=True)
        if not data.startswith(b"\x89PNG\r\n\x1a\n") or len(data)>100_000:raise ValueError("Invalid flag image")
        (target/(code+".png")).write_bytes(data)
    if not {"es","pl","gbeng","de","us","ca"}.issubset(flags):raise ValueError("Missing essential flag assets")
    print("Local circular flag assets:",len(flags))

def build(root=ROOT):
    output = root / "_site"
    required = [src for src, _, _ in PAGES] + ["profiles.html", "tennis.html","country-flags.json"] + ASSETS
    missing = [name for name in required if not (root / name).is_file()]

    if missing:
        raise FileNotFoundError("Brak plików: " + ", ".join(missing))

    if output.exists():
        shutil.rmtree(output)

    output.mkdir()

    for asset in ASSETS:
        shutil.copy2(root / asset, output / asset)
    publish_flags(root,output)


    build_htft(root, output)
    build_forecasts(output,root)
    from triangle_model import build as build_triangles
    build_triangles(root,output)
    from match_calendar import calendar_build
    calendar_index=calendar_build(root,output)
    from trend_lab import build as build_trends
    build_trends(root,output,calendar_index=calendar_index)
    from research36 import build as build_research
    build_research(root,output,calendar_index)
    from studio40 import build as build_studio
    build_studio(root,output,calendar_index)
    split_sport_views(root,output)
    coverage=read_view(output/"sports_coverage.json")

    if (root / "player_logs").is_dir():
        shutil.copytree(root / "player_logs", output / "player_logs")

    for src, dest, _ in PAGES:
        html = (root / src).read_text(encoding="utf-8")
        if src == "sports_coverage.html":
            html='<!doctype html><html lang="pl"><head><meta charset="utf-8"><title>Bazy NBA i NHL</title><script>location.replace(new URLSearchParams(location.search).get("sport")==="nhl"?"./nhl.html#baza":"./nba.html#baza")</script></head><body><header><nav></nav></header><main><p><a href="./nba.html#baza">Baza NBA</a> · <a href="./nhl.html#baza">Baza NHL</a></p></main></body></html>'
        if src == "triangles.html":
            html=html.replace('src="triangles.js"','src="triangles.js?v=380"')
        if src == "trends.html":
            html=html.replace('src="trends.js"','src="trends.js?v=380"')
        if src == "daily_picks.html":
            html=html.replace("<!-- VERIFIED_ODDS -->", '<section class="panel" style="padding:18px;margin:18px 0"><h2>Własne linie statystyczne</h2><p>Bez API i bez kluczy: analiza próby, skaner dzień po dniu i test historyczny. Linie nie są kursami bukmacherów.</p><a href="trends.html">Otwórz laboratorium statystyk</a></section>')

        (output / dest).write_text(inject(html, dest), encoding="utf-8")
        print("Gotowa strona:", dest)

    archive_template = (root / "football_events.html").read_text(encoding="utf-8")
    for sport, (main, archive, _, _) in SPORTS.items():
        template = (root / ("tennis.html" if sport == "tennis" else "profiles.html")).read_text(encoding="utf-8")
        (output / main).write_text(inject(sport_profile(template, sport, coverage), main), encoding="utf-8")
        (output / archive).write_text(inject(sport_archive(archive_template, sport), archive), encoding="utf-8")
        print("Gotowe profile i archiwum:", sport)
    (output / "profiles.html").write_text(home_redirect(), encoding="utf-8")
    (output / ".nojekyll").touch()
    validate(output)

    print("Sport Analytics 4.6: pakiet gotowy.")


if __name__ == "__main__":
    build()



