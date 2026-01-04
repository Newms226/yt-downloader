# YT-Downloader

A simple YouTube audio downloader that creates high-quality M4A files with embedded metadata and album art, perfect for music apps like Spotify.

## What it does

- Downloads high-quality audio from YouTube videos
- Embeds metadata (artist, title, album art) directly into the audio file
- Saves files with clean filenames: `Artist - Title.m4a`
- Automatically saves to your `~/Music` directory
- Works with any YouTube URL

## Installation

```bash
# Install dependencies
poetry install

# Install ffmpeg for metadata embedding
brew install ffmpeg
```

## Usage

```bash
# Download any YouTube video as high-quality audio
poetry run download <youtube_url>

# Example
poetry run download https://www.youtube.com/watch?v=dQw4w9WgXcQ

# If you encounter 403 errors, use the android client (most reliable)
poetry run download <youtube_url> --client-type android --force-ipv4

# Custom output directory
poetry run download <youtube_url> -o /path/to/output
```

That's it! Your music will be saved with full metadata and album art embedded, ready for any music player.

**Note**: If downloads fail with HTTP 403 errors, the tool automatically tries alternative client types (web → android → ios). For best results with problematic videos, use `--client-type android` directly.

## Troubleshooting

### HTTP 403 Forbidden Errors

YouTube occasionally blocks certain client profiles, especially when forcing SABR (Server-Assisted Bitrate Reduction) streaming. The tool automatically tries different client types, but here are manual solutions:

**Recommended Solution (Most Reliable):**
```bash
# Use android client with IPv4 (avoids SABR streaming issues)
poetry run download <youtube_url> --client-type android --force-ipv4
```

**Alternative Solutions:**

```bash
# Try iOS client instead
poetry run download <youtube_url> --client-type ios --force-ipv4

# Use web client with IPv4 (may still hit SABR issues on some videos)
poetry run download <youtube_url> --client-type web --force-ipv4

# Import cookies from your browser (helps with restricted/age-gated/region-locked videos)
poetry run download <youtube_url> --cookies-from-browser safari
# Other examples: chrome, brave, edge, firefox

# Provide a custom User-Agent
poetry run download <youtube_url> --user-agent "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
```

**Automatic Retry:**
The tool automatically tries different client types (web → android → ios) when encountering 403 errors or format availability issues. You can control the number of attempts with `--max-attempts` (default: 3).

### Other Issues

- **"Requested format is not available"**: This usually indicates SABR streaming. Use `--client-type android` or `--client-type ios`.
- **Slow downloads**: Large files (500MB+) can take several minutes. The download is working if you see progress.
- **Cookie import permission errors**: Browser cookies require special permissions on macOS. Consider using `--client-type android` instead, which usually works without cookies.
