"""Veille des actualités de la démoscène.

Sources publiques :
- news.scene.org (flux JSON) : annonces de parties, concours, outils ;
- pouet.net (flux RSS + API publique) : dernières productions sorties et leur capture ;
- YouTube (flux Atom des chaînes officielles Revision, Assembly, Evoke) : vidéos des parties.

Écrit data/news.json. Les anciennes entrées sont conservées (journal),
dans la limite de MAX_ITEMS, les plus récentes en premier.
Usage : python tools/veille_news.py
"""
import datetime as dt
import email.utils
import html
import json
import pathlib
import re
import time
import urllib.request
import xml.etree.ElementTree as ET

OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "news.json"
UA = {"User-Agent": "NextEffect-demoscene-journal/1.0 (veille non commerciale)"}
MAX_ITEMS = 240
SUMMARY_LEN = 200  # extrait court (droit de courte citation), lien vers l'article complet
POUET_NS = "{https://www.pouet.net/faq.php#faq12}"
# Emoji et pictogrammes retirés des résumés (règle du site : aucun emoji)
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️‍]")


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read(524288)
        cs = r.headers.get_content_charset()
        if not cs:
            m = re.search(br'encoding=["\']([^"\']+)["\']', raw[:200], re.I)
            cs = m.group(1).decode("ascii", "ignore") if m else "utf-8"
        return raw.decode(cs or "utf-8", "replace")


def clean_str(s):
    return EMOJI.sub("", s or "").replace("\u2014", "-").strip()


def text(fragment):
    t = html.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))
    t = re.sub(r"\s+", " ", clean_str(t))
    t = re.sub(r"^\[ [^\]]+ \]\s*", "", t)  # retire « [ Source - News ] »
    return t if len(t) <= SUMMARY_LEN else t[:SUMMARY_LEN].rsplit(" ", 1)[0] + "..."


def iso(rfc822):
    d = email.utils.parsedate_to_datetime(rfc822)
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def scene_news():
    feed = json.loads(fetch("https://news.scene.org/feeds/json/"))
    for it in feed.get("items", []):
        title = clean_str(it["title"])
        summary = text(it.get("contents"))
        if summary.lower().startswith(title.lower()):  # le flux répète souvent le titre en tête
            summary = summary[len(title):].lstrip(" :.-")
        yield {
            "url": it["url"],
            "title": title,
            "date": iso(it["pubDate"]),
            "summary": summary,
            "source": "news.scene.org",
            "kind": "news",
        }


RSS_NEWS = {
    "CSDb": "https://csdb.dk/rss/scenenews.php",
    "demoparty.net": "https://www.demoparty.net/news.xml",
    "3DVF": "https://3dvf.com/thematique/demoscene/feed/",
    "Ctrl-Alt-Test": "https://www.ctrl-alt-test.fr/feed/",
    "Got Papers?": "https://gotpapers.scene.org/?feed=rss2",
    "Echtzeit (CH)": "https://www.echtzeitkultur.org/feed/",
    "Scene.hu (HU)": "https://www.scene.hu/feed/",
    "Zerkman (FR)": "https://zerkman.sector1.fr/index.php?feed/atom",
    "Cookie Collective (FR)": "https://cookie.paris/rss.xml",
    "Skrolli (FI)": "https://skrolli.fi/feed/",
    "AtariOnline.pl (PL)": "https://atarionline.pl/rss/all.xml",
    "PPA (PL)": "https://www.ppa.pl/aktualnosci/rss/",
    "Amiga-News.de (DE)": "https://www.amiga-news.de/en/backends/news/rss20.xml",
    "IndieRetroNews (UK)": "https://www.indieretronews.com/feeds/posts/default?alt=rss",
    "Commodore Plus (ES)": "https://www.commodoreplus.org/feeds/posts/default?alt=rss",
    "Instanssi (FI)": "https://instanssi.org/blog/rss/",
    "TRSAC (DK)": "https://trsac.dk/feed/",
    "Birdie (SE)": "https://www.birdie.org/feed/",
    "Transmission64": "https://transmission64.com/feed/",
    "Slengpung": "https://www.slengpung.com/news/slengpung.rss.php",
    "SceneSat": "https://scenesat.com/rss/archive",
    "scene.org Curio": "https://curio.scene.org/rss/",
}

RSS_FILTERED = {
    "MO5.COM Le Mag (FR)": (
        "https://mag.mo5.com/feed/",
        ("demoscene", "démoscène", "demoparty", "cracktro", "chipmusic", "chiptune", "pouet.net", "scene.org"),
    ),
}


def parse_rss_source(source, url, limit=4, keywords=None):
    try:
        root = ET.fromstring(fetch(url))
    except Exception:
        return
    entries = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
    for it in entries[:limit]:
        is_atom = it.tag.endswith("entry")
        if is_atom:
            title = clean_str(it.findtext("{http://www.w3.org/2005/Atom}title"))
            lk = it.find("{http://www.w3.org/2005/Atom}link")
            link = (lk.attrib.get("href") if lk is not None else "") or ""
            pub = (it.findtext("{http://www.w3.org/2005/Atom}updated") or it.findtext("{http://www.w3.org/2005/Atom}published") or "").strip()
            raw_desc = it.findtext("{http://www.w3.org/2005/Atom}summary") or it.findtext("{http://www.w3.org/2005/Atom}content") or ""
        else:
            title = clean_str(it.findtext("title"))
            link = (it.findtext("link") or "").strip()
            pub = (it.findtext("pubDate") or "").strip()
            raw_desc = it.findtext("description") or ""
        if not (title and link.startswith("http") and pub):
            continue
        try:
            if is_atom:
                d_iso = dt.datetime.fromisoformat(pub.replace("Z", "+00:00")).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
            else:
                d_iso = iso(pub)
        except Exception:
            continue
        summary = text(raw_desc)
        if keywords:
            haystack = (title + " " + summary).lower()
            if not any(k in haystack for k in keywords):
                continue
        yield {
            "url": link,
            "title": title,
            "date": d_iso,
            "summary": summary,
            "source": source,
            "kind": "news",
        }


def rss_news():
    for source, url in RSS_NEWS.items():
        yield from parse_rss_source(source, url, limit=4)
        time.sleep(0.4)
    for source, (url, keywords) in RSS_FILTERED.items():
        yield from parse_rss_source(source, url, limit=20, keywords=keywords)
        time.sleep(0.4)


def pouet_prods():
    root = ET.fromstring(fetch("https://www.pouet.net/export/lastprodsreleased.rss.php"))
    for it in root.iter("item"):
        title = it.findtext(POUET_NS + "title") or it.findtext("title")
        group = it.findtext(POUET_NS + "group") or ""
        kind = it.findtext(POUET_NS + "type") or ""
        platform = it.findtext(POUET_NS + "platform") or ""
        yield {
            "url": it.findtext("link"),
            "title": clean_str(title) + (f" ({clean_str(group)})" if clean_str(group) else ""),
            "date": iso(it.findtext("pubDate")),
            "summary": " / ".join(x for x in (kind, platform) if x),
            "source": "pouet.net",
            "kind": "prod",
            "name": clean_str(title),
            "group": clean_str(group),
            "type": kind,
            "platform": platform,
        }


SHOT = re.compile(r"^https://content\.pouet\.net/files/screenshots/\d+/\d+\.(gif|png|jpe?g)$")


YT_ID = re.compile(r"(?:youtube\.com/watch\?v=|youtu\.be/)([A-Za-z0-9_-]{11})")


def add_screenshots(items):
    """Capture d'écran et vidéo YouTube éventuelle, fournies par l'API publique de pouet.net.
    Une seule requête par production : les valeurs sont gardées d'un passage à l'autre."""
    for it in items:
        if it.get("kind") != "prod" or "pouet_checked" in it:
            continue
        m = re.search(r"which=(\d+)", it["url"])
        if not m:
            continue
        try:
            prod = json.loads(fetch(f"https://api.pouet.net/v1/prod/?id={m.group(1)}")).get("prod", {})
            shot = prod.get("screenshot") or ""
            it["screenshot"] = shot if SHOT.match(shot) else ""
            for link in prod.get("downloadLinks") or []:
                y = YT_ID.search(link.get("link", ""))
                if y:
                    it["video"] = y.group(1)
                    break
            it["pouet_checked"] = True
        except Exception:
            pass  # pas de capture : la ligne s'affiche sans image
        time.sleep(1)


YT_CHANNELS = {  # chaînes officielles (flux Atom publics de YouTube)
    "Revision Demoparty": "UCFtrxOb0K67hvOt_lRuX1Uw",
    "AssemblyTV": "UCKd3lgwWVhcKaseieJk_9yQ",
    "Evoke": "UCAV1ZQX6CAA26C4Io0TxQcg",
    "Deadline": "UCjgRDBFOPgge2yvw12Ilnfg",
    "Inércia": "UCSA74hezzr5aX-rgHWWJSyA",
    "Lovebyte": "UCg_OysOeHi-IcRfolomG5CQ",
    "Conspiracy": "UCFR3RmV3yrG9FabxVSa5OxQ",
    "Cookie Collective": "UC20eaOqnUX156pkXtlWg9Kw",
    "psenough": "UCmyZTaqmKKYD1CS_ApJL9rg",
    "Nordlicht": "UCowS50F_ZC6swaJFtYBUjcQ",
    "Solskogen": "UC-yrEdiXTuzK0LienrEgCwQ",
    "TheDemoTube": "UCyoCwKwPiCJGOB2Ya2yiBkA",
    "Inigo Quilez": "UCdmAhiG8HQDlz8uyekw4ENw",
    "Echtzeit / Buenzli": "UCmsfSA9KMknfscMO7qKykhg",
    "Shadow Party": "UCAMab0DseF-Hvq3kGkAtyfg",
    "Flashparty": "UCCvT83mOytNZRF4ALgSHC6Q",
    "MountainBytes": "UCDBF5DFsM318zQtQNn5XWZA",
    "Xenium": "UCpq9BQ4eDHK9O2kejmo_YWQ",
    "Silly Venture": "UCbnzkRaH_xBCSj4qEM1WT0w",
}
ATOM = "{http://www.w3.org/2005/Atom}"
YT = "{http://www.youtube.com/xml/schemas/2015}"


# AssemblyTV publie surtout sur le jeu vidéo : on n'y garde que les vidéos de démoscène
SCENE_WORDS = re.compile(r"demo|compo|intro|4k|8k|64k|256b|oldskool|shader|tracker|pixel|graphics|music|seminar|scene|amiga|c64|commodore|atari|zx|realtime|real-time|1k", re.I)
FILTERED = {"AssemblyTV"}


def youtube_videos():
    for channel, cid in YT_CHANNELS.items():
        try:
            root = ET.fromstring(fetch(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"))
            entries = root.findall(ATOM + "entry")
            if channel in FILTERED:
                entries = [e for e in entries if SCENE_WORDS.search(e.findtext(ATOM + "title") or "")]
            for e in entries[:8]:
                vid = e.findtext(YT + "videoId") or ""
                if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
                    continue
                yield {
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "title": clean_str(e.findtext(ATOM + "title")),
                    "date": dt.datetime.fromisoformat(e.findtext(ATOM + "published")).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
                    "summary": "",
                    "source": "YouTube, " + channel,
                    "kind": "video",
                    "video": vid,
                    "channel": channel,
                }
        except Exception:
            pass
        time.sleep(1)


def main():
    old = {}
    if OUT.exists():
        old = {i["url"]: i for i in json.loads(OUT.read_text(encoding="utf-8"))["items"]
               if not (i.get("channel") == "Evoke" and i.get("date", "") < "2020")}
    errors = []
    for name, source in (("news.scene.org", scene_news), ("rss_news", rss_news), ("pouet.net", pouet_prods), ("YouTube", youtube_videos)):
        try:
            for item in source():
                for key in ("screenshot", "video", "pouet_checked"):
                    if key in old.get(item["url"], {}) and item["kind"] == "prod":
                        item[key] = old[item["url"]][key]
                old[item["url"]] = item
        except Exception as e:  # une source en panne ne bloque pas l'autre
            errors.append(f"{name}: {type(e).__name__}")
    # Limite par type : les sorties, plus nombreuses, ne chassent pas les annonces
    ordered = sorted(old.values(), key=lambda i: i["date"], reverse=True)
    items = ([i for i in ordered if i["kind"] == "news"][:MAX_ITEMS // 2]
             + [i for i in ordered if i["kind"] == "prod"][:MAX_ITEMS // 2]
             + [i for i in ordered if i["kind"] == "video"][:60])
    items.sort(key=lambda i: i["date"], reverse=True)
    add_screenshots(items)
    OUT.parent.mkdir(exist_ok=True)
    now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    OUT.write_text(json.dumps({
        "checked": now_iso,
        "errors": errors,
        "items": items,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    write_atom_feed(items, now_iso)
    print(f"{len(items)} actualités enregistrées dans {OUT}" + (f" ; erreurs : {errors}" if errors else ""))


def write_atom_feed(items, updated):
    """Flux Atom public (titres, sources et liens seulement) dans feed.xml."""
    base = "https://gamepartsonline.github.io/next-effect/"
    esc = html.escape
    entries = []
    for it in items[:30]:
        u = esc(it["url"])
        d = it["date"][:-1] + ":00Z" if len(it["date"]) == 17 and it["date"].endswith("Z") else it["date"]
        entries.append(
            f'  <entry>\n'
            f'    <title>{esc(it["title"])} ({esc(it["source"])})</title>\n'
            f'    <link href="{u}"/>\n'
            f'    <id>{u}</id>\n'
            f'    <updated>{esc(d)}</updated>\n'
            f'  </entry>'
        )
    upd = updated[:-1] + ":00Z" if len(updated) == 17 and updated.endswith("Z") else updated
    atom = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<feed xmlns="http://www.w3.org/2005/Atom">\n'
        '  <title>Next Effect - Actualites demoscene</title>\n'
        f'  <link href="{base}"/>\n'
        f'  <link rel="self" href="{base}feed.xml"/>\n'
        f'  <id>{base}</id>\n'
        f'  <updated>{esc(upd)}</updated>\n'
        + "\n".join(entries) + "\n</feed>\n"
    )
    (OUT.parent.parent / "feed.xml").write_text(atom, encoding="utf-8")


if __name__ == "__main__":
    main()
