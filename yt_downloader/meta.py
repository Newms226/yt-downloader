#!/usr/bin/env python3
"""
Interactive metadata editor for M4A/MP4 files (audio and video).
"""

import sys
import argparse
from pathlib import Path
from mutagen.mp4 import MP4


SUPPORTED_EXTENSIONS = {".m4a", ".mp4", ".m4v"}

METADATA_FIELDS = {
    "title":       "©nam",
    "artist":      "©ART",
    "album":       "©alb",
    "year":        "©day",
    "genre":       "©gen",
    "comment":     "©cmt",   # source URL / venue notes
    "description": "desc",   # set notes / tracklist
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


def print_metadata(filepath: str) -> None:
    """Print current metadata fields to stdout."""
    metadata = read_metadata(filepath)
    print(f"\nMetadata for: {Path(filepath).name}\n")
    for field, value in metadata.items():
        print(f"  {field}: {value if value else '(empty)'}")
    print()


def batch_edit(filepath: str, updates: dict[str, str]) -> None:
    """Merge provided fields into existing metadata and save."""
    current = read_metadata(filepath)
    current.update(updates)
    write_metadata(filepath, current)

    print(f"\nUpdated metadata for: {Path(filepath).name}\n")
    for field, value in updates.items():
        print(f"  {field}: {value}")
    print()


def main():
    """CLI entry point for standalone metadata editing."""
    parser = argparse.ArgumentParser(
        description="Edit metadata of M4A/MP4 files (audio and video)"
    )
    parser.add_argument("file", help="Path to an M4A/MP4 file")
    parser.add_argument("--show", action="store_true", help="Print current metadata and exit")
    for field in METADATA_FIELDS:
        parser.add_argument(f"--{field}", help=f"Set {field}")
    args = parser.parse_args()

    filepath = Path(args.file).expanduser().resolve()
    if not filepath.exists():
        print(f"Error: File not found: {filepath}", file=sys.stderr)
        sys.exit(1)
    if filepath.suffix.lower() not in SUPPORTED_EXTENSIONS:
        print(f"Error: Unsupported file type: {filepath.suffix} (supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))})", file=sys.stderr)
        sys.exit(1)

    filepath_str = str(filepath)

    if args.show:
        print_metadata(filepath_str)
        return

    updates = {}
    for field in METADATA_FIELDS:
        value = getattr(args, field, None)
        if value is not None:
            updates[field] = value

    if updates:
        batch_edit(filepath_str, updates)
        return

    interactive_edit(filepath_str)


if __name__ == "__main__":
    main()
