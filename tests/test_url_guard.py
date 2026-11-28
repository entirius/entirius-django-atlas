# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Tests for security.url_guard — the internal-address check, redirect re-validation + streamed body cap."""

from unittest.mock import MagicMock, patch

import pytest

from django_atlas.security import assert_safe_url, safe_get
from django_atlas.security.url_guard import _internal


def _mock_response(*, status_code: int = 200, content: bytes = b"", location: str | None = None) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.headers = {"Location": location} if location else {}
    resp.iter_content = MagicMock(return_value=[content])
    resp.raise_for_status = MagicMock()
    return resp


def test_safe_get_returns_body_under_cap():
    with patch("django_atlas.security.url_guard.requests.get", return_value=_mock_response(content=b"hello")):
        assert safe_get("https://example.com/feed", timeout=5, cap=100) == b"hello"


def test_safe_get_follows_safe_redirect():
    hop1 = _mock_response(status_code=302, location="https://example.com/final")
    hop2 = _mock_response(content=b"final-body")
    with patch("django_atlas.security.url_guard.requests.get", side_effect=[hop1, hop2]) as gget:
        body = safe_get("https://example.com/start", timeout=5, cap=100)
    assert body == b"final-body"
    for call in gget.call_args_list:
        assert call.kwargs["allow_redirects"] is False


def test_safe_get_blocks_redirect_to_internal_ip(monkeypatch):
    monkeypatch.setattr("django_atlas.security.url_guard.settings.ATLAS_BLOCK_PRIVATE_HOSTS", True, raising=False)
    hop1 = _mock_response(status_code=302, location="http://169.254.169.254/latest/meta-data/")
    with patch("django_atlas.security.url_guard.requests.get", return_value=hop1):
        with pytest.raises(ValueError, match="Internal host blocked"):
            safe_get("https://example.com/start", timeout=5, cap=100)


def test_safe_get_too_many_redirects_raises():
    hop = _mock_response(status_code=302, location="https://example.com/loop")
    with patch("django_atlas.security.url_guard.requests.get", return_value=hop):
        with pytest.raises(ValueError, match="Too many redirects"):
            safe_get("https://example.com/loop", timeout=5, cap=100)


def test_safe_get_aborts_stream_over_cap():
    resp = _mock_response()
    resp.iter_content = MagicMock(return_value=[b"X" * 60, b"Y" * 60])
    with patch("django_atlas.security.url_guard.requests.get", return_value=resp):
        with pytest.raises(ValueError, match="exceeds cap"):
            safe_get("https://example.com/big", timeout=5, cap=100)


@pytest.mark.parametrize(
    "host",
    [
        "100.100.100.200",  # shared address space 100.64.0.0/10
        "169.254.169.254",  # link-local
        "10.0.0.1",
        "127.0.0.1",
        "[::1]",
        "[::ffff:10.0.0.1]",  # IPv4-mapped private
    ],
)
def test_assert_safe_url_refuses_every_non_public_address(monkeypatch, host):
    monkeypatch.setattr("django_atlas.security.url_guard.settings.ATLAS_BLOCK_PRIVATE_HOSTS", True, raising=False)
    with pytest.raises(ValueError, match="Internal host blocked"):
        assert_safe_url(f"http://{host}/feed.xml")


def test_assert_safe_url_passes_a_public_address(monkeypatch):
    monkeypatch.setattr("django_atlas.security.url_guard.settings.ATLAS_BLOCK_PRIVATE_HOSTS", True, raising=False)
    assert_safe_url("https://93.184.216.34/feed.xml")


def test_an_address_that_does_not_parse_is_internal():
    assert _internal("not-an-address")


def test_switched_off_check_lets_a_non_public_address_through(monkeypatch):
    monkeypatch.setattr("django_atlas.security.url_guard.settings.ATLAS_BLOCK_PRIVATE_HOSTS", False, raising=False)
    assert_safe_url("http://100.100.100.200/feed.xml")
