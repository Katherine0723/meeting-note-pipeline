#!/usr/bin/env python3

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable

from faster_whisper import WhisperModel


def format_timestamp(seconds: float) -> str:
    return f"{seconds:.2f}"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a local first-pass transcript with faster-whisper."
    )
    parser.add_argument("audio_files", nargs="+", help="Audio files to transcribe.")
    parser.add_argument(
        "--model",
        default="base",
        help="Whisper model size. Default: base",
    )
    parser.add_argument(
        "--language",
        default="en",
        help="Language hint. Default: en",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing .firstpass.txt outputs.",
    )
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="Delete source audio files after successful transcription.",
    )
    return parser.parse_args()


def ensure_file(path_str: str) -> Path:
    path = Path(path_str).expanduser()
    if not path.is_file():
        raise FileNotFoundError(path)
    return path


def transcribe_file(model: WhisperModel, audio_path: Path, language: str) -> str:
    segments, info = model.transcribe(
        str(audio_path),
        language=language,
        vad_filter=True,
        condition_on_previous_text=False,
    )

    lines = [f"[language={info.language} prob={info.language_probability:.2f}]", ""]
    for segment in segments:
        text = segment.text.strip()
        if not text:
            continue
        lines.append(
            f"[{format_timestamp(segment.start)}-{format_timestamp(segment.end)}]   {text}"
        )

    lines.append("")
    return "\n".join(lines)


def iter_targets(audio_files: Iterable[Path]) -> Iterable[tuple[Path, Path]]:
    for audio_path in audio_files:
        target = audio_path.with_suffix("")
        yield audio_path, Path(f"{target}.firstpass.txt")


def main() -> int:
    args = parse_args()
    audio_files = [ensure_file(path_str) for path_str in args.audio_files]

    pending_files = []
    for audio_path, target in iter_targets(audio_files):
        if target.exists() and not args.force:
            print(f"Skipping existing transcript: {target}")
            continue
        pending_files.append((audio_path, target))

    if not pending_files:
        return 0

    model = WhisperModel(args.model, device="cpu", compute_type="int8")

    for audio_path, target in pending_files:
        print(f"Transcribing locally with faster-whisper: {audio_path}")
        transcript = transcribe_file(model, audio_path, args.language)
        target.write_text(transcript, encoding="utf-8")
        print(f"Saved first-pass transcript: {target}")
        if args.cleanup:
            audio_path.unlink()
            print(f"Deleted source audio: {audio_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
