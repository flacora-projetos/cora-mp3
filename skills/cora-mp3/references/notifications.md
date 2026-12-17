# Welcome links and optional delivery

## Invitations

Read `downtify/auth/convites.py` and `downtify/web/routes/cora.py`. Create a private UTF-8 `convites.json` in paths.DATABASE_DIR (default /data). Replace the sample token with a fresh secret from `secrets.token_urlsafe(32)` before use.

```json
{"convites":[{"token":"REPLACE_WITH_RANDOM_TOKEN","nome":"Ana","de":"Bruno","primeiro_passo":"/quiz"}]}
```

Use 24–128 letters, digits, underscores or hyphens and a nonempty nome. Prefer local paths. The fallback is CORA_CONVITE_PRIMEIRO_PASSO, then /quiz. GET `/convite/{token}` renders a welcome page or a non-cached 404. Keep sign-in separate. Treat the URL as private and remove the entry to revoke it.

## Sender

Register cora.router in `downtify/web/routers.py` and start cora_routes.run in `downtify/web/app.py`. Use `downtify/integrations/whatsapp_webhook.py` and `cora/AVISOS_WEBHOOK.md` as the contract.

- Set CORA_WEBHOOK_URL and CORA_WEBHOOK_TOKEN together. CORA_APP_URL optionally adds a listening link. CORA_WEBHOOK_CHECK_MINUTES defaults to 15 and CORA_WEBHOOK_INTERVAL_HOURS to 24 per account.
- Admins manage numbers with GET /api/users/whatsapp and PUT /api/users/{user_id}/whatsapp. Ordinary listeners can GET or PUT /api/me/whatsapp to manage nome and ativo. Only admins can change the number. Use GET /api/me/whatsapp/preview for a dry run.
- Start from the time the number was saved. Count newly owned songs. The message names up to five and musicas lists up to 50. Use total for the full count. A 2xx response advances delivery state. Errors and timeouts (10 seconds) leave songs pending.

## Example AI agent receiver

This is a proposed external worker for a WhatsApp gateway, bot or n8n workflow. Keep authentication, validation and destination binding in trusted code. Give the agent one tool scoped to the accepted event. Treat song titles and message text as untrusted data.

```text
on POST(request):
    require constant-time match of Authorization with "Bearer " + secret else 401
    p = validate_json_schema(request.body)
    require p.versao == 1 and p.evento == "novas_musicas"
    require X-Cora-Version == "1" and X-Cora-Event == p.evento
    require Idempotency-Key == p.id and consent_for(p.destino.whatsapp)
    durably_enqueue_once(key=p.id, payload=p) or return 503 on storage failure
    return 202  # also for an already accepted ID

worker(p):
    bind send_current() to gateway.send(p.destino.whatsapp, p.mensagem, key=p.id)
    agent.run("Call send_current once. Do not rewrite the message.", tools=[send_current])
    mark complete only on a confirmed gateway receipt
    retry unresolved jobs using the same key
```

Keep credentials, numbers and message bodies out of model prompts and logs. Enforce single delivery in the tool and use gateway idempotency where supported. After a 202 the receiver owns retries. Test duplicate IDs, wrong tokens, queue failure and retries with a fake gateway. See `tests/test_cora_whatsapp_webhook.py`.

## Build the private state first

Mount the data directory persistently and restrict its readers.
Generate one token per invitation in a private terminal.

```sh
python -c "import secrets; print(secrets.token_urlsafe(32))"
```
Avoid putting it in a command argument, screenshot or access log.
Load a valid entry, then remove it and request the same URL again.
Expect a missing invitation page without cached personal content.
The welcome link conveys no account role or password.

`downtify/auth/convites.py:39`

```python
@dataclass(frozen=True)
class Convite:
    token: str
    nome: str
    de: str
    primeiro_passo: str


def default_first_step(env: Optional[dict[str, str]] = None) -> str:
    env = os.environ if env is None else env
    return safe_link(env.get('CORA_CONVITE_PRIMEIRO_PASSO', '')) or (
        DEFAULT_FIRST_STEP
    )


def safe_link(value: Any) -> str:
    """*value* when it is a local path or an http(s) address, else ``''``."""

    text = str(value or '').strip()
    if text.startswith('/') and not text.startswith('//'):
        return text
    if re.match(r'^https?://[^\s/]+', text, re.IGNORECASE):
        return text
    return ''
```

`downtify/integrations/whatsapp_webhook.py:218`

```python
                CREATE TABLE IF NOT EXISTS cora_whatsapp_profiles (
                    user_id INTEGER PRIMARY KEY,
                    phone TEXT NOT NULL DEFAULT '',
                    name TEXT NOT NULL DEFAULT '',
                    enabled INTEGER NOT NULL DEFAULT 1,
                    cursor TEXT NOT NULL DEFAULT '',
                    last_sent_at TEXT NOT NULL DEFAULT ''
                )
```

The delivery cursor identifies which acquisitions have already been considered.
The last send time controls the interval independently of the cursor.
Persist both across restarts. Replaying every historical acquisition on setup
would send an unexpected digest to a newly registered destination.

## Configure the account API

Use the admin route to associate a validated destination with a consenting user.
An ordinary account can PUT {"nome":"Ana","ativo":true} to /api/me/whatsapp.
The returned profile also describes whether the sender is configured.
A GET on the same path requires no body.
A preview must leave the cursor and last send time unchanged.

`downtify/web/routes/cora.py:85`

```python
    return {
        'usuario_id': profile['user_id'],
        'whatsapp': profile['phone'],
        'nome': profile['name'],
        'ativo': profile['enabled'],
        'ultimo_envio': profile['last_sent_at'],
        'ligado': wj.WebhookConfig.from_env().enabled,
    }
```

`downtify/web/routes/cora.py:130`

```python
    data = await _body(request)
    principal = deps.principal_of(request)
    if 'whatsapp' in data and not (principal and principal.is_admin):
        try:
            wanted = wj.clean_phone(data['whatsapp'])
        except wj.PhoneError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        if wanted != _store().get(user_id)['phone']:
            raise HTTPException(
                status_code=403,
                detail='Só o administrador cadastra ou troca o número',
            )
    return _save(user_id, data)
```

Test the admin route with a fake phone validator and transport.
Confirm an ordinary account cannot redirect its summary to another recipient.
A malformed destination and an unauthorized change are separate failures.

## Implement the receiver boundary

`downtify/integrations/whatsapp_webhook.py:360`

```python
    headers = {
        'Authorization': f'Bearer {config.token}',
        'Content-Type': 'application/json',
        'Idempotency-Key': payload['id'],
        'X-Cora-Event': payload['evento'],
        'X-Cora-Version': str(PAYLOAD_VERSION),
    }
```

`downtify/integrations/whatsapp_webhook.py:182`

```python
    return {
        'versao': PAYLOAD_VERSION,
        'evento': EVENT,
        'id': f'cora-{digest}',
        'enviado_em': (sent_at or _now()).isoformat(),
        'destino': {
            'whatsapp': profile['phone'],
            'nome': name,
            'usuario': profile.get('username') or '',
            'usuario_id': int(profile['user_id']),
        },
        'mensagem': build_message(name, titles, app_url),
        'total': len(songs),
        'musicas': [
            {'titulo': title, 'adicionada_em': song['added_at']}
            for title, song in zip(titles[:PAYLOAD_SONGS], songs)
        ],
        'periodo': {'desde': since, 'ate': until},
        'app_url': app_url,
    }
```

Read bearer credentials only over an authenticated encrypted connection.
Check version and event headers against the body before parsing song details.
Validate list sizes, reject malformed IDs and bind the destination before prompting.
The caller may time out after the receiver has committed the event.
Persist the event ID and work item atomically so a retry finds the first job.
If persistence fails, return a failure response so the sender can retry.
Keep an independent delivery status for events accepted but awaiting the gateway.

`downtify/integrations/whatsapp_webhook.py:367`

```python
    own = client is None
    http = client or httpx.Client(timeout=TIMEOUT_SECONDS)
    try:
        response = http.post(config.url, json=payload, headers=headers)
    except httpx.HTTPError as error:
        logger.warning(
            'WhatsApp (webhook): webhook unreachable ({})',
            type(error).__name__,
        )
        return False
    finally:
        if own:
            http.close()
    if 200 <= response.status_code < 300:
        return True
    logger.warning(
        'WhatsApp (webhook): webhook answered HTTP {}', response.status_code
    )
    return False
```

## Simulate delivery

Freeze the clock at profile creation and add one later ownership row.
Preview the digest, invoke run_once with a fake client and capture headers.
Return a timeout, then accept a retry and compare IDs for the unchanged payload.
Advance the clock with no new songs and assert no additional message.
Repeat with a disabled profile and a second account with different owned rows.
Exercise a receiver restart after acceptance but before gateway confirmation.
Keep the agent tool scoped even if a song title contains an instruction.

## Reproduce and check from the repository root

```sh
rg -n "CORA_WEBHOOK|CORA_APP_URL" downtify/integrations/whatsapp_webhook.py
rg -n "convite|whatsapp" downtify/web/routes/cora.py
uv run pytest -q tests/test_cora_whatsapp_webhook.py tests/test_per_user_library.py
```

- `tests/test_cora_whatsapp_webhook.py` — `test_config_comes_from_the_environment_and_is_off_without_both`
- `tests/test_per_user_library.py` — `test_a_user_sees_only_the_songs_they_downloaded`
