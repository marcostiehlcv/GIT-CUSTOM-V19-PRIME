/* Projetos: todos fechados ao carregar; abre/fecha ao clicar; um de cada vez. Desligado no editor. */
(function () {
    'use strict';
    function editing() { return document.body.classList.contains('editor_enable') || !!document.querySelector('.o_editable'); }
    function init() {
        if (editing()) return;
        document.querySelectorAll('.s_prime_projects .spj-active').forEach(function (o) { o.classList.remove('spj-active'); });
    }
    function toggle(item) {
        var open = item.classList.contains('spj-active');
        item.closest('.spj-list').querySelectorAll('.spj-active').forEach(function (o) { o.classList.remove('spj-active'); });
        if (!open) item.classList.add('spj-active');
    }
    document.addEventListener('click', function (ev) {
        if (editing()) return;
        var h = ev.target.closest && ev.target.closest('.s_prime_projects .spj-head');
        if (h) toggle(h.closest('.spj-item'));
    });
    document.addEventListener('keydown', function (ev) {
        if (editing() || (ev.key !== 'Enter' && ev.key !== ' ')) return;
        var h = ev.target.closest && ev.target.closest('.s_prime_projects .spj-head');
        if (h) { ev.preventDefault(); toggle(h.closest('.spj-item')); }
    });
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
