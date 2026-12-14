/* Journal des parties : lit data/parties.json.
   - En haut : les parties en cours et celles des 15 prochains jours, en cartes.
   - En dessous : le calendrier complet, filtré et paginé (12 par page).
   Chaque partie cite sa source (fiche demoparty.net, site officiel via le flux iCal).
   Tout est inséré avec textContent : aucune donnée n'est interprétée comme du HTML. */
(function () {
    'use strict';
    var PER_PAGE = 12, data = null, page = 1;
    var $ = function (id) { return document.getElementById(id); };
    var today = new Date().toLocaleDateString('sv'); /* date locale du visiteur, format AAAA-MM-JJ */
    var SOON_DAYS = 15;
    function addDays(iso, n) { var d = new Date(iso + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); }
    function daysUntil(iso) { return Math.round((new Date(iso + 'T00:00:00Z') - new Date(today + 'T00:00:00Z')) / 86400000); }
    function officialSite(ev) { return ev.website && /^https?:\/\/[a-z0-9.-]+\.[a-z]{2,}([\/:?#]|$)/i.test(ev.website) && ev.website.indexOf('@') < 0 ? ev.website : null; }

    function el(tag, cls, text) {
        var e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text != null) e.textContent = text;
        return e;
    }
    function countryName(cc) {
        try { return new Intl.DisplayNames([SITE.lang()], { type: 'region' }).of(cc); } catch (e) { return cc; }
    }
    function fmt(iso, opts) {
        return new Intl.DateTimeFormat(SITE.lang() === 'fr' ? 'fr-FR' : 'en-GB',
            Object.assign({ timeZone: 'UTC' }, opts)).format(new Date(iso + 'T00:00:00Z'));
    }
    function dates(ev) {
        if (ev.start === ev.end) return fmt(ev.start, { day: 'numeric', month: 'long', year: 'numeric' });
        return fmt(ev.start, { day: 'numeric', month: 'short' }) + SITE.t(' au ', ' to ')
            + fmt(ev.end, { day: 'numeric', month: 'short', year: 'numeric' });
    }
    function safeUrl(u) { return /^https:\/\/www\.demoparty\.net\//.test(u) ? u : 'https://www.demoparty.net/'; }

    function filtered() {
        var period = $('fPeriod').value, cc = $('fCountry').value, q = $('fSearch').value.trim().toLowerCase();
        return data.events.filter(function (ev) {
            if (period === 'upcoming' && ev.end < today) return false;
            if (period === 'past' && ev.end >= today) return false;
            if (cc === 'ONLINE' && !ev.online) return false;
            if (cc && cc !== 'ONLINE' && ev.cc !== cc) return false;
            if (q && (ev.name + ' ' + ev.city).toLowerCase().indexOf(q) < 0) return false;
            return true;
        }).sort(function (a, b) {
            return period === 'past' ? (a.start < b.start ? 1 : -1) : (a.start < b.start ? -1 : 1);
        });
    }

    function fillPeriods() {
        var sel = $('fPeriod'), keep = sel.value || 'upcoming';
        sel.textContent = '';
        [['upcoming', 'À venir et en cours', 'Upcoming and ongoing'], ['past', 'Passées', 'Past'], ['all', 'Toutes', 'All']]
            .forEach(function (o) { sel.appendChild(new Option(SITE.t(o[1], o[2]), o[0])); });
        sel.value = keep;
    }

    function fillCountries() {
        var sel = $('fCountry'), keep = sel.value, seen = {};
        sel.textContent = '';
        sel.appendChild(new Option(SITE.t('Tous les pays', 'All countries'), ''));
        sel.appendChild(new Option(SITE.t('En ligne', 'Online'), 'ONLINE'));
        data.events.forEach(function (ev) { if (ev.cc) seen[ev.cc] = countryName(ev.cc); });
        Object.keys(seen).sort(function (a, b) { return seen[a].localeCompare(seen[b]); })
            .forEach(function (cc) { sel.appendChild(new Option(seen[cc], cc)); });
        sel.value = keep;
    }

    /* Lieu : drapeau (décoratif, le pays est écrit à côté) ou globe pour les parties en ligne */
    function placeLine(ev) {
        var city = ev.city && ev.country && ev.city.toLowerCase() === ev.country.toLowerCase() ? '' : ev.city;
        var place = ev.online && !ev.cc ? SITE.t('En ligne', 'Online') : [city, countryName(ev.cc)].filter(Boolean).join(', ');
        var p = el('p', 'small mb-0 text-body-secondary d-flex flex-wrap align-items-center gap-1');
        if (ev.cc && /^[A-Z]{2}$/.test(ev.cc)) {
            var flag = el('img', 'flag');
            flag.src = 'img/flags/' + ev.cc.toLowerCase() + '.svg';
            flag.alt = ''; flag.width = 18; flag.height = 18; flag.loading = 'lazy';
            flag.onerror = function () { this.remove(); };
            p.appendChild(flag);
        } else if (ev.online) {
            var globe = el('i', 'fas fa-globe text-accent');
            globe.setAttribute('aria-hidden', 'true');
            p.appendChild(globe);
        }
        p.appendChild(el('span', null, place));
        return p;
    }

    /* Source citée : fiche demoparty.net, et site officiel (lien venu du flux iCal) */
    function sourceLine(ev) {
        var p = el('p', 'source-line small mb-0 d-flex flex-wrap align-items-center gap-2');
        p.appendChild(el('span', 'text-body-secondary', SITE.t('Source :', 'Source:')));
        var a = el('a', null, SITE.t('fiche demoparty.net', 'demoparty.net entry'));
        a.href = safeUrl(ev.url); a.rel = 'noopener';
        p.appendChild(a);
        var site = officialSite(ev);
        if (site) {
            p.appendChild(el('span', 'text-body-secondary', '·'));
            var s = el('a', null, SITE.t('site officiel', 'official website'));
            s.href = site; s.rel = 'noopener nofollow ugc';
            p.appendChild(s);
        }
        return p;
    }

    function countdown(ev) {
        if (ev.start <= today) return SITE.t('En cours', 'Happening now');
        var n = daysUntil(ev.start);
        if (n === 1) return SITE.t('Demain', 'Tomorrow');
        return SITE.t('Dans ' + n + ' jours', 'In ' + n + ' days');
    }

    function renderSoon() {
        var list = $('soon'), limit = addDays(today, SOON_DAYS);
        var items = data.events.filter(function (ev) { return ev.end >= today && ev.start <= limit; })
            .sort(function (a, b) { return a.start < b.start ? -1 : 1; });
        list.textContent = '';
        if (!items.length) {
            list.appendChild(el('li', 'col-12 text-body-secondary', SITE.t(
                'Aucune partie annoncée dans les 15 prochains jours. Le calendrier complet est juste en dessous.',
                'No party announced in the next 15 days. The full calendar is just below.')));
            return;
        }
        items.slice(0, 24).forEach(function (ev) {
            var now = ev.start <= today;
            var li = el('li', 'col-md-6 col-lg-4');
            var card = el('article', 'card h-100 story soon-card' + (now ? ' is-now' : ''));
            var body = el('div', 'card-body d-flex flex-column gap-2 p-4');
            body.appendChild(el('span', 'countdown font-monospace small align-self-start', countdown(ev)));
            body.appendChild(el('p', 'small font-monospace text-accent mb-0', dates(ev)));
            var h = el('h3', 'h5 fw-bold mb-0', ev.name);
            body.appendChild(h);
            body.appendChild(placeLine(ev));
            if (ev.status.indexOf('rescheduled') >= 0) body.appendChild(el('span', 'badge text-bg-warning badge-status align-self-start', SITE.t('Reportée', 'Rescheduled')));
            var src = sourceLine(ev);
            src.classList.add('mt-auto', 'pt-2');
            body.appendChild(src);
            card.appendChild(body);
            li.appendChild(card);
            list.appendChild(li);
        });
    }

    function render() {
        var list = $('events'), items = filtered(), pages = Math.max(1, Math.ceil(items.length / PER_PAGE));
        if (page > pages) page = pages;
        list.textContent = '';
        $('count').textContent = items.length + ' ' + SITE.t(items.length > 1 ? 'parties' : 'partie', items.length > 1 ? 'parties' : 'party');
        if (!items.length) list.appendChild(el('li', 'text-body-secondary', SITE.t('Aucune partie ne correspond à ces filtres.', 'No party matches these filters.')));
        items.slice((page - 1) * PER_PAGE, page * PER_PAGE).forEach(function (ev) {
            var past = ev.end < today, now = ev.start <= today && ev.end >= today;
            var li = el('li', 'event-item' + (past ? ' past' : ''));
            li.id = 'ev-' + ev.id;
            li.appendChild(el('div', 'small font-monospace text-accent', dates(ev)));
            var a = el('a', 'h5 fw-bold d-inline-block mt-1 mb-1', ev.name);
            a.href = safeUrl(ev.url); a.rel = 'noopener';
            li.appendChild(a);
            var p = placeLine(ev);
            if (now) p.appendChild(el('span', 'badge text-bg-success badge-status ms-1', SITE.t('En cours', 'Happening now')));
            if (ev.status.indexOf('online') >= 0 && ev.cc) p.appendChild(el('span', 'badge text-bg-info badge-status ms-1', SITE.t('Aussi en ligne', 'Also online')));
            if (ev.status.indexOf('rescheduled') >= 0) p.appendChild(el('span', 'badge text-bg-warning badge-status ms-1', SITE.t('Reportée', 'Rescheduled')));
            li.appendChild(p);
            li.appendChild(sourceLine(ev));
            if (window.XREF) window.XREF.decorateParty(ev, li);
            list.appendChild(li);
        });
        pager(pages);
    }

    function pager(pages) {
        var nav = $('pager');
        nav.textContent = '';
        if (pages < 2) return;
        for (var i = 1; i <= pages; i++) {
            var b = el('button', 'btn ' + (i === page ? 'btn-accent' : 'btn-outline-secondary'), String(i));
            b.type = 'button';
            b.setAttribute('aria-label', SITE.t('Page ', 'Page ') + i);
            if (i === page) b.setAttribute('aria-current', 'page');
            b.addEventListener('click', (function (n) { return function () {
                page = n; render(); var h = $('journal-title'); h.setAttribute('tabindex', '-1'); h.focus(); h.scrollIntoView();
            }; })(i));
            nav.appendChild(b);
        }
    }

    function checked() {
        var d = new Date(data.checked.replace('Z', ':00Z'));
        /* Alerte si la veille automatique ne tourne plus (plus de 48 h) */
        var old = Date.now() - d.getTime() > 48 * 3600 * 1000;
        $('checked').classList.toggle('text-warning', old);
        $('checked').textContent = new Intl.DateTimeFormat(SITE.lang() === 'fr' ? 'fr-FR' : 'en-GB',
            { dateStyle: 'long', timeStyle: 'short', timeZone: 'UTC' }).format(d) + ' UTC';
    }

    ['fPeriod', 'fCountry'].forEach(function (id) { $(id).addEventListener('change', function () { page = 1; render(); }); });
    $('fSearch').addEventListener('input', function () { page = 1; render(); });

    fillPeriods();
    window.addEventListener('nexteffect:xref', function () { if (data) render(); });
    SITE.onLang(function () { fillPeriods(); if (data) { fillCountries(); checked(); renderSoon(); render(); } });
    document.addEventListener('visibilitychange', function () {
        if (document.visibilityState !== 'visible' || !data) return;
        var now = new Date().toLocaleDateString('sv');
        if (now !== today) {
            today = now;
            renderSoon();
            render();
        }
    });

    fetch('data/parties.json', { cache: 'no-cache' })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function (json) {
            data = json;
            window.__PARTIES_DATA = json;
            window.dispatchEvent(new CustomEvent('nexteffect:parties', { detail: json }));
            fillCountries(); checked(); renderSoon(); render();
        })
        .catch(function () {
            $('soon').textContent = '';
            $('events').textContent = '';
            $('events').appendChild(el('li', 'text-danger', SITE.t(
                'Le journal n\'a pas pu être chargé. Consultez directement demoparty.net.',
                'The log could not be loaded. Please check demoparty.net directly.')));
        });
})();
