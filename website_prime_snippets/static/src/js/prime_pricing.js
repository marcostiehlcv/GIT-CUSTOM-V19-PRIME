/* Preços
   - Site: ao passar o rato numa linha, destaca a mesma linha em todos os planos.
   - Editor: clicar no ícone (✓ / —) à esquerda de uma linha troca incluído ↔ não incluído. */
(function () {
    'use strict';
    function editing() { return document.body.classList.contains('editor_enable'); }
    function idx(el) { return Array.prototype.indexOf.call(el.parentNode.querySelectorAll(':scope > .spp-li'), el); }
    document.addEventListener('mouseover', function (ev) {
        var li = ev.target.closest && ev.target.closest('.s_prime_pricing .spp-li');
        document.querySelectorAll('.s_prime_pricing .spp-hot').forEach(function (e) { e.classList.remove('spp-hot'); });
        if (!li || editing()) return;
        var box = li.closest('.spp-box'), i = idx(li);
        box.querySelectorAll('.spp-plan').forEach(function (p) {
            var r = p.querySelectorAll('.spp-list > .spp-li')[i];
            if (r) r.classList.add('spp-hot');
        });
    });
    document.addEventListener('click', function (ev) {
        if (!editing()) return;
        var li = ev.target.closest && ev.target.closest('.s_prime_pricing .spp-li');
        if (!li) return;
        var x = ev.clientX - li.getBoundingClientRect().left;
        if (x > 34) return; // só a zona do ícone
        var on = li.classList.contains('spp-on');
        li.classList.toggle('spp-on', !on);
        li.classList.toggle('spp-off', on);
    }, true);
})();
