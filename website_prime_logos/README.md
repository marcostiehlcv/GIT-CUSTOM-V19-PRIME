# website_prime_logos (Odoo 19)

Bloco reutilizável **Carrossel de Logos**: faixa contínua, sem saltos, com qualquer número de logos.

## Instalar
Copiar a pasta para os addons → Apps → Atualizar lista → instalar "Prime · Carrossel de Logos".
No editor: Blocos → *Content* → **Carrossel de Logos**. Pode ser usado em várias páginas e várias vezes na mesma página.

## Editar logos
No editor o carrossel fica parado e os logos aparecem em grelha.
- **Trocar**: clicar no logo → *Replace*.
- **Adicionar**: selecionar um logo (coluna) → botão **Duplicar**, depois *Replace*. Pode adicionar quantos quiser.
- **Remover**: selecionar o logo → **Apagar**.
- **Texto alternativo**: no painel da imagem (nome do cliente — importante para acessibilidade/SEO).
- Título e subtítulo editáveis diretamente.

## Logos
SVG ou PNG transparente, recortados sem margens. Altura de exibição: 44 px (32 px na variante compacta); largura máx. 180 px.

## Opções (editar HTML da `<section>`)
- `data-speed="40"` — velocidade em píxeis/segundo.
- Classes na `<section>`:
  - `spl-color` — logos a cores (por defeito: cinzento, cor ao passar o rato).
  - `spl-compact` — logos mais pequenos e mais juntos.
  - `spl-no-title` — esconde o título.
Pausa ao passar o rato; respeita "reduzir movimento" do sistema.
- `spl-cards` — cada logo num cartão branco (como na proposta).
- `spl-reverse` — move no sentido contrário. Para o efeito de duas faixas: dois blocos seguidos, o segundo com `spl-no-title spl-reverse`.

## v1.2 — duas faixas no mesmo bloco
- O bloco já vem com **duas faixas**: a de cima anda para a esquerda, a de baixo para a direita. Cada faixa tem os seus logos (duplicar / Replace / apagar em cada uma).
- Só uma faixa: classe `spl-one-row` na `<section>`.
- Fundo: Background → Theme/Custom do editor.
