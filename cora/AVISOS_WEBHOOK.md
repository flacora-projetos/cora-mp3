# Avisos de músicas novas por webhook

O Corá MP3 pode avisar cada pessoa, uma vez por dia no máximo, das músicas que chegaram na biblioteca dela.
O app **não envia WhatsApp sozinho**: ele chama um endereço HTTP seu (um *webhook*) com o texto pronto,
e quem recebe faz a entrega — um gateway de WhatsApp, um bot do Telegram, uma automação no n8n, o que você usar.
Desligado enquanto `CORA_WEBHOOK_URL` e `CORA_WEBHOOK_TOKEN` não estiverem definidos.

## Resumo

- O app guarda, para cada conta, um número de WhatsApp opcional e um nome para a saudação.
- A cada 15 minutos o app confere quem tem músicas novas **na própria biblioteca** (as que aquela conta baixou).
- Se a pessoa tem músicas novas e não recebeu aviso nas últimas 24 horas, o app faz **uma** chamada HTTP ao seu webhook
  com o resumo pronto. O receptor só entrega o texto (no WhatsApp ou onde quiser).
- Salvar o número não manda o histórico: conta só o que chegar **depois** de o número ser salvo.
- Se o receptor não responder ou responder erro, nada se perde: as mesmas músicas entram no próximo aviso,
  e o app tenta de novo na conferência seguinte (15 minutos depois).

## Configuração (no `.env` do app, nunca no código nem no Git)

| Variável | Obrigatória | Padrão | Para quê |
|---|---|---|---|
| `CORA_WEBHOOK_URL` | sim | — | Endereço do seu receptor (gateway de WhatsApp, bot, n8n, Zapier...). Sem ela o aviso fica desligado. |
| `CORA_WEBHOOK_TOKEN` | sim | — | Segredo combinado com o receptor (vai no cabeçalho `Authorization`). Sem ele o aviso fica desligado. |
| `CORA_WEBHOOK_INTERVAL_HOURS` | não | `24` | Intervalo mínimo entre dois avisos para a mesma pessoa. |
| `CORA_WEBHOOK_CHECK_MINUTES` | não | `15` | De quanto em quanto tempo o app confere se há o que avisar. |
| `CORA_APP_URL` | não | vazio | Link do app colocado no fim da mensagem ("Ouvir agora: …"). |

Gerar o token: `python -c "import secrets; print(secrets.token_urlsafe(32))"`. O mesmo valor vai no `.env` do app e no receptor.

Se o app roda em Docker, o endereço precisa ser alcançável de dentro do contêiner (por exemplo, um serviço na mesma rede Docker). Não é preciso abrir porta na internet.

## A chamada

```
POST <CORA_WEBHOOK_URL>
Authorization: Bearer <CORA_WEBHOOK_TOKEN>
Content-Type: application/json
Idempotency-Key: cora-<24 caracteres>
X-Cora-Event: novas_musicas
X-Cora-Version: 1
```

Corpo JSON (exemplo com números e músicas fictícios; a lista `musicas` foi encurtada):

```json
{
  "versao": 1,
  "evento": "novas_musicas",
  "id": "cora-3f9a0c1d2e4b5a6978c0d1e2",
  "enviado_em": "2026-12-17T09:00:00+00:00",
  "destino": {
    "whatsapp": "+5511900000002",
    "nome": "Ana",
    "usuario": "ana",
    "usuario_id": 2
  },
  "mensagem": "Oi, Ana! 🎵 8 músicas novas na sua biblioteca:\n• Legião Urbana - Tempo Perdido\n• Titãs - Epitáfio\n• Cássia Eller - Malandragem\n• Raul Seixas - Maluco Beleza\n• Kid Abelha - Como Eu Quero\n…e mais 3.\n\nOuvir agora: https://musica.exemplo",
  "total": 8,
  "musicas": [
    {"titulo": "Legião Urbana - Tempo Perdido", "adicionada_em": "2026-12-16T14:02:11+00:00"},
    {"titulo": "Titãs - Epitáfio", "adicionada_em": "2026-12-16T14:03:40+00:00"}
  ],
  "periodo": {
    "desde": "2026-12-16T12:00:00+00:00",
    "ate": "2026-12-16T18:45:02+00:00"
  },
  "app_url": "https://musica.exemplo"
}
```

Campos:

| Campo | O que é |
|---|---|
| `versao` | Versão do formato. Muda se a forma do corpo mudar. |
| `evento` | Sempre `novas_musicas` por enquanto. |
| `id` | Identificador do aviso; igual ao cabeçalho `Idempotency-Key`. Se chegar repetido, o receptor deve ignorar. |
| `enviado_em` | Quando o app montou o aviso (UTC). |
| `destino.whatsapp` | Número no formato `+<país><DDD><número>`, só dígitos depois do `+`. |
| `destino.nome` | Nome para a saudação (o que a pessoa salvou, ou o usuário com inicial maiúscula). |
| `destino.usuario`, `destino.usuario_id` | A conta no app, para registro. |
| `mensagem` | Texto pronto para enviar como está. Cita até 5 músicas e conta o resto. |
| `total` | Quantas músicas novas entraram neste aviso. |
| `musicas` | Até 50 músicas, da mais antiga para a mais nova (`titulo` é o nome do arquivo sem a extensão). |
| `periodo` | Intervalo coberto pelo aviso. |
| `app_url` | O link do app, se configurado. |

## A resposta que o app espera

- **Qualquer 2xx** (200, 201, 202, 204): o app considera entregue e não manda essas músicas de novo.
- **Qualquer outra coisa** (401, 4xx, 5xx, tempo esgotado em 10 segundos, conexão recusada): o app guarda as músicas
  e tenta de novo na próxima conferência. O corpo da resposta é ignorado.
- O receptor deve recusar com **401** quando o `Authorization` não for exatamente `Bearer <token>`.
- Sugestão para o receptor: responder 202 assim que validar o token e enfileirar o envio, para não segurar o app.

## Como cadastrar o número de cada pessoa

Por enquanto o número se grava pela API do app:

- `GET /api/me/whatsapp` — mostra o número, o nome, se o aviso está ativo para ela e se o servidor tem o webhook configurado.
- `PUT /api/me/whatsapp` com `{"whatsapp": "(11) 98765-4321", "nome": "Ana", "ativo": true}` — grava.
  Número brasileiro sem `+55` ganha o `55`. `"whatsapp": ""` apaga.
  **Só o administrador cadastra, troca ou apaga número** (aqui ou no de outra pessoa): assim ninguém aponta o aviso
  para um telefone que não é seu. A pessoa comum só muda o nome da saudação e liga ou desliga o aviso.
- `GET /api/me/whatsapp/preview` — mostra o que iria no próximo aviso, **sem enviar nada**.
- Administrador: `GET /api/users/whatsapp` (todos) e `PUT /api/users/<id>/whatsapp` (o de outra pessoa, mesmo corpo).

## Onde está no código

- Regra do aviso, formato e envio: `downtify/integrations/whatsapp_webhook.py`.
- Rotas e início da rotina: `downtify/web/routes/cora.py` (registrada em `downtify/web/routers.py` e iniciada em `downtify/web/app.py`).
- Testes (com servidor falso local, nenhuma mensagem real): `tests/test_cora_whatsapp_webhook.py`.
- Os números ficam na tabela `cora_whatsapp_profiles` do banco da biblioteca.
