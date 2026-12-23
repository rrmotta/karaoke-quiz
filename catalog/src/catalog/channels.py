"""Lista curada de canais (data/channels.json)."""

from __future__ import annotations

import json
from pathlib import Path

VALID_FORMATS = {"auto", "artist_first", "song_first"}


class ChannelConfigError(ValueError):
    pass


def load_channels(path: Path) -> list[dict]:
    """Lê e valida a lista. Cada canal precisa de `id` (UC...) ou `handle` (@...)."""
    channels = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(channels, list):
        raise ChannelConfigError("channels.json deve ser uma lista")
    seen: set[str] = set()
    for i, ch in enumerate(channels):
        where = f"canal #{i + 1} ({ch.get('name') or ch.get('handle') or ch.get('id')})"
        cid, handle = ch.get("id"), ch.get("handle")
        if not cid and not handle:
            raise ChannelConfigError(f"{where}: informe 'id' ou 'handle'")
        if cid and not (cid.startswith("UC") and len(cid) == 24):
            raise ChannelConfigError(f"{where}: id inválido '{cid}' (esperado UC + 22 caracteres)")
        if handle and not handle.startswith("@"):
            raise ChannelConfigError(f"{where}: handle deve começar com @")
        fmt = ch.setdefault("title_format", "auto")
        if fmt not in VALID_FORMATS:
            raise ChannelConfigError(f"{where}: title_format '{fmt}' inválido")
        priority = ch.setdefault("priority", 3)
        if not isinstance(priority, int) or not 1 <= priority <= 5:
            raise ChannelConfigError(f"{where}: priority deve ser inteiro de 1 a 5")
        key = cid or handle.lower()
        if key in seen:
            raise ChannelConfigError(f"{where}: canal repetido")
        seen.add(key)
    return channels
