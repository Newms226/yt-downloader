# YT-Downloader

Claude-driven YouTube audio downloader for live music sets. Downloads high-quality M4A files with embedded metadata.

## Commands

```bash
poetry install              # Install Python dependencies
brew install ffmpeg         # Required system dependency for audio conversion
poetry run download <url>   # Download audio from YouTube URL
poetry run meta <file.m4a>  # Edit metadata interactively
poetry run meta <file.m4a> --show  # Print current metadata
poetry run meta <file.m4a> --title "X" --artist "Y"  # Set fields directly
```

## Architecture

CLI tool in `yt_downloader/`:
- `main.py` — Download logic: arg parsing, yt-dlp options builder, download with retry, post-download metadata prompt
- `meta.py` — Metadata editor: read/write M4A tags via mutagen, interactive field editing, non-interactive CLI flags, standalone CLI
- Entry points registered in `pyproject.toml`: `download` → `main:main`, `meta` → `meta:main`

## Key Patterns

- **Client fallback chain**: On 403/SABR errors, automatically retries with different YouTube client types (web → android → ios). Android client is most reliable.
- **Post-processing pipeline**: Downloads best audio → extracts to M4A via ffmpeg → embeds metadata + thumbnail
- **Output**: Files saved as `Artist - Title.m4a` in `~/Music` by default

## Dependencies

- `yt-dlp` — YouTube downloading engine
- `ffmpeg-python` — Python bindings (ffmpeg CLI must also be installed via brew)
- `mutagen` — M4A metadata reading/writing
- Python 3.13+

## Gotchas

- ffmpeg must be installed separately via `brew install ffmpeg` — not handled by `poetry install`
- YouTube frequently changes client restrictions; if downloads break, update yt-dlp first: `poetry add yt-dlp@latest`
- `--client-type android --force-ipv4` is the most reliable combo for 403 errors

## Keeping docs up to date

- **Always update `CHANGELOG.md`** when creating a commit. Add a new date heading if one doesn't exist for today, and list what changed as simple bullet points.
- **Always update this `CLAUDE.md`** when the project structure, commands, architecture, key patterns, dependencies, or gotchas change. Keep it accurate so future sessions have correct context.
