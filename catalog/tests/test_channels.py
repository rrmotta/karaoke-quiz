import json
from pathlib import Path

import pytest

from catalog.channels import ChannelConfigError, load_channels

REAL = Path(__file__).parents[1] / "data" / "channels.json"


def test_curated_list_is_valid():
    channels = load_channels(REAL)
    assert len(channels) >= 10
    assert all(c["id"].startswith("UC") for c in channels)
    assert {c["language"] for c in channels} >= {"en", "pt"}


@pytest.mark.parametrize(
    "entry, message",
    [
        ({"name": "x"}, "informe 'id' ou 'handle'"),
        ({"id": "UCcurto"}, "id inválido"),
        ({"handle": "semarroba"}, "handle deve começar"),
        ({"handle": "@a", "title_format": "?"}, "title_format"),
        ({"handle": "@a", "priority": 9}, "priority"),
    ],
)
def test_invalid_entries(tmp_path, entry, message):
    p = tmp_path / "c.json"
    p.write_text(json.dumps([entry]), encoding="utf-8")
    with pytest.raises(ChannelConfigError, match=message):
        load_channels(p)


def test_duplicate_channel(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps([{"handle": "@A"}, {"handle": "@a"}]), encoding="utf-8")
    with pytest.raises(ChannelConfigError, match="repetido"):
        load_channels(p)
