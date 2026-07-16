# Requirements

What this pipeline needs to run, and the rules it must follow. Read alongside
[README.md](README.md) (install + usage) and [SKILL.md](SKILL.md) (the agent
workflow).

## 1. Where the recordings come from

Meetings are captured with **Obsidian's built-in "Audio Recorder" core plugin**
(enabled under *Settings → Core plugins → Audio Recorder*; it is a core plugin,
not a community one). Starting/stopping it drops an attachment into the vault
named:

```
Recording <YYYYMMDDHHMMSS>.<ext>
```

- The 14-digit timestamp in the filename is the recording start time.
- The container is typically **`.m4a`** on macOS (`.webm` on some platforms).
  The finder accepts either — it matches on extension, not on a fixed one.

No third-party recorder, meeting bot, or cloud recorder is used. If you record
some other way, just make sure the file lands in the vault (or on the Desktop)
with one of the audio extensions below.

**Supported audio extensions:** `.m4a`, `.webm`, `.wav`, `.mp3`, `.mov`, `.mp4`,
`.aac`, `.flac`, `.ogg`. This set is defined once in `scripts/pipeline_paths.py`
so the finder and the sweeper always agree.

## 2. System requirements

| Requirement | Version / notes |
|---|---|
| macOS or Linux | Developed on macOS arm64; the scripts are portable. `transcribe_firstpass.sh` runs under **bash** (`#!/usr/bin/env bash`), and the Python tools derive all paths from `Path.home()` / config — nothing is hardcoded to a user or OS. |
| Python | 3.9+ (working environment uses 3.12). The **system** Python is often PEP 668-locked, so always install into a project-local `.venv`. |
| ffmpeg / ffprobe | Recommended. `ffprobe` is used to check a recording's duration (skip accidental 2-second taps); `ffmpeg` backs the optional Whisper-CLI fallback. Install with `brew install ffmpeg` (macOS) or your package manager (Linux). |
| Disk / RAM | The `base` model is CPU-friendly. ~30–50 min of audio transcribes in a few minutes on a laptop CPU. |

### Configuring search roots

The finder (`find_recent_recordings.py`) and sweeper (`meeting_sweep.py`) resolve
their search roots from, in order: command-line paths → the
`MEETING_PIPELINE_ROOTS` environment variable (OS-path-separator-joined) →
`~/Desktop` if it exists → the current directory. Nested/overlapping roots are
de-duplicated. See README "Configuration".

## 3. Python dependencies

Two direct dependencies:

- **`faster-whisper==1.2.1`** — CTranslate2 reimplementation of Whisper. Runs
  fully offline on CPU (`int8`), no paid API and no network calls once the model
  is cached.
- **`PyYAML>=6.0`** — parses the YAML vault config. Optional: a JSON config needs
  no dependency, and the routing content is read by the agent directly.

faster-whisper pulls in `ctranslate2`, `tokenizers`, `onnxruntime`, `av`,
`numpy`, and `huggingface_hub`. The full pinned graph is in
[`requirements.lock.txt`](requirements.lock.txt).

The **first** transcription downloads the chosen Whisper model weights (e.g.
`base`) from Hugging Face into the local cache; every run after that is offline.

## 4. Functional requirements (the rules the pipeline must honor)

These are guarantees, not preferences — the scripts and the skill enforce them:

1. **Local-first, no paid API.** Transcription runs on-device via faster-whisper.
   No transcript is ever sent to a paid transcription service by default.
2. **No silent upload.** A browser fallback (`assets/transcribe-tool.html`)
   exists, but it uploads audio to a **public** Hugging Face Space and must never
   be used silently — only with the user's explicit, informed consent.
3. **Reuse before regenerate.** If a `<basename>.firstpass.txt` already exists,
   use it; do not re-transcribe unless asked.
4. **The transcript is the permanent record.** First-pass transcripts
   (`.firstpass.txt`) are never deleted during cleanup.
5. **Guarded audio deletion.** Source audio is deleted **only** after its
   transcript exists *and* is saved, and (in the full skill flow) the meeting
   note is written. `meeting_sweep.py` only ever deletes audio that has BOTH a
   transcript and a note referencing it. An unprocessed recording is never
   deleted — it is surfaced to the user.
6. **Bleed-through check.** Recordings occasionally capture an unrelated call or
   TV/streaming audio. Always glance at the transcript before trusting it or
   deleting the audio; discard junk instead of writing a note from it.
7. **Preserve meaning.** Keep technical terms, names, numbers, and versions as
   spoken; mark uncertain passages `[unclear]` rather than guessing.

## 5. Output conventions

Folder names come from the vault config (`layout`, see
[config/README.md](config/README.md)); the paths below use its field names.

- First-pass transcript: `<basename>.firstpass.txt`, saved next to the audio.
- Meeting note: `YYYY-MM-DD-topic.md` (the meeting's date), in the owning
  project's `<meetings_subdir>/` folder, following
  [references/output-format.md](references/output-format.md).
- Permanent transcript copy: filed under the project's `<assets_subdir>/`.
- Follow-up routing and cleanup: [references/post-processing.md](references/post-processing.md).
