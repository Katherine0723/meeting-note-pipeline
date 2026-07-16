# Vault configuration

Everything vault-specific — your folder layout, the signal→project routing map,
and identity/transcription rules — lives in one config file, so you can run the
full note-routing flow against your own vault **without editing the reference
docs or scripts**.

## Quick start

```bash
# 1. Copy the example to an active config at the repo root
cp config/vault.example.yaml vault.yaml

# 2. Edit vault.yaml for your vault (folders + routing + identity)

# 3. Validate and inspect what it resolves to (run with the project venv)
.venv/bin/python scripts/pipeline_config.py --validate
.venv/bin/python scripts/pipeline_config.py --print
```

`vault.yaml` at the repo root is git-ignored, so your personal layout never gets
committed. `config/vault.katherine.yaml` is a filled-in real-world example.

## Discovery order

The pipeline finds the active config in this order (first that exists wins):

1. `$MEETING_PIPELINE_CONFIG` — an explicit path
2. `./vault.yaml` or `./vault.json` in the current directory
3. `<repo>/vault.yaml` or `<repo>/vault.json`
4. `config/vault.example.yaml` — the shipped generic example (fallback)

## Formats

- **YAML** (`.yaml`/`.yml`) — recommended, human-friendly; needs PyYAML (bundled
  in the project venv, listed in `requirements.txt`).
- **JSON** (`.json`) — zero dependencies, always parseable by the standard library.

Pick by file extension. The agent reads the routing/identity content directly, so
YAML works for the note-routing flow even where the scripts run under a plain
system Python without PyYAML.

## Fields

| Field | Meaning |
|---|---|
| `vault_root` | Root of your notes vault. Layout paths are relative to it unless absolute. `~` is expanded. |
| `search_roots` | Where to look for recordings. Optional; falls back to `$MEETING_PIPELINE_ROOTS`, then `vault_root`, then `~/Desktop`, then the cwd. |
| `layout.projects_root` | Folder holding one subfolder per project. **Required.** |
| `layout.areas_root` | Folder holding team/area subfolders. |
| `layout.resources_root` | Durable non-meeting artifacts. |
| `layout.inbox_root` | Where recordings that can't be confidently routed go. |
| `layout.daily_dir` | Daily notes: `<daily_dir>/YYYY-MM-DD.md`. **Required.** |
| `layout.meetings_subdir` | Per-project meeting-notes folder: `<project>/<meetings_subdir>/`. |
| `layout.assets_subdir` | Per-project transcript/asset folder: `<project>/<assets_subdir>/`. **Required.** |
| `routing[]` | Signal→project rules. Each has `folder`, optional `root` (`projects` or `areas`, default `projects`), and a list of `signals` (keywords the agent matches in the transcript). |
| `identity.owner` | Who first-person speech refers to in solo recordings. |
| `identity.aliases[]` | Transcription mishears → canonical spelling, each with a `context` (`always` or a restricting phrase). |
| `identity.unclear_policy` | How to mark low-confidence content. |
| `identity_skill` | Optional external identity/config skill to apply if installed (e.g. `kat`). Leave blank if unused. |

## How the pipeline uses it

- **`SKILL.md` step 4 (routing)** — the agent loads this config, matches transcript
  signals to `routing[]`, and files the note under the resolved layout folders.
- **`find_recent_recordings.py` / `meeting_sweep.py`** — use `search_roots` (when
  no CLI arg / env var is given) and `layout.assets_subdir`.
- Missing/invalid config never crashes the scripts — they fall back to the
  portable `~/Desktop`-or-cwd defaults.
