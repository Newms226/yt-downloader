# YT-Downloader

A Claude Code-driven YouTube audio and video downloader built for live music sets, DJ mixes, and concert recordings. Downloads high-quality M4A audio or MP4 video files with smart metadata handling.

## Why this exists

Downloading live sets from YouTube and getting clean metadata is tedious. This tool pairs a CLI downloader with a [Claude Code skill](.claude/skills/yt-download/SKILL.md) that handles the whole workflow: download, clean up artist/title metadata, and apply live set naming conventions (venue + year, not artist name in the title).

## What it does

- Downloads high-quality audio from YouTube as M4A with embedded album art
- Downloads high-quality video as MP4 (best video + best audio merged) with embedded thumbnail
- Handles YouTube's 403/SABR errors automatically (client fallback chain: web → android → ios)
- Includes a Claude Code skill for AI-driven downloads with smart metadata cleanup
- Live set title conventions: `Venue, City - Year` instead of raw YouTube titles
- Interactive and non-interactive metadata editing

## Requirements

- Python 3.13+
- [Poetry](https://python-poetry.org/docs/#installation)
- ffmpeg (`brew install ffmpeg` on macOS)

## Installation

Fresh-Mac quickstart (system Python is usually 3.9, so install 3.13 first):

```bash
brew install python@3.13 ffmpeg pipx
pipx install poetry
git clone https://github.com/Newms226/yt-download.git
cd yt-download
poetry env use python3.13
poetry install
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

### Video downloads

```bash
# Basic video download (saves to ~/Movies, best video + best audio merged to MP4)
poetry run download-video "<youtube_url>"

# Cap resolution (e.g. 1080p) to keep file sizes down
poetry run download-video "<youtube_url>" --max-height 1080

# With browser cookies (required — YouTube blocks unauthenticated requests)
poetry run download-video --cookies-from-browser safari "<youtube_url>"

# Custom output directory
poetry run download-video "<youtube_url>" -o /path/to/output
```

`download-video` shares all the same hardening flags as `download`
(`--cookies-from-browser`, `--force-ipv4`, `--user-agent`, `--client-type`,
`--max-attempts`, `-o`, `-y`).

Downloads default to the best **H.264 (AVC) + AAC MP4** for universal playback
(QuickTime, iOS, TVs). On YouTube, H.264 tops out at 1080p, so 1080p is the
effective ceiling by default — use `--max-height` to cap lower. (Higher
resolutions like 1440p/4K are only available as AV1/VP9, which aren't downloaded
by default.)

### Metadata editing

Works on both audio (`.m4a`) and video (`.mp4`, `.m4v`) files.

```bash
# View current metadata
poetry run meta "~/Music/Artist - Title.m4a" --show

# Set fields directly (also: --album, --year, --genre, --comment, --description)
poetry run meta "~/Music/Artist - Title.m4a" --title "Boiler Room, London - 2024" --artist "Fred again.."

# Works on video files too
poetry run meta "~/Movies/Artist - Title.mp4" --show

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

This usually means YouTube is forcing SABR streaming for that video. Use `--client-type android` or `--client-type ios` to avoid it. Video downloads (`download-video`) hit this more often than audio because the desired video+audio combination may not exist for every client — the client fallback chain (web → android → ios) usually resolves it automatically.

### Slow downloads

Large files (500MB+) can take several minutes at fluctuating speeds. The download is working if you see progress output.

### Cookie import permission errors

YouTube blocks most unauthenticated requests now, so cookies are usually required. If `--cookies-from-browser safari` fails with `Operation not permitted`, try in this order:

1. **Use Chrome or Firefox instead** — Safari's cookies live in a sandboxed container that requires Full Disk Access:
   ```bash
   poetry run download --cookies-from-browser chrome "<url>"
   ```

2. **Grant Full Disk Access to Safari cookies** — System Settings → Privacy & Security → Full Disk Access → enable for your terminal (Terminal.app, iTerm, Warp, etc.) and restart it. Then `--cookies-from-browser safari` will work.

3. **Last resort: no cookies + android client** — works for some videos, but YouTube increasingly blocks this:
   ```bash
   poetry run download "<url>" --client-type android --force-ipv4
   ```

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
