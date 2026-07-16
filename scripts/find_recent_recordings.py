#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable, List

from pipeline_config import effective_search_roots
from pipeline_paths import AUDIO_EXTENSIONS, ENV_VAR


SKIP_DIR_NAMES = {
    ".git",
    "node_modules",
    ".trash",
    ".obsidian",
    ".Trash",
    "__pycache__",
}


@dataclass
class Recording:
    audio_path: str
    modified_at: str
    firstpass_path: str | None
    transcript_path: str | None


def iter_audio_files(roots: Iterable[Path]) -> Iterable[Path]:
    seen: set[Path] = set()
    for root in roots:
        if not root.exists():
            continue

        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [
                name for name in dirnames if name not in SKIP_DIR_NAMES
            ]
            base = Path(dirpath)

            for filename in filenames:
                path = base / filename
                if path.suffix.lower() not in AUDIO_EXTENSIONS:
                    continue
                key = path.resolve()
                if key in seen:
                    continue
                seen.add(key)
                yield path


def transcript_candidates(audio_path: Path) -> tuple[Path, Path]:
    stem = audio_path.with_suffix("")
    return Path(f"{stem}.firstpass.txt"), Path(f"{stem}.txt")


def build_record(path: Path) -> Recording:
    firstpass_path, transcript_path = transcript_candidates(path)
    stat = path.stat()
    modified_at = datetime.fromtimestamp(stat.st_mtime).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    return Recording(
        audio_path=str(path),
        modified_at=modified_at,
        firstpass_path=str(firstpass_path) if firstpass_path.exists() else None,
        transcript_path=str(transcript_path) if transcript_path.exists() else None,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Find recent meeting recordings and nearby transcripts."
    )
    parser.add_argument(
        "roots",
        nargs="*",
        help=(
            "Optional search roots. Defaults to ${%s} if set, else the config's "
            "search_roots, else ~/Desktop if it exists, else the current directory." % ENV_VAR
        ),
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum number of results to print.",
    )
    parser.add_argument(
        "--today",
        action="store_true",
        help="Only include files modified today.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print JSON instead of text.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    roots = effective_search_roots(args.roots)
    records: List[Recording] = [build_record(path) for path in iter_audio_files(roots)]
    records.sort(key=lambda item: item.modified_at, reverse=True)

    if args.today:
        today = datetime.now().strftime("%Y-%m-%d")
        records = [record for record in records if record.modified_at.startswith(today)]

    records = records[: max(args.limit, 0)]

    if args.json:
        print(json.dumps([asdict(record) for record in records], indent=2))
        return 0

    if not records:
        print("No recordings found.")
        return 0

    for index, record in enumerate(records, start=1):
        print(f"{index}. {record.audio_path}")
        print(f"   modified:   {record.modified_at}")
        print(
            f"   first-pass: {record.firstpass_path if record.firstpass_path else '-'}"
        )
        print(
            f"   transcript: {record.transcript_path if record.transcript_path else '-'}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
