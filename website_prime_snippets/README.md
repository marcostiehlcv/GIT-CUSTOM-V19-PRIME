# website_prime_snippets (Odoo 19)

Três blocos reutilizáveis em Blocos → *Content*: **Prime · Preços**, **Prime · FAQ**, **Prime · Parceiros**.

## Prime · Preços
Pensado para ser reutilizado em qualquer produto (primeERP, primeHotel, primePOS…).
- **Tudo editável no editor**: rótulo do topo, nome, descrição, preço, botão (texto + link), "Inclui", cada linha (título + subtexto) e a nota final.
- **Linha incluída / não incluída**: classe do `<li>` → `spp-on` (✓) ou `spp-off` (— e subtexto escondido). Os ícones são automáticos.
- **Adicionar/remover linhas**: duplicar/apagar um `<li>`. Manter **o mesmo número de linhas** em todos os planos para ficarem alinhadas (a comparação ao passar o rato usa a posição da linha).
- **Plano em destaque**: classe `spp-featured` no `div.spp-plan` (azul, maior). **Estrela** no rótulo: `spp-star`.
- **Número de planos**: duplicar um `div.spp-plan` — as colunas ajustam-se sozinhas (2, 3 ou 4).
- Textos longos são cortados com "…" para não desalinhar; manter títulos e subtextos curtos.
- Telemóvel: planos em coluna, destacado primeiro.

## Prime · FAQ
- Cartões numerados com botão +/−; abre uma pergunta de cada vez. No editor todas as respostas ficam visíveis.
- Adicionar pergunta: duplicar uma `details.spf-item` e atualizar o número.
- Cartão de contacto à esquerda (email/telefone editáveis), fixo ao fazer scroll em desktop.
- Telemóvel: título antes das perguntas.

## Prime · Parceiros
- Lista editorial: logo (máx. 48 px de altura), nome, cidade e "Contactar →". Duplicar uma linha para adicionar; link editável.

## Prime · Tags (inner content)
Arrastar de Blocos → **Inner content** → **Prime · Tags** para dentro de qualquer bloco (texto, cartão, coluna…).
- **Clicar numa tag** no editor abre um painel: **Cor** (8 cores), **Estilo** (Suave, Contorno, Cheio, Ponto), **Tamanho** (P/M/G) e **Ícone** (adicionar/remover).
- **Trocar o ícone**: duplo clique no ícone → galeria de ícones do Odoo.
- **Texto e link**: editar diretamente; link pela barra de link do Odoo.
- **Adicionar tag**: copiar/colar uma tag existente, ou duplicar o bloco.
- Hover com preenchimento e seta ↗ em tags com link.

## Edição no editor (v1.2)
- **Cor de fundo**: todos os blocos usam as cores do tema (Background → Theme/Custom). Já não há fundos fixos no código.
- **Textos**: clicar diretamente — perguntas, respostas, nomes e cidades são parágrafos normais. Os links estão só no "Contactar →" e no email/telefone.
- **Adicionar FAQ / parceiro**: selecionar o cartão → botão **Duplicar** (⧉) na barra; **Apagar** (🗑) para remover. Atualizar o número da pergunta à mão.
- No editor a FAQ mostra todas as respostas abertas para edição; no site abre uma de cada vez.

## Preços — editar linhas (v1.3)
- **Adicionar linha**: clicar na linha → **Duplicar** (⧉) na barra. Fazer o mesmo nos outros planos para manter o alinhamento.
- **Incluído / não incluído**: no editor, **clicar no ícone ✓ ou —** à esquerda da linha.
- **Adicionar plano**: selecionar a coluna do plano → **Duplicar**.

## Prime · Passos
Para "como aderir", fluxos, processos, onboarding.
- **Adicionar passo**: selecionar a coluna do passo → **Duplicar**. A numeração (01, 02, 03…) é **automática**.
- **Lista**: texto normal com marcadores ✓ — Enter cria novo item; apagar todos os itens esconde a lista.
- Linha de progresso desenha-se ao entrar no ecrã; hover destaca o passo.
- **Vertical** (fluxos longos ou com mais de 4 passos): classe `spst-vertical` na `<section>`. Em telemóvel fica sempre vertical.
- Fundo: Background → Theme/Custom.

## Prime · Funcionalidades
Grelha de cartões com ícone, título, descrição, lista ✓ e link "Saber mais →".
- **Ícone**: duplo clique → galeria de ícones do Odoo.
- **Adicionar cartão**: selecionar a coluna → **Duplicar**. Lista: Enter cria item; apagar todos esconde a lista.
- **Link**: editar "Saber mais →" (apagar o texto esconde-o).
- Hover: cartão sobe, ícone enche e roda ligeiramente, seta avança.
- **Variantes** (classe na `<section>`): `spft-3` (3 colunas), `spft-compact` (mais denso), `spft-no-link` (sem links).
- **Fundo escuro**: Background → Theme → preset escuro (4 ou 5) adapta cartões e textos automaticamente.

## Tags — onde largar (v1.6.1)
O bloco usa as mesmas zonas do bloco *Badge* do Odoo: pode ser largado junto a títulos, parágrafos e outros textos dentro de qualquer bloco.

## Prime · Projetos (v1.7.0)
- Arraste **Prime · Projetos** (grupo Conteúdo). No editor, todos os projetos aparecem abertos para edição.
- **Adicionar projeto:** selecione um projeto e use *Duplicar*; arraste para reordenar; *Eliminar* para remover.
- **Imagem:** clique duas vezes na imagem e substitua (ideal 1600×1000, ecrã do sistema).
- Cliente, nome, setor, ano, descrição e pontos são texto editável.
- No site: o primeiro projeto abre por defeito; no desktop abre ao passar o rato; no telemóvel todos aparecem como cartões abertos.

## Prime · Catálogo de projetos (v1.8.0)
- Grelha de cartões com filtros para a página /projetos. Use por baixo do título e dos números existentes.
- **Filtros automáticos:** são criados a partir da tag de setor de cada cartão (ex.: "Gestão Académica"). Para mudar ou criar uma categoria, basta editar o texto da tag. Com uma só categoria, os filtros não aparecem.
- **Adicionar projeto:** selecione um cartão (coluna) e use *Duplicar*. Imagem: duplo clique para substituir (ideal 1600×1000). Link: clique em "Ver projeto" e edite o URL (o cartão inteiro segue esse link no site).
- O texto do botão "Todos" muda-se no atributo data-all-label da secção.
