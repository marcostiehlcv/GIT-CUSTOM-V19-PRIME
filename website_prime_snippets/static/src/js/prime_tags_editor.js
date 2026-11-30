/* Prime · Tags — painel rápido no editor (aparece ao clicar numa tag).
   Cor, estilo, tamanho e ícone. Trocar o ícone: duplo clique no ícone abre a galeria de ícones do Odoo. */
(function () {
    'use strict';
    var COLORS = [['', '#213F86'], ['spt-navy', '#0E1A3D'], ['spt-teal', '#0F6E7A'], ['spt-green', '#1D6A48'], ['spt-gold', '#B07A12'], ['spt-red', '#B23A2B'], ['spt-purple', '#5B3FA8'], ['spt-grey', '#3A4358']];
    var STYLES = [['', 'Suave'], ['spt-outline', 'Contorno'], ['spt-solid', 'Cheio'], ['spt-dot', 'Ponto']];
    var SIZES = [['spt-sm', 'P'], ['', 'M'], ['spt-lg', 'G']];
    var panel, current;
    function editing() { return document.body.classList.contains('editor_enable') || !!document.querySelector('.o_editable'); }
    function setGroup(tag, list, cls) {
        list.forEach(function (o) { if (o[0]) tag.classList.remove(o[0]); });
        if (cls) tag.classList.add(cls);
    }
    function btn(row, label, cls, list, swatch) {
        var b = document.createElement('button');
        b.type = 'button';
        if (swatch) { b.className = 'sw'; b.style.background = swatch; b.title = cls || 'azul'; } else b.textContent = label;
        var on = cls ? current.classList.contains(cls) : !list.some(function (o) { return o[0] && current.classList.contains(o[0]); });
        if (on) b.classList.add('on');
        b.addEventListener('mousedown', function (e) { e.preventDefault(); e.stopPropagation(); setGroup(current, list, cls); render(); });
        row.appendChild(b);
    }
    function row(title) {
        var r = document.createElement('div'); r.className = 'spt-panel-row';
        var t = document.createElement('b'); t.textContent = title; r.appendChild(t);
        panel.appendChild(r); return r;
    }
    function render() {
        if (!current) return;
        if (!panel) { panel = document.createElement('div'); panel.className = 'spt-panel'; panel.setAttribute('contenteditable', 'false'); document.body.appendChild(panel); }
        panel.innerHTML = '';
        var r1 = row('Cor'); COLORS.forEach(function (c) { btn(r1, '', c[0], COLORS, c[1]); });
        var r2 = row('Estilo'); STYLES.forEach(function (c) { btn(r2, c[1], c[0], STYLES); });
        var r3 = row('Tamanho'); SIZES.forEach(function (c) { btn(r3, c[1], c[0], SIZES); });
        var r4 = row('Ícone');
        var has = !!current.querySelector('.spt-ic');
        var b = document.createElement('button'); b.type = 'button'; b.textContent = has ? 'Remover ícone' : 'Adicionar ícone';
        b.addEventListener('mousedown', function (e) {
            e.preventDefault(); e.stopPropagation();
            var ic = current.querySelector('.spt-ic');
            if (ic) ic.remove(); else { ic = document.createElement('i'); ic.className = 'fa fa-check spt-ic'; current.insertBefore(ic, current.firstChild); }
            render();
        });
        r4.appendChild(b);
        var hint = document.createElement('span'); hint.style.color = '#8A92A6'; hint.textContent = has ? 'duplo clique no ícone para trocar' : '';
        r4.appendChild(hint);
        var rc = current.getBoundingClientRect();
        panel.style.top = (window.scrollY + rc.bottom + 8) + 'px';
        panel.style.left = (window.scrollX + rc.left) + 'px';
    }
    function close() { if (panel) { panel.remove(); panel = null; } current = null; }
    document.addEventListener('click', function (e) {
        if (!editing()) return close();
        if (panel && panel.contains(e.target)) return;
        var tag = e.target.closest && e.target.closest('.spt-tag');
        if (tag) { current = tag; render(); } else close();
    }, true);
    document.addEventListener('click', function (e) {
        if (editing()) return;
        var t = e.target.closest && e.target.closest('a.spt-tag[href="#"]');
        if (t) e.preventDefault();
    });
    window.addEventListener('scroll', function () { if (current) render(); }, true);
})();
