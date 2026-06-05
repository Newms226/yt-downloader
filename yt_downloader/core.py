#!/usr/bin/env python3
"""
Shared, format-agnostic download engine for yt-dlp with a MediaProfile abstraction.

This module factors the hardened download + retry-loop logic so that both audio
and video commands can share a single engine. The retry/hardening behavior is
preserved verbatim from the original audio downloader; only the format-specific
parts (format selector, postprocessors, output dir, merge format) are
generalized via MediaProfile.
"""

import os
import sys
import argparse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import yt_dlp


@dataclass(frozen=True)
class MediaProfile:
    name: str                                  # "audio" | "video"
    format_selector: str                       # yt-dlp "format" string
    postprocessors: List[Dict[str, Any]]
    expected_ext: str                          # "m4a" / "mp4"
    default_output_dir: str                    # "~/Music" / "~/Movies" (NOT yet expanded)
    merge_output_format: Optional[str] = None
    extra_opts: Dict[str, Any] = field(default_factory=dict)
    # Ordered YouTube client types to try when no explicit --client-type is given.
    # `None` means "no player_client override" → yt-dlp's default multi-client, which
    # is the ONLY way the high-resolution DASH ladder (720p–4K) is exposed. Pinning
    # "web"/"android"/"ios" hides everything above 360p for many videos, so video must
    # lead with None. Audio is unaffected (format 140 is available on every client).
    default_client_chain: tuple = ("web", "android", "ios")


def audio_profile() -> MediaProfile:
    """High quality audio-only profile, matching the original downloader behavior."""
    return MediaProfile(
        name="audio",
        format_selector="bestaudio[ext=m4a]/bestaudio[ext=opus]/bestaudio[ext=webm]/bestaudio/best",
        expected_ext="m4a",
        default_output_dir="~/Music",
        merge_output_format=None,
        postprocessors=[
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "m4a",
                "preferredquality": "0",  # 0 = best quality (lossless when possible)
                "nopostoverwrites": False,
            },
            {
                "key": "FFmpegMetadata",
                "add_metadata": True,
            },
            {
                "key": "EmbedThumbnail",
                "already_have_thumbnail": False,
            },
        ],
    )


def video_profile(max_height: Optional[int] = None) -> MediaProfile:
    """High quality video profile (mp4), prioritizing H.264/AVC + AAC for universal
    compatibility (plays in QuickTime/iOS/TVs). On YouTube, H.264 tops out at 1080p,
    so this naturally caps there; 1440p/4K are only available as AV1/VP9 and are
    intentionally NOT selected by default. Optionally cap resolution lower with max_height.
    """
    height = f"[height<=?{max_height}]" if max_height is not None else ""
    # Preference order: best H.264 video + m4a audio → any mp4 video + m4a → any
    # video+audio → pre-muxed best. The `?` in height<=? keeps it a soft cap so a
    # missing exact match never hard-fails the whole download.
    format_selector = (
        f"bestvideo[vcodec^=avc1]{height}+bestaudio[ext=m4a]/"
        f"bestvideo[ext=mp4]{height}+bestaudio[ext=m4a]/"
        f"bestvideo{height}+bestaudio/"
        f"best[ext=mp4]{height}/best{height}"
    )
    return MediaProfile(
        name="video",
        format_selector=format_selector,
        expected_ext="mp4",
        default_output_dir="~/Movies",
        merge_output_format="mp4",
        # Lead with None (yt-dlp default multi-client) so the full DASH ladder is
        # exposed; fall back to android/ios only if that 403s (they cap at 360p but
        # beat outright failure).
        default_client_chain=(None, "android", "ios"),
        postprocessors=[
            {
                "key": "FFmpegMetadata",
                "add_metadata": True,
            },
            {
                "key": "EmbedThumbnail",
                "already_have_thumbnail": False,
            },
        ],
    )


def build_ydl_opts(
    profile: MediaProfile,
    output_dir: str,
    user_agent: Optional[str],
    force_ipv4: bool,
    cookies_from_browser: Optional[str],
    client_type: Optional[str] = None,
    http_chunk_size_bytes: int = 1_048_576,
) -> Dict[str, Any]:
    """
    Build yt-dlp options dict with sane defaults and optional hardening for YouTube 403 issues.

    Args:
        profile: MediaProfile describing format selector, postprocessors, merge format, etc.
        client_type: YouTube client type to use. Options: 'web', 'android', 'ios', 'tv', None (default)
    """
    extractor_args: Dict[str, Dict[str, Any]] = {}
    if client_type:
        # Use specified client type (android/ios often avoid SABR streaming issues)
        extractor_args = {"youtube": {"player_client": [client_type]}}

    http_headers: Dict[str, str] = {}
    if user_agent:
        http_headers["User-Agent"] = user_agent

    ydl_opts: Dict[str, Any] = {
        "format": profile.format_selector,
        "outtmpl": f"{output_dir}/%(uploader)s - %(title)s.%(ext)s",
        "nocheckcertificate": True,
        "writeinfojson": False,
        "writethumbnail": True,
        "embedthumbnail": True,
        "addmetadata": True,
        # Improve resilience
        "retries": 10,
        "fragment_retries": 10,
        "concurrent_fragment_downloads": 1,
        "http_chunk_size": http_chunk_size_bytes,
        "postprocessors": profile.postprocessors,
    }

    if profile.merge_output_format:
        ydl_opts["merge_output_format"] = profile.merge_output_format

    if profile.extra_opts:
        ydl_opts.update(profile.extra_opts)

    if extractor_args:
        ydl_opts["extractor_args"] = extractor_args

    if http_headers:
        ydl_opts["http_headers"] = http_headers

    # Enable remote JS challenge solver (needed for YouTube n-parameter decryption)
    ydl_opts["allow_unplayable_formats"] = False
    ydl_opts["remote_components"] = {"ejs:github": True}

    if cookies_from_browser:
        # Pass-through browser cookies if requested (e.g., "safari", "chrome", etc.)
        ydl_opts["cookiesfrombrowser"] = (cookies_from_browser,)

    if force_ipv4:
        # Forcing IPv4 can avoid some CDN 403s seen on IPv6 routes
        ydl_opts["source_address"] = "0.0.0.0"

    return ydl_opts


def run_download(
    profile: MediaProfile,
    url: str,
    output_dir: Optional[str] = None,
    user_agent: Optional[str] = None,
    force_ipv4: bool = False,
    cookies_from_browser: Optional[str] = None,
    client_type: Optional[str] = None,
    max_attempts: int = 3,
) -> Optional[str]:
    """
    Download a YouTube video using the given MediaProfile, with client-fallback hardening.

    Args:
        profile: MediaProfile describing the desired output format.
        url: YouTube video URL
        output_dir: Directory to save the file (default: profile.default_output_dir)
        user_agent: Optional user-agent override
        force_ipv4: Force IPv4 connections (workaround for some 403s)
        cookies_from_browser: Name of a local browser to import cookies from
        client_type: YouTube client type ('web', 'android', 'ios', 'tv', or None for default)
        max_attempts: Number of attempts with escalating hardening before failing

    Returns:
        Path to the downloaded file, or None on failure.
    """
    if output_dir is None:
        output_dir = os.path.expanduser(profile.default_output_dir)
    attempt = 1

    # Client types to try in order when encountering 403/SABR issues.
    # An explicit --client-type pins a single client; otherwise use the profile's
    # chain (video leads with None=default multi-client to expose the high-res ladder).
    client_fallback_chain = [client_type] if client_type else list(profile.default_client_chain)
    current_client_idx = 0

    # First attempt with provided flags
    ydl_opts = build_ydl_opts(
        profile=profile,
        output_dir=output_dir,
        user_agent=user_agent,
        force_ipv4=force_ipv4,
        cookies_from_browser=cookies_from_browser,
        client_type=client_fallback_chain[current_client_idx] if current_client_idx < len(client_fallback_chain) else None,
    )

    while attempt <= max_attempts:
        current_client = client_fallback_chain[current_client_idx] if current_client_idx < len(client_fallback_chain) else None
        client_str = f" ({current_client} client)" if current_client else ""
        print(f"Downloading {profile.name} from: {url} (attempt {attempt}/{max_attempts}{client_str})")
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
            print("Download completed successfully!")
            filepath = info["requested_downloads"][0]["filepath"]
            return filepath
        except Exception as e:
            error_text = str(e)
            print(f"Error downloading {profile.name}: {error_text}")

            # If we still have attempts left and this looks like a 403, SABR, or format availability issue, try different client
            if attempt < max_attempts and (
                "403" in error_text or
                "Forbidden" in error_text or
                "SABR" in error_text or
                "not available" in error_text.lower() or
                "Requested format is not available" in error_text
            ):
                # Try next client in fallback chain
                current_client_idx += 1
                if current_client_idx < len(client_fallback_chain):
                    print(f"Trying alternative client type: {client_fallback_chain[current_client_idx]}")
                    hardened_user_agent = user_agent or (
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) "
                        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
                    )
                    ydl_opts = build_ydl_opts(
                        profile=profile,
                        output_dir=output_dir,
                        user_agent=hardened_user_agent,
                        force_ipv4=True,
                        cookies_from_browser=cookies_from_browser,
                        client_type=client_fallback_chain[current_client_idx],
                        http_chunk_size_bytes=1_048_576,
                    )
                    attempt += 1
                    continue
                else:
                    # No more client types to try, escalate with final hardened attempt
                    print("Applying final hardened settings...")
                    hardened_user_agent = user_agent or (
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) "
                        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
                    )
                    ydl_opts = build_ydl_opts(
                        profile=profile,
                        output_dir=output_dir,
                        user_agent=hardened_user_agent,
                        force_ipv4=True,
                        cookies_from_browser=cookies_from_browser,
                        client_type="android",  # android is usually most reliable
                        http_chunk_size_bytes=1_048_576,
                    )
                    attempt += 1
                    continue

            # No more retries or not a 403-type error
            return None


def add_common_download_args(parser: argparse.ArgumentParser) -> None:
    """Add the shared CLI args used by both the audio and video download commands."""
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument(
        "-o", "--output",
        default=None,
        help="Output directory (default: ~/Music)"
    )
    parser.add_argument(
        "-y", "--no-confirm",
        action="store_true",
        help="Skip the post-download metadata editing prompt"
    )
    parser.add_argument(
        "--cookies-from-browser",
        dest="cookies_from_browser",
        default=None,
        help="Import cookies from a local browser (e.g. safari, chrome, brave, edge, firefox)"
    )
    parser.add_argument(
        "--force-ipv4",
        action="store_true",
        help="Force IPv4 connections (can avoid some CDN 403s)"
    )
    parser.add_argument(
        "--user-agent",
        dest="user_agent",
        default=None,
        help="Custom HTTP User-Agent to use for requests"
    )
    parser.add_argument(
        "--client-type",
        dest="client_type",
        choices=["web", "android", "ios", "tv"],
        default=None,
        help="YouTube client type to use. 'android' and 'ios' often avoid SABR streaming 403s (default: auto-fallback)"
    )
    parser.add_argument(
        "--max-attempts",
        type=int,
        default=3,
        help="Max download attempts with client fallback on HTTP 403 (default: 3)"
    )


def post_download_prompt(filepath: str, no_confirm: bool) -> None:
    """Offer interactive metadata editing after a successful download."""
    if not no_confirm and sys.stdin.isatty():
        try:
            answer = input("\nEdit metadata? [Y/n] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            answer = "n"
        if answer in ("", "y", "yes"):
            from yt_downloader.meta import interactive_edit
            interactive_edit(filepath)
