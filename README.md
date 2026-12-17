<p align="right"><b>English</b> · <a href="README.pt-BR.md">Português (BR)</a></p>

<h1 align="center">Corá MP3</h1>

<p align="center">
  A self-hosted music player, in Brazilian Portuguese, that looks and moves like a 1960s/70s turntable.
</p>

<p align="center">
  <img src="assets/readme/cora-vitrola.gif" alt="The Corá MP3 player: the album cover is the label of a vinyl record, and the tonearm comes down when the music plays." width="100%">
</p>

<p align="center">
  <a href="#quick-start"><b>Quick start</b></a> ·
  <a href="#highlights">Highlights</a> ·
  <a href="#configuration">Configuration</a> ·
  <a href="#build-your-own-with-ai">Build your own with AI</a> ·
  <a href="#credits-and-license">Credits</a>
</p>

## Highlights

- **Search and download.** Look up a song, artist or album by name and save it as MP3, with cover art and tags, plus lyrics when they are found. No Spotify account or API key.
- **Vitrola look.** Press play and the tonearm comes down on a spinning record, with the album cover as its label. A dial on the home page changes the colors through four phases of the 60s, or lets the year of the song choose.
- **Taste quiz.** Each person picks genres, artists, decades and moods, and what they never want to hear. The answers become daily suggestions and, if they turn it on, up to 50 new songs downloaded every week.
- **A library per person.** Everyone has an account, and each can see only their own music. [Turn it on](#a-library-for-each-person) in the settings.
- **Invitations.** A personal welcome page that greets your guest by name and leads to the quiz.
- **New music alerts.** A digest of each person's new songs, once a day at most, sent to a webhook of yours.
- **Portuguese first.** The app opens in Brazilian Portuguese. Other languages are in the settings, but the quiz and the invitations exist only in Portuguese.

<p align="center">
  <img src="assets/readme/cora-inicio.png" alt="The home page of Corá MP3." width="49%">
  <img src="assets/readme/cora-player.png" alt="The full-screen player, with the record and the tonearm." width="49%">
</p>
<p align="center">
  <img src="assets/readme/cora-quiz.png" alt="The taste quiz." width="66%">
  <img src="assets/readme/cora-celular.png" alt="Corá MP3 on a phone." width="30%">
</p>

## Quick start

You need Git and [Docker](https://docs.docker.com/get-docker/) with Compose:

```bash
git clone https://github.com/flacora-projetos/cora-mp3.git && cd cora-mp3 && docker compose up -d --build
```

Open [localhost:8000](http://localhost:8000) and sign in as `admin` with the password `downtify`. **Change that password right away**, above all if anyone else can reach the server.

Your music is saved in `docker/downloads`, and the database and settings in `docker/data`. Back up both.

### On a server, with HTTPS

[`deploy/`](deploy/) has an example with [Caddy](https://caddyserver.com/), which gets the certificate for you. Point your domain at the server, replace `musica.exemplo.com` with it in [`deploy/Caddyfile`](deploy/Caddyfile), and run:

```bash
cp deploy/.env.example deploy/.env
docker compose -f deploy/docker-compose.yml up -d --build
```

Set your domain in `deploy/.env` too. This setup keeps its files in `deploy/music` and `deploy/data`.

## Configuration

These variables are all optional. With the server setup, they go in `deploy/.env`. With the quick start, add them under `environment:` in `docker-compose.yml`.

| Variable | Default | What it does |
| --- | --- | --- |
| `CORA_APP_URL` | empty | Your app's address, added to the end of each alert |
| `CORA_WEBHOOK_URL` | empty | Where new music alerts are sent |
| `CORA_WEBHOOK_TOKEN` | empty | Secret sent to your webhook as `Authorization: Bearer …` |
| `CORA_WEBHOOK_INTERVAL_HOURS` | `24` | Minimum hours between two alerts to the same person |
| `CORA_WEBHOOK_CHECK_MINUTES` | `15` | How often the app checks for new songs to announce |
| `CORA_CONVITE_PRIMEIRO_PASSO` | `/quiz` | Where the button on an invitation leads |

Everything else is set inside the app or with Downtify's own [environment variables](docs/getting-started/environment-variables.md).

### A library for each person

By default, all accounts share one library. To separate them, sign in as an admin, open `/settings/library` and turn on **Cada usuário tem a própria biblioteca** (each user has their own library). Admins still see everything.

### Alerts

Alerts stay off until both `CORA_WEBHOOK_URL` and `CORA_WEBHOOK_TOKEN` are set. The app doesn't send WhatsApp messages itself: it hands the finished text, in Portuguese, to your webhook, and a WhatsApp gateway, a bot or an n8n flow delivers it. An admin also has to register each person's number, for now only through the API. See [the webhook guide](cora/AVISOS_WEBHOOK.md) (in Portuguese).

### Invitations

Create the person's account, then add the invitation to `convites.json` in the data folder:

```json
{
  "convites": [
    { "token": "<random token>", "nome": "Ana", "de": "Bruno" }
  ]
}
```

The page opens at `/convite/<token>`. The token takes 24 to 128 letters, numbers, `-` or `_`; make a random one with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. The invitation doesn't create the account or contain the password, so send those separately.

## Build your own with AI

The skill in [`skills/cora-mp3/`](skills/cora-mp3/) teaches AI coding agents how this app is put together, so they can help you build your own version. Open this repository in your agent and ask, for example:

> Read skills/cora-mp3/SKILL.md and help me build my own music player, with a different look.

## Legal notice

Corá MP3 is for personal use. Download only what you have the right to, and respect copyright and YouTube's terms of service. This project doesn't host or distribute music; the audio comes from third-party services, and you are responsible for how you use it.

## Credits and license

Built on [Downtify](https://github.com/henriquesebastiao/downtify) by Henrique Sebastião. The search, download, library and player foundations come from Downtify and its contributors. If you enjoy this app, support the original author on [GitHub Sponsors](https://github.com/sponsors/henriquesebastiao) or [Buy Me a Coffee](https://www.buymeacoffee.com/henriquesebastiao).

Corá MP3 is a modified version of Downtify 3.16.0, under the same [AGPL-3.0](LICENSE) license. [What we changed](cora/MODIFICACOES.md) is listed in Portuguese. If you publish your own modified version, its users must be able to get its source code.

---

If Corá MP3 got a record spinning at your place, leave a star ⭐. It helps other people find the project.
