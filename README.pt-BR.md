<p align="right"><a href="README.md">English</a> · <b>Português (BR)</b></p>

<h1 align="center">Corá MP3</h1>

<p align="center">
  Um player de música self-hosted, em português, com visual de toca-discos dos anos 60/70.
</p>

<p align="center">
  <img src="assets/readme/cora-vitrola.gif" alt="O player do Corá MP3: a capa do álbum é o selo de um disco de vinil, e o braço desce quando a música toca." width="100%">
</p>

<p align="center">
  <a href="#começo-rápido"><b>Começo rápido</b></a> ·
  <a href="#destaques">Destaques</a> ·
  <a href="#configuração">Configuração</a> ·
  <a href="#monte-o-seu-com-ia">Monte o seu com IA</a> ·
  <a href="#créditos-e-licença">Créditos</a>
</p>

## Destaques

- **Busca e download.** Procure uma música, um artista ou um álbum pelo nome e salve em MP3, com capa e tags, e com a letra quando ela é encontrada. Sem conta no Spotify nem chave de API.
- **Visual Vitrola.** Aperte o play e o braço desce sobre o disco girando, com a capa do álbum no selo. Um dial na página inicial muda as cores por quatro fases dos anos 60, ou deixa o ano da música escolher.
- **Quiz de gosto.** Cada pessoa marca estilos, artistas, épocas e climas, e o que não quer ouvir de jeito nenhum. As respostas viram sugestões diárias e, se ela ligar a opção, até 50 músicas novas baixadas por semana.
- **Biblioteca por pessoa.** Todo mundo tem sua conta, e cada um pode ver só as próprias músicas. [Ligue a opção](#uma-biblioteca-para-cada-pessoa) nas configurações.
- **Convites.** Uma página de boas-vindas que chama a pessoa pelo nome e leva ao quiz.
- **Avisos de músicas novas.** Um resumo do que chegou para cada pessoa, no máximo uma vez por dia, enviado a um webhook seu.
- **Português do Brasil.** O app já abre em português. Há outros idiomas nas configurações, mas o quiz e os convites só existem em português.

<p align="center">
  <img src="assets/readme/cora-inicio.png" alt="A página inicial do Corá MP3." width="49%">
  <img src="assets/readme/cora-player.png" alt="O player em tela cheia, com o disco e o braço do toca-discos." width="49%">
</p>
<p align="center">
  <img src="assets/readme/cora-quiz.png" alt="O quiz de gosto musical." width="66%">
  <img src="assets/readme/cora-celular.png" alt="O Corá MP3 no celular." width="30%">
</p>

## Começo rápido

Você precisa do Git e do [Docker](https://docs.docker.com/get-docker/) com Compose:

```bash
git clone https://github.com/flacora-projetos/cora-mp3.git && cd cora-mp3 && docker compose up -d --build
```

Abra [localhost:8000](http://localhost:8000) e entre com o usuário `admin` e a senha `downtify`. **Troque essa senha logo**, principalmente se mais alguém alcança o servidor.

As músicas ficam em `docker/downloads`, e o banco de dados e as configurações, em `docker/data`. Faça backup das duas pastas.

### Num servidor, com HTTPS

A pasta [`deploy/`](deploy/) traz um exemplo com o [Caddy](https://caddyserver.com/), que cuida do certificado para você. Aponte seu domínio para o servidor, coloque-o no lugar de `musica.exemplo.com` em [`deploy/Caddyfile`](deploy/Caddyfile) e rode:

```bash
cp deploy/.env.example deploy/.env
docker compose -f deploy/docker-compose.yml up -d --build
```

Coloque seu domínio também em `deploy/.env`. Nessa instalação, os arquivos ficam em `deploy/music` e `deploy/data`.

## Configuração

Todas estas variáveis são opcionais. Na instalação em servidor, elas vão em `deploy/.env`. No começo rápido, coloque-as em `environment:` no `docker-compose.yml`.

| Variável | Padrão | Para que serve |
| --- | --- | --- |
| `CORA_APP_URL` | vazio | Endereço do seu app, colocado no fim de cada aviso |
| `CORA_WEBHOOK_URL` | vazio | Para onde vão os avisos de músicas novas |
| `CORA_WEBHOOK_TOKEN` | vazio | Segredo enviado ao seu webhook em `Authorization: Bearer …` |
| `CORA_WEBHOOK_INTERVAL_HOURS` | `24` | Mínimo de horas entre dois avisos para a mesma pessoa |
| `CORA_WEBHOOK_CHECK_MINUTES` | `15` | De quantos em quantos minutos o app procura músicas novas para avisar |
| `CORA_CONVITE_PRIMEIRO_PASSO` | `/quiz` | Para onde leva o botão do convite |

O resto se ajusta dentro do app ou com as [variáveis de ambiente](docs/pt-BR/getting-started/environment-variables.md) do próprio Downtify.

### Uma biblioteca para cada pessoa

Por padrão, todas as contas dividem a mesma biblioteca. Para separar, entre como administrador, abra `/settings/library` e ligue **Cada usuário tem a própria biblioteca**. Os administradores continuam vendo tudo.

### Avisos

Os avisos ficam desligados até `CORA_WEBHOOK_URL` e `CORA_WEBHOOK_TOKEN` estarem preenchidas. O app não envia WhatsApp sozinho: ele entrega o texto pronto ao seu webhook, e um gateway de WhatsApp, um bot ou um fluxo no n8n faz o envio. Um administrador também precisa cadastrar o número de cada pessoa, por enquanto só pela API. Veja [o guia do webhook](cora/AVISOS_WEBHOOK.md).

### Convites

Crie a conta da pessoa e depois inclua o convite em `convites.json`, na pasta de dados:

```json
{
  "convites": [
    { "token": "<token aleatório>", "nome": "Ana", "de": "Bruno" }
  ]
}
```

A página abre em `/convite/<token>`. O token tem de 24 a 128 letras, números, `-` ou `_`; gere um aleatório com `python -c "import secrets; print(secrets.token_urlsafe(32))"`. O convite não cria a conta nem traz a senha, então mande o acesso separadamente.

## Monte o seu com IA

A skill em [`skills/cora-mp3/`](skills/cora-mp3/) ensina agentes de IA como este app é feito, para que eles ajudem você a montar a sua versão. Abra este repositório no seu agente e peça, por exemplo:

> Leia skills/cora-mp3/SKILL.md e me ajude a montar meu próprio player de música, com outro visual.

## Aviso legal

O Corá MP3 é para uso pessoal. Baixe só o que você tem direito de baixar e respeite os direitos autorais e os termos de serviço do YouTube. Este projeto não hospeda nem distribui música; o áudio vem de serviços de terceiros, e a responsabilidade pelo uso é sua.

## Créditos e licença

Feito sobre o [Downtify](https://github.com/henriquesebastiao/downtify), de Henrique Sebastião. A base de busca, download, biblioteca e player é trabalho do autor e de quem contribuiu com o Downtify. Se você gostar do app, apoie o autor original no [GitHub Sponsors](https://github.com/sponsors/henriquesebastiao) ou no [Buy Me a Coffee](https://www.buymeacoffee.com/henriquesebastiao).

O Corá MP3 é uma versão modificada do Downtify 3.16.0, sob a mesma licença, a [AGPL-3.0](LICENSE). Veja [o que mudamos](cora/MODIFICACOES.md). Se você publicar a sua própria versão modificada, quem usa precisa ter acesso ao código-fonte dela.

---

Se o Corá MP3 botou um disco para girar aí na sua casa, deixe uma estrela ⭐. Ela ajuda outras pessoas a encontrar o projeto.
