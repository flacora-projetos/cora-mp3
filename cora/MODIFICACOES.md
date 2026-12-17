# Corá MP3 — o que mudou em relação ao Downtify

O Corá MP3 é uma **versão modificada** do [Downtify](https://github.com/henriquesebastiao/downtify),
de Henrique Sebastião, distribuída sob a mesma licença, a
[GNU Affero General Public License v3.0](../LICENSE). Todo o código original continua sendo do
autor do Downtify; as mudanças abaixo são nossas e seguem a mesma licença.

- **Base:** Downtify 3.16.0 (dezembro de 2026).
- **Modificações:** dezembro de 2026.

| Área | O que mudou |
|---|---|
| Idioma | Interface inteira em português do Brasil, com frases próprias. |
| Visual | Tema "Vitrola" (anos 60/70): toca-discos com braço e agulha que descem quando a música toca, capas como discos, paleta e tipografia próprias, novo logotipo e ícones. |
| Quiz de gosto | Quiz por pessoa (gêneros, artistas, épocas, com exemplos) que alimenta sugestões e um download semanal automático. |
| Biblioteca por pessoa | Opção para cada conta ver só a própria biblioteca (Configurações, desligada por padrão). |
| Convites | Página de boas-vindas personalizada por link (`/convite/<código>`), que leva ao quiz. |
| Avisos | Resumo diário das músicas novas de cada pessoa, entregue a um webhook seu (veja [AVISOS_WEBHOOK.md](AVISOS_WEBHOOK.md)). |
| Instalação | Exemplo de servidor com Docker e Caddy em `deploy/`. |

O histórico detalhado das mudanças fica no próprio Git deste repositório.

## Código-fonte para quem usa o app

A AGPL pede que quem usa o app pela rede tenha acesso ao código-fonte da versão que está rodando.
O link "Código-fonte" nos **Ajustes** do app aponta para este repositório. Se você publicar a sua
própria versão modificada, troque esse link pelo endereço do seu código.
