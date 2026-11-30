/* Hero Prime — rotação dos ecrãs e indicador na linha de transição (Odoo 19).
   requestAnimationFrame + transform para movimento fluido; imagens pré-descodificadas antes de cada troca.
   No editor: não roda; clique nos separadores para mostrar cada ecrã e substituir a imagem. */
(function () {
    'use strict';
    var heroes = new Map();

    function q(el, sel) { return Array.prototype.slice.call(el.querySelectorAll(sel)); }

    function isEditing(el) {
        return document.body.classList.contains('editor_enable') ||
            !!el.closest('.o_editable, [contenteditable="true"]');
    }

    function decode(img) {
        if (!img) return Promise.resolve();
        if (img.complete && img.naturalWidth) return img.decode ? img.decode().catch(function () {}) : Promise.resolve();
        return new Promise(function (res) {
            img.addEventListener('load', function () { (img.decode ? img.decode() : Promise.resolve()).catch(function () {}).then(res); }, { once: true });
            img.addEventListener('error', res, { once: true });
        });
    }

    function setBar(st, p) {
        st.tabs.forEach(function (t, i) {
            var f = t.querySelector('.sph-bar-fill');
            if (f) f.style.transform = 'scaleX(' + (i === st.index ? p : 0) + ')';
        });
    }

    function show(st, index) {
        var n = Math.min(st.slides.length, st.tabs.length) || st.slides.length;
        if (!n) return;
        index = ((index % n) + n) % n;
        var img = st.slides[index].querySelector('img');
        st.switching = true;
        decode(img).then(function () {
            st.slides.forEach(function (s, i) { s.classList.toggle('sph-active', i === index); });
            st.tabs.forEach(function (t, i) {
                t.classList.toggle('sph-active', i === index);
                t.setAttribute('aria-selected', i === index ? 'true' : 'false');
            });
            st.index = index;
            st.elapsed = 0;
            st.switching = false;
            setBar(st, 0);
        });
    }

    function register(el) {
        if (heroes.has(el)) return heroes.get(el);
        var st = {
            el: el,
            slides: q(el, '.sph-slide'),
            tabs: q(el, '.sph-tab'),
            index: 0, elapsed: 0, paused: false, switching: false,
        };
        var a = st.slides.findIndex(function (s) { return s.classList.contains('sph-active'); });
        st.index = a > 0 ? a : 0;
        var screen = el.querySelector('.sph-screen');
        if (screen) {
            screen.addEventListener('mouseenter', function () { st.paused = true; });
            screen.addEventListener('mouseleave', function () { st.paused = false; });
        }
        // pré-carregar e descodificar todos os ecrãs logo à partida
        st.slides.forEach(function (s) { decode(s.querySelector('img')); });
        heroes.set(el, st);
        return st;
    }

    function scan() {
        q(document, '.s_prime_hero').forEach(register);
        heroes.forEach(function (st, el) { if (!el.isConnected) heroes.delete(el); });
    }

    document.addEventListener('click', function (ev) {
        var tab = ev.target.closest && ev.target.closest('.s_prime_hero .sph-tab');
        if (!tab) return;
        ev.preventDefault();
        var st = register(tab.closest('.s_prime_hero'));
        show(st, st.tabs.indexOf(tab));
    });

    var last = 0;
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)');
    function frame(now) {
        var dt = last ? Math.min(now - last, 100) : 0;
        last = now;
        heroes.forEach(function (st) {
            if (isEditing(st.el)) { setBar(st, 1); return; }
            if (st.paused || st.switching || (reduce && reduce.matches)) return;
            var dur = (parseFloat(st.el.getAttribute('data-interval')) || 6) * 1000;
            st.elapsed += dt;
            if (st.elapsed >= dur) { setBar(st, 1); show(st, st.index + 1); return; }
            setBar(st, st.elapsed / dur);
        });
        requestAnimationFrame(frame);
    }

    document.addEventListener('visibilitychange', function () { last = 0; });
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', scan); else scan();
    new MutationObserver(scan).observe(document.documentElement, { childList: true, subtree: true });
    requestAnimationFrame(frame);
})();
