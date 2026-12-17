"""Personal invitation pages (Corá MP3 Revival mod).

An invitation is a welcome page at ``/convite/<token>`` that greets one
person by name, says who invited them and sends them to their first
step (the taste quiz, built elsewhere). It creates no account and grants
nothing: the person still signs in with the username and password they
were given. The page lives outside the API prefixes, so it opens without
signing in; the long random token keeps it from being guessed.

Invitations are read from ``convites.json`` in the data folder::

    {"convites": [{"token": "<24+ random chars>", "nome": "Ana",
                   "de": "Bruno", "primeiro_passo": "/quiz"}]}

``primeiro_passo`` is optional: without it the link is
``CORA_CONVITE_PRIMEIRO_PASSO`` from the environment, else ``/quiz``.
Only a path on this server (``/...``) or an ``http(s)`` address is
accepted as the link.
"""

from __future__ import annotations

import html
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from loguru import logger

FILE_NAME = 'convites.json'
DEFAULT_FIRST_STEP = '/quiz'
TOKEN_RE = re.compile(r'^[A-Za-z0-9_-]{24,128}$')
APP_NAME = 'Corá MP3 Revival'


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


def load(path: Path, env: Optional[dict[str, str]] = None) -> list[Convite]:
    """The valid invitations in *path* (none when it is missing or bad)."""

    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as error:
        logger.warning('Convites: {} unreadable ({})', path.name, error)
        return []
    items = data.get('convites') if isinstance(data, dict) else None
    if not isinstance(items, list):
        return []
    fallback = default_first_step(env)
    found = []
    for item in items:
        if not isinstance(item, dict):
            continue
        token = str(item.get('token') or '').strip()
        nome = ' '.join(str(item.get('nome') or '').split())[:60]
        if not TOKEN_RE.match(token) or not nome:
            continue
        found.append(
            Convite(
                token=token,
                nome=nome,
                de=' '.join(str(item.get('de') or '').split())[:60],
                primeiro_passo=safe_link(item.get('primeiro_passo'))
                or fallback,
            )
        )
    return found


def find(
    path: Path, token: str, env: Optional[dict[str, str]] = None
) -> Optional[Convite]:
    if not TOKEN_RE.match(str(token or '')):
        return None
    for convite in load(path, env):
        if convite.token == token:
            return convite
    return None


_STYLE = """
:root{color-scheme:dark;--ink:#14110f;--paper:#f4ede4;--muted:#b9ac9c;
--amber:#f2a541;--plum:#7a3b69;--card:#1f1a17}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:grid;place-items:center;
background:radial-gradient(120% 80% at 80% 0%,#3a1f33 0%,var(--ink) 55%);
color:var(--paper);font:400 17px/1.6 system-ui,-apple-system,"Segoe UI",
Roboto,sans-serif;padding:24px}
main{max-width:520px;width:100%;background:var(--card);border-radius:24px;
padding:40px 32px;box-shadow:0 30px 80px -30px #000;
animation:rise .42s cubic-bezier(.22,1,.36,1) both}
.disc{width:72px;height:72px;border-radius:50%;margin-bottom:24px;
background:repeating-radial-gradient(circle,#2b2522 0 2px,#1a1614 2px 4px);
position:relative;box-shadow:0 0 0 1px #3a322d}
.disc::after{content:"";position:absolute;inset:26px;border-radius:50%;
background:var(--amber)}
.marca{font-size:13px;letter-spacing:.14em;text-transform:uppercase;
color:var(--amber);font-weight:600;margin:0 0 8px}
h1{font-size:30px;line-height:1.2;margin:0 0 16px;font-weight:700}
p{margin:0 0 16px;color:var(--muted)}
p strong{color:var(--paper)}
ol{padding-left:20px;margin:0 0 28px;color:var(--muted)}
li{margin-bottom:6px}
a.passo{display:inline-block;background:var(--amber);color:var(--ink);
text-decoration:none;font-weight:700;padding:14px 24px;border-radius:999px;
transition:transform .15s cubic-bezier(.22,1,.36,1)}
a.passo:active{transform:scale(.97)}
a.passo:focus-visible{outline:3px solid var(--paper);outline-offset:3px}
@media (hover:hover){a.passo:hover{transform:translateY(-1px)}}
@keyframes rise{from{opacity:0;transform:translateY(8px)}
to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){main{animation:none}
a.passo{transition:none}}
"""


def _page(title: str, body: str) -> str:
    return (
        '<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="robots" content="noindex,nofollow">'
        f'<title>{html.escape(title)}</title><style>{_STYLE}</style>'
        f'</head><body><main>{body}</main></body></html>'
    )


def render(convite: Convite) -> str:
    """The welcome page for *convite*."""

    nome = html.escape(convite.nome)
    de = html.escape(convite.de) if convite.de else 'Um amigo'
    link = html.escape(convite.primeiro_passo, quote=True)
    body = (
        '<div class="disc" aria-hidden="true"></div>'
        f'<p class="marca">{APP_NAME}</p>'
        f'<h1>{nome}, o {de} te chamou pro {APP_NAME}!</h1>'
        '<p>É um cantinho só nosso pra achar música pelo nome, artista ou '
        'álbum, guardar em MP3 e ouvir quando quiser. A sua biblioteca é '
        '<strong>só sua</strong>.</p>'
        '<ol><li>Entre com o usuário e a senha que o '
        f'{de} te mandou.</li>'
        '<li>Responda o quiz rápido de gosto: gêneros, artistas e época '
        'que você curte.</li>'
        '<li>Pronto: o app começa a sugerir música com a sua cara.</li></ol>'
        f'<a class="passo" href="{link}">Começar pelo quiz de gosto</a>'
    )
    return _page(f'{convite.nome}, bem-vindo ao {APP_NAME}', body)


def render_missing() -> str:
    body = (
        f'<p class="marca">{APP_NAME}</p>'
        '<h1>Convite não encontrado</h1>'
        '<p>Esse link não vale mais ou foi digitado errado. Peça um novo '
        'a quem te convidou.</p>'
    )
    return _page('Convite não encontrado', body)
