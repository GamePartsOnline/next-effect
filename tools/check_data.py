"""Contrôle qualité des fichiers JSON du site Next Effect.

Vérifie l'intégrité des schémas, l'unicité des identifiants et URL,
la cohérence des dates et l'absence d'emojis ou de tirets cadratins.
Écrit data/health.json. Retourne 1 si une erreur bloquante est détectée.
"""
import datetime as dt
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u26FF\u2700-\u27BF]")


def check_text(val, file_name, item_id, errors):
    if not isinstance(val, str):
        return
    if "\ufffd" in val:
        errors.append({"file": file_name, "id": item_id, "rule": "utf8", "detail": "Caractère de remplacement U+FFFD"})
    if "\u2014" in val:
        errors.append({"file": file_name, "id": item_id, "rule": "no-em-dash", "detail": "Tiret cadratin interdit"})
    if EMOJI.search(val):
        errors.append({"file": file_name, "id": item_id, "rule": "no-emoji", "detail": "Emoji interdit"})


def main():
    errors = []
    warnings = []
    today = dt.date.today().isoformat()

    # 1. parties.json
    p_path = DATA / "parties.json"
    if p_path.exists():
        pdata = json.loads(p_path.read_text(encoding="utf-8"))
        seen_ids, seen_urls = set(), set()
        for ev in pdata.get("events", []):
            eid = ev.get("id", "")
            url = ev.get("url", "")
            if eid in seen_ids:
                errors.append({"file": "parties.json", "id": eid, "rule": "unique-id", "detail": "ID en double"})
            seen_ids.add(eid)
            if url in seen_urls:
                errors.append({"file": "parties.json", "id": eid, "rule": "unique-url", "detail": f"URL en double : {url}"})
            seen_urls.add(url)
            if ev.get("start", "") > ev.get("end", ""):
                errors.append({"file": "parties.json", "id": eid, "rule": "date-order", "detail": f"{ev.get('start')} > {ev.get('end')}"})
            if not ev.get("online") and not ev.get("cc"):
                warnings.append({"file": "parties.json", "id": eid, "rule": "missing-cc", "detail": "Pays manquant sur partie physique"})
            check_text(ev.get("name", ""), "parties.json", eid, errors)
            check_text(ev.get("city", ""), "parties.json", eid, errors)

    # 2. news.json
    n_path = DATA / "news.json"
    if n_path.exists():
        ndata = json.loads(n_path.read_text(encoding="utf-8"))
        seen_urls = set()
        latest_video = ""
        for it in ndata.get("items", []):
            url = it.get("url", "")
            if url in seen_urls:
                errors.append({"file": "news.json", "id": url, "rule": "unique-url", "detail": "URL en double"})
            seen_urls.add(url)
            if it.get("kind") == "video":
                d = it.get("date", "")
                if d > latest_video:
                    latest_video = d
                if it.get("channel") == "Evoke" and d < "2020":
                    errors.append({"file": "news.json", "id": url, "rule": "evoke-channel", "detail": "Ancienne fausse vidéo Evoke"})
            check_text(it.get("title", ""), "news.json", url, errors)
            check_text(it.get("summary", ""), "news.json", url, errors)
        if latest_video:
            age = (dt.date.today() - dt.date.fromisoformat(latest_video[:10])).days
            if age > 180:
                warnings.append({"file": "news.json", "id": "videos", "rule": "stale-videos", "detail": f"Dernière vidéo âgée de {age} jours"})

    # 3. library.json
    lib_path = DATA / "library.json"
    if lib_path.exists():
        ldata = json.loads(lib_path.read_text(encoding="utf-8"))
        seen_urls = set()
        for it in ldata.get("items", []):
            url = it.get("url", "")
            if url in seen_urls:
                errors.append({"file": "library.json", "id": url, "rule": "unique-url", "detail": "URL en double"})
            seen_urls.add(url)
            if not it.get("fr") or not it.get("en"):
                errors.append({"file": "library.json", "id": url, "rule": "bilingual", "detail": "Description FR ou EN manquante"})
            if it.get("date", "")[:10] > today:
                warnings.append({"file": "library.json", "id": url, "rule": "future-date", "detail": f"Date future : {it.get('date')}"})
            for k in ("title", "t_fr", "t_en", "fr", "en", "source"):
                check_text(it.get(k, ""), "library.json", url, errors)

    # 4. links.json
    lnk_path = DATA / "links.json"
    if lnk_path.exists():
        kdata = json.loads(lnk_path.read_text(encoding="utf-8"))
        seen_urls = set()
        for cat in kdata.get("categories", []):
            for it in cat.get("links", []):
                url = it.get("url", "")
                if url in seen_urls:
                    warnings.append({"file": "links.json", "id": url, "rule": "unique-url", "detail": "URL en double"})
                seen_urls.add(url)
                if url.startswith("http://"):
                    warnings.append({"file": "links.json", "id": url, "rule": "http-only", "detail": "Lien en HTTP non chiffré"})
                for k in ("name", "name_en", "fr", "en"):
                    check_text(it.get(k, ""), "links.json", url, errors)

    # 5. gfx.json, code.json, music.json
    for fname in ("gfx.json", "code.json", "music.json"):
        g_path = DATA / fname
        if g_path.exists():
            gdata = json.loads(g_path.read_text(encoding="utf-8"))
            seen_urls = set()
            for it in gdata.get("items", []):
                url = it.get("url", "")
                if url in seen_urls:
                    errors.append({"file": fname, "id": url, "rule": "unique-url", "detail": "URL en double"})
                seen_urls.add(url)
                if not it.get("credit"):
                    errors.append({"file": fname, "id": url, "rule": "missing-credit", "detail": "Credit manquant"})
                for k in ("name", "group", "party", "credit"):
                    check_text(it.get(k, ""), fname, url, errors)

    health = {
        "checked": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "errors": errors,
        "warnings": warnings,
    }
    (DATA / "health.json").write_text(json.dumps(health, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Contrôle terminé : {len(errors)} erreur(s), {len(warnings)} avertissement(s).")
    if errors:
        for e in errors:
            print("ERREUR:", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
