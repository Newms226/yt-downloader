"""Tests for the metadata read/write/batch layer (real mp4 round-trips)."""

import shutil
import subprocess

import pytest

from yt_downloader.meta import (
    METADATA_FIELDS,
    SUPPORTED_EXTENSIONS,
    batch_edit,
    read_metadata,
    write_metadata,
)


def test_supported_extensions():
    assert {".m4a", ".mp4", ".m4v"} <= SUPPORTED_EXTENSIONS


def test_metadata_fields_present():
    assert "comment" in METADATA_FIELDS
    assert "description" in METADATA_FIELDS


@pytest.fixture
def sample_mp4(tmp_path):
    if shutil.which("ffmpeg") is None:
        pytest.skip("ffmpeg not available")
    path = tmp_path / "sample.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-f", "lavfi",
            "-i", "testsrc=d=0.1:s=64x64",
            "-y", str(path),
        ],
        check=True,
        capture_output=True,
    )
    return str(path)


def test_round_trip_all_fields(sample_mp4):
    data = {
        "title": "My Title",
        "artist": "My Artist",
        "year": "2026",
        "comment": "Source URL",
        "description": "Set notes",
    }
    write_metadata(sample_mp4, data)
    result = read_metadata(sample_mp4)

    for key, value in data.items():
        assert result[key] == value


def test_batch_edit_does_not_clobber(sample_mp4):
    write_metadata(sample_mp4, {"title": "Original", "artist": "Original Artist"})

    batch_edit(sample_mp4, {"artist": "New Artist"})

    result = read_metadata(sample_mp4)
    assert result["artist"] == "New Artist"
    assert result["title"] == "Original"  # untouched


def test_empty_string_clears_tag(sample_mp4):
    write_metadata(sample_mp4, {"title": "Has A Title"})
    assert read_metadata(sample_mp4)["title"] == "Has A Title"

    write_metadata(sample_mp4, {"title": ""})
    assert read_metadata(sample_mp4)["title"] == ""
