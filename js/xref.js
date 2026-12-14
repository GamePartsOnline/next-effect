/* Liens croisés : lit data/xref.json (optionnel, dégradation silencieuse en 404)
   et ajoute sous chaque partie du journal les liens vers son site, ses vidéos et la bibliothèque. */
(function () {
    'use strict';
    var xref = null;

    function el(tag, cls, text) {
        var e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text != null) e.textContent = text;
        return e;
    }

    function safeHttps(u) {
        return typeof u === 'string' && /^https:\/\//.test(u) ? u : null;
    }

    function decorateParty(ev, container) {
        if (!xref || !xref.by_party || !container) return;
        var info = xref.by_party[ev.id];
        if (!info) return;
        var parts = [];
        var site = safeHttps(info.site);
        if (site) parts.push({ label: SITE.t('Site dans l\'annuaire', 'Website in directory'), url: site });
        if (info.videos && info.videos.length) {
            parts.push({
                label: SITE.t('Vidéos (' + info.videos.length + ')', 'Videos (' + info.videos.length + ')'),
                url: 'actualites.html#videos'
            });
        }
        if (info.library && info.library.length) {
            var libUrl = safeHttps(info.library[0].url);
            if (libUrl) {
                parts.push({
                    label: SITE.t('Bibliothèque (' + info.library.length + ')', 'Library (' + info.library.length + ')'),
                    url: libUrl
                });
            }
        }
        if (!parts.length) return;
        var p = el('p', 'source-line small mb-0 d-flex flex-wrap align-items-center gap-2');
        p.appendChild(el('span', 'text-body-secondary', SITE.t('Voir aussi :', 'See also:')));
        parts.forEach(function (item, idx) {
            if (idx > 0) p.appendChild(el('span', 'text-body-secondary', '·'));
            var a = el('a', null, item.label);
            a.href = item.url;
            if (/^https:\/\//.test(item.url)) a.rel = 'noopener';
            p.appendChild(a);
        });
        container.appendChild(p);
    }

    window.XREF = { decorateParty: decorateParty };

    fetch('data/xref.json', { cache: 'no-cache' })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function (json) {
            xref = json;
            window.dispatchEvent(new CustomEvent('nexteffect:xref'));
        })
        .catch(function () {});
})();
