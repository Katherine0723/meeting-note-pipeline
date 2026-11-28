# Meeting Note Pipeline

A local-first workflow for turning a meeting **recording** into a clean
**transcript**, a structured **meeting note**, and routed **follow-ups**, with
no paid API and nothing uploaded to the cloud by default.

The recording is captured with Obsidian's built-in **Audio Recorder** core
plugin. Everything downstream (transcription, summarizing, note-writing,
cleanup) runs on this machine.

## The steps we use

1. **Record** the meeting with Obsidian's core *Audio Recorder* plugin. It saves
   a `Recording <timestamp>.m4a` attachment into the vault.
2. **Find** the recording: `scripts/find_recent_recordings.py`.
3. **Transcribe** it locally with faster-whisper: `scripts/transcribe_firstpass.sh`
   writes `<basename>.firstpass.txt` next to the audio. Reuse an existing
   transcript if there is one.
4. **Summarize** the transcript into a meeting note
   (see [references/output-format.md](references/output-format.md)).
5. **Route & integrate** the note and its action items into the right project /
   daily note (see [references/post-processing.md](references/post-processing.md)).
6. **Clean up**: file the transcript permanently, and delete the source audio
   *only* once the transcript and note are safely saved
   (`scripts/meeting_sweep.py` does this safely in bulk).

Full agent workflow: [SKILL.md](SKILL.md). Rules and dependencies:
[REQUIREMENTS.md](REQUIREMENTS.md).

## Download & install the tools

```bash
# 1. Get the tools
git clone https://github.com/Katherine0723/meeting-note-pipeline.git
cd meeting-note-pipeline

# 2. Create a local Python environment and install faster-whisper
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt      # or requirements.lock.txt for the exact pins

# 3. (Recommended) install ffmpeg for duration checks + the Whisper-CLI fallback
brew install ffmpeg                             # macOS; use your package manager on Linux
```

`transcribe_firstpass.sh` automatically prefers a `.venv` sitting at the repo
root, so once step 2 is done the scripts are self-contained, with no extra config.

> The **first** transcription downloads the Whisper `base` model weights from
> Hugging Face into your local cache. Every run after that is fully offline.

## Usage

```bash
# List recent recordings (search roots resolved as described under Configuration)
python3 scripts/find_recent_recordings.py --today
python3 scripts/find_recent_recordings.py --limit 20
# Or point it at any directory
python3 scripts/find_recent_recordings.py ~/Recordings --limit 20

# Transcribe one recording -> Recording ....firstpass.txt next to it
bash scripts/transcribe_firstpass.sh "/full/path/to/Recording 20260617130141.m4a"

# Or call the transcriber directly (useful for batches)
.venv/bin/python scripts/transcribe_firstpass.py --model base --language en "/path/to/Recording.m4a"

# Safe cleanup: report only (never deletes without --delete-audio)
python3 scripts/meeting_sweep.py
# Delete ONLY audio that has both a transcript and a note referencing it
python3 scripts/meeting_sweep.py --delete-audio
```

Common flags on `transcribe_firstpass.sh`: `--force` (re-transcribe over an
existing transcript), `--cleanup` (delete source audio after a successful
transcription), `--open-fallback` (open the browser tool, see the caveat under
Privacy).

## Configuration

Nothing is tied to a specific user, machine, or vault.

**Vault config.** Folder layout, the signal→project routing map, and identity
rules all live in one config file, so you can run the full note-routing flow
against your own vault without editing the reference docs. Copy the example and
edit it:

```bash
cp config/vault.example.yaml vault.yaml   # then edit for your vault
.venv/bin/python scripts/pipeline_config.py --validate
```

`config/vault.katherine.yaml` is a filled-in real example. Full field reference:
[config/README.md](config/README.md).

**Search roots.** Where the finder and sweeper look for recordings, resolved in
this order:

1. **Command-line paths**: `find_recent_recordings.py ~/Recordings`.
2. **`MEETING_PIPELINE_ROOTS`**: an environment variable of one or more paths
   joined by the OS path separator (`:` on macOS/Linux, `;` on Windows):
   ```bash
   export MEETING_PIPELINE_ROOTS="$HOME/Obsidian/Vault:$HOME/Recordings"
   ```
3. **The config's `search_roots`** (or its `vault_root`).
4. **Fallback**: `~/Desktop` if it exists, otherwise the current directory.

Overlapping or nested roots are de-duplicated, so a recording is never listed twice.

## Checks

CI (`.github/workflows/ci.yml`) runs these on every push to `main` and every
pull request. It also runs `--help` on `find_recent_recordings.py`,
`meeting_sweep.py` and `transcribe_firstpass.sh`. To run the checks locally
from the repo root, after the install above:

```bash
.venv/bin/pip install "ruff==0.17.6"                  # the version CI uses
.venv/bin/ruff check .                                # rules in ruff.toml
.venv/bin/python -m py_compile scripts/*.py
bash -n scripts/transcribe_firstpass.sh
shellcheck scripts/transcribe_firstpass.sh            # if ShellCheck is installed
.venv/bin/python scripts/pipeline_config.py --validate --config config/vault.example.yaml
.venv/bin/python scripts/pipeline_config.py --validate --config config/vault.katherine.yaml
```

The checks do not install faster-whisper or transcribe audio.

## What's in here

| Path | What it is |
|---|---|
| `config/vault.example.yaml` | The vault config: folder layout, signal→project routing, identity rules. |
| `config/vault.katherine.yaml` | A filled-in real example of the vault config. |
| `config/README.md` | Config field reference and discovery order. |
| `scripts/pipeline_config.py` | Load/validate the config; resolve layout + search roots. |
| `scripts/pipeline_paths.py` | Shared, portable search-root resolution + the audio-extension set. |
| `scripts/find_recent_recordings.py` | Find recent audio files and any nearby transcripts. |
| `scripts/transcribe_firstpass.sh` | Wrapper that prefers the local faster-whisper venv; writes `.firstpass.txt`. |
| `scripts/transcribe_firstpass.py` | The faster-whisper transcriber (CPU, `int8`, offline). |
| `scripts/meeting_sweep.py` | Safe bulk reconcile/cleanup: only deletes audio that has a transcript **and** a note. |
| `references/output-format.md` | The meeting-note and daily-note templates. |
| `references/project-routing.md` | Which project each meeting belongs to, identity hygiene, and spec integration (vault-specific example). |
| `references/post-processing.md` | Routing follow-ups + Desktop cleanup rules. |
| `assets/transcribe-tool.html` | Browser fallback (uploads to a public HF Space, so not private). |
| `requirements.txt` / `requirements.lock.txt` | Python deps. |
| `SKILL.md` | The full agent workflow. |
| `REQUIREMENTS.md` | System/functional requirements and the Obsidian recorder used. |
| `ruff.toml`, `.editorconfig` | Lint rules and editor settings. |
| `.github/workflows/ci.yml` | The checks listed above. |

## Privacy

Local by default. The only path that leaves the machine is the browser fallback
in `assets/transcribe-tool.html`, which uploads audio to a **public** Hugging
Face Space. Never use it silently. Recordings and transcripts are git-ignored
so meeting content is never committed.
