"""Tests for the per-profile client fallback chain and video codec selection.

Regression coverage for the 360p bug: pinning the YouTube `web` client hides the
high-resolution DASH ladder, so video must lead with None (yt-dlp default
multi-client). Audio is unaffected and keeps web-first.
"""

import yt_downloader.core as core
from yt_downloader.core import run_download, audio_profile, video_profile


def test_audio_chain_is_web_first():
    assert audio_profile().default_client_chain == ("web", "android", "ios")


def test_video_chain_leads_with_default_client():
    # None == no player_client override == yt-dlp default multi-client (exposes 720p–4K).
    assert video_profile().default_client_chain[0] is None
    assert video_profile().default_client_chain == (None, "android", "ios")


def test_video_selector_prefers_h264():
    # Best H.264/AVC + AAC first so the merged mp4 plays everywhere (caps at 1080p).
    assert video_profile().format_selector.startswith("bestvideo[vcodec^=avc1]+bestaudio[ext=m4a]")


def test_video_max_height_soft_caps():
    sel = video_profile(720).format_selector
    assert "height<=?720" in sel
    # Still prefers H.264.
    assert sel.startswith("bestvideo[vcodec^=avc1]")


class _RecordingYDL:
    """Fake YoutubeDL that records the opts it was built with and reports success."""

    def __init__(self, opts):
        _RecordingYDL.captured.append(opts)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def extract_info(self, url, download):
        return {"requested_downloads": [{"filepath": "/tmp/out"}]}


def test_video_first_attempt_uses_default_client(monkeypatch):
    _RecordingYDL.captured = []
    monkeypatch.setattr(core.yt_dlp, "YoutubeDL", _RecordingYDL)
    run_download(video_profile(), "http://x", max_attempts=1)
    # First (and only) attempt must NOT pin a player_client — that's what unlocks high-res.
    assert "extractor_args" not in _RecordingYDL.captured[0]


def test_audio_first_attempt_pins_web_client(monkeypatch):
    _RecordingYDL.captured = []
    monkeypatch.setattr(core.yt_dlp, "YoutubeDL", _RecordingYDL)
    run_download(audio_profile(), "http://x", max_attempts=1)
    assert _RecordingYDL.captured[0]["extractor_args"] == {"youtube": {"player_client": ["web"]}}
