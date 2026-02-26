# YT-Downloader

YouTube audio downloader CLI that saves high-quality M4A files with embedded metadata.

## Commands

```bash
poetry install              # Install Python dependencies
brew install ffmpeg         # Required system dependency for audio conversion
poetry run download <url>   # Download audio from YouTube URL
```

## Architecture

Single-module CLI tool in `yt_downloader/`:
- `main.py` — All logic: arg parsing, yt-dlp options builder, download with retry
- Entry point: `yt_downloader.main:main` (registered as `download` in pyproject.toml)

## Key Patterns

- **Client fallback chain**: On 403/SABR errors, automatically retries with different YouTube client types (web → android → ios). Android client is most reliable.
- **Post-processing pipeline**: Downloads best audio → extracts to M4A via ffmpeg → embeds metadata + thumbnail
- **Output**: Files saved as `Artist - Title.m4a` in `~/Music` by default

## Dependencies

- `yt-dlp` — YouTube downloading engine
- `ffmpeg-python` — Python bindings (ffmpeg CLI must also be installed via brew)
- Python 3.13+

## Gotchas

- ffmpeg must be installed separately via `brew install ffmpeg` — not handled by `poetry install`
- YouTube frequently changes client restrictions; if downloads break, update yt-dlp first: `poetry add yt-dlp@latest`
- `--client-type android --force-ipv4` is the most reliable combo for 403 errors
