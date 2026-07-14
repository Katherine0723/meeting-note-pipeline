---
name: meeting-note-pipeline
description: >
  Local-first workflow for recurring Obsidian meeting processing. Use when the user wants to find a recent
  meeting recording, create or reuse a first-pass speech-to-text transcript without paid API keys when possible,
  summarize a meeting, route it to the right project, integrate decisions into each affected project's spec/docs,
  write a daily summary note, and then delete the recording.
---

# Meeting Note Pipeline

Use this skill for the recurring meeting workflow. It is no longer just "transcribe + note" — the full
pipeline turns a recording into **learning that lands in the right project specs and the daily log**:

1. Find the recording
2. Reuse or generate a first-pass transcript (local, no paid API)
3. Summarize the discussion
4. **Learn & route** — figure out what's going on and which project(s) it touches
5. Write the meeting note in the correct project's `meetings/` folder
6. **Integrate into each project's spec/docs** — create or update the spec for every project the meeting affects
7. **Write / update the daily summary note**
8. Delete the source recording (only after everything above is saved and verified)

The recording itself is captured with **Obsidian's built-in "Audio Recorder" core plugin**, which saves a
`Recording <YYYYMMDDHHMMSS>.m4a` attachment into the vault (`.webm` on some platforms).

## Setup

The scripts need a local faster-whisper environment. See [README.md](README.md) for full install steps; the
short version:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

`scripts/transcribe_firstpass.sh` automatically prefers a `.venv` at the skill root, so once that exists the
scripts are self-contained. (On Katherine's machine the installed copy lives at
`~/.codex/skills/meeting-note-pipeline/`, and paths below can be read relative to that.)

## Defaults

- Default to local and no-paid-API transcription.
- Reuse existing transcripts before generating new ones.
- Save first-pass transcripts next to the audio file as `<basename>.firstpass.txt`, then file the
  permanent copy under the owning project's `meetings/assets/`.
- Preserve technical terms, names, numbers, and versions.
- Mark uncertain passages and low-confidence names as `[unclear]`.
- This is **Katherine's** vault — apply the `kat` skill's identity rules, conventions, and gotchas throughout.

## Transcription backend

faster-whisper runs on CPU, offline, with no paid API. Never use the browser Hugging Face fallback
(`assets/transcribe-tool.html`) silently — it uploads audio to a public Space. If the `.sh` ever reports
"Local Whisper is not ready," call the Python transcriber directly:

```bash
.venv/bin/python scripts/transcribe_firstpass.py --model base --language en "/full/path/to/Recording.m4a"
```

## Workflow

### 1. Find the recording

```bash
python3 scripts/find_recent_recordings.py --today
```

Prefer the newest recording or the one the user named. **Skip duds:** a recording only a few seconds long
(check duration with `ffprobe -v error -show_entries format=duration ...`) is an accidental tap — ignore it.
For long recordings, transcription is the long pole; run it in the background and keep working.

### 2. Reuse existing transcripts

Before transcribing, check for an existing `<basename>.firstpass.txt` (next to the audio **or** under any
project's `meetings/assets/`). If a good transcript exists, use it and do not regenerate unless asked.

### 3. Generate a first-pass transcript

```bash
zsh scripts/transcribe_firstpass.sh "/full/path/to/Recording.m4a"
```

It writes `<basename>.firstpass.txt` next to the audio. ~30–50 min of audio takes a few minutes on CPU with
the `base` model; output is written at the end.

> **Bleed-through caveat:** recordings sometimes capture an unrelated call or TV/streaming audio instead of
> the meeting. Always glance at the transcript before trusting it or deleting the audio — if it is clearly not
> the meeting, discard both the audio and the junk transcript instead of writing a note.

### 4. Learn & route to project(s)  ← the analysis step

Read the whole transcript and work out **what is actually going on**, then map it to Katherine's portfolio.
A single meeting can touch several projects — capture all of them.

| Signal in transcript | Project / folder |
|---|---|
| ROI files, segments, overrides, masking, panels, transcripts, Reference Pulse, the website/UI, Matt's DB tables, CBI handoff | `01-projects/roi/` |
| Mascot / Mascot-Plus, CNV calling, mapability, truth set, ML calling, UMAP/noise filter | `01-projects/cnv-calling-optimization/` |
| DeepVariant, GIAB, Parabricks, make_examples, training/retraining, Qian Zeng | `01-projects/deep-variant/` |
| BPmatch, QA → director sign-off → prod | `01-projects/bpmatch/` |
| Sanger bypass, manifest, coverage tracking | `01-projects/sanger-manifest-coverage/` |
| Whole-team / cross-project status, Angela leading the room | `02-areas/bioinformatics-team/` |

Identity & transcription hygiene (from the `kat` skill — apply every time):
- **"Catherine" = Katherine** (the owner). Don't introduce a separate person.
- **"Chen" → "Qian" (Qian Zeng)** *only* in Deep-Variant / Katherine's-genome contexts. If the speaker
  self-corrects (e.g. "Ken and Chen… Ken and Jen"), follow the correction; do not force Qian.
- Flag every low-confidence name/site/panel as `[unclear]` with a "verify" note, rather than guessing.

### 5. Write the meeting note

Create `YYYY-MM-DD-topic.md` in the **owning project's** `meetings/` folder (use the date the meeting
happened, not today). Follow the vault meeting-note frontmatter (`created`, `title`, `attendees`, `tags`,
`type`, `status`, `recording`, `related`) and this body structure:

- `## Summary`
- `## What Was Decided`
- `## Actual Next Steps`  (checkbox action items, owner-prefixed)
- `## Transcript Highlights`  (short attributed quotes — never dump the raw transcript)
- `## Recording Notes`  (recording filename, link to `[[assets/<basename>.firstpass.txt]]`, speaker/identity
  notes, and the `[unclear]` names to verify)

Move the permanent transcript copy into that project's `meetings/assets/`. If the meeting spans projects,
put the full note in the primary project and add a short cross-link note (or a `related:` link) in the others.

### 6. Integrate into each project's spec / docs  ← make the meeting change the project

For **every** project the meeting touched, turn decisions and requests into durable project knowledge — this
is what keeps specs alive instead of letting insight die in a meeting note:

- **Map requests/decisions to the spec.** For ROI/Reference Pulse the specs live in
  `01-projects/roi/aws-phase-3-plan/specs/` (e.g. `02-ui-website.md`) and architecture/scope notes in the
  wiki. For other projects use that project's `spec.md` / `docs/` / `tasks/`.
- **State the delta explicitly:** is each item already in the spec, a gap (new requirement), or a
  **scope question**? Reference the exact spec section.
- **Create a doc when there isn't one** — a short proposal/decision note under the project's `docs/` or a
  spec backlog block. Keep edits minimal and additive; preserve existing frontmatter.
- **Don't silently expand scope.** When something sits on a scope boundary (e.g. run-performance vs.
  reference data), record it as an open question for the owner, don't just add it.
- For anything risky (editing a handoff package, a shared spec, or sending to Matt's team), propose the edit
  and get a green light rather than committing it unasked.

### 7. Write / update the daily summary note

Create or update `daily/YYYY-MM-DD.md` (the **meeting's** date) using the vault daily-note template:

```markdown
---
created: YYYY-MM-DD
tags:
  - daily-note
---

## YYYY-MM-DD

### Meetings
- [[path/to/meeting-note]] — one-line summary

### Work
- what was processed / decided / integrated

### Blockers & Follow-ups
- [ ] open action items, scope questions, and `[unclear]` names to verify
```

Create the `daily/` folder if it doesn't exist yet.

### 8. Delete the source recording (guarded)

Only after the transcript, meeting note, spec integration, and daily note are saved. **Delete carefully:**

1. Confirm the first-pass transcript is preserved in the vault `meetings/assets/` (non-empty / sensible line
   count); if it was copied, `shasum -a 256` both copies and require a match.
2. Confirm the meeting note exists and references the recording.
3. Only then `rm` the `.m4a`, and update the note's `## Recording Notes` to say
   *"source audio deleted after transcription per pipeline (YYYY-MM-DD)."*

```bash
rm "/full/path/to/Recording.m4a"
```

For a **bulk reconcile** of audio transcribed earlier and still lying around, use `scripts/meeting_sweep.py`.
It only ever deletes audio that has BOTH a transcript and a meeting note referencing it:

```bash
python3 scripts/meeting_sweep.py                 # read-only report
python3 scripts/meeting_sweep.py --delete-audio  # delete only SAFE_TO_DELETE_AUDIO; transcripts kept
```

Never delete a recording that has **no** transcript and **no** note — surface it to the user instead.

## Rules

- Do not use paid transcription APIs by default.
- Do not silently upload audio to remote services (the browser fallback uploads to a public Space).
- Preserve first-pass transcripts even after note cleanup — the transcript is the permanent record.
- **Delete the source audio only after** transcript + meeting note + spec integration + daily note are saved
  and the transcript is verified preserved. Recordings are too large to keep, but never delete an
  unprocessed one.
- Apply the `kat` skill's identity rules, conventions, and gotchas throughout; flag low-confidence names.
- A meeting can touch multiple projects — route, note, and integrate into **all** of them.
