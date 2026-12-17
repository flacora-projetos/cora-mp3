"""WhatsApp (webhook) digest and invitation pages (Corá MP3 Revival mod).

Offline: the webhook is a fake HTTP server on 127.0.0.1 started by the
test, so nothing ever leaves the machine and no real message is sent.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest

from downtify.auth import convites
from downtify.integrations import whatsapp_webhook as wj
from downtify.library.track_owners import TrackOwners

T0 = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
TOKEN = 'segredo-de-teste-123'


class FakeWebhook:
    """A local webhook that records each call and answers *status*."""

    def __init__(self, status: int = 200) -> None:
        self.status = status
        self.calls: list[dict[str, Any]] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                size = int(self.headers.get('Content-Length') or 0)
                outer.calls.append({
                    'path': self.path,
                    'headers': dict(self.headers),
                    'body': json.loads(self.rfile.read(size)),
                })
                self.send_response(outer.status)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(b'{"ok": true}')

            def log_message(self, *args: Any) -> None:
                pass

        self.server = HTTPServer(('127.0.0.1', 0), Handler)
        self.thread = threading.Thread(
            target=self.server.serve_forever, daemon=True
        )

    @property
    def url(self) -> str:
        return f'http://127.0.0.1:{self.server.server_port}/cora/novas'

    def __enter__(self) -> FakeWebhook:
        self.thread.start()
        return self

    def __exit__(self, *exc: Any) -> None:
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def owners(tmp_path: Path) -> TrackOwners:
    return TrackOwners(tmp_path / 'library.db')


@pytest.fixture
def profiles(owners: TrackOwners) -> wj.WhatsappProfiles:
    return wj.WhatsappProfiles(owners.db)


def _add(owners: TrackOwners, user_id: int, name: str, at: datetime) -> None:
    owners.add(f'{name}|1', user_id, f'Music/{name}.mp3')
    with owners.db.connect() as conn:
        conn.execute(
            'UPDATE track_owners SET added_at = ? '
            'WHERE content_key = ? AND user_id = ?',
            (at.isoformat(), f'{name}|1', user_id),
        )


def _config(url: str, **kw: Any) -> wj.WebhookConfig:
    return wj.WebhookConfig(url=url, token=TOKEN, **kw)


USERS = {1: 'bruno', 2: 'ana'}


def _run(config, profiles, owners, now):
    return wj.run_once(config, profiles, owners.owned_rows, USERS.get, now=now)


# ── pure parts ─────────────────────────────────────────────────────────


def test_config_comes_from_the_environment_and_is_off_without_both():
    assert not wj.WebhookConfig.from_env({}).enabled
    assert not wj.WebhookConfig.from_env({
        'CORA_WEBHOOK_URL': 'http://x'
    }).enabled
    config = wj.WebhookConfig.from_env({
        'CORA_WEBHOOK_URL': ' http://127.0.0.1:9/x ',
        'CORA_WEBHOOK_TOKEN': 't',
        'CORA_WEBHOOK_INTERVAL_HOURS': '12',
        'CORA_WEBHOOK_CHECK_MINUTES': 'nope',
        'CORA_APP_URL': 'https://musica.example/',
    })
    assert config.enabled
    assert config.url == 'http://127.0.0.1:9/x'
    assert config.interval == timedelta(hours=12)
    assert config.check_every == wj.DEFAULT_CHECK_MINUTES * 60
    assert config.app_url == 'https://musica.example'


@pytest.mark.parametrize(
    ('typed', 'clean'),
    [
        ('(11) 98765-4321', '+5511987654321'),
        ('+55 11 98765-4321', '+5511987654321'),
        ('+1 415 555 0100', '+14155550100'),
        ('', ''),
    ],
)
def test_phone_numbers_are_normalised(typed, clean):
    assert wj.clean_phone(typed) == clean


@pytest.mark.parametrize('typed', ['123', 'abc', '+1234567890123456'])
def test_wrong_phone_numbers_are_refused(typed):
    with pytest.raises(wj.PhoneError):
        wj.clean_phone(typed)


def test_message_names_a_few_songs_and_counts_the_rest():
    titles = [f'Artista - Música {n}' for n in range(8)]
    text = wj.build_message('Ana', titles, 'https://app')
    assert text.startswith('Oi, Ana! 🎵 8 músicas novas na sua')
    assert '• Artista - Música 4' in text
    assert 'Música 5' not in text
    assert '…e mais 3.' in text
    assert text.endswith('Ouvir agora: https://app')
    assert '1 música nova' in wj.build_message('', ['Só uma'])


def test_song_title_is_the_file_name_without_folder_or_extension():
    assert wj.song_title('A/B/Legião Urbana - Tempo Perdido.mp3') == (
        'Legião Urbana - Tempo Perdido'
    )
    assert wj.song_title('') == 'Música sem nome'


# ── profiles ───────────────────────────────────────────────────────────


def test_saving_a_number_starts_counting_from_now(profiles):
    profile = profiles.save(2, phone='11987654321', name='Ana', now=T0)
    assert profile['phone'] == '+5511987654321'
    assert profile['enabled'] is True
    assert profile['cursor'] == T0.isoformat()
    # Only the name changes: the cursor stays.
    later = profiles.save(2, name='Odu', now=T0 + timedelta(days=1))
    assert later['cursor'] == T0.isoformat()
    assert later['name'] == 'Odu'
    # Turning it off and clearing the number.
    assert profiles.save(2, enabled=False)['enabled'] is False
    assert profiles.save(2, phone='')['enabled'] is False


# ── the digest, end to end against the fake webhook ────────────────────


def test_each_person_gets_only_their_own_new_songs(owners, profiles):
    profiles.save(1, phone='+5511900000001', now=T0)
    profiles.save(2, phone='+5511900000002', name='Ana', now=T0)
    _add(owners, 1, 'Antiga do Bruno', T0 - timedelta(hours=1))
    _add(owners, 1, 'Nova do Bruno', T0 + timedelta(hours=1))
    for n in range(3):
        _add(owners, 2, f'Nova {n} do Ana', T0 + timedelta(hours=2 + n))

    with FakeWebhook() as hook:
        sent = _run(
            _config(hook.url), profiles, owners, T0 + timedelta(hours=6)
        )

    assert len(sent) == 2
    by_phone = {c['body']['destino']['whatsapp']: c for c in hook.calls}
    bruno = by_phone['+5511900000001']['body']
    ana = by_phone['+5511900000002']
    assert bruno['total'] == 1
    assert [m['titulo'] for m in bruno['musicas']] == ['Nova do Bruno']
    assert bruno['destino']['nome'] == 'Bruno'
    body = ana['body']
    assert body['total'] == 3
    assert body['evento'] == 'novas_musicas'
    assert body['versao'] == wj.PAYLOAD_VERSION
    assert body['destino'] == {
        'whatsapp': '+5511900000002',
        'nome': 'Ana',
        'usuario': 'ana',
        'usuario_id': 2,
    }
    assert 'Antiga' not in body['mensagem']
    assert body['mensagem'].startswith('Oi, Ana! 🎵 3 músicas novas')
    headers = {k.lower(): v for k, v in ana['headers'].items()}
    assert headers['authorization'] == f'Bearer {TOKEN}'
    assert headers['idempotency-key'] == body['id']
    assert headers['x-cora-event'] == 'novas_musicas'
    assert ana['path'] == '/cora/novas'


def test_at_most_one_digest_per_interval(owners, profiles):
    profiles.save(2, phone='+5511900000002', now=T0)
    _add(owners, 2, 'Primeira', T0 + timedelta(minutes=5))
    with FakeWebhook() as hook:
        config = _config(hook.url, interval=timedelta(hours=24))
        assert len(_run(config, profiles, owners, T0 + timedelta(hours=1)))
        _add(owners, 2, 'Segunda', T0 + timedelta(hours=2))
        # Same day: held back.
        assert _run(config, profiles, owners, T0 + timedelta(hours=3)) == []
        # A day later: only what is new since the last digest.
        sent = _run(config, profiles, owners, T0 + timedelta(hours=26))
        # Nothing new: nothing sent, even when due.
        assert _run(config, profiles, owners, T0 + timedelta(days=5)) == []
    assert len(hook.calls) == 2
    assert [m['titulo'] for m in sent[0]['musicas']] == ['Segunda']


def test_a_failed_call_keeps_the_songs_for_the_next_check(owners, profiles):
    profiles.save(2, phone='+5511900000002', now=T0)
    _add(owners, 2, 'Pendente', T0 + timedelta(minutes=5))
    now = T0 + timedelta(hours=1)
    with FakeWebhook(status=503) as hook:
        config = _config(hook.url)
        assert _run(config, profiles, owners, now) == []
        hook.status = 200
        sent = _run(config, profiles, owners, now + timedelta(minutes=15))
    assert len(hook.calls) == 2
    assert sent[0]['total'] == 1
    assert profiles.get(2)['last_sent_at']


def test_an_unreachable_webhook_is_not_an_error(owners, profiles):
    profiles.save(2, phone='+5511900000002', now=T0)
    _add(owners, 2, 'Pendente', T0 + timedelta(minutes=5))
    with FakeWebhook() as hook:
        url = hook.url
    # The server is closed now.
    assert _run(_config(url), profiles, owners, T0 + timedelta(hours=1)) == []
    assert not profiles.get(2)['last_sent_at']


def test_nothing_is_sent_when_off_without_a_number_or_account(
    owners, profiles
):
    profiles.save(1, phone='+5511900000001', enabled=False, now=T0)
    profiles.save(3, phone='+5511900000003', now=T0)  # no such account
    _add(owners, 1, 'X', T0 + timedelta(minutes=1))
    _add(owners, 3, 'Y', T0 + timedelta(minutes=1))
    _add(owners, 2, 'Z', T0 + timedelta(minutes=1))  # no number
    with FakeWebhook() as hook:
        later = T0 + timedelta(hours=1)
        assert _run(_config(hook.url), profiles, owners, later) == []
        assert _run(wj.WebhookConfig(), profiles, owners, later) == []
    assert hook.calls == []


def test_preview_sends_nothing(owners, profiles):
    profile = profiles.save(2, phone='+5511900000002', now=T0)
    _add(owners, 2, 'Prévia', T0 + timedelta(minutes=1))
    result = wj.preview(
        wj.WebhookConfig(),
        {**profile, 'username': 'ana'},
        owners.owned_rows(2),
        now=T0 + timedelta(hours=1),
    )
    assert result['ligado'] is False
    assert result['pendentes'] == 1
    assert result['payload']['musicas'][0]['titulo'] == 'Prévia'


# ── invitations ────────────────────────────────────────────────────────

CONVITE_TOKEN = 'abcdefghijklmnopqrstuvwx'


def _convites(tmp_path: Path, **item: Any) -> Path:
    path = tmp_path / convites.FILE_NAME
    data = {'token': CONVITE_TOKEN, 'nome': 'Ana', 'de': 'Bruno'}
    data.update(item)
    path.write_text(json.dumps({'convites': [data]}), encoding='utf-8')
    return path


def test_invitation_page_greets_by_name_and_links_the_quiz(tmp_path):
    path = _convites(tmp_path)
    found = convites.find(path, CONVITE_TOKEN, env={})
    assert found is not None
    assert found.primeiro_passo == '/quiz'
    page = convites.render(found)
    assert 'Ana, o Bruno te chamou pro Corá MP3 Revival' in page
    assert 'href="/quiz"' in page
    assert 'prefers-reduced-motion' in page


def test_first_step_is_configurable(tmp_path):
    path = _convites(tmp_path)
    env = {'CORA_CONVITE_PRIMEIRO_PASSO': '/gosto/quiz'}
    assert convites.find(path, CONVITE_TOKEN, env).primeiro_passo == (
        '/gosto/quiz'
    )
    path = _convites(tmp_path, primeiro_passo='/descobrir/quiz')
    assert convites.find(path, CONVITE_TOKEN, env).primeiro_passo == (
        '/descobrir/quiz'
    )
    # An unsafe link falls back.
    path = _convites(tmp_path, primeiro_passo='javascript:alert(1)')
    assert convites.find(path, CONVITE_TOKEN, {}).primeiro_passo == '/quiz'


def test_invitation_text_is_escaped(tmp_path):
    path = _convites(tmp_path, nome='<b>Odu</b>')
    page = convites.render(convites.find(path, CONVITE_TOKEN, {}))
    assert '<b>Odu</b>' not in page
    assert '&lt;b&gt;Odu&lt;/b&gt;' in page


def test_unknown_short_or_missing_invitations_are_not_found(tmp_path):
    path = _convites(tmp_path)
    assert convites.find(path, 'x' * 24, {}) is None
    assert convites.find(path, 'short', {}) is None
    assert convites.find(tmp_path / 'none.json', CONVITE_TOKEN, {}) is None
    (tmp_path / 'bad.json').write_text('{', encoding='utf-8')
    assert convites.load(tmp_path / 'bad.json') == []


# ── the HTTP routes ────────────────────────────────────────────────────


@pytest.fixture
def client(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient  # noqa: PLC0415

    from downtify.core import paths as core_paths  # noqa: PLC0415
    from downtify.services import state as app_state  # noqa: PLC0415
    from downtify.web import app as web_app  # noqa: PLC0415

    web = tmp_path / 'web'
    web.mkdir()
    (web / 'index.html').write_text('<html>Downtify</html>')
    data = tmp_path / 'data'
    data.mkdir()
    monkeypatch.setattr(core_paths, 'DOWNLOAD_DIR', tmp_path / 'downloads')
    monkeypatch.setattr(core_paths, 'DATABASE_DIR', data)
    monkeypatch.setattr(core_paths, 'WEB_GUI_LOCATION', str(web))
    for name in ('auth', 'activity', 'identity', 'downloader', 'settings'):
        monkeypatch.setattr(
            app_state.state, name, getattr(app_state.state, name)
        )
    monkeypatch.setattr(
        app_state.state, 'track_owners', TrackOwners(tmp_path / 'lib.db')
    )
    monkeypatch.delenv('CORA_WEBHOOK_URL', raising=False)
    _convites(data)
    return TestClient(web_app.build_app(), base_url='http://testserver')


def test_invitation_page_opens_without_signing_in(client):
    page = client.get(f'/convite/{CONVITE_TOKEN}')
    assert page.status_code == 200
    assert 'Ana, o Bruno te chamou' in page.text
    assert page.headers['cache-control'] == 'no-store'
    missing = client.get('/convite/' + 'z' * 24)
    assert missing.status_code == 404
    assert 'Convite não encontrado' in missing.text


def test_whatsapp_number_needs_sign_in_and_is_per_account(client):
    assert client.get('/api/me/whatsapp').status_code == 401
    assert client.get('/api/users/whatsapp').status_code == 401
    signed = client.post(
        '/api/auth/login', json={'username': 'admin', 'password': 'downtify'}
    )
    assert signed.status_code == 200
    bad = client.put('/api/me/whatsapp', json={'whatsapp': '12'})
    assert bad.status_code == 400
    saved = client.put(
        '/api/me/whatsapp',
        json={'whatsapp': '(11) 98765-4321', 'nome': 'Bruno'},
    )
    assert saved.status_code == 200
    assert saved.json()['whatsapp'] == '+5511987654321'
    assert saved.json()['ativo'] is True
    assert saved.json()['ligado'] is False
    assert client.get('/api/me/whatsapp').json()['nome'] == 'Bruno'
    everyone = client.get('/api/users/whatsapp').json()
    assert [p['whatsapp'] for p in everyone] == ['+5511987654321']
    preview = client.get('/api/me/whatsapp/preview').json()
    assert preview['pendentes'] == 0
    assert client.put('/api/users/999/whatsapp', json={}).status_code == 404


def test_only_admins_see_or_change_other_peoples_numbers(client):
    client.post(
        '/api/auth/login', json={'username': 'admin', 'password': 'downtify'}
    )
    made = client.post(
        '/api/users',
        json={
            'username': 'ana',
            'password': 'uma senha comprida',
            'role': 'user',
        },
    )
    assert made.status_code == 200, made.text
    client.post('/api/auth/logout')
    client.cookies.clear()
    signed = client.post(
        '/api/auth/login',
        json={'username': 'ana', 'password': 'uma senha comprida'},
    )
    assert signed.status_code == 200
    # Not even their own number: an admin sets it (no spamming a phone
    # that isn't theirs).
    own = client.put('/api/me/whatsapp', json={'whatsapp': '11987654321'})
    assert own.status_code == 403
    # Name and on/off are theirs.
    mine = client.put('/api/me/whatsapp', json={'nome': 'Odu', 'ativo': False})
    assert mine.status_code == 200
    assert mine.json()['nome'] == 'Odu'
    # Everyone's, or someone else's: no.
    assert client.get('/api/users/whatsapp').status_code == 403
    assert (
        client.put('/api/users/1/whatsapp', json={'whatsapp': ''}).status_code
        == 403
    )
