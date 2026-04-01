# YT-Downloader

A Claude Code-driven YouTube audio downloader built for live music sets, DJ mixes, and concert recordings. Downloads high-quality M4A files with smart metadata handling.

## Why this exists

Downloading live sets from YouTube and getting clean metadata is tedious. This tool pairs a CLI downloader with a [Claude Code skill](.claude/skills/yt-download/SKILL.md) that handles the whole workflow: download, clean up artist/title metadata, and apply live set naming conventions (venue + year, not artist name in the title).

## What it does

- Downloads high-quality audio from YouTube as M4A with embedded album art
- Handles YouTube's 403/SABR errors automatically (client fallback chain: web → android → ios)
- Includes a Claude Code skill for AI-driven downloads with smart metadata cleanup
- Live set title conventions: `Venue, City - Year` instead of raw YouTube titles
- Interactive and non-interactive metadata editing

## Requirements

- Python 3.13+
- [Poetry](https://python-poetry.org/docs/#installation)
- ffmpeg (`brew install ffmpeg` on macOS)

## Installation

```bash
git clone https://github.com/Newms226/yt-download.git
cd yt-download
poetry install
brew install ffmpeg
```

## Usage

### With Claude Code (recommended)

If you use [Claude Code](https://docs.anthropic.com/en/docs/claude-code), the included skill handles everything. Just paste a YouTube URL and Claude will download, clean up metadata, and apply live set naming conventions.

The skill lives in `.claude/skills/yt-download/` and activates automatically when you paste a YouTube link.

### CLI directly

```bash
# Basic download (saves to ~/Music)
poetry run download "<youtube_url>"

# With browser cookies (required — YouTube blocks unauthenticated requests)
poetry run download --cookies-from-browser safari "<youtube_url>"

# Skip metadata prompt
poetry run download --cookies-from-browser safari "<youtube_url>" -y

# Force a specific client type
poetry run download "<youtube_url>" --client-type android --force-ipv4

# Custom output directory
poetry run download "<youtube_url>" -o /path/to/output
```

### Metadata editing

```bash
# View current metadata
poetry run meta "~/Music/Artist - Title.m4a" --show

# Set fields directly
poetry run meta "~/Music/Artist - Title.m4a" --title "Boiler Room, London - 2024" --artist "Fred again.."

# Interactive editor
poetry run meta "~/Music/Artist - Title.m4a"
```

## Troubleshooting

### HTTP 403 / "Sign in to confirm you're not a bot"

YouTube requires authentication. Use browser cookies:

```bash
poetry run download --cookies-from-browser safari "<url>"
```

The tool auto-retries with different client types (web → android → ios) when it hits 403 or SABR (Server-Assisted Bitrate Reduction) errors. For stubborn videos, force the most reliable combo:

```bash
# Most reliable — android client with IPv4 (avoids SABR streaming issues)
poetry run download --cookies-from-browser safari "<url>" --client-type android --force-ipv4

# Alternative — iOS client
poetry run download --cookies-from-browser safari "<url>" --client-type ios --force-ipv4

# Custom User-Agent (if all else fails)
poetry run download "<url>" --user-agent "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
```

You can control retry count with `--max-attempts` (default: 3).

### "Requested format is not available"

This usually means YouTube is forcing SABR streaming for that video. Use `--client-type android` or `--client-type ios` to avoid it.

### Slow downloads

Large files (500MB+) can take several minutes at fluctuating speeds. The download is working if you see progress output.

### Cookie import permission errors

Browser cookies require special permissions on macOS. If cookie import fails, try `--client-type android --force-ipv4` instead — it usually works without cookies.

### Downloads breaking after a yt-dlp update

YouTube changes things frequently. Update yt-dlp first:

```bash
poetry add yt-dlp@latest
```

### ffmpeg errors

ffmpeg must be installed separately:

```bash
brew install ffmpeg
```

## License

[MIT](LICENSE)
