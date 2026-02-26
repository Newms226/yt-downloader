#!/usr/bin/env python3
"""
Interactive metadata editor for M4A files.
"""

import sys
import argparse
from pathlib import Path
from mutagen.mp4 import MP4


METADATA_FIELDS = {
    "title": "©nam",
    "artist": "©ART",
    "album": "©alb",
    "year": "©day",
    "genre": "©gen",
}


def read_metadata(filepath: str) -> dict[str, str]:
    """Read metadata fields from an M4A file."""
    audio = MP4(filepath)
    metadata = {}
    for name, atom in METADATA_FIELDS.items():
        values = audio.tags.get(atom) if audio.tags else None
        metadata[name] = values[0] if values else ""
    return metadata


def write_metadata(filepath: str, metadata: dict[str, str]) -> None:
    """Write metadata fields to an M4A file."""
    audio = MP4(filepath)
    if audio.tags is None:
        audio.add_tags()
    for name, value in metadata.items():
        atom = METADATA_FIELDS[name]
        if value:
            audio.tags[atom] = [value]
        elif atom in audio.tags:
            del audio.tags[atom]
    audio.save()


def interactive_edit(filepath: str) -> None:
    """Show each metadata field for editing. Enter keeps current value."""
    print(f"\nEditing metadata for: {Path(filepath).name}")
    print("Press Enter to keep current value, or type a new value.\n")

    current = read_metadata(filepath)
    updated = {}
    changed = False

    for field, value in current.items():
        display = value if value else "(empty)"
        new_value = input(f"  {field}: [{display}] ")
        if new_value:
            updated[field] = new_value
            changed = True
        else:
            updated[field] = value

    if changed:
        write_metadata(filepath, updated)
        print("\nMetadata updated.")
    else:
        print("\nNo changes made.")


def main():
    """CLI entry point for standalone metadata editing."""
    parser = argparse.ArgumentParser(description="Edit metadata of M4A audio files")
    parser.add_argument("file", help="Path to an M4A file")
    args = parser.parse_args()

    filepath = Path(args.file).expanduser().resolve()
    if not filepath.exists():
        print(f"Error: File not found: {filepath}", file=sys.stderr)
        sys.exit(1)
    if filepath.suffix.lower() != ".m4a":
        print(f"Error: Not an M4A file: {filepath}", file=sys.stderr)
        sys.exit(1)

    interactive_edit(str(filepath))


if __name__ == "__main__":
    main()
