/* Catálogo de projetos: filtros gerados automaticamente a partir da tag de setor de cada cartão. */
(function () {
    'use strict';
    function editing() { return document.body.classList.contains('editor_enable') || !!document.querySelector('.o_editable'); }
    function build(sec) {
        var box = sec.querySelector('.spc-filters'); if (!box) return;
        var cols = [].slice.call(sec.querySelectorAll('.spc-col'));
        box.innerHTML = '';
        cols.forEach(function (c) { c.classList.remove('spc-hide', 'spc-in'); });
        if (editing()) return;
        var cats = [], count = {};
        cols.forEach(function (c) { var t = (c.querySelector('.spc-sector') || {}).textContent; t = (t || '').trim(); c.dataset.cat = t; if (!t) return; if (!count[t]) { count[t] = 0; cats.push(t); } count[t]++; });
        if (cats.length < 2) return;
        var all = sec.getAttribute('data-all-label') || 'Todos';
        [[all, cols.length, '*']].concat(cats.map(function (c) { return [c, count[c], c]; })).forEach(function (f, i) {
            var b = document.createElement('button'); b.type = 'button'; b.className = 'spc-filter' + (i === 0 ? ' spc-on' : ''); b.dataset.f = f[2];
            b.innerHTML = '<span></span><span class="spc-count"></span>'; b.firstChild.textContent = f[0]; b.lastChild.textContent = f[1];
            box.appendChild(b);
        });
    }
    function apply(sec, f) {
        sec.querySelectorAll('.spc-filter').forEach(function (b) { b.classList.toggle('spc-on', b.dataset.f === f); });
        sec.querySelectorAll('.spc-col').forEach(function (c, i) {
            var show = f === '*' || c.dataset.cat === f;
            c.classList.toggle('spc-hide', !show); c.classList.remove('spc-in');
            if (show) { void c.offsetWidth; c.style.animationDelay = (i % 6) * 40 + 'ms'; c.classList.add('spc-in'); }
        });
    }
    document.addEventListener('click', function (ev) {
        var b = ev.target.closest && ev.target.closest('.s_prime_project_grid .spc-filter');
        if (b && !editing()) apply(b.closest('.s_prime_project_grid'), b.dataset.f);
    });
    // Cartão inteiro clicável (só no site; no editor cada texto é editável)
    document.addEventListener('click', function (ev) {
        if (editing() || !ev.target.closest) return;
        var card = ev.target.closest('.s_prime_project_grid .spc-card');
        if (!card || ev.target.closest('a')) return;
        var a = card.querySelector('a.spc-more'); if (a && a.href) { if (ev.ctrlKey || ev.metaKey) window.open(a.href); else window.location.href = a.href; }
    });
    function init() { document.querySelectorAll('.s_prime_project_grid').forEach(build); }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
