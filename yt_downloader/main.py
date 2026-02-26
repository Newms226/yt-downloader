#!/usr/bin/env python3
"""
Simple YouTube audio downloader using yt-dlp.
"""

import sys
import argparse
from pathlib import Path
import yt_dlp
import os
from typing import Dict, Any, Optional


def build_ydl_opts(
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
        # Always get audio-only in highest quality
        # Format priority: best audio-only formats, preferring m4a/opus/webm, then any audio-only
        # If no audio-only format available, fall back to best format and extract audio via postprocessor
        "format": "bestaudio[ext=m4a]/bestaudio[ext=opus]/bestaudio[ext=webm]/bestaudio/best",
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
        # Post-processing: always extract/convert to audio-only m4a, then embed metadata and thumbnail
        "postprocessors": [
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
    }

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


def download_audio(
    url: str,
    output_dir: Optional[str] = None,
    user_agent: Optional[str] = None,
    force_ipv4: bool = False,
    cookies_from_browser: Optional[str] = None,
    client_type: Optional[str] = None,
    max_attempts: int = 3,
) -> Optional[str]:
    """
    Download a YouTube video as high quality audio.

    Args:
        url: YouTube video URL
        output_dir: Directory to save the audio (default: ~/Music)
        user_agent: Optional user-agent override
        force_ipv4: Force IPv4 connections (workaround for some 403s)
        cookies_from_browser: Name of a local browser to import cookies from
        client_type: YouTube client type ('web', 'android', 'ios', 'tv', or None for default)
        max_attempts: Number of attempts with escalating hardening before failing

    Returns:
        Path to the downloaded file, or None on failure.
    """
    if output_dir is None:
        output_dir = os.path.expanduser("~/Music")
    attempt = 1

    # Client types to try in order when encountering 403/SABR issues
    # android and ios often avoid SABR streaming that causes 403s
    client_fallback_chain = [client_type] if client_type else ["web", "android", "ios"]
    current_client_idx = 0

    # First attempt with provided flags
    ydl_opts = build_ydl_opts(
        output_dir=output_dir,
        user_agent=user_agent,
        force_ipv4=force_ipv4,
        cookies_from_browser=cookies_from_browser,
        client_type=client_fallback_chain[current_client_idx] if current_client_idx < len(client_fallback_chain) else None,
    )

    while attempt <= max_attempts:
        current_client = client_fallback_chain[current_client_idx] if current_client_idx < len(client_fallback_chain) else None
        client_str = f" ({current_client} client)" if current_client else ""
        print(f"Downloading audio from: {url} (attempt {attempt}/{max_attempts}{client_str})")
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
            print("Download completed successfully!")
            filepath = info["requested_downloads"][0]["filepath"]
            return filepath
        except Exception as e:
            error_text = str(e)
            print(f"Error downloading audio: {error_text}")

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


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Download YouTube videos as high quality audio")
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

    args = parser.parse_args()

    # Set default output directory if not provided
    output_dir = args.output if args.output else os.path.expanduser("~/Music")

    # Validate output directory
    output_path = Path(output_dir)
    if not output_path.exists():
        output_path.mkdir(parents=True, exist_ok=True)

    filepath = download_audio(
        url=args.url,
        output_dir=output_dir,
        user_agent=args.user_agent,
        force_ipv4=args.force_ipv4,
        cookies_from_browser=args.cookies_from_browser,
        client_type=args.client_type,
        max_attempts=args.max_attempts,
    )

    if filepath is None:
        sys.exit(1)

    # Offer interactive metadata editing after download
    if not args.no_confirm and sys.stdin.isatty():
        try:
            answer = input("\nEdit metadata? [Y/n] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            answer = "n"
        if answer in ("", "y", "yes"):
            from yt_downloader.meta import interactive_edit
            interactive_edit(filepath)


if __name__ == "__main__":
    main()