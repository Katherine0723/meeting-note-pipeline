#!/usr/bin/env python3
"""
meeting_sweep.py — safe reconcile / cleanup for the meeting-note pipeline.

The transcribe step (transcribe_firstpass.sh / .py) already supports `--cleanup`
to delete audio right after transcription. This tool handles the *other* case:
audio that was transcribed earlier and is still sitting around (e.g. dozens of
`Recording*.m4a` next to their `.firstpass.txt` in `meetings/assets/`).

It scans a root for recordings and classifies each one so audio is only ever
deleted when it is provably safe:

  SAFE_TO_DELETE_AUDIO  transcript exists AND a meeting note references it  -> deletable
  NEEDS_NOTE            transcript exists but no note references it yet     -> keep audio
  NEEDS_TRANSCRIPTION   no transcript found anywhere                        -> keep audio
  LOOSE_TRANSCRIPT      a .firstpass.txt that is NOT under a meetings/assets/ folder

Defaults are read-only (dry run). Nothing is uploaded anywhere. Transcripts are
NEVER deleted. Audio is deleted ONLY with --delete-audio and ONLY for SAFE rows.

Search roots default to $MEETING_PIPELINE_ROOTS if set, else ~/Desktop if it
exists, else the current directory. Pass one or more roots to override.

Usage:
  python3 meeting_sweep.py [ROOT ...]             # report only (default: see above)
  python3 meeting_sweep.py --delete-audio         # delete SAFE audio after the report
  python3 meeting_sweep.py --delete-audio --yes   # skip the confirmation prompt
  python3 meeting_sweep.py --json                 # machine-readable report
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from pipeline_config import assets_subdir, effective_search_roots, try_load_config
from pipeline_paths import AUDIO_EXTENSIONS as AUDIO_EXTS
from pipeline_paths import ENV_VAR
# Directories we never descend into (build artifacts, vcs, app bundles, deps).
SKIP_DIRS = {
    ".git", "node_modules", "dist", "build", ".next", ".venv", "venv",
    "__pycache__", ".specify", ".obsidian", "Pods",
}
SKIP_SUFFIXES = (".asar", ".app")


def iter_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            d for d in dirnames
            if d not in SKIP_DIRS and not d.endswith(SKIP_SUFFIXES)
        ]
        for name in filenames:
            yield Path(dirpath) / name


def human(nbytes: int) -> str:
    f = float(nbytes)
    for unit in ("B", "KB", "MB", "GB"):
        if f < 1024 or unit == "GB":
            return f"{f:.0f}{unit}" if unit in ("B", "KB") else f"{f:.1f}{unit}"
        f /= 1024
    return f"{f:.1f}GB"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("roots", nargs="*",
                    help=f"root directories to scan (default: ${ENV_VAR} if set, "
                         "else ~/Desktop if it exists, else the current directory)")
    ap.add_argument("--delete-audio", action="store_true",
                    help="delete audio classified SAFE_TO_DELETE_AUDIO")
    ap.add_argument("--yes", action="store_true",
                    help="skip the confirmation prompt for --delete-audio")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    args = ap.parse_args()

    roots = effective_search_roots(args.roots)
    valid_roots = [r for r in roots if r.is_dir()]
    if not valid_roots:
        looked = ", ".join(str(r) for r in roots) or "(none)"
        print(f"No valid directory to scan (looked at: {looked})", file=sys.stderr)
        return 1

    # Per-project transcript/asset folder (config-driven; defaults to meetings/assets).
    assets_marker = assets_subdir(try_load_config())

    files = []
    for root in valid_roots:
        files.extend(iter_files(root))
    md_files = [f for f in files if f.suffix.lower() == ".md"]
    audio_files = [f for f in files if f.suffix.lower() in AUDIO_EXTS]
    transcripts = [f for f in files if f.name.endswith(".firstpass.txt")]

    # transcript stems present anywhere (stem = filename minus .firstpass.txt)
    transcript_stems = {t.name[: -len(".firstpass.txt")] for t in transcripts}

    # Build one big blob of note text so "is this recording referenced by a note?"
    # is a simple substring test against the recording stem.
    note_blob = []
    for m in md_files:
        try:
            note_blob.append(m.read_text(encoding="utf-8", errors="ignore"))
        except OSError:
            pass
    note_blob = "\n".join(note_blob)

    rows = []
    for a in sorted(audio_files):
        stem = a.stem  # e.g. "Recording 20260617130141"
        has_transcript = stem in transcript_stems
        referenced = stem in note_blob
        in_assets = assets_marker in a.as_posix() or "/assets/" in a.as_posix()
        if not has_transcript:
            status = "NEEDS_TRANSCRIPTION"
        elif not referenced:
            status = "NEEDS_NOTE"
        else:
            status = "SAFE_TO_DELETE_AUDIO"
        rows.append({
            "audio": a.as_posix(),
            "size": a.stat().st_size,
            "status": status,
            "has_transcript": has_transcript,
            "referenced_by_note": referenced,
            "in_assets": in_assets,
        })

    # loose transcripts not under an assets/ folder
    loose = [t.as_posix() for t in sorted(transcripts)
             if assets_marker not in t.as_posix() and "/assets/" not in t.as_posix()]

    if args.json:
        print(json.dumps({"roots": [r.as_posix() for r in valid_roots],
                          "audio": rows, "loose_transcripts": loose}, indent=2))
    else:
        print("Scan roots:\n" + "\n".join(f"  {r}" for r in valid_roots) + "\n")
        by_status = {}
        for r in rows:
            by_status.setdefault(r["status"], []).append(r)
        order = ["SAFE_TO_DELETE_AUDIO", "NEEDS_NOTE", "NEEDS_TRANSCRIPTION"]
        for st in order:
            group = by_status.get(st, [])
            if not group:
                continue
            tot = sum(r["size"] for r in group)
            print(f"== {st}  ({len(group)} files, {human(tot)}) ==")
            for r in group:
                print(f"  [{human(r['size']):>7}] {r['audio']}")
            print()
        if loose:
            print(f"== LOOSE_TRANSCRIPT (not under {assets_marker}/) ({len(loose)}) ==")
            for t in loose:
                print(f"  {t}")
            print()
        safe_tot = sum(r["size"] for r in by_status.get("SAFE_TO_DELETE_AUDIO", []))
        print(f"Reclaimable now (SAFE audio): {human(safe_tot)}")

    if not args.delete_audio:
        if not args.json:
            print("\n(read-only run — pass --delete-audio to remove SAFE audio)")
        return 0

    safe = [r for r in rows if r["status"] == "SAFE_TO_DELETE_AUDIO"]
    if not safe:
        print("\nNothing SAFE to delete.")
        return 0
    safe_tot = sum(r["size"] for r in safe)
    if not args.yes:
        ans = input(f"\nDelete {len(safe)} audio files ({human(safe_tot)})? [y/N] ").strip().lower()
        if ans not in ("y", "yes"):
            print("Aborted. No files deleted.")
            return 0
    deleted = 0
    for r in safe:
        try:
            os.remove(r["audio"])
            deleted += 1
            print(f"deleted: {r['audio']}")
        except OSError as e:
            print(f"FAILED:  {r['audio']}  ({e})", file=sys.stderr)
    print(f"\nDeleted {deleted}/{len(safe)} files, freed ~{human(safe_tot)}. "
          f"Transcripts kept as the permanent record.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
