"""Agent de recherche automatique en ligne pour Next Effect.

Explore un echantillon de sites de data/links.json, les flux techniques et les API publiques :
- decouvre les flux RSS/Atom non suivis dans tools/veille_news.py ;
- repere de nouveaux liens externes demoscene verifies HTTP 200 ;
- teste si les liens http:// de links.json supportent desormais HTTPS ;
- surveille les nouveaux articles de fond (Ctrl-Alt-Test, Demofox, CyborgJeff, Fabien Sanglard) ;
- suit les annonces UNESCO / patrimoine immateriel (news.scene.org, Art of Coding) ;
- detecte de nouveaux seminaires media.ccc.de absents de data/library.json.

Ecrit data/research.json et un resume dans GITHUB_STEP_SUMMARY si present.
"""
import datetime as dt
import html
import json
import os
import pathlib
import random
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from urllib.parse import urljoin, urlparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
UA = {"User-Agent": "NextEffect-ResearchAgent/1.0 (exploration hebdomadaire non commerciale)"}
IGNORE_HOSTS = {
    "facebook.com", "twitter.com", "x.com", "instagram.com", "tiktok.com",
    "linkedin.com", "youtube.com", "youtu.be", "discord.gg", "discord.com",
    "twitch.tv", "github.com", "bsky.app", "mastodon.social", "fonts.googleapis.com",
    "wordpress.org", "w3.org", "creativecommons.org", "en.wikipedia.org",
    "gmpg.org", "statcounter.com", "activatejavascript.org", "feeds.feedburner.com",
}
TECH_BLOGS = {
    "Ctrl-Alt-Test": "https://www.ctrl-alt-test.fr/feed/",
    "Demofox": "https://blog.demofox.org/feed/",
    "Les Mondes de CyborgJeff": "https://www.lesmondesdecyborgjeff.be/feed/",
    "Fabien Sanglard": "https://fabiensanglard.net/rss.xml",
}
HERITAGE_RE = re.compile(r"\b(unesco|intangible|heritage|patrimoine|kulturerbe|immateriel)\b", re.I)
SAMPLE_SIZE = 10


def fetch(url, timeout=10):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.geturl(), r.read(131072).decode("utf-8", "replace")


def extract_title(body):
    m = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
    return html.unescape(" ".join(m.group(1).split()))[:120] if m else ""


def check_https_upgrades(all_sites):
    upgradable = []
    for name, u in all_sites:
        if not u.startswith("http://"):
            continue
        https_u = "https://" + u[7:]
        try:
            st, final_u, _ = fetch(https_u, timeout=8)
            if st == 200 and final_u.startswith("https://"):
                upgradable.append({"name": name, "http_url": u, "https_url": final_u})
        except Exception:
            pass
        time.sleep(0.2)
    return upgradable


def check_tech_articles(known_lib_urls):
    found = []
    for source, feed_url in TECH_BLOGS.items():
        try:
            _, _, xml_raw = fetch(feed_url, timeout=10)
            root = ET.fromstring(xml_raw)
        except Exception:
            continue
        entries = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
        for it in entries[:6]:
            if it.tag.endswith("entry"):
                title = html.unescape((it.findtext("{http://www.w3.org/2005/Atom}title") or "").strip())
                lk = it.find("{http://www.w3.org/2005/Atom}link")
                link = (lk.attrib.get("href") if lk is not None else "") or ""
            else:
                title = html.unescape((it.findtext("title") or "").strip())
                link = (it.findtext("link") or "").strip()
            if link and link.rstrip("/").lower() not in known_lib_urls:
                found.append({"source": source, "title": title[:120], "url": link})
        time.sleep(0.2)
    return found


def check_heritage_news(known_lib_urls):
    alerts = []
    try:
        _, _, raw = fetch("https://news.scene.org/feeds/json/", timeout=10)
        for it in json.loads(raw).get("items", [])[:30]:
            title = it.get("title", "")
            u = (it.get("url") or "").strip()
            if u and u.rstrip("/").lower() not in known_lib_urls and HERITAGE_RE.search(title + " " + (it.get("content_text") or "")):
                alerts.append({"source": "news.scene.org", "title": title[:120], "url": u})
    except Exception:
        pass
    try:
        _, _, body = fetch("https://demoscene-the-art-of-coding.net", timeout=10)
        for href, txt in re.findall(r"<a[^>]+href=[\"'](https?://[^\"'#]+)[\"'][^>]*>(.*?)</a>", body, re.I | re.S):
            clean_txt = " ".join(re.sub(r"<[^>]+>", " ", html.unescape(txt)).split())
            if href.rstrip("/").lower() not in known_lib_urls and HERITAGE_RE.search(clean_txt + " " + href):
                alerts.append({"source": "Art of Coding", "title": clean_txt[:120] or href, "url": href})
    except Exception:
        pass
    return alerts[:15]


def write_summary(report):
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    lines = [
        f"## Agent de recherche automatique (`{report['checked']}`)\n",
        f"- Sites explorés : **{report['explored_count']}**",
        f"- Nouveaux flux RSS/Atom : **{len(report['new_feeds'])}**",
        f"- Nouveaux sites candidats (`200 OK`) : **{len(report['candidate_sites'])}**",
        f"- Liens `http://` prêts pour HTTPS : **{len(report['https_ready'])}**",
        f"- Nouveaux articles techniques : **{len(report['new_articles'])}**",
        f"- Alertes patrimoine / UNESCO : **{len(report['heritage_alerts'])}**",
        f"- Nouveaux séminaires `media.ccc.de` : **{len(report['new_seminars'])}**\n",
    ]
    for title, key, fmt in [
        ("Nouveaux flux RSS", "new_feeds", lambda x: f"- {x['source']} : {x['feed_url']}"),
        ("Sites candidats (200 OK)", "candidate_sites", lambda x: f"- {x['title'] or x['url']} ({x['url']}), trouvé sur {x['found_on']}"),
        ("Passages HTTPS possibles", "https_ready", lambda x: f"- {x['name']} : `{x['http_url']}` -> `{x['https_url']}`"),
        ("Nouveaux articles techniques", "new_articles", lambda x: f"- [{x['source']}] {x['title']} ({x['url']})"),
        ("Alertes patrimoine / UNESCO", "heritage_alerts", lambda x: f"- [{x['source']}] {x['title']} ({x['url']})"),
        ("Nouveaux séminaires media.ccc.de", "new_seminars", lambda x: f"- {x['date']} [{x['lang']}] {x['title']} ({x['url']})"),
    ]:
        items = report.get(key) or []
        if items:
            lines.append(f"### {title}")
            lines.extend(fmt(i) for i in items[:10])
            lines.append("")
    with open(summary_path, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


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

        for raw_u in re.findall(r"<a[^>]+href=[\"'](https?://[^\"'#\s]+)[\"']", body, re.I):
            u = html.unescape(raw_u.strip())
            if re.search(r"\.(css|js|ico|png|jpe?g|gif|svg|xml|rss)(\?|$)", u, re.I):
                continue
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
        "https_ready": check_https_upgrades(all_sites),
        "new_articles": check_tech_articles(known_lib_urls),
        "heritage_alerts": check_heritage_news(known_lib_urls),
        "new_seminars": new_seminars[:20],
    }
    (DATA / "research.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    write_summary(report)
    print(
        f"Recherche terminee : {len(explored)} sites explores, "
        f"{len(found_feeds)} flux, {len(candidate_links)} candidats, "
        f"{len(report['https_ready'])} HTTPS prets, {len(report['new_articles'])} articles, "
        f"{len(report['heritage_alerts'])} alertes patrimoine, {len(new_seminars)} seminaires."
    )


if __name__ == "__main__":
    main()
