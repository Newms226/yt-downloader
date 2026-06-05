#!/usr/bin/env python3
"""Download YouTube audio in high quality (m4a)."""

import sys
import os
import argparse
from pathlib import Path

from yt_downloader.core import (
    run_download,
    audio_profile,
    add_common_download_args,
    post_download_prompt,
)


def download_audio(
    url,
    output_dir=None,
    user_agent=None,
    force_ipv4=False,
    cookies_from_browser=None,
    client_type=None,
    max_attempts=3,
):
    """Backward-compatible wrapper; downloads audio via the shared engine."""
    return run_download(
        audio_profile(),
        url,
        output_dir=output_dir,
        user_agent=user_agent,
        force_ipv4=force_ipv4,
        cookies_from_browser=cookies_from_browser,
        client_type=client_type,
        max_attempts=max_attempts,
    )


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Download YouTube videos as high quality audio"
    )
    add_common_download_args(parser)
    args = parser.parse_args()

    output_dir = args.output or os.path.expanduser("~/Music")
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    filepath = run_download(
        audio_profile(),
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

    post_download_prompt(filepath, args.no_confirm)


if __name__ == "__main__":
    main()
