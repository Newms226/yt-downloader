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

# Custom output directory
poetry run download <youtube_url> -o /path/to/output
```

That's it! Your music will be saved with full metadata and album art embedded, ready for any music player.
