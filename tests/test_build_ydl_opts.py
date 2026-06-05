"""Tests for build_ydl_opts: format wiring + hardening flag handling."""

from yt_downloader.core import audio_profile, build_ydl_opts, video_profile


def _opts(profile, **kwargs):
    defaults = dict(
        output_dir="/tmp/out",
        user_agent=None,
        force_ipv4=False,
        cookies_from_browser=None,
    )
    defaults.update(kwargs)
    return build_ydl_opts(profile=profile, **defaults)


def test_audio_opts_core_wiring():
    profile = audio_profile()
    opts = _opts(profile)

    assert opts["format"] == profile.format_selector
    assert "merge_output_format" not in opts
    assert opts["postprocessors"] == profile.postprocessors

    assert "/tmp/out" in opts["outtmpl"]
    assert "%(uploader)s - %(title)s.%(ext)s" in opts["outtmpl"]

    # Hardening defaults always present
    assert opts["nocheckcertificate"] is True
    assert opts["writethumbnail"] is True
    assert opts["embedthumbnail"] is True
    assert opts["retries"] == 10
    assert "remote_components" in opts


def test_video_opts_merge_format():
    opts = _opts(video_profile())
    assert opts["merge_output_format"] == "mp4"


def test_cookies_from_browser():
    profile = audio_profile()
    opts = _opts(profile, cookies_from_browser="safari")
    assert opts["cookiesfrombrowser"] == ("safari",)

    opts_none = _opts(profile)
    assert "cookiesfrombrowser" not in opts_none


def test_force_ipv4():
    profile = audio_profile()
    opts = _opts(profile, force_ipv4=True)
    assert opts["source_address"] == "0.0.0.0"

    opts_off = _opts(profile, force_ipv4=False)
    assert "source_address" not in opts_off


def test_client_type_extractor_args():
    profile = audio_profile()
    opts = _opts(profile, client_type="android")
    assert opts["extractor_args"] == {"youtube": {"player_client": ["android"]}}

    opts_none = _opts(profile, client_type=None)
    assert "extractor_args" not in opts_none


def test_user_agent_header():
    profile = audio_profile()
    ua = "MyAgent/1.0"
    opts = _opts(profile, user_agent=ua)
    assert opts["http_headers"]["User-Agent"] == ua

    opts_none = _opts(profile, user_agent=None)
    assert "http_headers" not in opts_none
