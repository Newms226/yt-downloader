# Changelog

## 2026-06-04
- Fixed video downloads being capped at 360p — video now leads with yt-dlp's default multi-client to expose the full 720p–4K format ladder (per-profile `default_client_chain`)
- Video defaults to best H.264/AVC + AAC (≤1080p) for universal playback; use `--max-height` to cap lower
- Added `download-video` command — downloads high-quality MP4 (best video + best audio merged via ffmpeg), with `--max-height` to cap resolution and a `~/Movies` default output directory; shares all the same hardening flags as `download`
- Refactored download internals into a shared `core.py` engine with a `MediaProfile` abstraction, so audio and video are two profiles of one download/retry engine (`main.py` keeps a backward-compatible `download_audio()` shim)
- `meta` now supports `.mp4`/`.m4v` files in addition to `.m4a`, and adds `comment` and `description` metadata fields (`--comment`, `--description`)
- Added a pytest test suite (pytest as a dev dependency)

## 2026-05-06
- README: expanded Installation section with fresh-Mac quickstart (brew install python@3.13/ffmpeg/pipx, pipx install poetry, `poetry env use python3.13`)
- README: rewrote "Cookie import permission errors" troubleshooting — recommend Chrome/Firefox cookies first (Safari cookies are sandboxed and need Full Disk Access), keep `--client-type android` as last resort
- .gitignore: ignore `.claude/scheduled_tasks.lock` runtime file

## 2026-04-01
- Updated yt-dlp from 2026.2.21 → 2026.3.17 to fix JS challenge solver (deno) failures
- Prepared repo for public GitHub release
- Added MIT LICENSE
- Added CONTRIBUTING.md
- Rewrote README for public audience (Claude-driven live music set downloader)
- Cleaned personal paths from CLAUDE.md and Claude Code skill
- Added .DS_Store to .gitignore
- Bumped version to 1.0.0

## 2026-02-26
- Updated yt-download skill to use `--cookies-from-browser safari` by default (YouTube now requires auth cookies)
- Added live set / DJ set title rules to skill: title should be venue/event + year, never the artist name
- Added bot detection error handling to skill

## 2026-02-25
- Added non-interactive metadata editing via CLI flags (`--title`, `--artist`, `--album`, `--year`, `--genre`)
- Added `--show` flag to print current metadata without entering interactive mode
- Added interactive metadata editor (`meta` CLI) for M4A files — edit title, artist, album, year, and genre
- Added post-download metadata editing prompt in `download` CLI (default: yes)
- Added `-y` / `--no-confirm` flag to skip the metadata prompt
- Added `mutagen` dependency for reading/writing M4A tags
- `download_audio()` now uses `extract_info()` instead of `download()` to capture the output filepath

## 2026-01-04
- Added client fallback chain for YouTube 403/SABR errors (web → android → ios)
- Added automatic retry with escalating hardening (user-agent spoofing, forced IPv4)
- Added `--client-type` flag to force a specific YouTube client
- Added `--force-ipv4`, `--user-agent`, `--cookies-from-browser`, `--max-attempts` flags
- Expanded README with troubleshooting guide

## 2025-07-22
- Initial working CLI: `poetry run download <url>`
- Downloads best audio from YouTube, converts to M4A via ffmpeg
- Embeds metadata and thumbnail via post-processing pipeline
- Output saved as `Artist - Title.m4a` in `~/Music`
- Poetry project setup with `yt-dlp` and `ffmpeg-python` dependencies
