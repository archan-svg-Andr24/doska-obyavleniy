"""Проверка учётных данных и разграничение доступа по ролям.

Токен — подписанный HMAC-SHA256 jwt-подобный набор из трёх частей:
    base64url(заголовок).base64url(полезная нагрузка).base64url(подпись)
Секрет и время жизни задаются в конфигурации (ADS_SECRET_KEY, ADS_TOKEN_TTL_HOURS).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from fastapi import Depends, Header, HTTPException

from .config import get_settings


@dataclass(frozen=True)
class User:
    user_id: int
    login: str
    role: str
    seller_id: int | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "user_id": self.user_id,
            "login": self.login,
            "role": self.role,
            "seller_id": self.seller_id,
        }


class TokenError(Exception):
    """Токен отсутствует, повреждён или просрочен."""


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def create_token(user: User) -> str:
    settings = get_settings()
    header = _b64encode(b'{"alg":"HS256","typ":"JWT"}')
    payload = {
        "sub": user.user_id,
        "login": user.login,
        "role": user.role,
        "seller_id": user.seller_id,
        "iat": int(time.time()),
        "exp": int(time.time()) + settings.token_ttl_hours * 3600,
    }
    body = _b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signature = _b64encode(
        hmac.new(settings.secret_key.encode("utf-8"), f"{header}.{body}".encode(), hashlib.sha256).digest()
    )
    return f"{header}.{body}.{signature}"


def decode_token(token: str) -> User:
    settings = get_settings()
    parts = token.split(".")
    if len(parts) != 3:
        raise TokenError("Токен состоит из трёх частей")
    header, body, signature = parts
    expected = _b64encode(
        hmac.new(settings.secret_key.encode("utf-8"), f"{header}.{body}".encode(), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(signature, expected):
        raise TokenError("Неверная подпись токена")
    try:
        payload = json.loads(_b64decode(body))
    except (ValueError, UnicodeDecodeError) as exc:
        raise TokenError("Некорректное содержимое токена") from exc
    if int(payload.get("exp", 0)) < time.time():
        raise TokenError("Срок действия токена истёк")
    if "sub" not in payload or "role" not in payload:
        raise TokenError("В токене нет данных пользователя")
    return User(
        user_id=int(payload["sub"]),
        login=str(payload["login"]),
        role=str(payload["role"]),
        seller_id=payload.get("seller_id"),
    )


def get_current_user(authorization: str | None = Header(default=None)) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Требуется авторизация", headers={"WWW-Authenticate": "Bearer"})
    try:
        return decode_token(authorization.split(None, 1)[1])
    except TokenError as exc:
        raise HTTPException(401, str(exc), headers={"WWW-Authenticate": "Bearer"}) from exc


def get_optional_user(authorization: str | None = Header(default=None)) -> User | None:
    """Необязательная авторизация для публичного каталога.

    Гость получает None и видит только опубликованные объявления без
    контактов продавца; авторизованный пользователь — полный набор данных.
    """
    if not authorization:
        return None
    try:
        return get_current_user(authorization)
    except HTTPException:
        return None


def require_roles(*roles: str) -> Callable[..., User]:
    """Фабрика зависимостей: доступ только перечисленным ролям."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(403, "Недостаточно прав для операции")
        return user

    return checker


ADMIN = require_roles("admin")
MODERATOR = require_roles("admin", "moderator")
# Зарегистрированный пользователь одновременно покупатель и продавец.
USER = require_roles("user")
ANY_USER = get_current_user
OPTIONAL_USER = get_optional_user
