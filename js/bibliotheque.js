/* Bibliothèque : lit data/library.json, filtre par type, langue et mot-clé, pagine (12 par page).
   Tout est inséré avec textContent ; seuls les liens https sont acceptés. */
(function () {
    'use strict';
    var PER_PAGE = 12, data = null, page = 1;
    var $ = function (id) { return document.getElementById(id); };
    var TYPES = {
        press: ['Presse', 'Press', 'fa-newspaper'],
        review: ['Critique', 'Review', 'fa-film'],
        audio: ['Radio et podcast', 'Radio and podcast', 'fa-microphone'],
        video: ['Vidéo', 'Video', 'fa-video'],
        institution: ['Officiel', 'Official', 'fa-landmark'],
        thesis: ['Thèse et mémoire', 'Thesis', 'fa-graduation-cap'],
        paper: ['Article de recherche', 'Research paper', 'fa-flask'],
        book: ['Livre', 'Book', 'fa-book'],
        report: ['Rapport', 'Report', 'fa-file-lines']
    };
    var LANGS = { fr: ['Français', 'French'], en: ['Anglais', 'English'], de: ['Allemand', 'German'], pl: ['Polonais', 'Polish'], da: ['Danois', 'Danish'], fi: ['Finnois', 'Finnish'], sv: ['Suédois', 'Swedish'], nl: ['Néerlandais', 'Dutch'], hu: ['Hongrois', 'Hungarian'] };

    function el(tag, cls, text) {
        var e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text != null) e.textContent = text;
        return e;
    }
    function label(map, k) { return map[k] ? SITE.t(map[k][0], map[k][1]) : k; }
    function year(d) { return (d || '').slice(0, 4); }
    function when(d) {
        if (!/^\d{4}-\d{2}-\d{2}$/.test(d || '')) return year(d);
        return new Intl.DateTimeFormat(SITE.lang() === 'fr' ? 'fr-FR' : 'en-GB', { dateStyle: 'long', timeZone: 'UTC' }).format(new Date(d + 'T00:00:00Z'));
    }

    function fillSelect(id, all, values, map) {
        var sel = $(id), keep = sel.value;
        sel.textContent = '';
        sel.appendChild(new Option(all, ''));
        values.forEach(function (v) { sel.appendChild(new Option(label(map, v), v)); });
        sel.value = keep;
    }
    function fillFilters() {
        var types = {}, langs = {}, years = {};
        data.items.forEach(function (i) {
            types[i.type] = 1; langs[i.lang] = 1;
            if (year(i.date)) years[year(i.date)] = 1;
        });
        fillSelect('fType', SITE.t('Tous les types', 'All types'), Object.keys(TYPES).filter(function (k) { return types[k]; }), TYPES);
        fillSelect('fLang', SITE.t('Toutes les langues', 'All languages'), Object.keys(langs).sort(), LANGS);
        var ySel = $('fYear'), yKeep = ySel.value;
        ySel.textContent = '';
        ySel.appendChild(new Option(SITE.t('Toutes les années', 'All years'), ''));
        Object.keys(years).sort().reverse().forEach(function (y) { ySel.appendChild(new Option(y, y)); });
        ySel.value = yKeep;
    }

    function countryName(cc) {
        try { return new Intl.DisplayNames([SITE.lang()], { type: 'region' }).of(cc); } catch (e) { return cc; }
    }

    function renderHeritage() {
        var grid = $('heritage-grid');
        if (!grid) return;
        grid.textContent = '';
        var list = data.items.filter(function (i) { return i.heritage && i.heritage.cc; })
            .sort(function (a, b) { return a.heritage.year - b.heritage.year || (a.heritage.cc === 'FR' ? 1 : -1); });
        list.forEach(function (i) {
            var h = i.heritage, li = el('li', 'col-6 col-md-3');
            var card = el('article', 'card h-100 story' + (h.cc === 'FR' ? ' heritage-fr' : ''));
            var body = el('div', 'card-body p-3 d-flex flex-column gap-1');
            var top = el('p', 'small font-monospace mb-1 d-flex align-items-center gap-2');
            var flag = el('img', 'flag');
            flag.src = 'img/flags/' + h.cc.toLowerCase() + '.svg';
            flag.alt = ''; flag.width = 28; flag.height = 28; flag.loading = 'lazy';
            flag.onerror = function () { this.remove(); };
            top.appendChild(flag);
            top.appendChild(el('span', 'h5 fw-bold text-accent mb-0', String(h.year)));
            body.appendChild(top);
            var title = el('h3', 'h6 fw-bold mb-1');
            var a = el('a', 'stretched-link text-reset text-decoration-none', countryName(h.cc));
            a.href = /^https:\/\//.test(i.url) ? i.url : '#';
            a.rel = 'noopener';
            title.appendChild(a);
            body.appendChild(title);
            body.appendChild(el('p', 'small text-body-secondary mb-0', i.source));
            card.appendChild(body);
            li.appendChild(card);
            grid.appendChild(li);
        });
    }

    function render() {
        var type = $('fType').value, lang = $('fLang').value, yr = $('fYear').value, q = $('fSearch').value.trim().toLowerCase();
        var items = data.items.filter(function (i) {
            if (type && i.type !== type) return false;
            if (lang && i.lang !== lang) return false;
            if (yr && year(i.date) !== yr) return false;
            if (q && (i.title + ' ' + (i.t_fr || '') + ' ' + (i.t_en || '') + ' ' + i.source + ' ' + i.fr + ' ' + i.en).toLowerCase().indexOf(q) < 0) return false;
            return true;
        }).sort(function (a, b) { return a.date < b.date ? 1 : -1; });
        var pages = Math.max(1, Math.ceil(items.length / PER_PAGE));
        if (page > pages) page = pages;
        var list = $('lib');
        list.textContent = '';
        $('count').textContent = items.length + ' ' + SITE.t(items.length > 1 ? 'références' : 'référence', items.length > 1 ? 'references' : 'reference');
        if (!items.length) list.appendChild(el('li', 'col-12 text-body-secondary', SITE.t('Aucune référence ne correspond.', 'No matching reference.')));
        items.slice((page - 1) * PER_PAGE, page * PER_PAGE).forEach(function (i) {
            var li = el('li', 'col-md-6 col-lg-4');
            var card = el('article', 'card h-100 story');
            var body = el('div', 'card-body d-flex flex-column gap-2 p-4');
            var kicker = el('p', 'story-kicker small font-monospace mb-0 d-flex flex-wrap align-items-center gap-2');
            if (i.heritage && i.heritage.cc && /^[A-Z]{2}$/.test(i.heritage.cc)) {
                var kf = el('img', 'flag');
                kf.src = 'img/flags/' + i.heritage.cc.toLowerCase() + '.svg';
                kf.alt = ''; kf.width = 18; kf.height = 18; kf.loading = 'lazy';
                kf.onerror = function () { this.remove(); };
                kicker.appendChild(kf);
            }
            var ic = el('i', 'fas ' + (TYPES[i.type] ? TYPES[i.type][2] : 'fa-file'));
            ic.setAttribute('aria-hidden', 'true');
            kicker.appendChild(ic);
            kicker.appendChild(el('span', null, label(TYPES, i.type) + ' · ' + when(i.date)));
            body.appendChild(kicker);
            var h = el('h3', 'h6 fw-bold mb-0');
            var a = el('a', 'stretched-link text-reset text-decoration-none keep-lang', i.title);
            a.lang = i.lang;
            a.href = /^https:\/\//.test(i.url) ? i.url : '#';
            a.rel = 'noopener';
            h.appendChild(a);
            body.appendChild(h);
            /* Titre original conservé (référence exacte) ; traduction dans la langue du site si différente */
            var tr = SITE.lang() === 'fr' ? (i.lang !== 'fr' && i.t_fr) : (i.lang !== 'en' && i.t_en);
            if (tr) body.appendChild(el('p', 'small fst-italic text-body-secondary mb-0', SITE.t('Traduction : ', 'Translation: ') + tr));
            /* Source toujours citée : éditeur ou média, auteur, et nom du site où se trouve le texte */
            var src = el('p', 'small mb-0');
            src.appendChild(el('span', 'text-body-secondary', SITE.t('Source : ', 'Source: ')));
            src.appendChild(el('span', 'text-accent', i.source + (i.author ? ', ' + i.author : '')));
            var host = (i.url.match(/^https:\/\/(?:www\.)?([^\/]+)/) || [])[1];
            if (host) src.appendChild(el('span', 'd-block font-monospace text-body-secondary', host));
            body.appendChild(src);
            body.appendChild(el('p', 'story-text small mb-0', SITE.t(i.fr, i.en)));
            var tags = el('p', 'small mt-auto mb-0 d-flex flex-wrap gap-2 pt-2');
            tags.appendChild(el('span', 'badge text-bg-secondary', label(LANGS, i.lang)));
            tags.appendChild(el('span', 'badge ' + (i.paid ? 'text-bg-warning' : 'text-bg-success'), i.paid ? SITE.t('Abonnés', 'Subscribers') : SITE.t('Accès libre', 'Free access')));
            body.appendChild(tags);
            card.appendChild(body);
            li.appendChild(card);
            list.appendChild(li);
        });
        var nav = $('pager');
        nav.textContent = '';
        if (pages < 2) return;
        for (var n = 1; n <= pages; n++) {
            var b = el('button', 'btn ' + (n === page ? 'btn-accent' : 'btn-outline-secondary'), String(n));
            b.type = 'button';
            b.setAttribute('aria-label', 'Page ' + n);
            if (n === page) b.setAttribute('aria-current', 'page');
            b.addEventListener('click', (function (k) { return function () {
                page = k; render(); var t = $('lib-title'); t.setAttribute('tabindex', '-1'); t.focus(); t.scrollIntoView();
            }; })(n));
            nav.appendChild(b);
        }
    }

    ['fType', 'fLang', 'fYear'].forEach(function (id) { $(id).addEventListener('change', function () { page = 1; render(); }); });
    $('fSearch').addEventListener('input', function () { page = 1; render(); });
    SITE.onLang(function () { if (data) { fillFilters(); renderHeritage(); render(); } });

    fetch('data/library.json', { cache: 'no-cache' })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function (json) { data = json; fillFilters(); renderHeritage(); render(); })
        .catch(function () {
            $('lib').textContent = '';
            $('lib').appendChild(el('li', 'col-12 text-danger', SITE.t('La bibliothèque n\'a pas pu être chargée.', 'The library could not be loaded.')));
        });
})();
