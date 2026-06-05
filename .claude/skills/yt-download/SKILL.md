---
name: yt-download
description: >
  Download YouTube audio or video and manage metadata for the yt-download project.
  Use when the user provides a YouTube URL to download, asks to download audio/music
  or video from YouTube, wants to set or fix metadata on downloaded M4A/MP4 files, or
  references "poetry run download", "poetry run download-video", or "poetry run meta".
  Also use when the user pastes a youtube.com or youtu.be link.
---

# YT-Download Skill

This skill handles BOTH audio (M4A → `~/Music`) and video (MP4 → `~/Movies`)
downloads, plus metadata cleanup for either. Pick the audio flow by default; use the
video flow when the user asks for video, the actual video (not just the audio), or an
MP4. The download/monitoring approach is identical for both — only the command,
output dir, and file extension differ.

All commands run from the project root.

## Downloading Audio

### Step 1: Start the download in background

```bash
poetry run download --cookies-from-browser safari "<url>" -y 2>&1
```

Use `--cookies-from-browser safari` — YouTube requires authentication cookies or all client types fail with "Sign in to confirm you're not a bot".

Use `-y` to skip the interactive metadata prompt (the skill handles metadata separately).

Use `run_in_background: true` on the Bash tool. Set initial timeout to 300000ms (5 min).

### Step 2: Monitor progress and manage timeout

Check on the background task with `TaskOutput` using `block: false` to peek at progress.

Parse the output with the bundled progress parser:

```bash
python3 .claude/skills/yt-download/scripts/parse_progress.py "<captured_output>"
```

Returns JSON with `status`, `percent`, `eta_seconds`, `speed_mbs`, `recommended_timeout_ms`.

**Timeout strategy:**
- ETA estimates are unreliable below 15% progress — the parser accounts for this
- `recommended_timeout_ms` includes a 2x safety margin plus 120s for ffmpeg post-processing
- Maximum Bash timeout is 600000ms (10 min). For larger files that exceed this, the background task will keep running — just poll with `TaskOutput` using `block: true, timeout: 600000`
- After download completes, ffmpeg conversion and thumbnail embedding add 30-120s

### Step 3: Identify the output file

The download output contains the final filepath. Look for patterns:
- `[MoveFiles] Moving file "..." to "~/Music/Artist - Title.m4a"`
- `[ffmpeg] Destination: ~/Music/Artist - Title.m4a`
- Output template: `~/Music/<uploader> - <title>.m4a`

If the filepath isn't clear from output, glob for the newest `.m4a` in `~/Music`:

```bash
ls -t ~/Music/*.m4a | head -1
```

## Downloading Video

Use this flow when the user wants the video (MP4), not just the audio.

### Step 1: Start the download in background

```bash
poetry run download-video --cookies-from-browser safari "<url>" -y 2>&1
```

`download-video` grabs the best **H.264 (AVC) ≤1080p video + AAC audio** and ffmpeg
merges them into a single MP4 with embedded thumbnail and metadata — H.264/AAC plays
everywhere (QuickTime, iOS, TVs). By default it saves to `~/Movies` as
`Artist - Title.mp4`. Resolution is NOT capped at 360p anymore (an earlier bug that
pinned a single client is fixed; video now uses yt-dlp's default multi-client to get
the full high-res ladder). Use `--max-height N` to cap lower.

The same hardening flags as audio apply: `--cookies-from-browser`, `--force-ipv4`,
`--user-agent`, `--client-type {web,android,ios,tv}`, `--max-attempts`, `-o/--output`,
`-y`.

Optional `--max-height N` caps resolution to keep file sizes down:

```bash
poetry run download-video --cookies-from-browser safari "<url>" -y --max-height 1080
```

Use `--cookies-from-browser safari` and `-y` for the same reasons as audio. Use
`run_in_background: true` on the Bash tool.

### Step 2: Monitor progress and manage timeout

Use the **same** background-task + progress-parser approach as audio — peek with
`TaskOutput` (`block: false`) and parse with
`python3 .claude/skills/yt-download/scripts/parse_progress.py "<captured_output>"`.

Video files are large (often 100s of MB to several GB), so the download AND the ffmpeg
merge take noticeably longer than audio. Bump your timeout expectations accordingly:

- Many videos exceed the 600000ms (10 min) Bash maximum. When `recommended_timeout_ms`
  is clamped at 600000 and the download isn't done, just keep the background task
  running and poll with `TaskOutput` using `block: true, timeout: 600000`, repeating
  until `parse_progress.py` reports `status: "finished"`.
- After the download completes, the ffmpeg merge of the separate video+audio streams
  plus thumbnail embedding can add meaningfully more time than audio's conversion step.

### Step 3: Identify the output file

Same filepath patterns as audio, but in `~/Movies` with an `.mp4` extension. Look for:
- `[MoveFiles] Moving file "..." to "~/Movies/Artist - Title.mp4"`
- `[Merger] Merging formats into "~/Movies/Artist - Title.mp4"`
- `[ffmpeg] Destination: ~/Movies/Artist - Title.mp4`
- Output template: `~/Movies/<uploader> - <title>.mp4`

If the filepath isn't clear from output, glob for the newest `.mp4` in `~/Movies`:

```bash
ls -t ~/Movies/*.mp4 | head -1
```

## Setting Metadata

The same cleanup rules and `poetry run meta` flow apply to BOTH audio (`.m4a`) and
video (`.mp4`) files — `meta` reads/writes the same atoms for either. For concert and
live-set VIDEOS the live-set title rules below (venue/event + year, never the artist in
the title) are especially relevant.

### Analyzing the filename

yt-dlp names files as `<uploader> - <video_title>.<ext>` (`.m4a` for audio, `.mp4` for
video). The uploader and title often need cleanup:

**Artist cleanup rules:**
- Remove "- Topic" suffix (e.g., "Pink Floyd - Topic" → "Pink Floyd") — these are YouTube auto-generated channels
- Remove "VEVO" suffix (e.g., "TaylorSwiftVEVO" → "Taylor Swift") — split camelCase first
- If uploader is a label/network (e.g., "Atlantic Records"), check if a real artist name is in the video title instead

**Title cleanup rules:**
- Remove tags in parentheses/brackets that are video-specific, not song-specific:
  `(Official Video)`, `(Official Music Video)`, `(Official Audio)`, `(Lyric Video)`,
  `(Lyrics)`, `(Visualizer)`, `(Audio)`, `[Official Video]`, `[MV]`, etc.
- Keep meaningful parentheticals: `(feat. ...)`, `(Remix)`, `(Live)`, `(Acoustic)`,
  `(Remastered)`, `(Deluxe)`, `(Bonus Track)`
- Remove leading/trailing whitespace and dangling ` -` or `- ` from cleanup
- If title contains " - " with an artist-like name before it (e.g., "Artist - Song Title"),
  that first part is likely the real artist — use it for the artist field

**Live set / DJ set title rules:**
- For live performances, DJ sets, festival recordings, and concert videos, the title should be
  the **venue/event/location and year** — NEVER put the artist name in the title.
- Format: `<Venue/Event>, <City/Location> - <Year>` (e.g., "Adidas Arena, Paris - 2025")
- Examples of good titles:
  - `Adidas Arena, Paris - 2025` (venue concert)
  - `Mayan Warrior - Burning Man 2026` (stage at festival)
  - `Bonnaroo 2025` (festival)
  - `Boiler Room, London - 2024` (event series + city)
- Strip channel/network names from titles (e.g., remove "ARTE Concert", "Boiler Room" if it's
  redundant with the event name)
- Look up the year of the performance on the web if not obvious from the video title — use the
  actual performance year, not the upload year

**Album inference:**
- Default album to empty — don't guess unless obvious from the title
- If the video title contains album info in brackets like `[Album Name]`, extract it

### Applying metadata

After analyzing, set metadata with non-interactive flags:

```bash
poetry run meta "<filepath>" --title "Clean Title" --artist "Clean Artist"
```

This works the same for audio (`.m4a`) and video (`.mp4`/`.m4v`) files.

Add `--album`, `--year`, `--genre` if values were inferred or are known. Two more
fields are available:
- `--comment` — source URL or venue notes
- `--description` — set notes / tracklist

Verify with:

```bash
poetry run meta "<filepath>" --show
```

### Present results to user

After setting metadata, show the user:
1. The final file path
2. The metadata that was set (and what was cleaned up from the original)
3. Ask if any fields should be adjusted

## Error Handling

**"Sign in to confirm you're not a bot"**: The `--cookies-from-browser safari` flag in Step 1 handles this. If it still fails, the user may need to visit YouTube in Safari and sign in first.

**403 / SABR errors**: The download CLI has a built-in client fallback chain (web → android → ios). If all clients fail, suggest:
```bash
poetry run download --cookies-from-browser safari "<url>" -y --client-type android --force-ipv4
```

**"Requested format is not available"**: More common with video, since the desired
video+audio combination may not exist for every client. The same client fallback chain
(web → android → ios) usually resolves it automatically. If it persists, the reliable
manual combo is `--client-type android --force-ipv4`:
```bash
poetry run download-video --cookies-from-browser safari "<url>" -y --client-type android --force-ipv4
```

**yt-dlp out of date**: If errors mention unknown formats or extraction failures:
```bash
poetry add yt-dlp@latest
```

**ffmpeg missing**: If post-processing fails with ffmpeg errors:
```bash
brew install ffmpeg
```
