"""Tests for the client-fallback retry loop in run_download (no network)."""

import yt_downloader.core as core
from yt_downloader.core import audio_profile, run_download


class _FakeYDL:
    """Fake yt_dlp.YoutubeDL context manager driven by a shared call counter/script."""

    # Class-level state shared across instances within a single test.
    calls = 0
    # Behavior callback: takes the (1-based) call number, returns info dict or raises.
    behavior = None

    def __init__(self, opts):
        self.opts = opts

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def extract_info(self, url, download=True):
        type(self).calls += 1
        return type(self).behavior(type(self).calls)


def _install_fake(monkeypatch, behavior):
    _FakeYDL.calls = 0
    _FakeYDL.behavior = staticmethod(behavior)
    monkeypatch.setattr(core.yt_dlp, "YoutubeDL", _FakeYDL)


def test_fallback_succeeds_after_403(monkeypatch):
    def behavior(call_num):
        if call_num == 1:
            raise Exception("ERROR: unable to download: HTTP Error 403: Forbidden")
        return {"requested_downloads": [{"filepath": "/tmp/out.m4a"}]}

    _install_fake(monkeypatch, behavior)

    result = run_download(audio_profile(), "http://x", max_attempts=3)

    assert result == "/tmp/out.m4a"
    assert _FakeYDL.calls > 1


def test_non_403_error_no_fallback(monkeypatch):
    def behavior(call_num):
        raise Exception("ERROR: Video unavailable")

    _install_fake(monkeypatch, behavior)

    result = run_download(audio_profile(), "http://x", max_attempts=3)

    assert result is None
    assert _FakeYDL.calls == 1
