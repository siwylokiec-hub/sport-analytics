"""Build the current Sport Analytics GitHub Pages site."""
import re
import shutil
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parent

SPORT_PAGES = {
    "football.html": ("football", "Piłka nożna"),
    "nba.html": ("nba", "NBA"),
    "nhl.html": ("nhl", "NHL"),
    "dart.html": ("dart", "Dart"),
    "tennis_archive.html": ("tennis", "Tenis"),
}

PAGES = [
    ("profiles.html", "index.html", "Profile"),
    ("daily_picks.html", "daily_picks.html", "Typy dnia · TOP 10"),
    ("insights.html", "leagues.html", "Ligi i kluby"),
    ("match_center.html", "match_center.html", "Centrum meczowe"),
    ("tennis.html", "tennis.html", "Profile tenisowe"),
    ("football_events.html", "football_events.html", "Archiwum"),
    ("data_quality.html", "data_quality.html", "Dane i jakość"),
]

ASSETS = [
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
.unified-nav .sports-nav a {font-weight:700; padding:11px 15px}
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


def navigation(current):
    def item(url, label, sport=None):
        active = ' class="active" aria-current="page"' if url == current else ""
        attr = f' data-sport-nav="{sport}"' if sport else ""
        return f'<a href="./{url}"{active}{attr}>{label}</a>'
    sports = "".join(item(url, label, sport) for url, (sport, label) in SPORT_PAGES.items())
    tools = "".join(item(url, label) for _, url, label in PAGES if url != "tennis.html")
    if current == "tennis.html":
        tools += item("tennis.html", "Profile tenisowe")
    return ('<nav class="unified-nav" aria-label="Menu główne">'
            '<div class="sports-nav">' + sports + '</div>'
            '<div class="tools-nav">' + tools + '</div></nav>')


def sport_page(template, page):
    sport, label = SPORT_PAGES[page]
    html = template.replace("<body>", f'<body data-sport="{sport}">', 1)
    html = html.replace("Sport Analytics — Archiwum meczów", "Sport Analytics — " + label, 1)
    html = html.replace("<h1>Archiwum meczów</h1>", f"<h1>{label}</h1>", 1)
    if sport == "tennis":
        links = [("tennis.html", "Profile zawodników")]
    else:
        links = [
            (f"index.html?sport={sport}", "Profile i porównywarka"),
            (f"match_center.html?sport={sport}", "Centrum meczowe"),
            (f"leagues.html?sport={sport}", "Ligi i drużyny"),
        ]
        if sport != "dart":
            links.append((f"daily_picks.html?sport={sport}", "Typy dnia"))
    sub = '<div class="sport-links" aria-label="Narzędzia dyscypliny"><a class="current" href="./' + page + '">Archiwum</a>'
    sub += "".join(f'<a href="./{url}">{name}</a>' for url, name in links) + '</div>'
    return html.replace('<div id="sport-tools"></div>', sub, 1)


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

    html = html.replace("</head>", CSS + "\n</head>", 1)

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

    html = html[:m.start()] + header + html[m.end():]

    if page == "index.html":
        if 'src="./profile_tools.js"' not in html:
            html = html.replace(
                "</body>",
                '<script src="./profile_tools.js"></script>\n</body>',
                1
            )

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

    if page in ("index.html", "match_center.html"):
        html = html.replace("</body>", '<script src="./match_details.js"></script>\n</body>', 1)

    if page in ("index.html", "match_center.html", "leagues.html", "daily_picks.html"):
        html = html.replace("<script>", '<script src="./sport_context.js"></script>\n<script>', 1)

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


def build(root=ROOT):
    output = root / "_site"
    required = [src for src, _, _ in PAGES] + ASSETS
    missing = [name for name in required if not (root / name).is_file()]

    if missing:
        raise FileNotFoundError("Brak plików: " + ", ".join(missing))

    if output.exists():
        shutil.rmtree(output)

    output.mkdir()

    for asset in ASSETS:
        shutil.copy2(root / asset, output / asset)

    if (root / "player_logs").is_dir():
        shutil.copytree(root / "player_logs", output / "player_logs")

    for src, dest, _ in PAGES:
        html = (root / src).read_text(encoding="utf-8")
        (output / dest).write_text(inject(html, dest), encoding="utf-8")
        print("Gotowa strona:", dest)

    template = (root / "football_events.html").read_text(encoding="utf-8")
    for dest in SPORT_PAGES:
        (output / dest).write_text(inject(sport_page(template, dest), dest), encoding="utf-8")
        print("Gotowa zakładka sportowa:", dest)

    (output / "profiles.html").write_text(REDIRECT, encoding="utf-8")
    (output / "analysis.html").write_text(REDIRECT.replace("./index.html", "./match_center.html"), encoding="utf-8")
    (output / ".nojekyll").touch()
    validate(output)

    print("Sport Analytics 2.2: pakiet gotowy.")


if __name__ == "__main__":
    build()
