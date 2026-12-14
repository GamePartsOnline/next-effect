/* Galerie par discipline (GFX, Code, Musique) : lit le JSON configure sur #main[data-json],
   filtre par type et par partie, pagine (12 par page). Vignettes depuis content.pouet.net avec credit. */
(function () {
    'use strict';
    var PER_PAGE = 12, data = null, page = 1;
    var $ = function (id) { return document.getElementById(id); };
    var SAFE_URL = /^https:\/\/(www\.pouet\.net|16colo\.rs|zxart\.ee|csdb\.dk)\//;
    var SAFE_SHOT = /^https:\/\/content\.pouet\.net\/files\/screenshots\/\d+\/\d+\.(gif|png|jpe?g)$/;
    var root = $('main');
    var jsonPath = (root && root.getAttribute('data-json')) || 'data/gfx.json';
    var unitFr = (root && root.getAttribute('data-unit-fr')) || 'création|créations';
    var unitEn = (root && root.getAttribute('data-unit-en')) || 'work|works';
    var emptyFr = (root && root.getAttribute('data-empty-fr')) || 'Aucun élément ne correspond.';
    var emptyEn = (root && root.getAttribute('data-empty-en')) || 'No matching item.';

    function el(tag, cls, text) {
        var e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text != null) e.textContent = text;
        return e;
    }

    function fillFilters() {
        var ft = $('fType'), fp = $('fParty');
        var kt = ft.value, kp = fp.value, types = {}, parties = {};
        data.items.forEach(function (i) {
            if (i.type) types[i.type] = 1;
            if (i.party) parties[i.party] = 1;
        });
        ft.textContent = ''; ft.appendChild(new Option(SITE.t('Tous les types', 'All types'), ''));
        Object.keys(types).sort().forEach(function (t) { ft.appendChild(new Option(t, t)); });
        ft.value = kt;
        fp.textContent = ''; fp.appendChild(new Option(SITE.t('Toutes les parties', 'All parties'), ''));
        Object.keys(parties).sort().forEach(function (p) { fp.appendChild(new Option(p, p)); });
        fp.value = kp;
    }

    function render() {
        var t = $('fType').value, p = $('fParty').value;
        var items = data.items.filter(function (i) {
            if (t && i.type !== t) return false;
            if (p && i.party !== p) return false;
            return true;
        });
        var pages = Math.max(1, Math.ceil(items.length / PER_PAGE));
        if (page > pages) page = pages;
        var list = $('gallery');
        list.textContent = '';
        var uFr = unitFr.split('|'), uEn = unitEn.split('|');
        $('count').textContent = items.length + ' ' + SITE.t(items.length > 1 ? uFr[1] : uFr[0], items.length !== 1 ? uEn[1] : uEn[0]);
        if (!items.length) list.appendChild(el('li', 'col-12 text-body-secondary', SITE.t(emptyFr, emptyEn)));

        items.slice((page - 1) * PER_PAGE, page * PER_PAGE).forEach(function (i) {
            var li = el('li', 'col-md-6 col-lg-4');
            var card = el('article', 'card h-100 story');
            if (i.screenshot && SAFE_SHOT.test(i.screenshot)) {
                var fig = el('figure', 'mb-0');
                var wrap = el('div', 'ratio ratio-16x9 bg-dark overflow-hidden');
                var img = el('img', 'w-100 h-100 object-fit-cover');
                img.src = i.screenshot;
                img.alt = (i.name || 'Production') + (i.group ? ' - ' + i.group : '');
                img.loading = 'lazy'; img.decoding = 'async'; img.referrerPolicy = 'no-referrer';
                img.onerror = function () { fig.remove(); };
                wrap.appendChild(img);
                fig.appendChild(wrap);
                fig.appendChild(el('figcaption', 'small text-body-secondary px-3 pt-2', i.credit || SITE.t('Image : pouet.net', 'Image: pouet.net')));
                card.appendChild(fig);
            }
            var body = el('div', 'card-body d-flex flex-column gap-2 p-4');
            var meta = [i.type, i.party ? i.party + (i.year ? ' ' + i.year : '') : i.date].filter(Boolean).join(' · ');
            if (meta) body.appendChild(el('p', 'story-kicker small font-monospace mb-0', meta));
            var h = el('h3', 'h6 fw-bold mb-0');
            var a = el('a', 'stretched-link text-reset text-decoration-none', i.name);
            a.href = SAFE_URL.test(i.url) ? i.url : '#';
            a.rel = 'noopener';
            h.appendChild(a);
            body.appendChild(h);
            if (i.group) body.appendChild(el('p', 'small text-accent mb-0', i.group));
            body.appendChild(el('p', 'small text-body-secondary mt-auto mb-0', SITE.t('Source : ', 'Source: ') + i.source));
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
                page = k; render(); var h2 = $('gallery-title'); h2.setAttribute('tabindex', '-1'); h2.focus(); h2.scrollIntoView();
            }; })(n));
            nav.appendChild(b);
        }
    }

    function checked() {
        if (!data || !data.checked) return;
        var d = new Date(data.checked.replace('Z', ':00Z'));
        if (isNaN(d.getTime())) return;
        $('checked').textContent = new Intl.DateTimeFormat(SITE.lang() === 'fr' ? 'fr-FR' : 'en-GB',
            { dateStyle: 'long', timeStyle: 'short', timeZone: 'UTC' }).format(d) + ' UTC';
    }

    ['fType', 'fParty'].forEach(function (id) { $(id).addEventListener('change', function () { page = 1; render(); }); });
    SITE.onLang(function () { if (data) { fillFilters(); checked(); render(); } });

    fetch(jsonPath, { cache: 'no-cache' })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function (json) { data = json; fillFilters(); checked(); render(); })
        .catch(function () {
            $('gallery').textContent = '';
            $('gallery').appendChild(el('li', 'col-12 text-danger', SITE.t('La galerie n\'a pas pu être chargée.', 'The gallery could not be loaded.')));
        });
})();
