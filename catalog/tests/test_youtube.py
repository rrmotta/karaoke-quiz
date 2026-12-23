import httpx
import pytest

from catalog.youtube import YouTubeClient, parse_duration


@pytest.mark.parametrize(
    "iso, seconds",
    [
        ("PT4M13S", 253),
        ("PT1H2M3S", 3723),
        ("PT45S", 45),
        ("PT3M", 180),
        ("P1DT1S", 86401),
        ("", None),
        ("P0D", 0),
    ],
)
def test_parse_duration(iso, seconds):
    assert parse_duration(iso) == seconds


def test_playlist_pagination_and_quota():
    pages = {
        None: {"items": [{"contentDetails": {"videoId": "a"}}], "nextPageToken": "p2"},
        "p2": {"items": [{"contentDetails": {"videoId": "b"}}]},
    }

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["x-goog-api-key"] == "k"
        assert "key" not in request.url.params
        return httpx.Response(200, json=pages[request.url.params.get("pageToken")])

    yt = YouTubeClient("k", httpx.Client(transport=httpx.MockTransport(handler)))
    assert list(yt.playlist_video_ids("UU1")) == ["a", "b"]
    assert yt.quota_used == 2


def test_missing_key_raises():
    with pytest.raises(ValueError):
        YouTubeClient("")
