"""Veille des productions Code et Musique de la demoscene.

Sources publiques :
- api.pouet.net (front-page latest-released, latest-added, top-of-the-month) ;
- data/news.json (prods pouet completees via api.pouet.net/v1/prod/).

Ecrit data/code.json et data/music.json (historique conserve jusqu'a MAX_ITEMS).
Usage : python tools/veille_disciplines.py
"""
import datetime as dt
import json
import pathlib
import re
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
NEWS = DATA / "news.json"
UA = {"User-Agent": "NextEffect-demoscene-journal/1.0 (veille non commerciale)"}
MAX_ITEMS = 240
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u26FF\u2700-\u27BF]")
SHOT = re.compile(r"^https://content\.pouet\.net/files/screenshots/\d+\/\d+\.(gif|png|jpe?g)$")

CODE_TYPES = {
    "demo", "64k", "4k", "1k", "8k", "16k", "32k", "40k", "512b", "256b", "128b", "64b", "32b",
    "intro", "cracktro", "bbstro", "dentro", "invitation", "demopack", "fastdemo", "wild",
    "procedural graphics", "shader", "live-coding",
}
MUSIC_KEYS = ("music", "chip", "sound", "audio", "synth", "tracker")


def clean_str(s):
    return EMOJI.sub("", s or "").replace("\u2014", "-").strip()


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "replace")


def classify(types):
    lows = [(t or "").lower() for t in (types or [])]
    is_music = any(any(k in t for k in MUSIC_KEYS) for t in lows)
    is_code = any(t in CODE_TYPES for t in lows)
    return is_code, is_music


def prod_to_item(p):
    pid = p.get("id")
    if not pid:
        return None
    types = p.get("types") or []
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


def collect_pouet():
    code_items, music_items = [], []
    seen_ids = set()

    def handle_prod(p):
        pid = p.get("id")
        if not pid or pid in seen_ids:
            return
        seen_ids.add(pid)
        is_code, is_music = classify(p.get("types"))
        if not (is_code or is_music):
            return
        item = prod_to_item(p)
        if not item:
            return
        if is_code:
            code_items.append(item)
        if is_music:
            music_items.append(item)

    for ep in ("latest-released", "latest-added", "top-of-the-month"):
        try:
            data = json.loads(fetch(f"https://api.pouet.net/v1/front-page/{ep}/"))
            for p in data.get("prods") or []:
                handle_prod(p)
        except Exception:
            pass
        time.sleep(0.5)

    # Recherche ciblee pour garantir des sorties musicales avec captures
    music_ids = []
    for q in ("music", "soundtrack", "chiptune", "sid"):
        try:
            data = json.loads(fetch(f"https://api.pouet.net/v1/search/prod/?q={q}"))
            res = data.get("results") or {}
            prods = res.values() if isinstance(res, dict) else res
            for p in list(prods)[:40]:
                _, is_m = classify(p.get("types"))
                if is_m and p.get("id"):
                    music_ids.append(str(p["id"]))
        except Exception:
            pass
        time.sleep(0.3)

    for pid in list(dict.fromkeys(music_ids))[:25]:
        if pid in seen_ids:
            continue
        try:
            d = json.loads(fetch(f"https://api.pouet.net/v1/prod/?id={pid}"))
            if d.get("prod"):
                handle_prod(d["prod"])
        except Exception:
            pass
        time.sleep(0.2)

    # Recherche ciblee pour inclure des productions shaders / GLSL / live coding avec captures
    shader_ids = []
    for q in ("shader", "showdown", "glsl"):
        try:
            data = json.loads(fetch(f"https://api.pouet.net/v1/search/prod/?q={q}"))
            res = data.get("results") or {}
            prods = res.values() if isinstance(res, dict) else res
            for p in list(prods)[:40]:
                is_c, _ = classify(p.get("types"))
                if is_c and p.get("id"):
                    shader_ids.append(str(p["id"]))
        except Exception:
            pass
        time.sleep(0.3)

    for pid in list(dict.fromkeys(shader_ids))[:25]:
        if pid in seen_ids:
            continue
        try:
            d = json.loads(fetch(f"https://api.pouet.net/v1/prod/?id={pid}"))
            if d.get("prod"):
                handle_prod(d["prod"])
        except Exception:
            pass
        time.sleep(0.2)

    if NEWS.exists():
        try:
            news = json.loads(NEWS.read_text(encoding="utf-8"))
            for it in news.get("items") or []:
                if it.get("kind") != "prod":
                    continue
                m = re.search(r"which=(\d+)", it.get("url") or "")
                if not m or m.group(1) in seen_ids:
                    continue
                try:
                    d = json.loads(fetch(f"https://api.pouet.net/v1/prod/?id={m.group(1)}"))
                    if d.get("prod"):
                        handle_prod(d["prod"])
                except Exception:
                    pass
                time.sleep(0.3)
        except Exception:
            pass

    return code_items, music_items


def merge_and_save(out_path, fresh_items):
    old = []
    if out_path.exists():
        try:
            old = json.loads(out_path.read_text(encoding="utf-8")).get("items") or []
        except Exception:
            old = []
    by_url = {}
    for it in old + fresh_items:
        u = it.get("url")
        if u and it.get("name"):
            by_url[u] = it
    merged = sorted(by_url.values(), key=lambda i: (bool(i.get("screenshot")), i.get("date") or ""), reverse=True)[:MAX_ITEMS]
    out_path.write_text(
        json.dumps(
            {
                "checked": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
                "count": len(merged),
                "items": merged,
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    return len(merged)


def main():
    code_items, music_items = collect_pouet()
    n_code = merge_and_save(DATA / "code.json", code_items)
    n_music = merge_and_save(DATA / "music.json", music_items)
    print(f"code.json: {n_code} elements | music.json: {n_music} elements")


if __name__ == "__main__":
    main()
