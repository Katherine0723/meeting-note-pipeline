# Meeting Output Format

Use these templates when writing the meeting note and the daily summary note.

## Meeting note

File as `YYYY-MM-DD-topic.md` (the meeting's date, not today) in the owning
project's `meetings/` folder. Follow the vault meeting-note frontmatter
(`created`, `title`, `attendees`, `tags`, `type`, `status`, `recording`,
`related`), then the body sections below. Move the permanent transcript copy into
that project's `meetings/assets/` and link it from `## Recording Notes`.

### `## Summary`

- 1 to 3 short paragraphs
- focus on the real outcome of the meeting, not the chronology

### `## What Was Decided`

- flat bullets only
- include decisions, confirmations, and explicit agreements

### `## Actual Next Steps`

- use actionable checkboxes when the note is meant to be worked from
- include owners only when they are clear from the transcript

### `## Transcript Highlights`

- short quoted or paraphrased highlights
- keep important wording when it affects meaning
- flag uncertain wording as `[unclear]`

### `## Recording Notes`

- source recording path or filename
- transcript filename
- note whether the transcript was `first-pass local` or `browser fallback`

### Writing guidance

- Keep technical terms exactly as spoken where possible.
- Normalize obvious transcription noise only when the intent is clear.
- Do not invent action owners or dates.
- If a section has no strong content, omit it instead of padding.
- If a raw transcript is especially noisy, write one line noting that it was lightly cleaned for clarity.

## Daily summary note

Create or update `daily/YYYY-MM-DD.md` (the meeting's date) using the vault
daily-note template. Create the `daily/` folder if it does not exist yet.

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
- [ ] open action items, scope questions, and [unclear] names to verify
```
