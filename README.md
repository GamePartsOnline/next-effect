# Next Effect

**FR** | [EN](#english)

> La démoscène, effet après effet.

Site en ligne : https://gamepartsonline.github.io/next-effect/

## Le projet

Next Effect explique ce qu'est la démoscène : une communauté internationale d'artistes numériques, née au milieu des années 1980, qui crée des démos, des programmes produisant en temps réel images, animations et musique. Le site est un exercice réalisé sur la démoscène. Il n'a aucun lien avec scene.org, pouet.net, demoparty.net ni avec les organisateurs des parties citées.

Le site n'a aucun but commercial : il est fait pour le partage, sans publicité ni collecte de données.

Le site est bilingue (bouton FR / EN) et propose un thème clair et un thème sombre.

## Les pages

| Page | Contenu |
|---|---|
| `index.html` | Accueil : manifeste, repères, productions de référence en rotation, aperçus Code/Musique/GFX, recherche globale |
| `journal.html` | Journal de bord des demoparties (15 prochains jours et calendrier complet), filtres et pagination |
| `actualites.html` | Actualités de news.scene.org, flux RSS, vidéos des parties et dernières sorties de pouet.net |
| `annuaire.html` | Annuaire de plus de 100 sites vérifiés, classés de A à Z, avec rubrique IRC, SceneNet & BBS |
| `categories.html` | Explication des catégories de compétition (compos) et règle No-AI |
| `code.html`, `music.html`, `gfx.html` | Galeries filtrées et paginées par discipline |
| `bibliotheque.html` | Bibliothèque de plus de 90 références vérifiées (presse, thèses, séminaires, podcasts, rapports) |
| `glossaire.html` | Histoire de la démoscène (1982-2026), glossaire, machines emblématiques et patrimoine |
| `newbies.html` | Guide pour débuter dans la démoscène (pourquoi, comment, conseils et règles) |
| `historique.html` | Journal discret des ajouts et évolutions du site (lien en pied de page) |

Les effets visuels (plasma, tunnel, champ d'étoiles, barres de couleurs) sont calculés en direct par le navigateur. Seule exception : sur la page Actualités, les images des productions sont affichées depuis pouet.net (lien direct, sans copie), avec le nom de leur auteur et un lien vers leur fiche.

## Mise à jour automatique

Deux tâches GitHub Actions tournent automatiquement sans aucune exécution locale :
- `.github/workflows/veille.yml` chaque jour à 05:23 UTC : met à jour `data/parties.json`, `data/news.json`, `data/gfx.json`, `data/code.json`, `data/music.json`, `data/health.json`, `data/xref.json` et `feed.xml`.
- `.github/workflows/recherche.yml` chaque dimanche à 06:15 UTC : explore de nouveaux sites/flux/séminaires et contrôle la santé des liens dans `data/research.json` et `data/links-health.json`.

GitHub Pages republie ensuite automatiquement le site.

## Travailler en local

Il faut Python 3 et pnpm.

```bash
pnpm run dev      # serveur local sur http://localhost:4321
pnpm run veille   # met à jour le journal des parties et les actualités
pnpm run build    # réassemble journal, actualités et annuaire après une modification
pnpm run og       # refait l'image de partage img/og-demoscene.png
```

Pour modifier le menu ou le pied de page : changer `index.html`, recopier le bloc dans `tools/parts/`, puis lancer `pnpm run build`. Les sites de l'annuaire sont dans `data/links.json`.

## Technique

- HTML, CSS et JavaScript sans framework ; Bootstrap 5.3 et Font Awesome 6.5 par CDN, avec empreintes d'intégrité (SRI)
- Politique de sécurité du contenu (CSP) en balise meta, `security.txt`
- Respect de l'option « réduire les animations », navigation au clavier, cibles de 44 px, aucun défilement horizontal
- Méta description, Open Graph, Twitter Card, données structurées JSON-LD, URL canonique

## Sources

Les sources des textes sont listées dans la rubrique « Articles et sources » de l'annuaire.

---

<a id="english"></a>

# Next Effect

[FR](#next-effect) | **EN**

> The demoscene, effect after effect.

Live site: https://gamepartsonline.github.io/next-effect/

## The project

Next Effect explains the demoscene: an international community of digital artists that emerged in the mid-1980s and creates demos, programs that generate images, animation and music in real time. It is an independent, non-commercial entry point about the demoscene. It is not affiliated with scene.org, pouet.net, demoparty.net or the organisers of the parties mentioned.

The site has no commercial purpose: it is made for sharing, with no ads and no data collection.

The site is bilingual (FR / EN switch) and offers a light and a dark theme.

## Pages

| Page | Content |
|---|---|
| `index.html` | Home: manifesto, milestones, rotating landmark productions, Code/Music/GFX previews, global search |
| `journal.html` | Demoparty log (next 15 days and full calendar), with filters and pagination |
| `actualites.html` | News from news.scene.org, RSS feeds, party videos and latest releases on pouet.net |
| `annuaire.html` | Directory of over 100 verified websites sorted A to Z, including IRC, SceneNet & BBS |
| `categories.html` | Guide to competition categories (compos) and the No-AI rule |
| `code.html`, `music.html`, `gfx.html` | Filtered and paginated galleries by discipline |
| `bibliotheque.html` | Library of over 90 verified references (press, papers, seminars, podcasts, official reports) |
| `glossaire.html` | History of the demoscene (1982-2026), glossary, iconic hardware and heritage |
| `newbies.html` | Getting started guide (why join, how to start, practical tips and scene etiquette) |
| `historique.html` | Discrete changelog of additions and updates (linked in the footer) |

Visual effects (plasma, tunnel, starfield, raster bars) are computed live by the browser. One exception: on the News page, release images are shown from pouet.net (direct link, no copy), with their author's name and a link to their page.

## Automatic updates

Two GitHub Actions jobs run automatically without any local execution:
- `.github/workflows/veille.yml` daily at 05:23 UTC: updates `data/parties.json`, `data/news.json`, `data/gfx.json`, `data/code.json`, `data/music.json`, `data/health.json`, `data/xref.json` and `feed.xml`.
- `.github/workflows/recherche.yml` every Sunday at 06:15 UTC: discovers new sites/feeds/seminars and checks link health in `data/research.json` and `data/links-health.json`.

GitHub Pages then republishes the site automatically.

## Local development

Requires Python 3 and pnpm.

```bash
pnpm run dev      # local server on http://localhost:4321
pnpm run veille   # refresh the party log and the news
pnpm run build    # rebuild the log, news and directory pages after a change
pnpm run og       # regenerate the share image img/og-demoscene.png
```

To change the menu or footer: edit `index.html`, copy the block into `tools/parts/`, then run `pnpm run build`. Directory entries live in `data/links.json`.

## Tech

- Plain HTML, CSS and JavaScript; Bootstrap 5.3 and Font Awesome 6.5 from CDN with Subresource Integrity
- Content Security Policy meta tag, `security.txt`
- Honours "reduce motion", keyboard navigation, 44 px targets, no horizontal scrolling
- Meta description, Open Graph, Twitter Card, JSON-LD structured data, canonical URL

## Sources

Sources for the texts are listed in the "Articles and sources" section of the directory.
