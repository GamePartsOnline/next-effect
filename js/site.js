/* Commun à toutes les pages : bascule FR / EN et thème clair / sombre. */
(function () {
    'use strict';
    var root = document.documentElement, listeners = [];

    function save(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }

    function applyLang(lang) {
        root.lang = lang;
        save('lang', lang);
        var t = root.getAttribute('data-title-' + lang);
        if (t) document.title = t;
        document.querySelectorAll('[data-label-' + lang + ']').forEach(function (el) {
            el.setAttribute('aria-label', el.getAttribute('data-label-' + lang));
        });
        var b = document.getElementById('langSwitch');
        if (b) {
            b.textContent = lang === 'fr' ? 'EN' : 'FR';
            b.setAttribute('aria-label', lang === 'fr' ? 'Switch to English' : 'Passer en français');
            b.lang = lang === 'fr' ? 'en' : 'fr'; b.classList.add('keep-lang');
        }
        updateThemeButton();
        listeners.forEach(function (cb) { cb(lang); });
    }

    function updateThemeButton() {
        var b = document.getElementById('themeSwitch');
        if (!b) return;
        var dark = root.getAttribute('data-bs-theme') === 'dark', fr = root.lang === 'fr';
        b.querySelector('i').className = 'fas ' + (dark ? 'fa-sun' : 'fa-moon');
        b.setAttribute('aria-label', dark
            ? (fr ? 'Passer au thème clair' : 'Switch to light theme')
            : (fr ? 'Passer au thème sombre' : 'Switch to dark theme'));
    }

    window.SITE = {
        lang: function () { return root.lang === 'en' ? 'en' : 'fr'; },
        t: function (fr, en) { return root.lang === 'en' ? en : fr; },
        onLang: function (cb) { listeners.push(cb); }
    };

    document.addEventListener('DOMContentLoaded', function () {
        var ls = document.getElementById('langSwitch'), ts = document.getElementById('themeSwitch');
        if (ls) ls.addEventListener('click', function () { applyLang(root.lang === 'fr' ? 'en' : 'fr'); });
        if (ts) ts.addEventListener('click', function () {
            var next = root.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark';
            root.setAttribute('data-bs-theme', next);
            save('theme', next);
            updateThemeButton();
        });
        applyLang(root.lang === 'en' ? 'en' : 'fr');
        /* Un lien vers une rubrique repliée (bible.html#sources) l'ouvre */
        function openTarget() {
            var t = location.hash && document.getElementById(location.hash.slice(1));
            if (t && t.tagName === 'DETAILS') { t.open = true; t.scrollIntoView(); }
        }
        openTarget();
        window.addEventListener('hashchange', openTarget);
        /* Tous les liens externes ouvrent directement le site cible dans un nouvel onglet */
        document.addEventListener('click', function (e) {
            var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
            if (!a || a.target) return;
            var href = a.getAttribute('href') || '';
            if (/^https?:\/\//i.test(href) && a.hostname && a.hostname !== location.hostname) {
                a.target = '_blank';
                a.rel = a.rel ? (a.rel.indexOf('noopener') === -1 ? a.rel + ' noopener' : a.rel) : 'noopener';
            }
        });
    });
})();
