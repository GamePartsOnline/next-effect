/* Recherche globale : interroge parties.json, news.json, library.json, links.json, code.json, music.json et gfx.json.
   Affiche au maximum 24 résultats, construits via textContent. */
(function () {
    'use strict';
    var MAX = 24, index = null, loading = false;

    function el(tag, cls, text) {
        var e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text != null) e.textContent = text;
        return e;
    }

    function safeHttps(u) {
        return typeof u === 'string' && /^https?:\/\//.test(u) ? u : null;
    }

    function buildIndex(res) {
        var list = [];
        if (res[0].status === 'fulfilled') {
            (res[0].value.events || []).forEach(function (ev) {
                list.push({ kind: 'party', label: [ev.name, ev.city, ev.country, ev.start].filter(Boolean).join(' '), title: ev.name, sub: (ev.start || '') + (ev.city ? ' · ' + ev.city : ''), url: ev.url });
            });
        }
        if (res[1].status === 'fulfilled' && res[1].value) {
            (res[1].value.items || []).forEach(function (it) {
                var t = it.title || it.name || '';
                list.push({ kind: it.kind || 'news', label: [t, it.group, it.platform, it.channel, it.summary].filter(Boolean).join(' '), title: t, sub: it.source || '', url: it.url });
            });
        }
        if (res[2].status === 'fulfilled') {
            (res[2].value.items || []).forEach(function (it) {
                list.push({ kind: 'library', label: [it.title, it.t_fr, it.t_en, it.source, it.fr, it.en].filter(Boolean).join(' '), title: it.title, sub: it.source || '', url: it.url });
            });
        }
        if (res[3].status === 'fulfilled') {
            (res[3].value.categories || []).forEach(function (c) {
                (c.links || []).forEach(function (l) {
                    list.push({ kind: 'link', label: [l.name, l.name_en, l.fr, l.en].filter(Boolean).join(' '), title_fr: l.name, title_en: l.name_en || l.name, sub_fr: c.fr, sub_en: c.en, url: l.url });
                });
            });
        }
        [4, 5, 6].forEach(function (idx) {
            if (res[idx] && res[idx].status === 'fulfilled' && res[idx].value) {
                (res[idx].value.items || []).forEach(function (it) {
                    list.push({
                        kind: 'prod',
                        label: [it.name, it.group, it.type, it.party, it.year].filter(Boolean).join(' '),
                        title: it.name || '',
                        sub: [it.type, it.group, it.party ? it.party + (it.year ? ' ' + it.year : '') : ''].filter(Boolean).join(' · '),
                        url: it.url
                    });
                });
            }
        });
        index = list;
    }

    function render(q) {
        var box = document.getElementById('gResults'), count = document.getElementById('gCount');
        if (!box || !count) return;
        box.textContent = '';
        if (!q || q.length < 2) { count.textContent = ''; return; }
        if (!index) { count.textContent = SITE.t('Chargement...', 'Loading...'); return; }
        var terms = q.toLowerCase().split(/\s+/).filter(Boolean);
        var hits = index.filter(function (it) {
            var hay = it.label.toLowerCase();
            return terms.every(function (t) { return hay.indexOf(t) >= 0; });
        });
        count.textContent = hits.length + ' ' + SITE.t(hits.length > 1 ? 'résultats' : 'résultat', hits.length > 1 ? 'results' : 'result')
            + (hits.length > MAX ? SITE.t(' (24 affichés)', ' (24 shown)') : '');
        hits.slice(0, MAX).forEach(function (it) {
            var li = el('li', 'col-md-6 col-lg-4');
            var card = el('article', 'card h-100 story');
            var body = el('div', 'card-body p-3 d-flex flex-column gap-1');
            var title = it.title_fr ? SITE.t(it.title_fr, it.title_en) : it.title;
            var sub = it.sub_fr ? SITE.t(it.sub_fr, it.sub_en) : it.sub;
            var a = el('a', 'stretched-link fw-bold text-reset text-decoration-none', title);
            var url = safeHttps(it.url);
            if (url) { a.href = url; a.rel = 'noopener'; }
            body.appendChild(a);
            if (sub) body.appendChild(el('p', 'small text-body-secondary mb-0', sub));
            card.appendChild(body);
            li.appendChild(card);
            box.appendChild(li);
        });
    }

    function loadAll(q) {
        if (loading) return;
        loading = true;
        var get = function (u) { return fetch(u, { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; }); };
        Promise.allSettled([
            get('data/parties.json'), get('data/news.json'), get('data/library.json'),
            get('data/links.json'), get('data/code.json'), get('data/music.json'), get('data/gfx.json')
        ]).then(function (res) { buildIndex(res); render(document.getElementById('gSearch').value.trim()); });
    }

    document.addEventListener('DOMContentLoaded', function () {
        var inp = document.getElementById('gSearch');
        if (!inp) return;
        inp.addEventListener('input', function () {
            var q = inp.value.trim();
            if (q.length >= 2 && !index) loadAll(q);
            render(q);
        });
        SITE.onLang(function () { if (index) render(inp.value.trim()); });
    });
})();
