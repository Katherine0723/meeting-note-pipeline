#!/usr/bin/env python3
"""Shared, portable search-root resolution for the meeting pipeline scripts.

No user, machine, or OS is hardcoded. Search roots are resolved with this
precedence:

  1. Explicit roots passed on the command line (positional args).
  2. The ``MEETING_PIPELINE_ROOTS`` environment variable — one or more paths
     joined by the OS path separator (``:`` on macOS/Linux, ``;`` on Windows).
  3. A sensible fallback: ``~/Desktop`` if it exists, otherwise the current
     working directory.

Overlapping / nested roots are de-duplicated so that a file living under two
roots (e.g. ``~/Desktop`` and ``~/Desktop/projects``) is never listed twice.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, List, Optional

# Environment variable used to configure default search roots without editing code.
ENV_VAR = "MEETING_PIPELINE_ROOTS"

# Audio containers treated as meeting recordings by every script in this pipeline.
# Kept here (not per-script) so the finder and the sweeper always agree on what
# counts as a recording.
AUDIO_EXTENSIONS = frozenset(
    {".m4a", ".webm", ".wav", ".mp3", ".mov", ".mp4", ".aac", ".flac", ".ogg"}
)


def _is_within(child: Path, parent: Path) -> bool:
    """True if ``child`` is ``parent`` or nested under it (3.8-safe)."""
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def _resolve(path: Path) -> Path:
    try:
        return path.expanduser().resolve()
    except OSError:
        return path.expanduser()


def dedupe_roots(roots: Iterable[Path]) -> List[Path]:
    """Resolve, drop duplicates, and remove any root nested inside another."""
    resolved: List[Path] = []
    for root in roots:
        rp = _resolve(Path(root))
        if rp not in resolved:
            resolved.append(rp)
    minimal: List[Path] = []
    for root in resolved:
        if not any(other != root and _is_within(root, other) for other in resolved):
            minimal.append(root)
    return minimal


def default_roots() -> List[Path]:
    """Roots to search when none are given on the command line."""
    env = os.environ.get(ENV_VAR, "").strip()
    if env:
        parts = [p.strip() for p in env.split(os.pathsep) if p.strip()]
        if parts:
            return [Path(p).expanduser() for p in parts]

    desktop = Path.home() / "Desktop"
    if desktop.is_dir():
        return [desktop]
    return [Path.cwd()]


def resolve_roots(cli_roots: Optional[Iterable[str]] = None) -> List[Path]:
    """Resolve the effective search roots from CLI args, env var, or fallback."""
    if cli_roots:
        roots = [Path(r).expanduser() for r in cli_roots]
    else:
        roots = default_roots()
    return dedupe_roots(roots)
