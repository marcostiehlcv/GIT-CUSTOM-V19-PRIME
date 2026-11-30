/* Hero Coworking (Odoo 19) — rotação dos espaços, separadores na linha, setas, e painel de opções no editor.
   Editor: clique na zona das fotos ou nos separadores para abrir o painel. Duplo clique numa foto para a trocar. */
(function () {
    'use strict';
    var heroes = new Map();
    var LAYOUTS = [['spc-l-frame', 'Moldura'], ['spc-l-window', 'Janela'], ['spc-l-diptych', 'Díptico'], ['spc-l-mosaic', 'Mosaico']];
    var TRANS = [['spc-t-fade', 'Desvanecer'], ['spc-t-rise', 'Subir']];
    var INTERVALS = [5, 7, 9, 12];

    function q(el, sel) { return Array.prototype.slice.call(el.querySelectorAll(sel)); }
    function editing(el) { return document.body.classList.contains('editor_enable') || !!(el && el.closest('.o_editable, [contenteditable="true"]')); }
    function pad(n) { return (n < 10 ? '0' : '') + n; }
    function dur(st) { return (parseFloat(st.el.getAttribute('data-interval')) || 7) * 1000; }
    function shown(img) { var ph = img.closest('.spc-ph'); return !ph || getComputedStyle(ph).display !== 'none'; }

    // O Odoo põe loading="lazy" nas imagens: dentro de blocos escondidos nunca carregam. Forçar eager.
    function eager(img) { if (img.getAttribute('loading') !== 'eager') img.setAttribute('loading', 'eager'); }

    // Espera a imagem estar carregada e descodificada, no máximo 1,5 s (nunca bloqueia a rotação)
    function ready(img) {
        var p = (img.complete && img.naturalWidth) ? Promise.resolve() : new Promise(function (res) {
            img.addEventListener('load', res, { once: true });
            img.addEventListener('error', res, { once: true });
        });
        p = p.then(function () { return img.decode ? img.decode().catch(function () {}) : null; });
        return Promise.race([p, new Promise(function (res) { setTimeout(res, 1500); })]);
    }

    function refresh(st) {
        st.slides = q(st.el, '.spc-slide');
        st.tabs = q(st.el, '.spc-tab');
        var tot = st.el.querySelector('.spc-total');
        if (tot && tot.textContent !== pad(st.slides.length)) tot.textContent = pad(st.slides.length);
    }

    function setBar(st, p) {
        p = Math.round(p * 1000) / 1000;
        st.tabs.forEach(function (t, i) {
            var v = i === st.index ? p : 0;
            if (t._spcV === v) return;
            t._spcV = v;
            var f = t.querySelector('.spc-bar-fill');
            if (f) f.style.transform = 'scaleX(' + v + ')';
        });
    }

    function show(st, index) {
        refresh(st);
        var n = st.slides.length;
        if (!n) return;
        index = ((index % n) + n) % n;
        if (index === st.index && st.slides[index].classList.contains('spc-active')) { st.elapsed = 0; return; }
        var token = st.token = (st.token || 0) + 1;
        st.switching = true;
        var imgs = q(st.slides[index], '.spc-ph img').filter(shown);
        imgs.forEach(eager);
        Promise.all(imgs.map(ready)).then(function () {
            if (token !== st.token) return;
            requestAnimationFrame(function () {
                if (token !== st.token) return;
                var old = st.index;
                st.slides.forEach(function (s, i) {
                    s.classList.toggle('spc-active', i === index);
                    s.classList.toggle('spc-prev', i === old && i !== index);
                });
                st.tabs.forEach(function (t, i) {
                    t.classList.toggle('spc-active', i === index);
                    t.setAttribute('aria-selected', i === index ? 'true' : 'false');
                });
                var num = st.el.querySelector('.spc-num');
                if (num) num.textContent = pad(index + 1);
                st.index = index; st.elapsed = 0; st.switching = false;
                if (!editing(st.el)) setBar(st, 0);
            });
        });
    }

    var io = 'IntersectionObserver' in window ? new IntersectionObserver(function (entries) {
        entries.forEach(function (e) { var st = heroes.get(e.target); if (st) st.visible = e.isIntersecting; });
    }) : null;

    function register(el) {
        if (heroes.has(el)) return heroes.get(el);
        var st = { el: el, index: 0, elapsed: 0, switching: false, visible: true };
        refresh(st);
        var a = st.slides.findIndex(function (s) { return s.classList.contains('spc-active'); });
        st.index = a > 0 ? a : 0;
        heroes.set(el, st);
        if (io) io.observe(el);
        if (!editing(el)) {
            el.style.setProperty('--spc-dur', (dur(st) + 1500) + 'ms');
            el.classList.remove('spc-ready');
            q(el, '.spc-ph img').forEach(function (img) { eager(img); if (shown(img)) ready(img); });
            requestAnimationFrame(function () { requestAnimationFrame(function () { el.classList.add('spc-ready'); }); });
        }
        return st;
    }

    function scan() {
        q(document, '.s_prime_cowork').forEach(register);
        heroes.forEach(function (st, el) { if (!el.isConnected) { heroes.delete(el); if (io) io.unobserve(el); } });
    }

    document.addEventListener('click', function (ev) {
        var t = ev.target;
        if (!t.closest) return;
        var tab = t.closest('.s_prime_cowork .spc-tab');
        var nav = t.closest('.s_prime_cowork .spc-nav');
        if (!tab && !nav) return;
        ev.preventDefault();
        var st = register((tab || nav).closest('.s_prime_cowork'));
        refresh(st);
        if (tab) show(st, st.tabs.indexOf(tab));
        else show(st, st.index + (nav.classList.contains('spc-prev-btn') ? -1 : 1));
    });

    var last = 0;
    function frame(now) {
        var dt = last ? Math.min(now - last, 100) : 0;
        last = now;
        heroes.forEach(function (st) {
            if (editing(st.el) || st.switching || !st.visible || st.slides.length < 2) return;
            var d = dur(st);
            st.elapsed += dt;
            if (st.elapsed >= d) { setBar(st, 1); show(st, st.index + 1); return; }
            setBar(st, st.elapsed / d);
        });
        requestAnimationFrame(frame);
    }
    document.addEventListener('visibilitychange', function () { last = 0; });
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', scan); else scan();
    var pend = false;
    new MutationObserver(function () {
        if (pend) return; pend = true;
        requestAnimationFrame(function () { pend = false; scan(); });
    }).observe(document.documentElement, { childList: true, subtree: true });
    requestAnimationFrame(frame);

    // ---------------- Painel de opções (editor) ----------------
    var panel, cur;
    function swap(el, list, cls) { list.forEach(function (o) { el.classList.remove(o[0]); }); el.classList.add(cls); }
    function row(title) {
        var r = document.createElement('div'); r.className = 'spc-panel-row';
        var b = document.createElement('b'); b.textContent = title; r.appendChild(b);
        panel.appendChild(r); return r;
    }
    function button(r, label, on, fn) {
        var b = document.createElement('button'); b.type = 'button'; b.textContent = label;
        if (on) b.className = 'on';
        b.addEventListener('mousedown', function (e) { e.preventDefault(); e.stopPropagation(); fn(); render(); });
        r.appendChild(b);
    }
    function addSpace(st) {
        refresh(st);
        var s = st.slides[st.index].cloneNode(true), t = st.tabs[st.index].cloneNode(true);
        s.classList.remove('spc-active', 'spc-prev'); t.classList.remove('spc-active'); t._spcV = undefined;
        var nm = t.querySelector('.spc-tab-name'), sb = t.querySelector('.spc-tab-sub');
        if (nm) nm.textContent = 'Novo espaço';
        if (sb) sb.textContent = 'Localização';
        st.slides[st.slides.length - 1].after(s);
        st.tabs[st.tabs.length - 1].after(t);
        refresh(st); show(st, st.slides.length - 1);
    }
    function removeSpace(st) {
        refresh(st);
        if (st.slides.length < 2) return;
        st.slides[st.index].remove(); if (st.tabs[st.index]) st.tabs[st.index].remove();
        st.index = -1; refresh(st); show(st, 0);
    }
    function place() {
        if (!panel || !cur) return;
        var m = cur.querySelector('.spc-media') || cur, rc = cur.getBoundingClientRect(), rm = m.getBoundingClientRect();
        panel.style.top = (window.scrollY + Math.max(rc.top, 0) + 16) + 'px';
        panel.style.left = (window.scrollX + Math.max(16, Math.min(rm.left + 16, window.innerWidth - 400))) + 'px';
    }
    function render() {
        if (!cur) return;
        var st = register(cur);
        if (!panel) { panel = document.createElement('div'); panel.className = 'spc-panel'; panel.setAttribute('contenteditable', 'false'); document.body.appendChild(panel); }
        panel.innerHTML = '';
        var head = document.createElement('div'); head.className = 'spc-panel-head'; head.textContent = 'Hero Coworking';
        var x = document.createElement('button'); x.type = 'button'; x.className = 'spc-x'; x.textContent = '✕';
        x.addEventListener('mousedown', function (e) { e.preventDefault(); e.stopPropagation(); close(); });
        head.appendChild(x); panel.appendChild(head);
        var r1 = row('Layout');
        LAYOUTS.forEach(function (l) { button(r1, l[1], cur.classList.contains(l[0]), function () { swap(cur, LAYOUTS, l[0]); }); });
        var r2 = row('Transição');
        TRANS.forEach(function (l) { button(r2, l[1], cur.classList.contains(l[0]), function () { swap(cur, TRANS, l[0]); }); });
        button(r2, 'Zoom lento', cur.classList.contains('spc-kb'), function () { cur.classList.toggle('spc-kb'); });
        var r3 = row('Tempo por espaço');
        var iv = parseFloat(cur.getAttribute('data-interval')) || 7;
        INTERVALS.forEach(function (s) { button(r3, s + ' s', iv === s, function () { cur.setAttribute('data-interval', String(s)); }); });
        refresh(st);
        var r4 = row('Espaços · ' + st.slides.length);
        button(r4, '+ Adicionar espaço', false, function () { addSpace(st); });
        if (st.slides.length > 1) button(r4, '− Remover o atual', false, function () { removeSpace(st); });
        var h = document.createElement('div'); h.className = 'spc-hint';
        h.textContent = 'Clique nos separadores para ver cada espaço · duplo clique numa foto para a trocar. O Díptico usa as fotos 1 e 2; o Mosaico usa as 3. As transições só se veem fora do modo de edição.';
        panel.appendChild(h);
        place();
    }
    function close() { if (panel) { panel.remove(); panel = null; } cur = null; }
    document.addEventListener('click', function (e) {
        if (!editing(e.target && e.target.closest ? e.target.closest('.s_prime_cowork') : null)) { if (panel) close(); return; }
        if (panel && panel.contains(e.target)) return;
        var hit = e.target.closest && e.target.closest('.s_prime_cowork .spc-media, .s_prime_cowork .spc-seam');
        if (hit) { cur = hit.closest('.s_prime_cowork'); render(); }
        else if (!(e.target.closest && e.target.closest('.o_we_toolbar, .o_select_media_dialog, .modal'))) close();
    }, true);
    var placing = false;
    window.addEventListener('scroll', function () {
        if (!cur || placing) return; placing = true;
        requestAnimationFrame(function () { placing = false; place(); });
    }, true);
})();
