"""Vérification mensuelle/hebdomadaire des liens de data/links.json et data/library.json.

Effectue une requête HEAD (ou GET léger si 405/403) avec User-Agent poli et pause de 0,5 s.
Signale les liens en erreur ET les redirections vers un autre nom de domaine (domaine racheté/détourné).
Écrit data/links-health.json (rapport informatif) et résume dans GITHUB_STEP_SUMMARY si présent.
"""
import datetime as dt
import json
import os
import pathlib
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
UA = {"User-Agent": "NextEffect-link-checker/1.0 (verification non commerciale)"}


def norm_host(url):
    return urlparse(url).netloc.lower().lstrip("www.")


def check_url(url):
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, headers=UA, method=method)
            with urllib.request.urlopen(req, timeout=12) as r:
                return r.status, r.geturl(), None
        except urllib.error.HTTPError as e:
            if method == "HEAD" and e.code in (403, 405, 501):
                continue
            return e.code, url, str(e.reason)
        except Exception as e:
            return 0, url, str(e)
    return 0, url, "Unknown"


def main():
    urls = []
    links = json.loads((DATA / "links.json").read_text(encoding="utf-8"))
    for c in links.get("categories", []):
        for l in c.get("links", []):
            urls.append(("links.json", l.get("name", ""), l.get("url", "")))
    lib = json.loads((DATA / "library.json").read_text(encoding="utf-8"))
    for i in lib.get("items", []):
        urls.append(("library.json", i.get("title", ""), i.get("url", "")))

    broken = []
    redirected = []
    for src, name, url in urls:
        if not url.startswith("http"):
            continue
        code, final_url, err = check_url(url)
        if code == 0 or code >= 400:
            broken.append({"file": src, "name": name[:80], "url": url, "status": code, "error": err})
        elif norm_host(final_url) and norm_host(final_url) != norm_host(url):
            redirected.append({"file": src, "name": name[:80], "url": url, "final_url": final_url})
        time.sleep(0.4)

    report = {
        "checked": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "total_checked": len(urls),
        "broken_count": len(broken),
        "redirected_count": len(redirected),
        "broken": broken,
        "redirected": redirected,
    }
    (DATA / "links-health.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(urls)} liens vérifiés, {len(broken)} en erreur, {len(redirected)} redirections inter-domaines.")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        lines = [
            "## Santé des liens (`check_links.py`)\n",
            f"- Liens vérifiés : **{len(urls)}**",
            f"- En erreur : **{len(broken)}**",
            f"- Redirections vers un autre domaine : **{len(redirected)}**\n",
        ]
        for r in redirected[:15]:
            lines.append(f"- Redirection `{r['file']}` : {r['name']} ({r['url']} -> {r['final_url']})")
        for b in broken[:15]:
            lines.append(f"- Erreur `{b['file']}` : {b['name']} ({b['url']}, HTTP {b['status']})")
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n\n")


if __name__ == "__main__":
    main()
