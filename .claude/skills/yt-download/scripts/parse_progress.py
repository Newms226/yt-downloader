#!/usr/bin/env python3
"""Parse yt-dlp download progress output and estimate timeout.

Usage: parse_progress.py <output_text>

Reads yt-dlp output (from a background download), finds all [download] progress
lines, and outputs a JSON object with:
  - percent: latest download percentage
  - total_size_mb: total file size in MB (if known)
  - speed_mbs: current download speed in MB/s (if known)
  - eta_seconds: estimated time remaining in seconds (if known)
  - recommended_timeout_ms: recommended Bash timeout in milliseconds
  - status: "downloading" | "finished" | "no_progress"
  - finished_file: path to the finished file (if download completed)
"""

import json
import re
import sys


def parse_eta(eta_str: str) -> int:
    """Convert ETA string like '01:23' or '01:23:45' to seconds."""
    parts = eta_str.strip().split(":")
    parts = [int(p) for p in parts]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    elif len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return parts[0]


def parse_size(size_str: str) -> float:
    """Convert size string like '502.78MiB' or '1.24GiB' to MB."""
    size_str = size_str.strip()
    m = re.match(r"([\d.]+)\s*(GiB|MiB|KiB|B)", size_str)
    if not m:
        return 0.0
    val = float(m.group(1))
    unit = m.group(2)
    if unit == "GiB":
        return val * 1024
    elif unit == "MiB":
        return val
    elif unit == "KiB":
        return val / 1024
    return val / (1024 * 1024)


def parse_speed(speed_str: str) -> float:
    """Convert speed string like '1.24MiB/s' to MB/s."""
    speed_str = speed_str.strip()
    m = re.match(r"([\d.]+)\s*(GiB|MiB|KiB|B)/s", speed_str)
    if not m:
        return 0.0
    val = float(m.group(1))
    unit = m.group(2)
    if unit == "GiB":
        return val * 1024
    elif unit == "MiB":
        return val
    elif unit == "KiB":
        return val / 1024
    return val / (1024 * 1024)


def main():
    text = sys.stdin.read() if len(sys.argv) < 2 else sys.argv[1]

    result = {
        "percent": 0.0,
        "total_size_mb": None,
        "speed_mbs": None,
        "eta_seconds": None,
        "recommended_timeout_ms": 300000,  # 5 min default
        "status": "no_progress",
        "finished_file": None,
    }

    # Check for completion
    # Pattern: [download] 100% of 502.78MiB in 00:05:12
    done = re.findall(
        r"\[download\]\s+100%\s+of\s+([\d.]+\s*\w+)\s+in\s+([\d:]+)", text
    )
    if done:
        result["status"] = "finished"
        result["percent"] = 100.0
        result["total_size_mb"] = parse_size(done[-1][0])
        result["recommended_timeout_ms"] = 120000  # 2 min for post-processing
        # Try to find output filepath
        dest = re.findall(r"\[(?:ffmpeg|ExtractAudio|EmbedThumbnail)\]\s+Destination:\s+(.+)", text)
        if dest:
            result["finished_file"] = dest[-1].strip()
        # Also check for Merging/Moving patterns
        merge = re.findall(r'\[Merger\]\s+Merging formats into "(.+)"', text)
        if merge:
            result["finished_file"] = merge[-1].strip()
        move = re.findall(r'\[MoveFiles\]\s+Moving file ".*" to "(.+)"', text)
        if move:
            result["finished_file"] = move[-1].strip()
        print(json.dumps(result))
        return

    # Parse progress lines: [download]  79.4% of  502.78MiB at    1.24MiB/s ETA 01:23
    progress_lines = re.findall(
        r"\[download\]\s+([\d.]+)%\s+of\s+~?([\d.]+\s*\w+)\s+at\s+([\d.]+\s*\w+/s)\s+ETA\s+([\d:]+)",
        text,
    )

    if not progress_lines:
        # Check for progress without ETA (very early in download)
        early = re.findall(
            r"\[download\]\s+([\d.]+)%\s+of\s+~?([\d.]+\s*\w+)", text
        )
        if early:
            result["status"] = "downloading"
            result["percent"] = float(early[-1][0])
            result["total_size_mb"] = parse_size(early[-1][1])
            # Conservative: assume 1 MB/s if no speed yet
            size = result["total_size_mb"] or 500
            result["recommended_timeout_ms"] = int(size / 1.0 * 1000 * 2.0)
        print(json.dumps(result))
        return

    # Use the LAST progress line (most recent/accurate)
    last = progress_lines[-1]
    pct = float(last[0])
    total = parse_size(last[1])
    speed = parse_speed(last[2])
    eta = parse_eta(last[3])

    result["status"] = "downloading"
    result["percent"] = pct
    result["total_size_mb"] = total
    result["speed_mbs"] = speed
    result["eta_seconds"] = eta

    # For timeout estimation, use ETA when progress is >15% (more stable)
    # Add 2x safety margin + 120s for post-processing (ffmpeg conversion)
    if pct >= 15 and eta > 0:
        timeout_s = eta * 2.0 + 120
    elif speed > 0 and total > 0:
        remaining_mb = total * (1.0 - pct / 100.0)
        timeout_s = (remaining_mb / speed) * 2.5 + 120
    else:
        timeout_s = 600  # 10 min fallback

    # Clamp to Bash tool limits
    result["recommended_timeout_ms"] = min(int(timeout_s * 1000), 600000)

    print(json.dumps(result))


if __name__ == "__main__":
    main()
