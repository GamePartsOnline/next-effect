"""Veille des graphismes de la demoscene (GFX, ExeGFX, ASCII, ANSI).

Sources publiques :
- api.pouet.net (front-page latest-released, latest-added, top-of-the-month) ;
- data/news.json (prods pouet graphiques completees via api.pouet.net/v1/prod/) ;
- 16colo.rs (flux RSS des artpacks ASCII/ANSI).

Ecrit data/gfx.json (historique conserve jusqu'a MAX_ITEMS).
Usage : python tools/veille_gfx.py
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

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "gfx.json"
NEWS = ROOT / "data" / "news.json"
UA = {"User-Agent": "NextEffect-demoscene-journal/1.0 (veille non commerciale)"}
MAX_ITEMS = 240
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u26FF\u2700-\u27BF]")
SHOT = re.compile(r"^https://content\.pouet\.net/files/screenshots/\d+/\d+\.(gif|png|jpe?g)$")
GFX_TYPES = {"graphics", "4k-exegfx", "256b-exegfx", "1k-exegfx", "ascii", "ansi", "artpack", "ascii/collection"}


def clean_str(s):
    return EMOJI.sub("", s or "").replace("\u2014", "-").strip()


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "replace")


def is_gfx(types):
    return any((t or "").lower() in GFX_TYPES or any(k in (t or "").lower() for k in ("gfx", "graphics", "ascii", "ansi")) for t in (types or []))


def prod_to_item(p):
    pid = p.get("id")
    if not pid:
        return None
    types = p.get("types") or []
    if not is_gfx(types):
        return None
    groups = ", ".join(clean_str(g.get("name")) for g in (p.get("groups") or []) if g.get("name"))
    placings = p.get("placings") or []
    party_obj = p.get("party") or (placings[0].get("party") if placings else {}) or {}
    party = party_obj.get("name") or ""
    year = str(p.get("party_year") or (placings[0].get("year") if placings else "") or (p.get("releaseDate") or "")[:4] or "")
    shot = p.get("screenshot") or ""
    valid_shot = shot if SHOT.match(shot) else ""
    if valid_shot:
        credit = f"Image : {groups}, via pouet.net" if groups else "Image : auteur non précisé, via pouet.net"
    else:
        credit = "Source : pouet.net"
    return {
        "url": f"https://www.pouet.net/prod.php?which={pid}",
        "name": clean_str(p.get("name")),
        "group": groups,
        "party": clean_str(party),
        "year": year,
        "type": ", ".join(clean_str(t) for t in types),
        "date": (p.get("releaseDate") or p.get("addedDate") or "")[:10],
        "screenshot": valid_shot,
        "source": "pouet.net",
        "credit": credit,
    }


def pouet_gfx():
    for ep in ("latest-released", "latest-added", "top-of-the-month"):
        try:
            data = json.loads(fetch(f"https://api.pouet.net/v1/front-page/{ep}/"))
            for p in data.get("prods") or []:
                item = prod_to_item(p)
                if item:
                    yield item
        except Exception:
            pass
        time.sleep(0.5)

    found_ids = []
    queries = (
        "exegfx", "graphics", "pixel", "ansi", "ascii", "artpack",
        "4k", "256b", "revision", "assembly", "evoke", "c64", "amiga", "zx",
    )
    for q in queries:
        try:
            data = json.loads(fetch(f"https://api.pouet.net/v1/search/prod/?q={q}"))
            res = data.get("results") or {}
            prods = res.values() if isinstance(res, dict) else res
            for p in list(prods)[:80]:
                if p.get("id") and is_gfx(p.get("types")):
                    found_ids.append(str(p["id"]))
        except Exception:
            pass
        time.sleep(0.25)

    known_with_shot = set()
    if OUT.exists():
        try:
            for it in json.loads(OUT.read_text(encoding="utf-8")).get("items", []):
                if it.get("screenshot"):
                    m = re.search(r"which=(\d+)", it.get("url", ""))
                    if m:
                        known_with_shot.add(m.group(1))
        except Exception:
            pass

    todo = [pid for pid in dict.fromkeys(found_ids) if pid not in known_with_shot][:80]
    for pid in todo:
        try:
            p = json.loads(fetch(f"https://api.pouet.net/v1/prod/?id={pid}")).get("prod", {})
            item = prod_to_item(p)
            if item and item.get("screenshot"):
                yield item
        except Exception:
            pass
        time.sleep(0.15)

    if NEWS.exists():
        ndata = json.loads(NEWS.read_text(encoding="utf-8"))
        for it in ndata.get("items", []):
            if it.get("kind") != "prod" or not is_gfx([it.get("type", "")]):
                continue
            m = re.search(r"which=(\d+)", it.get("url", ""))
            if not m:
                continue
            try:
                p = json.loads(fetch(f"https://api.pouet.net/v1/prod/?id={m.group(1)}")).get("prod", {})
                item = prod_to_item(p)
                if item:
                    yield item
            except Exception:
                pass
            time.sleep(0.5)


def sixteen_colors():
    for feed_url in ("https://16colo.rs/rss/releases", "https://16colo.rs/rss/uploads"):
        try:
            root = ET.fromstring(fetch(feed_url))
        except Exception:
            continue
        for it in root.findall(".//item")[:20]:
            title = clean_str(it.findtext("title"))
            link = (it.findtext("link") or "").strip()
            pub = (it.findtext("pubDate") or "").strip()
            if not (title and link.startswith("https://16colo.rs/")):
                continue
            date = ""
            try:
                date = email.utils.parsedate_to_datetime(pub).astimezone(dt.timezone.utc).strftime("%Y-%m-%d")
            except Exception:
                pass
            yield {
                "url": link,
                "name": title,
                "group": "",
                "party": "",
                "year": date[:4],
                "type": "ASCII / ANSI",
                "date": date,
                "screenshot": "",
                "source": "16colo.rs",
                "credit": "Source : 16colo.rs",
            }


def zxart_gfx():
    try:
        root = ET.fromstring(fetch("https://zxart.ee/rss/eng/"))
    except Exception:
        return
    for it in root.findall(".//item"):
        title = clean_str(it.findtext("title"))
        link = (it.findtext("link") or "").strip()
        pub = (it.findtext("pubDate") or "").strip()
        if not (title and link.startswith("https://zxart.ee/")):
            continue
        # Exclut les adaptations de jeux pour garder les graphismes et oeuvres d'auteurs
        if title.startswith("Release:") or "/soft/" in link:
            continue
        date = ""
        try:
            date = email.utils.parsedate_to_datetime(pub).astimezone(dt.timezone.utc).strftime("%Y-%m-%d")
        except Exception:
            pass
        yield {
            "url": link,
            "name": title,
            "group": "",
            "party": "",
            "year": date[:4],
            "type": "ZX Spectrum GFX",
            "date": date,
            "screenshot": "",
            "source": "zxart.ee",
            "credit": "Source : zxart.ee",
        }


def csdb_gfx():
    try:
        root = ET.fromstring(fetch("https://csdb.dk/rss/latestadditions.php?type=release"))
    except Exception:
        return
    for it in root.findall(".//item"):
        title = clean_str(it.findtext("title"))
        link = (it.findtext("link") or "").strip()
        desc = clean_str(it.findtext("description"))
        if not (title and link.startswith("https://csdb.dk/")):
            continue
        low = (title + " " + desc).lower()
        if "[2sid]" in low or "[sid]" in low or "sid" in low.split() or "grabber" in low:
            continue
        if re.search(r"\+\d|\+\s", title):
            continue
        if not any(k in low for k in ("gfx", "graphics", "petscii", "hires", "multicolor", "koala", "fli")):
            continue
        date = ""
        try:
            date = email.utils.parsedate_to_datetime((it.findtext("pubDate") or "").strip()).astimezone(dt.timezone.utc).strftime("%Y-%m-%d")
        except Exception:
            pass
        yield {
            "url": link,
            "name": title,
            "group": "",
            "party": "",
            "year": date[:4],
            "type": "C64 GFX",
            "date": date,
            "screenshot": "",
            "source": "csdb.dk",
            "credit": "Source : csdb.dk",
        }


def main():
    old = {}
    if OUT.exists():
        old = {i["url"]: i for i in json.loads(OUT.read_text(encoding="utf-8")).get("items", [])}
    for src in (pouet_gfx, sixteen_colors, zxart_gfx, csdb_gfx):
        for item in src():
            old[item["url"]] = item
    items = sorted(old.values(), key=lambda i: (bool(i.get("screenshot")), i.get("date", ""), i.get("name", "")), reverse=True)[:MAX_ITEMS]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({
        "checked": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "items": items,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(items)} graphismes enregistres dans {OUT}")


if __name__ == "__main__":
    main()
