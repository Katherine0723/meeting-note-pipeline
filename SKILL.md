---
name: meeting-note-pipeline
description: Local-first pipeline for processing Obsidian meeting recordings. This skill should be used to find a recent meeting recording, transcribe it locally with faster-whisper (no paid API), summarize it into a structured meeting note, route decisions and action items into the affected project specs and the daily note, and safely delete the source audio only after the transcript and note are saved.
---

# Meeting Note Pipeline

## Overview

Turn a meeting recording into durable knowledge: a local transcript, a structured
meeting note, decisions folded into the right project specs, and a daily summary —
then delete the large source audio once everything is safely saved. Transcription
runs on-device with faster-whisper; no paid API is used and no audio is uploaded
by default.

Recordings are captured with Obsidian's built-in **Audio Recorder** core plugin,
which saves a `Recording <timestamp>.m4a` attachment into the vault.

## When to use

Use this skill when the user wants to process a meeting recording end to end:
find the recording, transcribe it, summarize it, route follow-ups into projects
and the daily note, or clean up leftover recordings. Apply the user's identity/
config skill if one is installed (in the original setup this is Katherine's vault
and the `kat` skill); otherwise treat the routing table and folder names in the
references as examples to adapt to the current vault.

## Setup

The scripts need a local faster-whisper environment. See [README.md](README.md)
for the full install. In short: create a `.venv` at the skill root and
`pip install -r requirements.txt`. `scripts/transcribe_firstpass.sh` auto-detects
that venv, so the scripts are self-contained once it exists.

**Vault config.** Folder layout, the signal→project routing map, and identity
rules come from a config file, not from these instructions — so this skill works
against any vault. The shipped default is `config/vault.example.yaml`; copy it to
`vault.yaml` and edit, or point `$MEETING_PIPELINE_CONFIG` at your own. See
[config/README.md](config/README.md).

## Workflow

### 1. Find the recording

```bash
python3 scripts/find_recent_recordings.py --today
```

Search roots default to `$MEETING_PIPELINE_ROOTS`, else `~/Desktop`, else the
current directory; pass a directory explicitly to override (see README
"Configuration"). Prefer the newest recording, or the one the user named. Skip
duds: a recording only a few seconds long (check with
`ffprobe -v error -show_entries format=duration ...`) is an accidental tap — ignore it.

### 2. Reuse an existing transcript

Before transcribing, check for a `<basename>.firstpass.txt` next to the audio or
under any project's `meetings/assets/`. Reuse a good transcript; do not regenerate
unless asked.

### 3. Transcribe locally

```bash
bash scripts/transcribe_firstpass.sh "/full/path/to/Recording.m4a"
```

This writes `<basename>.firstpass.txt` next to the audio. Roughly 30–50 min of
audio takes a few minutes on CPU with the `base` model; run long jobs in the
background. Never use the browser fallback (`assets/transcribe-tool.html`)
silently — it uploads audio to a public Hugging Face Space.

Always glance at the transcript before trusting it: recordings occasionally
capture an unrelated call or TV/streaming audio (bleed-through). If it is clearly
not the meeting, discard both the audio and the junk transcript.

### 4. Route to project(s)

Load the vault config (`python3 scripts/pipeline_config.py --print`, or read the
active config file — see [config/README.md](config/README.md)). Read the
transcript, determine what is going on, and match it against the config's
`routing[]` signals to map it to the project(s) it touches — a meeting can span
several. Apply the config's `identity` rules while reading. Full instructions in
[references/project-routing.md](references/project-routing.md).

### 5. Write the meeting note

Summarize into `YYYY-MM-DD-topic.md` in the owning project's meetings folder
(`<projects_root>/<folder>/<meetings_subdir>/` from the config), and move the
permanent transcript copy into that project's `<assets_subdir>/`. Follow the
structure in [references/output-format.md](references/output-format.md). Never
dump the raw transcript — use short attributed highlights.

### 6. Integrate into the project specs

For every project the meeting touched, fold decisions and requests into the
project's spec/docs, stating each item as already-covered, a gap, or a scope
question. Keep edits minimal and additive; do not silently expand scope. Details
in [references/project-routing.md](references/project-routing.md).

### 7. Update the daily summary note

Create or update `daily/YYYY-MM-DD.md` (the meeting's date) using the daily-note
template in [references/output-format.md](references/output-format.md). Sync
open action items into its `### Blockers & Follow-ups`. Routing rules for
follow-ups and Desktop cleanup are in
[references/post-processing.md](references/post-processing.md).

### 8. Delete the source recording (guarded)

Delete the `.m4a` only after the transcript, meeting note, spec integration, and
daily note are saved:

1. Confirm the first-pass transcript is preserved (non-empty; if copied, match
   `shasum -a 256` on both copies).
2. Confirm the meeting note exists and references the recording.
3. Then `rm` the audio and note in `## Recording Notes` that the source audio was
   deleted after transcription.

For a bulk reconcile of audio left over from earlier meetings, use the safe
sweeper, which only deletes audio that has both a transcript and a referencing
note:

```bash
python3 scripts/meeting_sweep.py                 # read-only report
python3 scripts/meeting_sweep.py --delete-audio  # delete only SAFE audio; transcripts kept
```

Never delete a recording that has no transcript and no note — surface it instead.

## Rules

- Do not use paid transcription APIs by default.
- Do not silently upload audio to remote services.
- Preserve first-pass transcripts even after cleanup — the transcript is the
  permanent record.
- Delete source audio only after transcript, meeting note, spec integration, and
  daily note are saved and the transcript is verified preserved.
- Apply the user's identity/config skill (the `kat` skill in the original setup)
  if installed; flag low-confidence names as `[unclear]`.
- A meeting can touch multiple projects — route, note, and integrate into all of
  them.

## Bundled resources

- `scripts/pipeline_config.py` — load/validate the vault config; resolve layout + routing.
- `config/vault.example.yaml` — the vault config: layout, routing map, identity rules.
- `scripts/find_recent_recordings.py` — list recent recordings and nearby transcripts.
- `scripts/transcribe_firstpass.sh` / `.py` — local faster-whisper transcription.
- `scripts/meeting_sweep.py` — safe bulk reconcile and audio cleanup.
- `references/output-format.md` — meeting-note and daily-note templates.
- `references/project-routing.md` — project routing table, identity hygiene, spec integration.
- `references/post-processing.md` — follow-up routing, Desktop cleanup, deletion policy.
- `assets/transcribe-tool.html` — browser fallback (non-private; uploads to a public Space).
- `REQUIREMENTS.md` — system/functional requirements and the Obsidian recorder used.
