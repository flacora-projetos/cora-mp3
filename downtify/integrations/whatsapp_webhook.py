"""WhatsApp (webhook): a daily digest of each user's new songs.

Corá MP3 Revival mod. Each account may keep a WhatsApp number in its
profile (optional). When songs arrive in that account's library - the
rows :class:`downtify.library.track_owners.TrackOwners` records for it -
the app gathers them and, at most once every ``interval`` (a day by
default), hands one summary to an HTTP webhook of your choice (a
WhatsApp gateway, a bot, an automation tool). The receiver owns the
actual delivery; this side only calls the webhook, documented in
``cora/AVISOS_WEBHOOK.md``.

Off unless both ``CORA_WEBHOOK_URL`` and ``CORA_WEBHOOK_TOKEN``
are set in the environment (the ``.env``, never the code). The token is
never logged: a failed call logs the HTTP status only, and the songs
stay pending for the next check.

Who hears about what: only the songs *that account* owns, counted from
the moment its number was saved - saving a number never sends the
whole back catalogue.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import os
import re
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Optional

import httpx
from loguru import logger

from downtify.core.db.core import Connection, Database, as_database

#: Payload format version, sent in the body and the ``X-Cora-Version``
#: header; bump it when the shape changes.
PAYLOAD_VERSION = 1
EVENT = 'novas_musicas'
#: Titles named in the message text (the payload lists more).
MESSAGE_TITLES = 5
#: Songs listed in the payload.
PAYLOAD_SONGS = 50
DEFAULT_INTERVAL_HOURS = 24.0
DEFAULT_CHECK_MINUTES = 15.0
TIMEOUT_SECONDS = 10.0

_PHONE_DIGITS = re.compile(r'\D+')


class PhoneError(ValueError):
    """A WhatsApp number that cannot be right."""


@dataclass(frozen=True)
class WebhookConfig:
    """Where the webhook is and how often each person may hear from it."""

    url: str = ''
    token: str = ''
    interval: timedelta = timedelta(hours=DEFAULT_INTERVAL_HOURS)
    check_every: float = DEFAULT_CHECK_MINUTES * 60
    app_url: str = ''

    @property
    def enabled(self) -> bool:
        return bool(self.url and self.token)

    @classmethod
    def from_env(cls, env: Optional[dict[str, str]] = None) -> WebhookConfig:
        env = os.environ if env is None else env
        return cls(
            url=str(env.get('CORA_WEBHOOK_URL', '')).strip(),
            token=str(env.get('CORA_WEBHOOK_TOKEN', '')).strip(),
            interval=timedelta(
                hours=_positive(
                    env.get('CORA_WEBHOOK_INTERVAL_HOURS'),
                    DEFAULT_INTERVAL_HOURS,
                )
            ),
            check_every=60
            * _positive(
                env.get('CORA_WEBHOOK_CHECK_MINUTES'), DEFAULT_CHECK_MINUTES
            ),
            app_url=str(env.get('CORA_APP_URL', '')).strip().rstrip('/'),
        )


def _positive(value: Any, default: float) -> float:
    try:
        number = float(str(value).strip())
    except (TypeError, ValueError):
        return default
    return number if number > 0 else default


def clean_phone(value: Any) -> str:
    """``+<country><number>`` (digits only), or ``''`` to clear it.

    Spaces, dots, dashes and brackets are dropped; 10 to 15 digits must
    remain. A Brazilian number typed without the country code (10 or 11
    digits) gets ``55``.
    """

    text = str(value or '').strip()
    if not text:
        return ''
    digits = _PHONE_DIGITS.sub('', text)
    if not text.startswith('+') and len(digits) in {10, 11}:
        digits = '55' + digits
    if not 10 <= len(digits) <= 15:
        raise PhoneError('Número de WhatsApp inválido')
    return '+' + digits


def clean_name(value: Any) -> str:
    return ' '.join(str(value or '').split())[:60]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse(value: Any) -> Optional[datetime]:
    try:
        moment = datetime.fromisoformat(str(value or ''))
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment


def song_title(stored_path: str) -> str:
    """What a song is called in the message: its file name, no folder
    and no extension (Downtify names files ``Artist - Title``)."""

    name = PurePosixPath(str(stored_path or '').replace('\\', '/')).name
    stem = name.rsplit('.', 1)[0] if '.' in name else name
    return stem.strip() or 'Música sem nome'


def build_message(name: str, titles: list[str], app_url: str = '') -> str:
    """The WhatsApp text, in Portuguese."""

    count = len(titles)
    noun = 'música nova' if count == 1 else 'músicas novas'
    shown = titles[:MESSAGE_TITLES]
    rest = count - len(shown)
    listed = '\n'.join(f'• {title}' for title in shown)
    if rest:
        listed += f'\n…e mais {rest}.'
    greeting = f'Oi, {name}! ' if name else ''
    text = f'{greeting}🎵 {count} {noun} na sua biblioteca:\n{listed}'
    if app_url:
        text += f'\n\nOuvir agora: {app_url}'
    return text


def build_payload(
    *,
    profile: dict[str, Any],
    songs: list[dict[str, str]],
    since: str,
    until: str,
    app_url: str = '',
    sent_at: Optional[datetime] = None,
) -> dict[str, Any]:
    """The JSON body the webhook receives (see ``AVISOS_WEBHOOK.md``)."""

    name = profile.get('name') or str(profile.get('username') or '')
    name = name[:1].upper() + name[1:]
    titles = [song_title(song['stored_path']) for song in songs]
    digest = hashlib.sha256(
        f'{profile["user_id"]}|{since}|{until}|{len(songs)}'.encode()
    ).hexdigest()[:24]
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


class WhatsappProfiles:
    """Each account's number and where its digest stopped.

    One row per account in ``cora_whatsapp_profiles`` (library
    database, beside ``track_owners``): ``phone``, a display ``name``,
    ``enabled``, ``cursor`` (the ``added_at`` of the last song already
    announced, or when the number was saved) and ``last_sent_at``.
    """

    def __init__(self, path_or_db: str | Path | Database) -> None:
        self.db = as_database(path_or_db, 'library')
        self._lock = threading.Lock()
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cora_whatsapp_profiles (
                    user_id INTEGER PRIMARY KEY,
                    phone TEXT NOT NULL DEFAULT '',
                    name TEXT NOT NULL DEFAULT '',
                    enabled INTEGER NOT NULL DEFAULT 1,
                    cursor TEXT NOT NULL DEFAULT '',
                    last_sent_at TEXT NOT NULL DEFAULT ''
                )
            """)

    def _connect(self) -> contextlib.AbstractContextManager[Connection]:
        return self.db.connect()

    @staticmethod
    def _row(row: Any) -> dict[str, Any]:
        return {
            'user_id': int(row['user_id']),
            'phone': str(row['phone'] or ''),
            'name': str(row['name'] or ''),
            'enabled': bool(row['enabled']),
            'cursor': str(row['cursor'] or ''),
            'last_sent_at': str(row['last_sent_at'] or ''),
        }

    def get(self, user_id: int) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                'SELECT * FROM cora_whatsapp_profiles WHERE user_id = ?',
                (int(user_id),),
            ).fetchone()
        if row is None:
            return {
                'user_id': int(user_id),
                'phone': '',
                'name': '',
                'enabled': False,
                'cursor': '',
                'last_sent_at': '',
            }
        return self._row(row)

    def all(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                'SELECT * FROM cora_whatsapp_profiles ORDER BY user_id'
            ).fetchall()
        return [self._row(row) for row in rows]

    def save(
        self,
        user_id: int,
        *,
        phone: Any = None,
        name: Any = None,
        enabled: Any = None,
        now: Optional[datetime] = None,
    ) -> dict[str, Any]:
        """Change what is given; a new or changed number starts counting
        songs from *now*, so nothing older is announced."""

        current = self.get(user_id)
        new_phone = current['phone'] if phone is None else clean_phone(phone)
        new_name = current['name'] if name is None else clean_name(name)
        new_enabled = (
            (bool(new_phone) if not current['phone'] else current['enabled'])
            if enabled is None
            else bool(enabled)
        )
        cursor = current['cursor']
        if new_phone != current['phone']:
            cursor = (now or _now()).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute(
                'DELETE FROM cora_whatsapp_profiles WHERE user_id = ?',
                (int(user_id),),
            )
            conn.execute(
                """INSERT INTO cora_whatsapp_profiles
                   (user_id, phone, name, enabled, cursor, last_sent_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    int(user_id),
                    new_phone,
                    new_name,
                    int(new_enabled and bool(new_phone)),
                    cursor,
                    current['last_sent_at'],
                ),
            )
        return self.get(user_id)

    def mark_sent(self, user_id: int, cursor: str, sent_at: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                'UPDATE cora_whatsapp_profiles SET cursor = ?, '
                'last_sent_at = ? WHERE user_id = ?',
                (cursor, sent_at, int(user_id)),
            )

    def forget(self, user_id: int) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                'DELETE FROM cora_whatsapp_profiles WHERE user_id = ?',
                (int(user_id),),
            )


def pending_songs(
    owned_rows: list[dict[str, str]],
    cursor: str,
    until: datetime,
) -> list[dict[str, str]]:
    """The rows added after *cursor* and up to *until*, oldest first."""

    start = _parse(cursor)
    found = []
    for row in owned_rows:
        added = _parse(row.get('added_at'))
        if added is None or added > until:
            continue
        if start is not None and added <= start:
            continue
        found.append(row)
    found.sort(key=lambda row: _parse(row['added_at']) or until)
    return found


def is_due(
    profile: dict[str, Any], interval: timedelta, now: datetime
) -> bool:
    last = _parse(profile.get('last_sent_at'))
    return last is None or now - last >= interval


def send(
    config: WebhookConfig,
    payload: dict[str, Any],
    *,
    client: Optional[httpx.Client] = None,
) -> bool:
    """POST *payload* to the webhook. ``True`` on a 2xx answer."""

    headers = {
        'Authorization': f'Bearer {config.token}',
        'Content-Type': 'application/json',
        'Idempotency-Key': payload['id'],
        'X-Cora-Event': payload['evento'],
        'X-Cora-Version': str(PAYLOAD_VERSION),
    }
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


def run_once(
    config: WebhookConfig,
    profiles: WhatsappProfiles,
    owned_rows: Callable[[int], list[dict[str, str]]],
    username_of: Callable[[int], str],
    *,
    now: Optional[datetime] = None,
    client: Optional[httpx.Client] = None,
) -> list[dict[str, Any]]:
    """Send every digest that is due; the payloads the webhook accepted."""

    if not config.enabled:
        return []
    now = now or _now()
    sent = []
    for profile in profiles.all():
        if not (profile['enabled'] and profile['phone']):
            continue
        if not is_due(profile, config.interval, now):
            continue
        songs = pending_songs(
            owned_rows(profile['user_id']), profile['cursor'], now
        )
        if not songs:
            continue
        username = username_of(profile['user_id'])
        if not username:
            # The account is gone: nobody to tell.
            continue
        payload = build_payload(
            profile={**profile, 'username': username},
            songs=songs,
            since=profile['cursor'],
            until=songs[-1]['added_at'],
            app_url=config.app_url,
            sent_at=now,
        )
        if send(config, payload, client=client):
            profiles.mark_sent(
                profile['user_id'], songs[-1]['added_at'], now.isoformat()
            )
            sent.append(payload)
    return sent


def preview(
    config: WebhookConfig,
    profile: dict[str, Any],
    owned_rows: list[dict[str, str]],
    *,
    now: Optional[datetime] = None,
) -> dict[str, Any]:
    """What the next digest would carry, without sending anything."""

    now = now or _now()
    songs = pending_songs(owned_rows, profile['cursor'], now)
    last = _parse(profile.get('last_sent_at'))
    return {
        'ligado': config.enabled,
        'pendentes': len(songs),
        'proximo_envio_a_partir_de': (
            (last + config.interval).isoformat() if last else ''
        ),
        'payload': build_payload(
            profile=profile,
            songs=songs,
            since=profile['cursor'],
            until=songs[-1]['added_at'] if songs else now.isoformat(),
            app_url=config.app_url,
            sent_at=now,
        )
        if songs and profile.get('phone')
        else None,
    }


async def run_loop(
    config: WebhookConfig,
    profiles: Callable[[], Optional[WhatsappProfiles]],
    owned_rows: Callable[[int], list[dict[str, str]]],
    username_of: Callable[[int], str],
) -> None:
    """Check every ``check_every`` seconds until cancelled."""

    if not config.enabled:
        logger.info('WhatsApp (webhook): off (no webhook configured)')
        return
    logger.info(
        'WhatsApp (webhook): on, one digest per person at most every {}',
        config.interval,
    )
    while True:
        store = profiles()
        if store is not None:
            try:
                await asyncio.to_thread(
                    run_once, config, store, owned_rows, username_of
                )
            except Exception:
                logger.opt(exception=True).warning(
                    'WhatsApp (webhook): check failed'
                )
        await asyncio.sleep(config.check_every)
