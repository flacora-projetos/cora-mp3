# Corá MP3

O [roteiro em inglês](SKILL.md) e as 14 referências ensinam a montar um app de música em servidor próprio, do zero ou a partir do Downtify 3.16.0.

O guia cobre FastAPI e Vue, contas e bibliotecas por pessoa, busca, conversão de áudio autorizado, capas, letras, fila, karaokê, equalizador e o visual Vitrola. Também explica o quiz, as sugestões semanais, os convites, os avisos por webhook, a tradução, a publicação com Docker e Caddy e a oferta do código-fonte sob a AGPL.

## Como usar

Copie a pasta inteira `skills/cora-mp3`, incluindo `references`, para a raiz de habilidades do projeto de destino. A estrutura final depende da ferramenta.

- **Claude Code** — `.claude/skills/cora-mp3/SKILL.md`
- **Codex** — `.agents/skills/cora-mp3/SKILL.md`

Abra o projeto na ferramenta e peça, por exemplo, “Use a skill cora-mp3 para montar um player de música próprio. Comece com um arquivo local e teste a fila com duas contas”.

Os caminhos e testes citados são os do projeto de referência. A skill contém instruções e trechos de código. Para executar os testes originais, use uma cópia do projeto com as dependências instaladas.

Para adaptar um recurso, consulte as [receitas](references/recipes.md). Para investigar falhas, comece pelo [diagnóstico](references/troubleshooting.md). O filtro de biblioteca por pessoa controla a listagem e, sozinho, não protege o acesso direto aos arquivos.
