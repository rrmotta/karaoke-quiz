from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    """Carrega um .env simples (CHAVE=valor) sem sobrescrever variáveis já definidas."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


@dataclass(frozen=True)
class Settings:
    youtube_api_key: str
    db_path: Path
    mb_user_agent: str


def load_settings() -> Settings:
    _load_dotenv(Path.cwd() / ".env")
    return Settings(
        youtube_api_key=os.environ.get("YOUTUBE_API_KEY", ""),
        db_path=Path(os.environ.get("CATALOG_DB", "data/catalog.db")),
        mb_user_agent=os.environ.get("MB_USER_AGENT", "karaoke-quiz/0.1 (sem contato)"),
    )
