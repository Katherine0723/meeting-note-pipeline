#!/usr/bin/env python3
"""Load the meeting-pipeline vault configuration.

The config externalizes everything vault-specific — folder layout, the
signal->project routing map, and identity/transcription rules — so the pipeline
works against any vault by editing a config file instead of the reference docs.

Config discovery (first that exists wins):
  1. $MEETING_PIPELINE_CONFIG (explicit path)
  2. ./vault.yaml or ./vault.json in the current directory
  3. <repo>/vault.yaml or <repo>/vault.json
  4. <repo>/config/vault.example.yaml  (the shipped generic example)

Formats: YAML (needs PyYAML — bundled in the project venv) or JSON (stdlib, no
deps). Pick by file extension. Everything here degrades gracefully: if no config
is found or PyYAML is missing for a .yaml file, the loader returns None and the
scripts fall back to environment/Desktop defaults instead of crashing.

CLI:
  python3 scripts/pipeline_config.py --validate   # check the active config
  python3 scripts/pipeline_config.py --print       # dump resolved layout + roots
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Optional

import pipeline_paths

ENV_CONFIG = "MEETING_PIPELINE_CONFIG"
_REPO_ROOT = Path(__file__).resolve().parent.parent
_EXAMPLE = _REPO_ROOT / "config" / "vault.example.yaml"

REQUIRED_KEYS = ("layout",)
# Vault-relative roots -> resolved to absolute paths under vault_root.
LAYOUT_ROOT_KEYS = (
    "projects_root",
    "areas_root",
    "resources_root",
    "inbox_root",
    "daily_dir",
)
# Per-project relative fragments (e.g. "meetings/assets") -> kept as-is; the real
# path is <project_root>/<folder>/<subdir>, built by the caller per meeting.
LAYOUT_SUBDIR_KEYS = ("meetings_subdir", "assets_subdir")


class ConfigError(Exception):
    """Raised only by the CLI / explicit loads; script paths swallow errors."""


def candidate_paths() -> List[Path]:
    paths: List[Path] = []
    env = os.environ.get(ENV_CONFIG, "").strip()
    if env:
        paths.append(Path(env).expanduser())
    for base in (Path.cwd(), _REPO_ROOT):
        paths.append(base / "vault.yaml")
        paths.append(base / "vault.json")
    paths.append(_EXAMPLE)
    return paths


def find_config_path() -> Optional[Path]:
    for path in candidate_paths():
        if path.is_file():
            return path
    return None


def _parse(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    # .yaml / .yml
    try:
        import yaml  # type: ignore
    except ImportError as exc:  # pragma: no cover - env-dependent
        raise ConfigError(
            f"{path} is YAML but PyYAML is not installed. Install it "
            "(pip install pyyaml, or use the project venv) or provide a .json config."
        ) from exc
    data = yaml.safe_load(text)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: top-level config must be a mapping, got {type(data).__name__}.")
    return data


def load_config(path: Optional[Path] = None, *, strict: bool = False) -> Optional[dict]:
    """Return the parsed config dict, or None when unavailable.

    strict=True (CLI) raises ConfigError on problems; strict=False (scripts)
    returns None so callers fall back to defaults.
    """
    path = path or find_config_path()
    if path is None:
        if strict:
            raise ConfigError("No config found. Set $%s or create ./vault.yaml." % ENV_CONFIG)
        return None
    try:
        cfg = _parse(path)
    except (ConfigError, json.JSONDecodeError, OSError) as exc:
        if strict:
            raise ConfigError(str(exc)) from exc
        return None
    cfg["_path"] = str(path)
    return cfg


def try_load_config() -> Optional[dict]:
    """Never-raising config load for use inside the pipeline scripts."""
    return load_config(strict=False)


def _abs(vault_root: Path, value: str) -> Path:
    p = Path(value).expanduser()
    return p if p.is_absolute() else (vault_root / p)


def resolve_layout(cfg: dict) -> dict:
    """Resolve layout roots to absolute paths; keep per-project subdirs relative."""
    vault_root = Path(cfg.get("vault_root", "~/Desktop")).expanduser()
    layout = cfg.get("layout", {}) or {}
    resolved = {"vault_root": vault_root}
    for key in LAYOUT_ROOT_KEYS:
        if layout.get(key):
            resolved[key] = _abs(vault_root, str(layout[key]))
    for key in LAYOUT_SUBDIR_KEYS:
        if layout.get(key):
            resolved[key] = str(layout[key])
    return resolved


def config_search_roots(cfg: dict) -> List[Path]:
    """Search roots declared by the config (search_roots, else vault_root)."""
    roots = cfg.get("search_roots")
    if roots:
        return [Path(r).expanduser() for r in roots]
    vault_root = cfg.get("vault_root")
    if vault_root:
        return [Path(vault_root).expanduser()]
    return []


def assets_subdir(cfg: Optional[dict]) -> str:
    """The per-project transcript/asset folder used to classify loose files."""
    if cfg:
        layout = cfg.get("layout", {}) or {}
        val = layout.get("assets_subdir")
        if val:
            return str(val)
    return "meetings/assets"


def effective_search_roots(cli_roots=None) -> List[Path]:
    """Full search-root precedence: CLI -> env -> config -> Desktop/cwd fallback.

    Always safe to call: config problems degrade to the portable default.
    """
    if cli_roots:
        return pipeline_paths.dedupe_roots([Path(r).expanduser() for r in cli_roots])
    if os.environ.get(pipeline_paths.ENV_VAR, "").strip():
        return pipeline_paths.resolve_roots()  # env var path
    cfg = try_load_config()
    if cfg:
        roots = config_search_roots(cfg)
        if roots:
            return pipeline_paths.dedupe_roots(roots)
    return pipeline_paths.resolve_roots()  # ~/Desktop or cwd


def validate(cfg: dict) -> List[str]:
    """Return a list of human-readable problems (empty == valid)."""
    problems: List[str] = []
    for key in REQUIRED_KEYS:
        if key not in cfg:
            problems.append(f"missing required key: {key!r}")
    layout = cfg.get("layout", {}) or {}
    for key in ("projects_root", "daily_dir", "assets_subdir"):
        if key not in layout or not layout[key]:
            problems.append(f"layout.{key} is required")
    for i, rule in enumerate(cfg.get("routing", []) or []):
        if not isinstance(rule, dict):
            problems.append(f"routing[{i}] must be a mapping")
            continue
        if not rule.get("folder"):
            problems.append(f"routing[{i}] missing 'folder'")
        if not rule.get("signals"):
            problems.append(f"routing[{i}] ({rule.get('folder', '?')}) has no 'signals'")
        if rule.get("root") not in (None, "projects", "areas"):
            problems.append(f"routing[{i}] root must be 'projects' or 'areas'")
    return problems


def _main() -> int:
    ap = argparse.ArgumentParser(description="Load / validate the vault config.")
    ap.add_argument("--print", action="store_true", help="print resolved layout and search roots")
    ap.add_argument("--validate", action="store_true", help="validate the active config")
    ap.add_argument("--config", help="explicit config path (overrides discovery)")
    args = ap.parse_args()

    path = Path(args.config).expanduser() if args.config else None
    try:
        cfg = load_config(path, strict=True)
    except ConfigError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 1

    print(f"Using config: {cfg.get('_path')}")

    if args.validate or not args.print:
        problems = validate(cfg)
        if problems:
            print("INVALID:")
            for p in problems:
                print(f"  - {p}")
            return 1
        print("Config is valid.")

    if args.print:
        layout = resolve_layout(cfg)
        print("\nResolved layout:")
        for key, value in layout.items():
            print(f"  {key}: {value}")
        print("\nEffective search roots:")
        for root in effective_search_roots():
            print(f"  {root}")
        rules = cfg.get("routing", []) or []
        print(f"\nRouting rules: {len(rules)}")
        for rule in rules:
            print(f"  {rule.get('root', 'projects')}/{rule.get('folder')}: {', '.join(rule.get('signals', []))}")

    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
