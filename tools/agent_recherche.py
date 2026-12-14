"""Agent de recherche automatique en ligne pour Next Effect.

Explore un echantillon de sites de data/links.json et l'API media.ccc.de :
- decouvre les flux RSS/Atom non suivis dans tools/veille_news.py ;
- repere de nouveaux liens externes demoscene verifies HTTP 200 ;
- detecte de nouveaux seminaires media.ccc.de absents de data/library.json.

Ecrit data/research.json. Concu pour tourner automatiquement sur GitHub Actions.
"""
import datetime as dt
import html
import json
import pathlib
import random
import re
import time
import urllib.request
from urllib.parse import urljoin, urlparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
UA = {"User-Agent": "NextEffect-ResearchAgent/1.0 (exploration hebdomadaire non commerciale)"}
IGNORE_HOSTS = {
    "facebook.com", "twitter.com", "x.com", "instagram.com", "tiktok.com",
    "linkedin.com", "youtube.com", "youtu.be", "discord.gg", "discord.com",
    "twitch.tv", "github.com", "bsky.app", "mastodon.social", "fonts.googleapis.com",
    "wordpress.org", "w3.org", "creativecommons.org", "en.wikipedia.org",
}
SAMPLE_SIZE = 10


def fetch(url, timeout=10):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.geturl(), r.read(131072).decode("utf-8", "replace")


def extract_title(body):
    m = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
    return html.unescape(" ".join(m.group(1).split()))[:120] if m else ""


def main():
    links_data = json.loads((DATA / "links.json").read_text(encoding="utf-8"))
    lib_data = json.loads((DATA / "library.json").read_text(encoding="utf-8"))
    news_py = (ROOT / "tools" / "veille_news.py").read_text(encoding="utf-8")

    known_hosts = set()
    all_sites = []
    for c in links_data.get("categories", []):
        for l in c.get("links", []):
            u = l.get("url", "")
            if u.startswith("http"):
                known_hosts.add(urlparse(u).netloc.lower().lstrip("www."))
                all_sites.append((l.get("name", ""), u))

    known_lib_urls = {i.get("url", "").rstrip("/").lower() for i in lib_data.get("items", [])}

    found_feeds = []
    candidate_links = []
    seen_feeds = set()
    seen_candidates = set()

    sample = random.sample(all_sites, min(SAMPLE_SIZE, len(all_sites)))
    explored = []
    for name, url in sample:
        explored.append({"name": name, "url": url})
        try:
            _, base, body = fetch(url)
        except Exception:
            time.sleep(0.3)
            continue

        base_host = urlparse(base).netloc.lower().lstrip("www.")

        # 1. Flux RSS / Atom annonces dans <link rel="alternate">
        for tag in re.findall(r"<link[^>]+rel=[\"']alternate[\"'][^>]*>", body, re.I):
            if not re.search(r"(rss\+xml|atom\+xml)", tag, re.I):
                continue
            hm = re.search(r"href=[\"']([^\"']+)[\"']", tag, re.I)
            if not hm:
                continue
            f_url = urljoin(base, html.unescape(hm.group(1).strip()))
            if f_url not in seen_feeds and f_url not in news_py and f_url.startswith("http"):
                seen_feeds.add(f_url)
                found_feeds.append({"source": name, "feed_url": f_url})

        # 2. Liens externes vers des domaines inconnus
        for raw_u in re.findall(r"href=[\"'](https?://[^\"'#\s]+)[\"']", body, re.I):
            u = html.unescape(raw_u.strip())
            h = urlparse(u).netloc.lower().lstrip("www.")
            if not h or h == base_host or h in known_hosts or h in IGNORE_HOSTS or h in seen_candidates:
                continue
            seen_candidates.add(h)
            if len(candidate_links) >= 20:
                continue
            try:
                st, final_u, c_body = fetch(u, timeout=8)
                final_h = urlparse(final_u).netloc.lower().lstrip("www.")
                if st == 200 and final_h == h:
                    candidate_links.append({
                        "found_on": name,
                        "url": final_u,
                        "title": extract_title(c_body),
                    })
            except Exception:
                pass
            time.sleep(0.3)
        time.sleep(0.4)

    # 3. Nouveaux seminaires sur media.ccc.de absents de library.json
    new_seminars = []
    try:
        _, _, raw_ccc = fetch("https://api.media.ccc.de/public/events/search?q=demoscene", timeout=12)
        for ev in json.loads(raw_ccc).get("events") or []:
            u = (ev.get("frontend_link") or "").strip()
            if u and u.rstrip("/").lower() not in known_lib_urls:
                new_seminars.append({
                    "title": ev.get("title", ""),
                    "date": (ev.get("release_date") or "")[:10],
                    "lang": ev.get("original_language", ""),
                    "url": u,
                })
    except Exception:
        pass

    report = {
        "checked": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "explored_count": len(explored),
        "explored": explored,
        "new_feeds": found_feeds[:20],
        "candidate_sites": candidate_links[:20],
        "new_seminars": new_seminars[:20],
    }
    (DATA / "research.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(
        f"Recherche terminee : {len(explored)} sites explores, "
        f"{len(found_feeds)} flux, {len(candidate_links)} candidats, {len(new_seminars)} seminaires."
    )


if __name__ == "__main__":
    main()
