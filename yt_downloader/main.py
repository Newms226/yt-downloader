#!/usr/bin/env python3
"""
Simple YouTube audio downloader using yt-dlp.
"""

import sys
import argparse
from pathlib import Path
import yt_dlp
import os


def download_audio(url: str, output_dir: str = None) -> None:
    """
    Download a YouTube video as high quality audio.
    
    Args:
        url: YouTube video URL
        output_dir: Directory to save the audio (default: ~/Music)
    """
    if output_dir is None:
        output_dir = os.path.expanduser("~/Music")
    
    ydl_opts = {
        'format': 'bestaudio[ext=m4a]/bestaudio[ext=opus]/bestaudio[ext=webm]/bestaudio/best',
        'outtmpl': f'{output_dir}/%(uploader)s - %(title)s.%(ext)s',
        'nocheckcertificate': True,
        'writeinfojson': False,
        'writethumbnail': True,
        'embedthumbnail': True,
        'addmetadata': True,
        'postprocessors': [{
            'key': 'FFmpegMetadata',
            'add_metadata': True,
        }, {
            'key': 'EmbedThumbnail',
            'already_have_thumbnail': False,
        }],
    }
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            print(f"Downloading audio from: {url}")
            ydl.download([url])
            print("Download completed successfully!")
        except Exception as e:
            print(f"Error downloading audio: {e}")
            sys.exit(1)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Download YouTube videos as high quality audio")
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument(
        "-o", "--output", 
        default=None, 
        help="Output directory (default: ~/Music)"
    )
    
    args = parser.parse_args()
    
    # Set default output directory if not provided
    output_dir = args.output if args.output else os.path.expanduser("~/Music")
    
    # Validate output directory
    output_path = Path(output_dir)
    if not output_path.exists():
        output_path.mkdir(parents=True, exist_ok=True)
    
    download_audio(args.url, output_dir)


if __name__ == "__main__":
    main()