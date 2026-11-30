# website_prime_hero (Odoo 19)

Bloco **Hero Prime** para o editor do website.

## Instalar
1. Copiar a pasta `website_prime_hero` para o diretório de addons.
2. Apps → Atualizar lista de apps → procurar "Prime · Hero Snippet" → Instalar.
3. Website → Editar → Blocos → secção *Intro* → arrastar **Hero Prime**.

## Editar no editor
- **Título, texto e botões**: clicar e editar diretamente.
- **Imagens dos ecrãs**: clicar num separador do indicador (primeHotel / primeEMS / primeRGM) para mostrar esse ecrã, clicar na imagem → *Replace*.
- **Nomes dos separadores**: texto editável.
- No editor a rotação fica parada; no site roda sozinha e pausa com o rato sobre o ecrã.

## Imagens
- Formato recomendado: **WebP** (qualidade ~90) a **1880×1600** (2x de 940×800), com o canto superior esquerdo como ponto de referência — o ecrã é cortado à direita e em baixo.
- Modelo: `static/src/img/modelo-ecra-940x800.svg`.

## Intervalo
Atributo `data-interval="6"` (segundos) na `<section class="s_prime_hero">` — alterar pelo editor de código HTML do bloco.

## Mais/menos ecrãs
O JS adapta-se ao número de pares `.sph-slide` / `.sph-tab` (mesmo índice `data-sph-index`). Para adicionar um 4.º, duplicar um par no editor HTML e ajustar `grid-template-columns` em `.sph-tabs` se necessário.
