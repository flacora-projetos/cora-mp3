"""HTTP routes: Corá MP3 Revival's taste quiz (each account its own).

* ``GET  /api/me/taste-quiz`` - ``{answers, answered_at, dismissed_at,
  needs_quiz, auto_enabled, weekly_limit, last_run_at,
  queued_this_week, recent, catalog}``; ``catalog`` is ``{genres:
  [{id, label, examples, national}], eras: [{id, label}], moods: [{id,
  label}]}`` (see ``downtify.taste.catalog``)
* ``PUT  /api/me/taste-quiz`` - body ``{genres, artists: [{name,
  deezer_id}], eras, moods, avoid_genres, avoid_artists, avoid_explicit,
  auto_enabled?, weekly_limit?}``; answers the quiz (validated), answers
  like ``GET``
* ``POST /api/me/taste-quiz/later`` - "answer later": the quiz stops
  opening on its own
* ``PATCH /api/me/taste-quiz/discovery`` - ``{auto_enabled?,
  weekly_limit?}`` (1-50); answers ``{auto_enabled, weekly_limit}``
* ``GET  /api/me/taste-quiz/artists?query=`` - artists for the quiz's
  search box, ``[{name, deezer_id, image_url}]``
* ``GET  /api/me/taste-quiz/suggestions?refresh=`` - ``{artists: [{name,
  deezer_id, score, kind, because}], songs, partial, built_at}``; songs
  are shaped like ``/api/songs/search`` rows plus ``key``, ``artist``,
  ``kind`` and ``because``
* ``POST /api/me/taste-quiz/run`` - queue this week's songs now, up to
  the weekly limit: ``{queued, songs: [{name, artist}], reason}``

Every route is the signed-in account's own (``/api/me`` needs a user's
sign-in, see ``downtify/auth/core.py``); what reaches Deezer or YouTube
Music is refused with *Library only* on.
"""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from downtify.library import library_only
from downtify.services import taste as taste_service
from downtify.services.state import state
from downtify.web import deps

router = APIRouter(dependencies=[Depends(deps.library_only_guard)])


def _user(request: Request) -> int:
    user_id = deps.request_user_id(request)
    if user_id <= 0:
        raise HTTPException(status_code=400, detail='Sign in first')
    try:
        taste_service.store()
    except taste_service.TasteNotReady as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return user_id


@router.get('/api/me/taste-quiz')
def taste_quiz_status(request: Request) -> dict[str, Any]:
    return taste_service.status(_user(request))


@router.put('/api/me/taste-quiz')
async def answer_taste_quiz(request: Request) -> dict[str, Any]:
    user_id = _user(request)
    payload = await deps.json_object(request)
    quiz = taste_service.store()
    await asyncio.to_thread(quiz.save_answers, user_id, payload)
    if 'auto_enabled' in payload or 'weekly_limit' in payload:
        await asyncio.to_thread(
            quiz.set_discovery,
            user_id,
            auto_enabled=payload.get('auto_enabled'),
            weekly_limit=payload.get('weekly_limit'),
        )
    return await asyncio.to_thread(taste_service.status, user_id)


@router.post('/api/me/taste-quiz/later')
def taste_quiz_later(request: Request) -> dict[str, Any]:
    user_id = _user(request)
    taste_service.store().dismiss(user_id)
    return {'ok': True}


@router.patch('/api/me/taste-quiz/discovery')
async def taste_discovery_options(request: Request) -> dict[str, Any]:
    user_id = _user(request)
    payload = await deps.json_object(request)
    return taste_service.store().set_discovery(
        user_id,
        auto_enabled=payload.get('auto_enabled'),
        weekly_limit=payload.get('weekly_limit'),
    )


@router.get('/api/me/taste-quiz/artists')
async def taste_quiz_artists(
    request: Request, query: str = Query('', max_length=100)
) -> list[dict[str, Any]]:
    _user(request)
    with library_only.policy.external(state.settings):
        return await asyncio.to_thread(taste_service.search_artists, query)


@router.get('/api/me/taste-quiz/suggestions')
async def taste_quiz_suggestions(
    request: Request, refresh: bool = Query(False)
) -> dict[str, Any]:
    user_id = _user(request)
    with library_only.policy.external(state.settings):
        return await asyncio.to_thread(
            taste_service.suggestions_for, user_id, refresh=refresh
        )


@router.post('/api/me/taste-quiz/run')
async def taste_quiz_run(request: Request) -> dict[str, Any]:
    user_id = _user(request)
    if library_only.enabled(state.settings):
        raise HTTPException(status_code=409, detail=library_only.DETAIL)
    return await taste_service.run_weekly(user_id)
