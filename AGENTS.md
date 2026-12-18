# Corá MP3 — regras deste repositório (leia antes de tudo)

Versão modificada do Downtify 3.16.0 (`henriquesebastiao/downtify`, AGPL-3.0), publicada como
**`flacora-projetos/cora-mp3`** (repositório público). Primeira versão em 16/12/2026.
Leitura do estado: `README.md` (inglês) e `README.pt-BR.md` (português), mais o `CHANGELOG`.

Esta é a distribuição pública. Antes de editar, confirme se a mudança pertence à versão pública ou a outro projeto. Não traga dados, configurações ou instruções privadas para a distribuição.

## Proibido sem OK do PO

- Push, publicação, release, imagem no Docker Hub, alteração em serviço externo.
- Mantenha as automações herdadas desligadas. Ao atualizar a base, confira e remova qualquer workflow reintroduzido, inclusive `.github/workflows/`, `dependabot.yml` e `labeler.yml`, antes de enviar.
- Segredos nunca no Git nem na conversa (`.env` fica fora do Git).

## Como trabalhar

- Mude o mínimo do código original: prefira arquivos novos e pontos de extensão, para continuar
  dando para puxar atualizações do upstream.
- Comunicação com o PO em português do Brasil, sem jargão.
- O guia de código do autor original está preservado na íntegra em
  `docs-mod/UPSTREAM_DOWNTIFY_CLAUDE.md` — **leitura sob demanda**, pelos gatilhos abaixo.
  Até 18/12/2026 ele era o conteúdo do `CLAUDE.md` da raiz e carregava 27.910 bytes em toda
  sessão aberta nesta pasta.

## Gatilhos — leia ANTES de agir (em `docs-mod/UPSTREAM_DOWNTIFY_CLAUDE.md`)

- **Antes de escrever ou mexer em código Python:** seções *Coding standards* (ruff com
  `line-length = 79`, aspas simples, type hints, `loguru` — nunca reconfigurar o `logging` da
  stdlib) e *Layout* (camadas `web → services → domínio → core`, que só apontam para um lado).
- **Antes de mexer em qualquer tela da interface web:** seção *Motion, skeletons and lazy
  loading* inteira — só tokens de duração e easing, só `opacity`/`transform`/`filter`/`clip-path`
  se mexem, todo estado de carregamento é esqueleto com a forma do que vem, e reduzir movimento
  não é opcional.
- **Antes de mexer em metadados do Spotify, busca de áudio, download ou playlist M3U:** seções
  *Domain gotchas* e *Testing*.
- **Antes de mexer na biblioteca, em quem enxerga o quê ou no upgrade da biblioteca:** itens
  *Shared library / hiding*, *Library upgrade*, *Explicit mark* e *Tag embedding*.
- **Antes de dar uma tarefa por terminada:** seções *Quality bar* e *Final reply* — descontando
  release, Docker Hub, site público de documentação e o repositório Android, que não se aplicam.
- **Antes de investigar sem saber por onde começar:** seção *Useful entry points*.
