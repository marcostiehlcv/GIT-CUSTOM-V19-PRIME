/* Passos: desenha a linha de progresso quando o bloco entra no ecrã. */
(function () {
    'use strict';
    if (!('IntersectionObserver' in window)) return;
    var io = new IntersectionObserver(function (es) {
        es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('spst-in'); io.unobserve(e.target); } });
    }, { threshold: 0.35 });
    function scan() { document.querySelectorAll('.s_prime_steps .spst-row:not(.spst-in)').forEach(function (r) { io.observe(r); }); }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', scan); else scan();
    new MutationObserver(function () { clearTimeout(scan.t); scan.t = setTimeout(scan, 200); }).observe(document.documentElement, { childList: true, subtree: true });
})();
