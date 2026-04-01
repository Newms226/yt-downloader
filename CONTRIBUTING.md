# Contributing

Thanks for your interest in contributing!

## Setup

```bash
git clone https://github.com/Newms226/yt-download.git
cd yt-download
poetry install
brew install ffmpeg
```

## Making Changes

1. Fork and create a branch
2. Make your changes
3. Test with a real YouTube URL: `poetry run download --cookies-from-browser safari "<url>" -y`
4. Open a PR

## Reporting Issues

If downloads break, first try updating yt-dlp:

```bash
poetry add yt-dlp@latest
```

If it's still broken, open an issue with the error output and the yt-dlp version (`poetry show yt-dlp`).
