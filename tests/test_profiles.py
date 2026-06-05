"""Tests for MediaProfile construction via audio_profile / video_profile."""

import dataclasses

import pytest

from yt_downloader.core import MediaProfile, audio_profile, video_profile


def _postprocessor_keys(profile):
    return {pp["key"] for pp in profile.postprocessors}


def test_audio_profile_basics():
    profile = audio_profile()
    assert profile.name == "audio"
    assert profile.expected_ext == "m4a"
    assert profile.default_output_dir == "~/Music"
    assert profile.merge_output_format is None
    assert profile.format_selector.startswith("bestaudio")
    assert "FFmpegExtractAudio" in _postprocessor_keys(profile)


def test_video_profile_basics():
    profile = video_profile()
    assert profile.name == "video"
    assert profile.expected_ext == "mp4"
    assert profile.default_output_dir == "~/Movies"
    assert profile.merge_output_format == "mp4"
    assert "bestvideo" in profile.format_selector

    keys = _postprocessor_keys(profile)
    assert "FFmpegExtractAudio" not in keys
    assert "FFmpegMetadata" in keys
    assert "EmbedThumbnail" in keys


def test_video_profile_max_height():
    profile = video_profile(max_height=1080)
    # core.py emits the optional-match form "height<=?1080"
    assert "height<=?1080" in profile.format_selector


def test_media_profile_is_frozen():
    profile = audio_profile()
    with pytest.raises(dataclasses.FrozenInstanceError):
        profile.name = "something-else"  # type: ignore[misc]
