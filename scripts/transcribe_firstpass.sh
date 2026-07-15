#!/usr/bin/env bash

set -euo pipefail

# Portable self-location (works under bash on macOS and Linux; no zsh-only modifiers).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
BROWSER_FALLBACK="${SKILL_DIR}/assets/transcribe-tool.html"
PY_FASTER_WHISPER="${SCRIPT_DIR}/transcribe_firstpass.py"
MODEL="${WHISPER_MODEL:-base}"
LANGUAGE="${WHISPER_LANGUAGE:-en}"
FORCE=0
OPEN_FALLBACK=0
CLEANUP=0

usage() {
  cat <<'EOF'
Usage:
  transcribe_firstpass.sh [--force] [--cleanup] [--open-fallback] /full/path/to/Recording.m4a [...]

Behavior:
  - prefers local `faster-whisper` when available in Python
  - uses local Whisper only when both `whisper` and `ffmpeg` are available
  - writes <basename>.firstpass.txt next to each audio file
  - --cleanup deletes source audio after successful transcription
  - does not use paid API keys
  - if local Whisper is unavailable, prints fallback guidance
EOF
}

# Open a file with the platform's default handler (macOS `open`, Linux `xdg-open`).
open_file() {
  local target="$1"
  local opener
  opener="$(command -v open || command -v xdg-open || true)"
  if [[ -n "$opener" ]]; then
    "$opener" "$target"
    return 0
  fi
  return 1
}

FILES=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --force)
      FORCE=1
      shift
      ;;
    --cleanup)
      CLEANUP=1
      shift
      ;;
    --open-fallback)
      OPEN_FALLBACK=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      FILES+=("$1")
      shift
      ;;
  esac
done

if [[ ${#FILES[@]} -eq 0 ]]; then
  usage
  exit 1
fi

TMP_DIR="$(mktemp -d)"
cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

NEEDS_TRANSCRIPTION=0

for file in "${FILES[@]}"; do
  if [[ ! -f "$file" ]]; then
    echo "Missing file: $file" >&2
    exit 1
  fi

  dir="$(dirname "$file")"
  name="$(basename "$file")"
  stem="${name%.*}"
  target="$dir/$stem.firstpass.txt"

  if [[ -f "$target" && "$FORCE" -ne 1 ]]; then
    echo "Skipping existing transcript: $target"
    continue
  fi

  NEEDS_TRANSCRIPTION=1
done

# Prefer the skill-local venv: the system python3 is often PEP 668-locked and
# does NOT have faster-whisper, even though the venv does. Probing python3 here
# is what made this script fall back to the browser tool by mistake.
PYBIN="python3"
if [[ -x "${SKILL_DIR}/.venv/bin/python" ]]; then
  PYBIN="${SKILL_DIR}/.venv/bin/python"
fi

have_faster_whisper=0
if "$PYBIN" - <<'PY' >/dev/null 2>&1
from faster_whisper import WhisperModel
print("ok")
PY
then
  have_faster_whisper=1
fi

have_whisper_cli=1
if ! command -v whisper >/dev/null 2>&1; then
  have_whisper_cli=0
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  have_whisper_cli=0
fi

if [[ "$NEEDS_TRANSCRIPTION" -eq 0 ]]; then
  exit 0
fi

if [[ "$have_faster_whisper" -eq 1 ]]; then
  args=()
  if [[ "$FORCE" -eq 1 ]]; then
    args+=(--force)
  fi
  if [[ "$CLEANUP" -eq 1 ]]; then
    args+=(--cleanup)
  fi
  args+=(--model "$MODEL" --language "$LANGUAGE")
  args+=("${FILES[@]}")
  exec "$PYBIN" "$PY_FASTER_WHISPER" "${args[@]}"
fi

if [[ "$have_whisper_cli" -ne 1 ]]; then
  echo "Local Whisper is not ready on this machine."
  echo "Reason: missing local faster-whisper and missing \`whisper\` and/or \`ffmpeg\`."
  echo
  echo "Preferred next step:"
  echo "  Install local Whisper tooling, then rerun this script."
  echo
  if [[ -f "$BROWSER_FALLBACK" ]]; then
    echo "Fallback available:"
    echo "  $BROWSER_FALLBACK"
    echo "  This uploads audio to a public Hugging Face Space."
    if [[ "$OPEN_FALLBACK" -eq 1 ]]; then
      if open_file "$BROWSER_FALLBACK"; then
        echo
        echo "Opened browser fallback."
      else
        echo
        echo "No 'open'/'xdg-open' found — open the file above manually."
      fi
    fi
  fi
  exit 2
fi

for file in "${FILES[@]}"; do
  dir="$(dirname "$file")"
  name="$(basename "$file")"
  stem="${name%.*}"
  target="$dir/$stem.firstpass.txt"

  if [[ -f "$target" && "$FORCE" -ne 1 ]]; then
    continue
  fi

  echo "Transcribing locally: $file"
  whisper "$file" \
    --model "$MODEL" \
    --language "$LANGUAGE" \
    --output_format txt \
    --output_dir "$TMP_DIR" \
    --verbose False

  source_txt="$TMP_DIR/$stem.txt"
  if [[ ! -f "$source_txt" ]]; then
    echo "Whisper did not produce the expected output for: $file" >&2
    exit 1
  fi

  mv "$source_txt" "$target"
  echo "Saved first-pass transcript: $target"

  if [[ "$CLEANUP" -eq 1 ]]; then
    rm "$file"
    echo "Deleted source audio: $file"
  fi
done
