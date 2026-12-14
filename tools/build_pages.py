"""Assemble journal.html, actualites.html, annuaire.html, categories.html, gfx.html, code.html, music.html, bibliotheque.html, glossaire.html, newbies.html et historique.html à partir :
- de l'en-tête commun (HEAD ci-dessous),
- du menu et du pied de page de index.html (tools/parts/nav.html, foot.html),
- du contenu propre à chaque page (tools/pages/*.html).

Usage : python tools/build_pages.py   (après toute modification du menu ou d'un contenu)
"""
import datetime as dt
import html as html_lib
import json
import pathlib
import re
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
PARTS = ROOT / "tools" / "parts"
SITE = "https://gamepartsonline.github.io/next-effect/"
OG_IMG = SITE + "img/og-demoscene.png"
VER = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M")

PAGES = [
    {
        "file": "journal.html",
        "title_fr": "Journal des demoparties : les 15 prochains jours et le calendrier | Next Effect",
        "title_en": "Demoparty log: the next 15 days and the calendar | Next Effect",
        "desc": "Journal de bord des demoparties de l'année en cours et de la suivante, avec les 15 prochains jours en tête : dates, lieux, parties en ligne et reportées, mis à jour chaque jour depuis demoparty.net.",
        "schema": "CollectionPage",
        "script": "js/journal.js",
        "extra_scripts": ["js/xref.js", "js/stats.js"],
    },
    {
        "file": "actualites.html",
        "title_fr": "Actualités de la démoscène | Next Effect",
        "title_en": "Demoscene news | Next Effect",
        "desc": "Les dernières annonces de la démoscène (news.scene.org) et les dernières productions sorties (pouet.net), mises à jour chaque jour.",
        "schema": "CollectionPage",
        "script": "js/news.js",
    },
    {
        "file": "annuaire.html",
        "title_fr": "Annuaire des sites de la démoscène, de A à Z | Next Effect",
        "title_en": "Demoscene site directory, A to Z | Next Effect",
        "desc": "Annuaire de plus de 80 sites de la démoscène vérifiés, classés de A à Z : archives, outils pour apprendre, musique, radios, demoparties, scène française, groupes, articles et sources.",
        "schema": "CollectionPage",
        "script": "js/annuaire.js",
    },
    {
        "file": "categories.html",
        "title_fr": "Catégories des demoparties : démos, intros, graphisme, musique | Next Effect",
        "title_en": "Demoparty categories: demos, intros, graphics, music | Next Effect",
        "desc": "Explication des catégories de compétition (compos) en demoparty : démo, 64k, 4k, sizecoding, pixel art, ASCII/ANSI, executable graphics, tracker, chiptune, shader showdown et wild.",
        "schema": "CollectionPage",
        "script": "js/fx.js",
    },
    {
        "file": "gfx.html",
        "title_fr": "Graphismes des demoparties : ExeGFX, pixel art, ASCII et ANSI | Next Effect",
        "title_en": "Demoparty graphics: ExeGFX, pixel art, ASCII and ANSI | Next Effect",
        "desc": "Galerie des créations graphiques de la démoscène (4k ExeGFX, pixel art, ASCII, ANSI) avec crédits et liens vers pouet.net et 16colo.rs.",
        "schema": "CollectionPage",
        "script": "js/discipline.js",
    },
    {
        "file": "code.html",
        "title_fr": "Code et démos des demoparties : 64k, 4k, sizecoding | Next Effect",
        "title_en": "Demoparty code and demos: 64k, 4k, sizecoding | Next Effect",
        "desc": "Galerie des productions programmées de la démoscène (démos, 64 Ko, 4 Ko, 256 octets, intros) avec crédits et liens vers pouet.net.",
        "schema": "CollectionPage",
        "script": "js/discipline.js",
    },
    {
        "file": "music.html",
        "title_fr": "Musique des demoparties : musicdisks, chipmusic et trackers | Next Effect",
        "title_en": "Demoparty music: musicdisks, chipmusic and trackers | Next Effect",
        "desc": "Galerie des créations musicales de la démoscène (musicdisks, chipmusic, SID, bandes-son) avec crédits et liens vers pouet.net.",
        "schema": "CollectionPage",
        "script": "js/discipline.js",
    },
    {
        "file": "bibliotheque.html",
        "title_fr": "Bibliothèque de la démoscène : presse, thèses, rapports | Next Effect",
        "title_en": "Demoscene library: press, theses, reports | Next Effect",
        "desc": "Articles de presse, reportages, podcasts, thèses et rapports officiels sur la démoscène, vérifiés un par un, en français et dans d'autres langues.",
        "schema": "CollectionPage",
        "script": "js/bibliotheque.js",
    },
    {
        "file": "glossaire.html",
        "title_fr": "Histoire de la démoscène, glossaire et machines | Next Effect",
        "title_en": "Demoscene history, glossary and hardware | Next Effect",
        "desc": "Histoire de la démoscène des années 1980 à aujourd'hui, vocabulaire essentiel, machines emblématiques et reconnaissance au patrimoine immatériel.",
        "schema": "CollectionPage",
        "script": "",
    },
    {
        "file": "newbies.html",
        "title_fr": "Débuter dans la démoscène (Newbies) : pourquoi et comment participer | Next Effect",
        "title_en": "Getting started in the demoscene (Newbies): why and how to join | Next Effect",
        "desc": "Guide pour débuter dans la démoscène : pourquoi participer, outils par discipline (code, graphisme, musique) et étapes pour sa première demoparty.",
        "schema": "CollectionPage",
        "script": "",
    },
    {
        "file": "historique.html",
        "title_fr": "Journal des ajouts | Next Effect",
        "title_en": "Site changelog | Next Effect",
        "desc": "Historique des rubriques, sources et améliorations publiées sur Next Effect.",
        "schema": "CollectionPage",
        "script": "",
    },
]

HEAD = """<!DOCTYPE html>
<html lang="fr" data-bs-theme="dark" data-title-fr="{title_fr}" data-title-en="{title_en}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/; style-src 'self' https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/ https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/; font-src https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/; img-src 'self' data: https://content.pouet.net https://i.ytimg.com; frame-src https://www.youtube-nocookie.com; connect-src 'self'; base-uri 'self'; form-action 'none'; object-src 'none'">
    <meta name="referrer" content="strict-origin-when-cross-origin">
    <title>{title_fr}</title>
    <meta name="description" content="{desc}">
    <link rel="canonical" href="{url}">
    <meta property="og:type" content="website">
    <meta property="og:site_name" content="Next Effect">
    <meta property="og:title" content="{title_fr}">
    <meta property="og:description" content="{desc}">
    <meta property="og:url" content="{url}">
    <meta property="og:image" content="{og_img}">
    <meta property="og:image:width" content="1200">
    <meta property="og:image:height" content="630">
    <meta property="og:image:alt" content="Effet plasma, titre Next Effect et accroche The demoscene, effect after effect">
    <meta property="og:locale" content="fr_FR">
    <meta property="og:locale:alternate" content="en_US">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{title_fr}">
    <meta name="twitter:description" content="{desc}">
    <meta name="twitter:image" content="{og_img}">
    <link rel="icon" href="favicon.svg" type="image/svg+xml">
    <link rel="alternate" type="application/atom+xml" title="Next Effect" href="feed.xml">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" integrity="sha384-QWTKZyjpPEjISv5WaRU9OFeRpok6YctnYmDr5pNlyT2bRjXh0JMhjY6hW+ALEwIH" crossorigin="anonymous">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css" integrity="sha384-PPIZEGYM1v8zp5Py7UjFb79S58UeqCL9pYVnVPURKEqvioPROaVAJKKLzvH2rDnI" crossorigin="anonymous">
    <link rel="stylesheet" href="css/style.css?v={ver}">
    <script src="js/init.js?v={ver}"></script>
    <script type="application/ld+json">
    {jsonld}
    </script>
</head>
<body>
"""


def esc(s):
    return html_lib.escape(s, quote=True)


def sort_key(name):
    """Clé de tri alphabétique sans accents ni casse (« Évoke » rangé avec « E »)."""
    flat = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return flat.lstrip("'\". ")


def name_html(link):
    """Nom du site ; s'il contient du français, sa version anglaise est ajoutée (bascule FR/EN)."""
    if link.get("name_en"):
        return f'<span lang="fr">{esc(link["name"])}</span><span lang="en">{esc(link["name_en"])}</span>'
    return esc(link["name"])


def render_links():
    """Annuaire : tous les sites en une seule liste, classée de A à Z.
    Sans JavaScript, tout est visible ; avec, js/annuaire.js filtre et pagine (12 par page)."""
    data = json.loads((ROOT / "data" / "links.json").read_text(encoding="utf-8"))
    entries = [(cat, link) for cat in data["categories"] for link in cat["links"]]
    entries.sort(key=lambda e: sort_key(e[1]["name"]))
    icons = {"archives": "fa-box-archive", "learn": "fa-graduation-cap", "music": "fa-music",
             "parties": "fa-users", "france": "fa-location-dot", "world": "fa-earth-europe",
             "groups": "fa-people-group", "scenenet": "fa-terminal", "sources": "fa-book-open"}
    out = ['    <div id="cat-tiles" class="row g-2 mb-4" role="group" aria-label="Rubriques">']
    for cat in data["categories"]:
        cid = esc(cat["id"])
        out.append(
            f'        <div class="col-6 col-sm-4 col-lg-3"><button type="button" class="btn w-100 h-100 text-start p-0 border-0 cat-tile cat-{cid}" data-cat="{cid}">'
            f'<span class="news-band d-flex align-items-center justify-content-between px-3 py-2 rounded">'
            f'<span class="d-flex align-items-center gap-2 small fw-bold"><i class="fas {icons.get(cid, "fa-link")}" aria-hidden="true"></i>'
            f'<span lang="fr">{esc(cat["fr"])}</span><span lang="en">{esc(cat["en"])}</span></span>'
            f'<span class="badge text-bg-dark font-monospace">{len(cat["links"])}</span></span></button></div>'
        )
    out.append('    </div>\n    <ol id="dir" class="list-unstyled row g-4">')
    for cat, link in entries:
        first = sort_key(link["name"])[:1].upper()
        letter = first if first.isalpha() else "#"
        host = re.sub(r"^https?://(www\.)?", "", link["url"]).split("/")[0]
        cc = (link.get("cc") or "").lower()
        flag = (f'<img class="flag ms-auto" src="img/flags/{esc(cc)}.svg" alt="" width="22" height="22" loading="lazy">'
                if re.fullmatch(r"[a-z]{2}", cc) else "")
        out.append(
            f'        <li class="col-md-6 col-lg-4 dir-item" data-cat="{cat["id"]}" data-letter="{letter}"'
            f' data-cat-fr="{esc(cat["fr"])}" data-cat-en="{esc(cat["en"])}">\n'
            f'            <article class="card h-100 dir-card cat-{cat["id"]}">\n'
            f'                <div class="news-band d-flex align-items-center gap-2 px-3">'
            f'<i class="fas {icons.get(cat["id"], "fa-link")}" aria-hidden="true"></i>'
            f'<span class="small fw-bold"><span lang="fr">{esc(cat["fr"])}</span><span lang="en">{esc(cat["en"])}</span></span>{flag}</div>\n'
            f'                <div class="card-body">'
            f'<h3 class="h6 fw-bold mb-1"><a class="stretched-link text-reset" href="{esc(link["url"])}" rel="noopener">{name_html(link)}</a></h3>'
            f'<p class="small font-monospace text-accent mb-2">{esc(host)}</p>'
            f'<p class="small text-body-secondary mb-0"><span lang="fr">{esc(link["fr"])}</span>'
            f'<span lang="en">{esc(link["en"])}</span></p></div>\n'
            f'            </article>\n        </li>')
    out.append("    </ol>")
    d = dt.date.fromisoformat(data["checked"])
    months = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
              "septembre", "octobre", "novembre", "décembre"]
    return ("\n".join(out), f"{d.day} {months[d.month - 1]} {d.year}", d.strftime("%d %B %Y").lstrip("0"))


def main():
    nav = (PARTS / "nav.html").read_text(encoding="utf-8")
    foot = (PARTS / "foot.html").read_text(encoding="utf-8")
    # Sur les sous-pages, le lien « Accueil » n'est plus la page active
    nav = nav.replace('<a class="nav-link active" aria-current="page" href="index.html">',
                      '<a class="nav-link" href="index.html">')
    for p in PAGES:
        url = SITE + p["file"]
        jsonld = json.dumps({
            "@context": "https://schema.org", "@type": p["schema"],
            "name": p["title_fr"], "description": p["desc"], "url": url,
            "inLanguage": ["fr", "en"],
            "isPartOf": {"@type": "WebSite", "name": "Next Effect", "url": SITE},
            "author": {"@type": "Person", "name": "Callisto Arts", "url": "https://www.callistoarts.com"},
        }, ensure_ascii=False).replace("</", "<\\/")
        page_nav = nav.replace(f'<a class="nav-link" href="{p["file"]}">',
                               f'<a class="nav-link active" aria-current="page" href="{p["file"]}">')
        body = (ROOT / "tools" / "pages" / p["file"]).read_text(encoding="utf-8")
        if "{{LINKS}}" in body:
            links, fr_date, en_date = render_links()
            body = body.replace("{{LINKS}}", links).replace("{{CHECKED_FR}}", fr_date).replace("{{CHECKED_EN}}", en_date)
        scripts = foot.replace("{ver}", VER)
        for extra in p.get("extra_scripts", []):
            scripts += f'<script src="{extra}?v={VER}" defer></script>\n'
        if p["script"]:
            scripts += f'<script src="{p["script"]}?v={VER}" defer></script>\n'
        html = (HEAD.format(url=url, og_img=OG_IMG, jsonld=jsonld, ver=VER, **{k: p[k] for k in ("title_fr", "title_en", "desc")})
                + page_nav + body + scripts + "</body>\n</html>\n")
        (ROOT / p["file"]).write_text(html, encoding="utf-8")
        print("écrit :", p["file"])

    idx_path = ROOT / "index.html"
    if idx_path.exists():
        idx_html = idx_path.read_text(encoding="utf-8")
        idx_new = re.sub(r"\?v=\d+", f"?v={VER}", idx_html)
        if idx_new != idx_html:
            idx_path.write_text(idx_new, encoding="utf-8")
            print("mis à jour : index.html (?v=" + VER + ")")

    # Plan du site pour les moteurs de recherche
    today = dt.date.today().isoformat()
    urls = [SITE] + [SITE + p["file"] for p in PAGES]
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls)
        + "</urlset>\n", encoding="utf-8")
    print("écrit : sitemap.xml")

    # Page 404 de GitHub Pages, avec le même menu et pied de page (liens absolus : elle peut s'afficher à n'importe quelle adresse)
    body404 = """<main id="main" class="container py-5 text-center">
    <p class="display-1 font-monospace text-neon mb-2">404</p>
    <h1 class="h3 mb-3"><span lang="fr">Cette page n'existe pas (ou plus)</span><span lang="en">This page does not exist (anymore)</span></h1>
    <p class="mb-4"><span lang="fr">Comme une démo perdue sur une vieille disquette. Reprenez depuis l'accueil :</span><span lang="en">Like a demo lost on an old floppy disk. Start again from the home page:</span></p>
    <a class="btn btn-accent" href="{site}"><span lang="fr">Retour à l'accueil</span><span lang="en">Back to the home page</span></a>
</main>
""".replace("{site}", SITE)
    page404 = (HEAD.format(url=SITE + "404.html", og_img=OG_IMG,
                           jsonld=json.dumps({"@context": "https://schema.org", "@type": "WebPage", "name": "404"}).replace("</", "<\\/"),
                           title_fr="Page introuvable | Next Effect", title_en="Page not found | Next Effect",
                           desc="Page introuvable.", ver=VER)
               + nav + body404 + foot.replace("{ver}", VER) + "</body>\n</html>\n")
    page404 = page404.replace('href="css/', 'href="' + SITE + 'css/').replace('src="js/', 'src="' + SITE + 'js/') \
        .replace('href="favicon', 'href="' + SITE + 'favicon')
    for f in ["index.html"] + [p["file"] for p in PAGES]:
        page404 = page404.replace(f'href="{f}', f'href="{SITE}{f}')
    page404 = page404.replace('<meta name="robots"', '<meta name="x-robots"')
    page404 = page404.replace("<head>", '<head>\n    <meta name="robots" content="noindex">', 1)
    (ROOT / "404.html").write_text(page404, encoding="utf-8")
    print("écrit : 404.html")


if __name__ == "__main__":
    main()
