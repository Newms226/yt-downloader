#!/usr/bin/env python3
"""Download YouTube video in high quality (mp4)."""

import sys
import os
import argparse
from pathlib import Path

from yt_downloader.core import (
    run_download,
    video_profile,
    add_common_download_args,
    post_download_prompt,
)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Download YouTube videos in high quality (mp4)"
    )
    add_common_download_args(parser)
    parser.add_argument(
        "--max-height",
        dest="max_height",
        type=int,
        default=None,
        help="Cap video resolution height, e.g. 1080 (default: best available)",
    )
    args = parser.parse_args()

    output_dir = args.output or os.path.expanduser("~/Movies")
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    profile = video_profile(max_height=args.max_height)

    filepath = run_download(
        profile,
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
