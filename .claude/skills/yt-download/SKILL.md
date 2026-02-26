---
name: yt-download
description: >
  Download YouTube audio and manage metadata for the yt-download project.
  Use when the user provides a YouTube URL to download, asks to download audio/music
  from YouTube, wants to set or fix metadata on downloaded M4A files, or references
  "poetry run download" or "poetry run meta". Also use when the user pastes a
  youtube.com or youtu.be link.
---

# YT-Download Skill

All commands run from the project root: `/Users/michaelnewman/dev/yt-download`

## Downloading Audio

### Step 1: Start the download in background

```bash
cd /Users/michaelnewman/dev/yt-download && poetry run download --cookies-from-browser safari "<url>" -y 2>&1
```

Use `--cookies-from-browser safari` — YouTube requires authentication cookies or all client types fail with "Sign in to confirm you're not a bot".

Use `-y` to skip the interactive metadata prompt (the skill handles metadata separately).

Use `run_in_background: true` on the Bash tool. Set initial timeout to 300000ms (5 min).

### Step 2: Monitor progress and manage timeout

Check on the background task with `TaskOutput` using `block: false` to peek at progress.

Parse the output with the bundled progress parser:

```bash
python3 /Users/michaelnewman/dev/yt-download/.claude/skills/yt-download/scripts/parse_progress.py "<captured_output>"
```

Returns JSON with `status`, `percent`, `eta_seconds`, `speed_mbs`, `recommended_timeout_ms`.

**Timeout strategy:**
- ETA estimates are unreliable below 15% progress — the parser accounts for this
- `recommended_timeout_ms` includes a 2x safety margin plus 120s for ffmpeg post-processing
- Maximum Bash timeout is 600000ms (10 min). For larger files that exceed this, the background task will keep running — just poll with `TaskOutput` using `block: true, timeout: 600000`
- After download completes, ffmpeg conversion and thumbnail embedding add 30-120s

### Step 3: Identify the output file

The download output contains the final filepath. Look for patterns:
- `[MoveFiles] Moving file "..." to "/Users/.../Artist - Title.m4a"`
- `[ffmpeg] Destination: /Users/.../Artist - Title.m4a`
- Output template: `~/Music/<uploader> - <title>.m4a`

If the filepath isn't clear from output, glob for the newest `.m4a` in `~/Music`:

```bash
ls -t ~/Music/*.m4a | head -1
```

## Setting Metadata

### Analyzing the filename

yt-dlp names files as `<uploader> - <video_title>.m4a`. The uploader and title often need cleanup:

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
cd /Users/michaelnewman/dev/yt-download && poetry run meta "<filepath>" --title "Clean Title" --artist "Clean Artist"
```

Add `--album`, `--year`, `--genre` if values were inferred or are known.

Verify with:

```bash
cd /Users/michaelnewman/dev/yt-download && poetry run meta "<filepath>" --show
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
cd /Users/michaelnewman/dev/yt-download && poetry run download --cookies-from-browser safari "<url>" -y --client-type android --force-ipv4
```

**yt-dlp out of date**: If errors mention unknown formats or extraction failures:
```bash
cd /Users/michaelnewman/dev/yt-download && poetry add yt-dlp@latest
```

**ffmpeg missing**: If post-processing fails with ffmpeg errors:
```bash
brew install ffmpeg
```
