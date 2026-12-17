"""Corá MP3 Revival mod: WhatsApp (webhook) numbers and invitations.

* ``GET  /api/me/whatsapp`` - your number, name and whether the digest
  is on (``ligado``: the webhook is configured on the server).
* ``PUT  /api/me/whatsapp`` - ``{whatsapp?, nome?, ativo?}``. Anyone
  changes their name and turns the digest on or off; only an admin sets,
  changes or removes a number (an empty ``whatsapp`` removes it).
* ``GET  /api/me/whatsapp/preview`` - what the next digest would carry.
  Sends nothing.
* ``GET  /api/users/whatsapp`` (admins) - everyone's numbers.
* ``PUT  /api/users/{user_id}/whatsapp`` (admins) - set someone's.
* ``GET  /convite/{token}`` (public page) - a personal invitation,
  :mod:`downtify.auth.convites`.

The digest itself runs in :func:`run` (started by the app) and is
described in :mod:`downtify.integrations.whatsapp_webhook`.
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse

from downtify.auth import convites
from downtify.core import paths
from downtify.integrations import whatsapp_webhook as wj
from downtify.services import state as app_state
from downtify.web import deps

router = APIRouter()

_profiles: Optional[wj.WhatsappProfiles] = None
_profiles_db: Any = None

_NO_STORE = {
    'Cache-Control': 'no-store',
    'Referrer-Policy': 'no-referrer',
    'X-Robots-Tag': 'noindex, nofollow',
}


def profiles() -> Optional[wj.WhatsappProfiles]:
    """The store, on the library database once that is open."""

    global _profiles, _profiles_db  # noqa: PLW0603
    owners = app_state.state.track_owners
    if owners is None:
        return None
    if _profiles is None or _profiles_db is not owners.db:
        _profiles = wj.WhatsappProfiles(owners.db)
        _profiles_db = owners.db
    return _profiles


def _store() -> wj.WhatsappProfiles:
    store = profiles()
    if store is None:
        raise HTTPException(status_code=503, detail='Library not ready')
    return store


def _owned_rows(user_id: int) -> list[dict[str, str]]:
    owners = app_state.state.track_owners
    return owners.owned_rows(user_id) if owners is not None else []


def _username(user_id: int) -> str:
    auth = app_state.state.auth
    if auth is None:
        return ''
    user = auth.users.get(user_id)
    return str(user['username']) if user else ''


def _me(request: Request) -> int:
    principal = deps.principal_of(request)
    if principal is None or not principal.user_id:
        raise HTTPException(status_code=401, detail='Sign in required')
    return int(principal.user_id)


def _public(profile: dict[str, Any]) -> dict[str, Any]:
    return {
        'usuario_id': profile['user_id'],
        'whatsapp': profile['phone'],
        'nome': profile['name'],
        'ativo': profile['enabled'],
        'ultimo_envio': profile['last_sent_at'],
        'ligado': wj.WebhookConfig.from_env().enabled,
    }


async def _body(request: Request) -> dict[str, Any]:
    try:
        data = await request.json()
    except ValueError:
        data = None
    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail='Expected a JSON object')
    return data


def _save(user_id: int, data: dict[str, Any]) -> dict[str, Any]:
    try:
        profile = _store().save(
            user_id,
            phone=data.get('whatsapp'),
            name=data.get('nome'),
            enabled=data.get('ativo'),
        )
    except wj.PhoneError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return _public(profile)


@router.get('/api/me/whatsapp')
def get_my_whatsapp(request: Request) -> dict[str, Any]:
    return _public(_store().get(_me(request)))


@router.put('/api/me/whatsapp')
async def set_my_whatsapp(request: Request) -> dict[str, Any]:
    """Your name and on/off. Only an admin sets or changes a number
    (here or for anyone), so nobody can point the digest at a phone that
    isn't theirs."""

    user_id = _me(request)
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


@router.get('/api/me/whatsapp/preview')
def preview_my_whatsapp(request: Request) -> dict[str, Any]:
    user_id = _me(request)
    profile = {**_store().get(user_id), 'username': _username(user_id)}
    return wj.preview(
        wj.WebhookConfig.from_env(), profile, _owned_rows(user_id)
    )


@router.get('/api/users/whatsapp')
def list_whatsapp() -> list[dict[str, Any]]:
    return [_public(profile) for profile in _store().all()]


@router.put('/api/users/{user_id}/whatsapp')
async def set_user_whatsapp(user_id: int, request: Request) -> dict[str, Any]:
    if not _username(user_id):
        raise HTTPException(status_code=404, detail='No such user')
    return _save(user_id, await _body(request))


@router.get('/convite/{token}', response_class=HTMLResponse)
def convite_page(token: str) -> HTMLResponse:
    found = convites.find(paths.DATABASE_DIR / convites.FILE_NAME, token)
    if found is None:
        return HTMLResponse(
            convites.render_missing(), status_code=404, headers=_NO_STORE
        )
    return HTMLResponse(convites.render(found), headers=_NO_STORE)


async def run() -> None:
    """The digest loop; returns at once when the webhook is not set."""

    await wj.run_loop(
        wj.WebhookConfig.from_env(), profiles, _owned_rows, _username
    )
