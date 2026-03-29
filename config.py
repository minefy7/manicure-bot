"""Конфигурация проекта."""

from dataclasses import dataclass
from pathlib import Path
import os

# Можно указать значения прямо здесь (если не хотите использовать .env).
BOT_TOKEN_FALLBACK = ""
ADMIN_IDS_FALLBACK = "123456789"
ADMIN_USERNAMES_FALLBACK = ""
MASTER_USERNAME_FALLBACK = "@your_master_username"


@dataclass(frozen=True)
class Config:
    """Структура конфигурации бота."""

    bot_token: str
    admin_ids: tuple[int, ...]
    admin_usernames: tuple[str, ...]
    master_username: str


def _parse_admin_ids(raw_value: str) -> tuple[int, ...]:
    """Преобразует строку с ID админов в кортеж целых чисел."""
    ids = []
    for chunk in raw_value.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        ids.append(int(chunk))
    return tuple(ids)


def _parse_admin_usernames(raw_value: str) -> tuple[str, ...]:
    """Преобразует строку с username админов в кортеж строк."""
    usernames = []
    for chunk in raw_value.split(","):
        chunk = chunk.strip().lstrip("@")
        if not chunk:
            continue
        usernames.append(chunk.lower())
    return tuple(usernames)


def _load_dotenv_if_exists(dotenv_path: str = ".env") -> None:
    """Подгружает переменные из .env без внешних зависимостей."""
    path = Path(dotenv_path)
    if not path.exists():
        return

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        # Не перезаписываем уже выставленные переменные окружения.
        if key and key not in os.environ:
            os.environ[key] = value


def load_config() -> Config:
    """Загружает конфигурацию из переменных окружения."""
    _load_dotenv_if_exists()
    token = os.getenv("BOT_TOKEN", BOT_TOKEN_FALLBACK)
    admin_ids = _parse_admin_ids(os.getenv("ADMIN_IDS", ADMIN_IDS_FALLBACK))
    admin_usernames = _parse_admin_usernames(
        os.getenv("ADMIN_USERNAMES", ADMIN_USERNAMES_FALLBACK)
    )
    master_username = os.getenv("MASTER_USERNAME", MASTER_USERNAME_FALLBACK)
    return Config(
        bot_token=token,
        admin_ids=admin_ids,
        admin_usernames=admin_usernames,
        master_username=master_username,
    )
