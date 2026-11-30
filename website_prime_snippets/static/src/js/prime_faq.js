/* FAQ: todas fechadas ao carregar; abre/fecha ao clicar; uma de cada vez. Desligado no editor. */
(function () {
    'use strict';
    function editing() { return document.body.classList.contains('editor_enable') || !!document.querySelector('.o_editable'); }
    // Todas fechadas ao carregar (limpa estados guardados pelo editor)
    function init() {
        if (editing()) return;
        document.querySelectorAll('.s_prime_faq .spf-open').forEach(function (o) { o.classList.remove('spf-open'); });
    }
    function toggle(item) {
        var sec = item.closest('.s_prime_faq');
        var open = item.classList.contains('spf-open');
        sec.querySelectorAll('.spf-open').forEach(function (o) { o.classList.remove('spf-open'); });
        if (!open) item.classList.add('spf-open');
    }
    document.addEventListener('click', function (ev) {
        if (editing()) return;
        var q = ev.target.closest && ev.target.closest('.s_prime_faq .spf-q');
        if (q) toggle(q.closest('.spf-item'));
    });
    document.addEventListener('keydown', function (ev) {
        if (editing() || (ev.key !== 'Enter' && ev.key !== ' ')) return;
        var b = ev.target.closest && ev.target.closest('.s_prime_faq .spf-btn');
        if (b) { ev.preventDefault(); toggle(b.closest('.spf-item')); }
    });
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
