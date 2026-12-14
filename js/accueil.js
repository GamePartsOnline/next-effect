/* Accueil : remplit les tuiles « En ce moment sur la scène », les 3 aperçus (GFX, Code, Musique)
   et fait tourner les 4 productions de référence depuis data/landmarks.json.
   En cas d'échec ou sans JS, les contenus statiques de repli restent en place. */
(function () {
    'use strict';
    var parties = null, news = null, gfx = null, code = null, music = null, landmarks = null;
    var today = new Date().toLocaleDateString('sv');
    var prodPageOffset = 0;
    var SAFE_SHOT = /^https:\/\/content\.pouet\.net\/files\/screenshots\/\d+\/\d+\.(gif|png|jpe?g)$/;

    function el(tag, cls, text) {
        var e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text != null) e.textContent = text;
        return e;
    }

    function safeHttps(u) {
        return typeof u === 'string' && /^https:\/\//.test(u) ? u : null;
    }

    function daysUntil(iso) {
        return Math.round((new Date(iso + 'T00:00:00Z') - new Date(today + 'T00:00:00Z')) / 86400000);
    }

    function fmtShort(iso) {
        if (!iso || typeof iso !== 'string') return '';
        var d = new Date(iso.slice(0, 10) + 'T00:00:00Z');
        if (isNaN(d.getTime())) return '';
        return new Intl.DateTimeFormat(SITE.lang() === 'fr' ? 'fr-FR' : 'en-GB',
            { day: 'numeric', month: 'short', timeZone: 'UTC' }).format(d);
    }

    function setTile(id, title, meta, href, linkLabel, flagCc, thumbUrl, credit, checkShot) {
        var box = document.getElementById(id);
        if (!box) return;
        box.textContent = '';
        var validThumb = thumbUrl && safeHttps(thumbUrl) && (!checkShot || SAFE_SHOT.test(thumbUrl));
        if (validThumb) {
            var fig = el('figure', 'mb-2');
            var wrap = el('div', 'ratio ratio-16x9 overflow-hidden rounded');
            var shot = el('img', 'w-100 h-100 object-fit-cover');
            shot.src = thumbUrl;
            shot.alt = title;
            shot.loading = 'lazy'; shot.decoding = 'async'; shot.referrerPolicy = 'no-referrer';
            shot.onerror = function () { fig.remove(); };
            wrap.appendChild(shot);
            fig.appendChild(wrap);
            if (credit) fig.appendChild(el('figcaption', 'small text-body-secondary mt-1', credit));
            box.appendChild(fig);
        }
        var top = el('p', 'fw-bold mb-1 d-flex align-items-center gap-2');
        if (flagCc && /^[A-Z]{2}$/.test(flagCc)) {
            var img = el('img', 'flag');
            img.src = 'img/flags/' + flagCc.toLowerCase() + '.svg';
            img.alt = ''; img.width = 24; img.height = 24; img.loading = 'lazy';
            img.onerror = function () { this.remove(); };
            top.appendChild(img);
        }
        top.appendChild(el('span', null, title));
        box.appendChild(top);
        if (meta) box.appendChild(el('p', 'small text-body-secondary mb-2', meta));
        var url = safeHttps(href);
        if (url) {
            var a = el('a', 'small d-inline-flex align-items-center', linkLabel);
            a.href = url; a.rel = 'noopener';
            box.appendChild(a);
        }
    }

    function renderPreview(boxId, dataset, fallbackAlt) {
        var box = document.getElementById(boxId);
        if (!box || !dataset || !Array.isArray(dataset.items)) return;
        var shots = dataset.items.filter(function (i) { return i.screenshot && SAFE_SHOT.test(i.screenshot); }).slice(0, 3);
        if (!shots.length) shots = dataset.items.slice(0, 3);
        if (!shots.length) return;
        box.textContent = '';
        shots.forEach(function (g) {
            var col = el('div', 'col-md-4');
            var card = el('article', 'card h-100 story');
            if (g.screenshot && SAFE_SHOT.test(g.screenshot)) {
                var fig = el('figure', 'mb-0');
                var wrap = el('div', 'ratio ratio-16x9 bg-dark overflow-hidden');
                var img = el('img', 'w-100 h-100 object-fit-cover');
                img.src = g.screenshot;
                img.alt = (g.name || fallbackAlt) + (g.group ? ' - ' + g.group : '');
                img.loading = 'lazy'; img.decoding = 'async'; img.referrerPolicy = 'no-referrer';
                img.onerror = function () { fig.remove(); };
                wrap.appendChild(img);
                fig.appendChild(wrap);
                fig.appendChild(el('figcaption', 'small text-body-secondary px-3 pt-2', g.credit || SITE.t('Image : pouet.net', 'Image: pouet.net')));
                card.appendChild(fig);
            }
            var body = el('div', 'card-body p-3');
            if (g.type) body.appendChild(el('p', 'story-kicker small font-monospace mb-1', g.type));
            var h = el('h3', 'h6 fw-bold mb-1');
            var a = el('a', 'stretched-link text-reset text-decoration-none', g.name);
            if (safeHttps(g.url)) { a.href = g.url; a.rel = 'noopener'; }
            h.appendChild(a);
            body.appendChild(h);
            var meta = [g.group, g.party ? g.party + (g.year ? ' ' + g.year : '') : ''].filter(Boolean).join(' · ');
            if (meta) body.appendChild(el('p', 'small text-body-secondary mb-0', meta));
            card.appendChild(body);
            col.appendChild(card);
            box.appendChild(col);
        });
    }

    function renderLandmarks() {
        var grid = document.getElementById('prods-grid');
        if (!grid || !landmarks || !Array.isArray(landmarks.items) || landmarks.items.length < 4) return;
        var totalGroups = Math.floor(landmarks.items.length / 4);
        var dayIndex = Math.floor(Date.now() / 86400000);
        var groupIndex = (dayIndex + prodPageOffset) % totalGroups;
        var slice = landmarks.items.slice(groupIndex * 4, groupIndex * 4 + 4);
        var cards = grid.querySelectorAll('article');
        for (var i = 0; i < 4 && i < cards.length; i++) {
            var item = slice[i];
            var body = cards[i].querySelector('.p-3');
            if (!body || !item) continue;
            var card = cards[i].querySelector('.demo-card');
            if (card) card.classList.add('position-relative');
            body.textContent = '';
            body.appendChild(el('h3', 'h5 fw-bold mb-1', item.name));
            var plat = SITE.lang() === 'fr' ? (item.platform_fr || item.platform_en) : (item.platform_en || item.platform_fr);
            var meta = [item.group, plat, item.party ? item.party + ' ' + item.year : item.year].filter(Boolean).join(' · ');
            body.appendChild(el('p', 'small mb-2', meta));
            var a = el('a', 'small stretched-link', SITE.t('Fiche sur pouet.net', 'Entry on pouet.net'));
            a.href = safeHttps(item.url) || '#';
            a.rel = 'noopener';
            body.appendChild(a);
        }
    }

    function render() {
        if (parties && Array.isArray(parties.events)) {
            var next = parties.events.filter(function (e) { return e.end >= today; })
                .sort(function (a, b) { return a.start < b.start ? -1 : 1; })[0];
            if (next) {
                var n = daysUntil(next.start);
                var when = n <= 0 ? SITE.t('En cours', 'Happening now')
                    : (n === 1 ? SITE.t('Demain', 'Tomorrow') : SITE.t('Dans ' + n + ' jours', 'In ' + n + ' days'));
                setTile('tile-party', next.name, when + ' · ' + fmtShort(next.start),
                    next.url, SITE.t('Source : demoparty.net', 'Source: demoparty.net'), next.cc);
            }
        }
        if (news && Array.isArray(news.items)) {
            var prod = news.items.find(function (i) { return i.kind === 'prod'; });
            if (prod) {
                var prodCredit = prod.group ? SITE.t('Image : ' + prod.group + ', via pouet.net', 'Image: ' + prod.group + ', via pouet.net')
                    : SITE.t('Image : auteur non précisé, via pouet.net', 'Image: author not listed, via pouet.net');
                setTile('tile-prod', prod.name || prod.title,
                    [prod.group || SITE.t('Groupe non indiqué', 'Group not listed'), prod.summary].filter(Boolean).join(' · '),
                    prod.url, SITE.t('Source : pouet.net', 'Source: pouet.net'), null, prod.screenshot, prodCredit, true);
            }
            var ann = news.items.find(function (i) { return i.kind === 'news'; });
            if (ann) {
                setTile('tile-news', ann.title, fmtShort(ann.date),
                    ann.url, SITE.t('Source : news.scene.org', 'Source: news.scene.org'));
            }
            var vid = news.items.find(function (i) { return i.kind === 'video'; });
            if (vid) {
                var thumb = vid.video && /^[A-Za-z0-9_-]{11}$/.test(vid.video)
                    ? 'https://i.ytimg.com/vi/' + vid.video + '/hqdefault.jpg' : null;
                setTile('tile-video', vid.title, (vid.channel || 'YouTube') + ' · ' + fmtShort(vid.date),
                    vid.url, SITE.t('Voir sur YouTube', 'Watch on YouTube'), null, thumb);
            }
        }
        renderPreview('home-gfx', gfx, 'GFX');
        renderPreview('home-code', code, 'Code');
        renderPreview('home-music', music, 'Music');
        renderLandmarks();
    }

    var moreBtn = document.getElementById('btn-more-prods');
    if (moreBtn) {
        moreBtn.addEventListener('click', function () {
            prodPageOffset += 1;
            renderLandmarks();
        });
    }

    function loadJson(url, signal) {
        return fetch(url, { cache: 'no-store', signal: signal }).then(function (r) {
            if (!r.ok) throw new Error(r.status);
            return r.json();
        });
    }

    var ctrl = typeof AbortController === 'function' ? new AbortController() : null;
    if (ctrl) setTimeout(function () { ctrl.abort(); }, 8000);
    var sig = ctrl ? ctrl.signal : undefined;

    Promise.allSettled([
        loadJson('data/parties.json', sig),
        loadJson('data/news.json', sig),
        loadJson('data/gfx.json', sig),
        loadJson('data/code.json', sig),
        loadJson('data/music.json', sig),
        loadJson('data/landmarks.json', sig)
    ]).then(function (res) {
        if (res[0].status === 'fulfilled') parties = res[0].value;
        if (res[1].status === 'fulfilled') news = res[1].value;
        if (res[2].status === 'fulfilled') gfx = res[2].value;
        if (res[3].status === 'fulfilled') code = res[3].value;
        if (res[4].status === 'fulfilled') music = res[4].value;
        if (res[5].status === 'fulfilled') landmarks = res[5].value;
        render();
    });

    SITE.onLang(render);
})();
