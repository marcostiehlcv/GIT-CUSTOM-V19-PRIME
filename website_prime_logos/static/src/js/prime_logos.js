/* Carrossel de Logos — uma ou mais faixas por bloco; cada .spl-viewport anima-se sozinha.
   .spl-reverse numa faixa = sentido contrário. Velocidade: data-speed na <section> (px/s).
   No editor fica parado e mostra os logos em grelha. */
(function () {
    'use strict';
    var rows = new Map();

    function isEditing(el) {
        return document.body.classList.contains('editor_enable') || !!el.closest('.o_editable, [contenteditable="true"]');
    }
    function build(st) {
        var track = st.track;
        track.querySelectorAll('.spl-clone').forEach(function (c) { c.remove(); });
        st.offset = 0; track.style.transform = ''; st.width = 0;
        if (isEditing(st.sec)) return;
        var originals = Array.prototype.slice.call(track.children);
        if (!originals.length) return;
        st.width = track.scrollWidth;
        var copies = Math.max(1, Math.ceil(st.vp.clientWidth / Math.max(st.width, 1)));
        for (var c = 0; c < copies; c++) originals.forEach(function (o) {
            var k = o.cloneNode(true);
            k.classList.add('spl-clone'); k.setAttribute('aria-hidden', 'true');
            k.querySelectorAll('img').forEach(function (i) { i.setAttribute('loading', 'eager'); });
            track.appendChild(k);
        });
    }
    function register(vp) {
        if (rows.has(vp)) return;
        var sec = vp.closest('.s_prime_logos'), track = vp.querySelector('.spl-track');
        if (!sec || !track) return;
        var st = { vp: vp, sec: sec, track: track, offset: 0, width: 0, paused: false, editing: isEditing(sec) };
        vp.addEventListener('mouseenter', function () { st.paused = true; });
        vp.addEventListener('mouseleave', function () { st.paused = false; });
        var imgs = track.querySelectorAll('img'), pending = imgs.length;
        var done = function () { if (--pending <= 0) build(st); };
        if (!pending) build(st);
        imgs.forEach(function (i) { if (i.complete) done(); else { i.addEventListener('load', done, { once: true }); i.addEventListener('error', done, { once: true }); } });
        rows.set(vp, st);
    }
    function scan() {
        document.querySelectorAll('.s_prime_logos .spl-viewport').forEach(register);
        rows.forEach(function (st, vp) {
            if (!vp.isConnected) { rows.delete(vp); return; }
            var ed = isEditing(st.sec);
            if (ed !== st.editing) { st.editing = ed; build(st); }
        });
    }
    var rt;
    window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(function () { rows.forEach(build); }, 200); });
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)');
    var last = 0;
    function frame(now) {
        var dt = last ? Math.min(now - last, 100) / 1000 : 0; last = now;
        rows.forEach(function (st) {
            if (st.editing || !st.width || st.paused || (reduce && reduce.matches)) return;
            var speed = parseFloat(st.sec.getAttribute('data-speed')) || 36;
            var rev = st.vp.classList.contains('spl-reverse') || st.sec.classList.contains('spl-reverse');
            if (rev) speed *= 0.8;
            st.offset = (st.offset + speed * dt) % st.width;
            st.track.style.transform = 'translate3d(' + (rev ? st.offset - st.width : -st.offset).toFixed(2) + 'px,0,0)';
        });
        requestAnimationFrame(frame);
    }
    document.addEventListener('visibilitychange', function () { last = 0; });
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', scan); else scan();
    new MutationObserver(function () { clearTimeout(scan.t); scan.t = setTimeout(scan, 150); })
        .observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ['class', 'contenteditable'] });
    requestAnimationFrame(frame);
})();
