# YT-Downloader

Claude-driven YouTube audio and video downloader for live music sets. Downloads high-quality M4A audio or MP4 video files with embedded metadata.

## Commands

```bash
poetry install              # Install Python dependencies
brew install ffmpeg         # Required system dependency for audio conversion
poetry run download <url>   # Download audio (M4A) from YouTube URL → ~/Music
poetry run download-video <url>  # Download video (MP4) from YouTube URL → ~/Movies
poetry run download-video <url> --max-height 1080  # Cap video resolution
poetry run meta <file>      # Edit metadata interactively (.m4a, .mp4, .m4v)
poetry run meta <file> --show  # Print current metadata
poetry run meta <file> --title "X" --artist "Y" --comment "Z"  # Set fields directly
```

## Architecture

CLI tool in `yt_downloader/`:
- `core.py` — Shared, format-agnostic download engine. Holds the `MediaProfile` dataclass (including the per-profile `default_client_chain`), `build_ydl_opts`, `run_download` (the client-fallback retry loop), `audio_profile()`, `video_profile(max_height)`, `add_common_download_args`, and `post_download_prompt`. Both download commands delegate here.
- `main.py` — Audio CLI: arg parsing + delegates to `core.run_download(audio_profile())`. Keeps a backward-compatible `download_audio()` shim.
- `video.py` — Video CLI: arg parsing + `--max-height`, delegates to `core.run_download(video_profile(...))`.
- `meta.py` — Metadata editor: read/write tags via mutagen for `.m4a`/`.mp4`/`.m4v`, interactive field editing, per-field CLI flags, standalone CLI
- Entry points registered in `pyproject.toml`: `download` → `main:main`, `download-video` → `video:main`, `meta` → `meta:main`

## Key Patterns

- **MediaProfile abstraction**: Audio and video are two `MediaProfile`s (format selector, postprocessors, merge format, default output dir) fed to one shared engine in `core.py`. The retry/hardening logic is identical for both.
- **Per-profile client fallback chain**: On 403/SABR/"format not available" errors, `run_download` retries down each profile's `default_client_chain`. Audio uses `web → android → ios` (format 140 is on every client). Video leads with `None → android → ios`, where `None` = no `player_client` override = yt-dlp's default multi-client. This is deliberate: pinning web/android/ios only exposes the legacy 360p muxed format (18) for many videos; the default multi-client is the ONLY one that exposes the full 720p–4K DASH ladder. Android/ios remain as 403 fallbacks (they cap at 360p but beat outright failure).
- **Video codec policy**: `video_profile()` prefers H.264/AVC video + AAC (m4a) audio (`bestvideo[vcodec^=avc1]+bestaudio[ext=m4a]/...`) for universal playback (QuickTime/iOS/TVs). On YouTube, H.264 tops out at 1080p, so this naturally caps at 1080p; 1440p/4K exist only as AV1/VP9 and are intentionally NOT downloaded by default. `--max-height N` still soft-caps lower.
- **Post-processing pipeline**: Audio downloads best audio → extracts to M4A via ffmpeg → embeds metadata + thumbnail. Video downloads best H.264 video + best m4a audio and ffmpeg merges them into a single MP4 → embeds metadata + thumbnail.
- **Output**: Audio saved as `Artist - Title.m4a` in `~/Music`; video saved as `Artist - Title.mp4` in `~/Movies` by default.

## Dependencies

- `yt-dlp` — YouTube downloading engine
- `ffmpeg-python` — Python bindings (ffmpeg CLI must also be installed via brew)
- `mutagen` — M4A/MP4 metadata reading/writing
- `pytest` (dev) — test suite
- Python 3.13+

## Gotchas

- ffmpeg must be installed separately via `brew install ffmpeg` — not handled by `poetry install`
- YouTube frequently changes client restrictions; if downloads break, update yt-dlp first: `poetry add yt-dlp@latest`
- `--client-type android --force-ipv4` is the most reliable combo for 403 errors
- Video files are large (often 100s of MB to several GB) and ffmpeg merges the separate video+audio streams, so downloads take longer than audio
- Video is more prone to "Requested format is not available" — the client fallback chain handles this automatically
- Video must lead with the default multi-client (`None`) to get the high-res ladder — pinning `--client-type web/android/ios` caps the result at 360p for many videos. Default video output is H.264/AVC + AAC capping at 1080p; 1440p/4K would require AV1/VP9 and are not downloaded by default

## Git workflow

- **Committing directly to `main` is expected and fine** for this repo — it's a solo personal project. No feature-branch/PR workflow is required; commit and push straight to `main` unless explicitly asked otherwise.

## Keeping docs up to date

When you change the project, update the relevant docs **in the same commit**. Which files to touch, and when:

| File | Update when… |
|------|--------------|
| `CHANGELOG.md` | **Always, every commit.** Add a `## YYYY-MM-DD` heading for today if absent, then bullet what changed. |
| `CLAUDE.md` (this file) | Project structure, commands, architecture, key patterns, dependencies, or gotchas change. Keep it accurate for future sessions. |
| `README.md` | User-facing behavior changes: new/changed commands, flags, defaults, install steps, or troubleshooting. |
| `.claude/skills/yt-download/SKILL.md` | The download/metadata **workflow** changes: new commands, flags, output locations, progress-monitoring/timeout guidance, or error-handling steps. The skill drives how Claude runs downloads, so keep its commands and flags in sync with the CLI. |

Rule of thumb: a new flag or command touches **all four**; an internal refactor with no behavior change touches **CHANGELOG + CLAUDE.md**; a workflow/UX change also touches **README + SKILL.md**.
