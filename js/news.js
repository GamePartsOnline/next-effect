/* Actualités : lit data/news.json et affiche deux blocs.
   - « À la une » : annonces news.scene.org en cartes de lecture (6 par page).
   - « Dernières sorties » : productions pouet.net en liste compacte, groupées par jour (20 par page).
   Tout est inséré avec textContent : aucune donnée n'est interprétée comme du HTML. */
(function () {
    'use strict';
    var NEWS_PER_PAGE = 6, PRODS_PER_PAGE = 20, data = null, pageNews = 1, pageProds = 1;
    var $ = function (id) { return document.getElementById(id); };
    var ALLOWED = /^https:\/\/(news\.scene\.org|www\.pouet\.net)\//;

    function el(tag, cls, text) {
        var e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text != null) e.textContent = text;
        return e;
    }
    function locale() { return SITE.lang() === 'fr' ? 'fr-FR' : 'en-GB'; }
    function toDate(iso) { return new Date(iso.replace('Z', ':00Z')); }
    function when(iso, style) {
        return new Intl.DateTimeFormat(locale(), style || { dateStyle: 'medium', timeZone: 'UTC' }).format(toDate(iso));
    }

    /* Petit glossaire écrit pour le site (pas repris d'une source) : explique chaque type de production */
    var TYPES = {
        'demo': ['Démo : une œuvre audiovisuelle calculée en temps réel, sans limite de taille.', 'Demo: an audiovisual work computed in real time, with no size limit.'],
        'intro': ['Intro : une démo courte, souvent limitée en taille, présentée en compétition.', 'Intro: a short demo, often size-limited, shown in a competition.'],
        'cracktro': ['Cracktro : la petite séquence que les crackers ajoutaient en tête des jeux. Le genre est à l\'origine de la démoscène.', 'Cracktro: the short sequence crackers put in front of games. The genre is where the demoscene began.'],
        'wild': ['Wild : catégorie libre. Vidéo, matériel bricolé, machine inattendue : tout est permis.', 'Wild: the open category. Video, custom hardware, unexpected machines: anything goes.'],
        'musicdisk': ['Musicdisk : un album de musique livré sous forme de programme.', 'Musicdisk: a music album delivered as a program.'],
        'diskmag': ['Diskmag : un magazine de la scène, lu à l\'écran comme un programme.', 'Diskmag: a scene magazine, read on screen as a program.'],
        'game': ['Jeu : un jeu complet, souvent sur une machine ancienne.', 'Game: a full game, often for a vintage machine.'],
        'invitation': ['Invitation : une intro qui annonce une prochaine demoparty.', 'Invitation: an intro announcing an upcoming demoparty.'],
        'slideshow': ['Slideshow : une suite d\'images de graphistes, en musique.', 'Slideshow: a sequence of artists\' pictures, set to music.'],
        'artpack': ['Artpack : un recueil d\'images, de pixel art ou d\'ANSI.', 'Artpack: a collection of pictures, pixel art or ANSI.'],
        'procedural graphics': ['Image procédurale : une image entière produite par un minuscule programme.', 'Procedural graphics: a whole picture produced by a tiny program.'],
        'demotool': ['Outil : un logiciel pour créer des démos.', 'Demotool: software for making demos.'],
        'fastdemo': ['Fastdemo : une démo faite en quelques heures pendant la partie.', 'Fastdemo: a demo made within hours at the party.'],
        'bbstro': ['BBStro : une petite intro qui faisait la publicité d\'un serveur BBS.', 'BBStro: a small intro advertising a BBS server.'],
        'dentro': ['Dentro : une intro de groupe, souvent ajoutée à un logiciel diffusé.', 'Dentro: a group intro, often added to a released program.'],
        'demopack': ['Demopack : un recueil de plusieurs productions sur un même support.', 'Demopack: a bundle of several productions on one medium.'],
        'report': ['Report : un compte rendu de partie, en vidéo ou en programme.', 'Report: a party report, as a video or a program.'],
        'liveact': ['Live act : une performance audiovisuelle jouée en direct sur scène.', 'Live act: an audiovisual performance played live on stage.'],
        'votedisk': ['Votedisk : le programme qui sert à voter pendant une partie.', 'Votedisk: the program used to vote at a party.']
    };
    function typeNote(type) {
        if (!type) return null;
        var k = type.toLowerCase();
        if (TYPES[k]) return SITE.t(TYPES[k][0], TYPES[k][1]);
        var m = /^(\d+)(b|k)$/.exec(k);
        if (m) {
            var size = m[1] + (m[2] === 'k' ? ' Ko' : ' octets'), sizeEn = m[1] + (m[2] === 'k' ? ' KB' : ' bytes');
            return SITE.t('Intro ' + type + ' : tout tient dans un fichier de ' + size + ', image et musique comprises.',
                type + ' intro: everything fits in a ' + sizeEn + ' file, visuals and music included.');
        }
        return null;
    }

    var SHOT = /^https:\/\/content\.pouet\.net\/files\/screenshots\/\d+\/\d+\.(gif|png|jpe?g)$/;
    function safe(url, fallback) { return ALLOWED.test(url) ? url : fallback; }

    function pager(nav, pages, current, go, titleId) {
        nav.textContent = '';
        if (pages < 2) return;
        for (var i = 1; i <= pages; i++) {
            var b = el('button', 'btn ' + (i === current ? 'btn-accent' : 'btn-outline-secondary'), String(i));
            b.type = 'button';
            b.setAttribute('aria-label', 'Page ' + i);
            if (i === current) b.setAttribute('aria-current', 'page');
            b.addEventListener('click', (function (n) { return function () {
                go(n);
                var h = $(titleId); h.setAttribute('tabindex', '-1'); h.focus(); h.scrollIntoView();
            }; })(i));
            nav.appendChild(b);
        }
    }

    function renderNews() {
        var items = data.items.filter(function (i) { return i.kind === 'news'; });
        var pages = Math.max(1, Math.ceil(items.length / NEWS_PER_PAGE));
        if (pageNews > pages) pageNews = pages;
        var list = $('news');
        list.textContent = '';
        $('countNews').textContent = '(' + items.length + ')';
        if (!items.length) list.appendChild(el('li', 'col-12 text-body-secondary', SITE.t('Aucune annonce pour le moment.', 'No announcements yet.')));
        items.slice((pageNews - 1) * NEWS_PER_PAGE, pageNews * NEWS_PER_PAGE).forEach(function (it, n) {
            /* La toute première annonce prend toute la largeur */
            var lead = pageNews === 1 && n === 0;
            var li = el('li', lead ? 'col-12' : 'col-md-6');
            var card = el('article', 'card h-100 story' + (lead ? ' story-lead' : ''));
            var body = el('div', 'card-body d-flex flex-column p-4');
            var kicker = el('p', 'story-kicker small font-monospace mb-2');
            var time = el('time', null, when(it.date, { dateStyle: 'long', timeZone: 'UTC' }));
            time.dateTime = it.date.slice(0, 10);
            kicker.appendChild(time);
            kicker.appendChild(document.createTextNode(' · ' + it.source));
            body.appendChild(kicker);
            var h = el('h3', lead ? 'h4 fw-bold mb-3' : 'h5 fw-bold mb-3');
            var a = el('a', 'stretched-link text-reset text-decoration-none', it.title);
            a.lang = 'en'; a.classList.add('keep-lang'); /* sources anglophones : bonne prononciation au lecteur d'écran */
            a.href = safe(it.url, 'https://news.scene.org/');
            a.rel = 'noopener';
            h.appendChild(a);
            body.appendChild(h);
            if (it.summary) { var s = el('p', 'story-text mb-3', it.summary); s.lang = 'en'; s.classList.add('keep-lang'); body.appendChild(s); }
            var more = el('p', 'story-more small fw-bold mt-auto mb-0', SITE.t('Lire l\'article', 'Read the article') + ' ');
            var arrow = el('i', 'fas fa-arrow-right');
            arrow.setAttribute('aria-hidden', 'true');
            more.appendChild(arrow);
            body.appendChild(more);
            card.appendChild(body);
            li.appendChild(card);
            list.appendChild(li);
        });
        pager($('pagerNews'), pages, pageNews, function (n) { pageNews = n; renderNews(); }, 'news-title');
    }

    function fillProdFilters() {
        var ft = $('fProdType'), fp = $('fPlatform');
        if (!ft || !fp) return;
        var types = {}, plats = {}, kt = ft.value, kp = fp.value;
        data.items.filter(function (i) { return i.kind === 'prod'; }).forEach(function (i) {
            if (i.type) types[i.type] = 1;
            if (i.platform) plats[i.platform] = 1;
        });
        ft.textContent = ''; ft.appendChild(new Option(SITE.t('Tous les types', 'All types'), ''));
        Object.keys(types).sort().forEach(function (t) { ft.appendChild(new Option(t, t)); });
        ft.value = kt;
        fp.textContent = ''; fp.appendChild(new Option(SITE.t('Toutes les plateformes', 'All platforms'), ''));
        Object.keys(plats).sort().forEach(function (p) { fp.appendChild(new Option(p, p)); });
        fp.value = kp;
    }

    function renderProds() {
        var ft = $('fProdType') ? $('fProdType').value : '';
        var fp = $('fPlatform') ? $('fPlatform').value : '';
        var items = data.items.filter(function (i) {
            if (i.kind !== 'prod') return false;
            if (ft && i.type !== ft) return false;
            if (fp && i.platform !== fp) return false;
            return true;
        });
        var pages = Math.max(1, Math.ceil(items.length / PRODS_PER_PAGE));
        if (pageProds > pages) pageProds = pages;
        var box = $('prods');
        box.textContent = '';
        $('countProds').textContent = '(' + items.length + ')';
        if (!items.length) box.appendChild(el('p', 'text-body-secondary', SITE.t('Aucune sortie pour le moment.', 'No releases yet.')));
        var day = null, ul = null;
        items.slice((pageProds - 1) * PRODS_PER_PAGE, pageProds * PRODS_PER_PAGE).forEach(function (it) {
            var d = it.date.slice(0, 10);
            if (d !== day) {
                /* Un intertitre par jour, puis la liste des sorties du jour */
                day = d;
                box.appendChild(el('h3', 'release-day h6 font-monospace text-accent mt-4 mb-2',
                    when(it.date, { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' })));
                ul = el('ul', 'list-unstyled release-list mb-0');
                box.appendChild(ul);
            }
            var parts = (it.summary || '').split(' / ');
            var type = it.type || parts[0];
            var platform = it.platform || parts.slice(1).join(' / ');
            var li = el('li', 'release d-flex flex-wrap align-items-center gap-2');
            if (it.screenshot && SHOT.test(it.screenshot) && (type || '').toLowerCase() !== 'cracktro') {
                /* Capture hébergée par pouet.net (lien direct, sans copie), cliquable vers la fiche, créditée dessous.
                   Pas d'image pour les cracktros : elles montrent souvent des logos de jeux. */
                var fig = el('figure', 'release-shot mb-0');
                var hasVideo = /^[A-Za-z0-9_-]{11}$/.test(it.video || '');
                var link = el(hasVideo ? 'button' : 'a', hasVideo ? 'video-play release-play' : null);
                if (hasVideo) {
                    /* Vignette cliquable : lance la vidéo de la production sous la ligne */
                    link.type = 'button';
                    link.setAttribute('aria-label', SITE.t('Voir la vidéo de ', 'Watch the video of ') + (it.name || it.title));
                    var playIcon = el('span', 'video-icon small-icon');
                    var pi = el('i', 'fas fa-play'); pi.setAttribute('aria-hidden', 'true');
                    playIcon.appendChild(pi);
                    link.addEventListener('click', (function (row, vid, title) { return function () {
                        var box = row.querySelector('.release-video');
                        if (box) { box.remove(); return; }
                        box = el('div', 'release-video ratio ratio-16x9 w-100 mt-2');
                        var f = document.createElement('iframe');
                        f.src = 'https://www.youtube-nocookie.com/embed/' + vid + '?autoplay=1&rel=0';
                        f.title = title;
                        f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
                        f.allowFullscreen = true;
                        box.appendChild(f);
                        row.appendChild(box);
                        f.focus();
                    }; })(li, it.video, it.name || it.title));
                } else {
                    link.href = safe(it.url, 'https://www.pouet.net/'); link.rel = 'noopener'; link.tabIndex = -1;
                    link.setAttribute('aria-hidden', 'true');
                }
                var img = el('img');
                img.src = it.screenshot; img.alt = ''; img.loading = 'lazy'; img.decoding = 'async';
                img.width = 160; img.height = 120; img.referrerPolicy = 'no-referrer';
                img.onerror = function () { fig.remove(); };
                link.appendChild(img);
                if (hasVideo) link.appendChild(playIcon);
                fig.appendChild(link);
                fig.appendChild(el('figcaption', 'small text-body-secondary',
                    SITE.t('Image : ', 'Image: ') + (it.group || SITE.t('auteur', 'author')) + SITE.t(', via pouet.net', ', via pouet.net')));
                li.appendChild(fig);
            }
            var info = el('div', 'release-info d-flex flex-wrap align-items-center gap-2 flex-grow-1');
            if (type) info.appendChild(el('span', 'release-type font-monospace small', type));
            var a = el('a', 'fw-bold', it.name || it.title);
            a.lang = 'en'; a.classList.add('keep-lang');
            a.href = safe(it.url, 'https://www.pouet.net/');
            a.rel = 'noopener';
            info.appendChild(a);
            if (it.group) info.appendChild(el('span', 'text-body-secondary', SITE.t('par ', 'by ') + it.group));
            if (platform) info.appendChild(el('span', 'release-platform small ms-md-auto', platform));
            var note = typeNote(type);
            if (note) info.appendChild(el('p', 'release-note small text-body-secondary w-100 mb-1', note));
            li.appendChild(info);
            ul.appendChild(li);
        });
        pager($('pagerProds'), pages, pageProds, function (n) { pageProds = n; renderProds(); }, 'prods-title');
    }

    /* Vidéos : miniature + titre ; le lecteur YouTube (nocookie) n'est créé qu'au clic */
    var VIDEOS_PER_PAGE = 6, pageVideos = 1;
    function renderVideos() {
        var items = data.items.filter(function (i) { return i.kind === 'video' && /^[A-Za-z0-9_-]{11}$/.test(i.video || ''); });
        var pages = Math.max(1, Math.ceil(items.length / VIDEOS_PER_PAGE));
        if (pageVideos > pages) pageVideos = pages;
        var list = $('videos');
        list.textContent = '';
        $('countVideos').textContent = '(' + items.length + ')';
        if (!items.length) list.appendChild(el('li', 'col-12 text-body-secondary', SITE.t('Aucune vidéo pour le moment.', 'No videos yet.')));
        items.slice((pageVideos - 1) * VIDEOS_PER_PAGE, pageVideos * VIDEOS_PER_PAGE).forEach(function (it) {
            var li = el('li', 'col-md-6 col-lg-4');
            var card = el('article', 'card h-100 story');
            var frame = el('div', 'ratio ratio-16x9 video-box');
            var btn = el('button', 'video-play');
            btn.type = 'button';
            btn.setAttribute('aria-label', SITE.t('Lire la vidéo : ', 'Play video: ') + it.title);
            var img = el('img');
            img.src = 'https://i.ytimg.com/vi/' + it.video + '/hqdefault.jpg';
            img.alt = ''; img.loading = 'lazy'; img.decoding = 'async'; img.referrerPolicy = 'no-referrer';
            img.width = 480; img.height = 360;
            btn.appendChild(img);
            var ic = el('span', 'video-icon');
            var i2 = el('i', 'fas fa-play'); i2.setAttribute('aria-hidden', 'true');
            ic.appendChild(i2);
            btn.appendChild(ic);
            btn.addEventListener('click', function () {
                var f = document.createElement('iframe');
                f.src = 'https://www.youtube-nocookie.com/embed/' + it.video + '?autoplay=1&rel=0';
                f.title = it.title;
                f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
                f.referrerPolicy = 'strict-origin-when-cross-origin';
                f.allowFullscreen = true;
                frame.textContent = '';
                frame.appendChild(f);
                f.focus();
            });
            frame.appendChild(btn);
            card.appendChild(frame);
            var body = el('div', 'card-body d-flex flex-column gap-2');
            body.appendChild(el('p', 'story-kicker small font-monospace mb-0', when(it.date)));
            var h = el('h3', 'h6 fw-bold mb-0 keep-lang', it.title);
            h.lang = 'en';
            body.appendChild(h);
            var src = el('p', 'small mb-0 mt-auto');
            src.appendChild(el('span', 'text-body-secondary', SITE.t('Source : ', 'Source: ')));
            var a = el('a', null, SITE.t('chaîne YouTube ', 'YouTube channel ') + it.channel);
            a.href = /^https:\/\/www\.youtube\.com\/watch\?v=/.test(it.url) ? it.url : 'https://www.youtube.com/';
            a.rel = 'noopener';
            src.appendChild(a);
            body.appendChild(src);
            card.appendChild(body);
            li.appendChild(card);
            list.appendChild(li);
        });
        pager($('pagerVideos'), pages, pageVideos, function (n) { pageVideos = n; renderVideos(); }, 'videos-title');
    }

    function checked() { $('checked').textContent = new Intl.DateTimeFormat(locale(), { dateStyle: 'long', timeStyle: 'short', timeZone: 'UTC' }).format(toDate(data.checked)) + ' UTC'; }
    function renderAll() { checked(); fillProdFilters(); renderNews(); renderVideos(); renderProds(); }
    ['fProdType', 'fPlatform'].forEach(function (id) { if ($(id)) $(id).addEventListener('change', function () { pageProds = 1; renderProds(); }); });

    SITE.onLang(function () { if (data) renderAll(); });

    fetch('data/news.json', { cache: 'no-cache' })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function (json) { data = json; renderAll(); })
        .catch(function () {
            $('news').textContent = '';
            $('news').appendChild(el('li', 'col-12 text-danger', SITE.t(
                'Les actualités n\'ont pas pu être chargées. Consultez directement news.scene.org.',
                'News could not be loaded. Please check news.scene.org directly.')));
        });
})();
