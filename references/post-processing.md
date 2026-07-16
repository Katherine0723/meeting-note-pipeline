# Post-Processing Guide

Use this after the transcript and meeting note are done.

> **Folder names come from the vault config**, not this file. The destinations
> below are written in terms of the config's `layout` fields (`projects_root`,
> `areas_root`, `resources_root`, `inbox_root`, `daily_dir`, `meetings_subdir`,
> `assets_subdir` — see [../config/README.md](../config/README.md)). Concrete
> `01-projects/…` paths are shown only as examples from the original vault; your
> config decides the real folder names.

## Goals

1. Make the meeting note the canonical summary.
2. Push real follow-up work into the notes the user actually works from.
3. Get loose meeting artifacts off the Desktop.
4. Keep deletion safe and reversible by default.

## Action-list sync

When a meeting produces concrete next steps:

- Keep the full checklist in the meeting note under `## Actual Next Steps`.
- Update today's daily note under `### Blockers & Follow-ups`.
- If the vault uses a weekly todo or checklist note, update that too.
- If no current weekly todo exists but the user is clearly using that pattern, create one for the current week and link it from today's daily note.

This means, using the config's `daily_dir`:
- `<daily_dir>/YYYY-MM-DD.md`
- `<daily_dir>/YYYY-MM-DD-weekly-todo.md` when a weekly note is being maintained

## Cleanup destinations

Use the narrowest folder that matches the artifact. Folder names below refer to
the config `layout` fields; the `01-projects/…` forms in parentheses are the
original vault's values as an example.

### Project meeting files

Move project-specific recordings and transcripts to:

- `<projects_root>/<project>/<assets_subdir>/`
  (e.g. `projects/01-projects/roi/meetings/assets/`)

### Area / team meeting files

Move area-wide meeting assets to:

- `<areas_root>/<area>/<assets_subdir>/`
  (e.g. `projects/02-areas/bioinformatics-team/meetings/assets/`)

### Daily scratch material

Move short scratch notes, pasted screenshots, and transient working notes to:

- `<daily_dir>/assets/`

Rename generic files like `Untitled 3.md` into date-based scratch names when the date is clear, for example:
- `<daily_dir>/assets/2026-04-13-scratch.md`

### Unclear ownership

If you cannot confidently place a recording or export into a project or area:

- move it to `<inbox_root>/` or another obvious inbox/archive folder
- do not guess

### Reference exports and helper tools

Use resource folders for durable non-meeting artifacts:

- exported docs / drafts -> a relevant folder under `<resources_root>/`
- helper scripts -> `<resources_root>/tools/`

## Reference repair

After moving files:

- update absolute paths in meeting notes, daily notes, and wiki notes if they now point at the wrong location
- leave older references alone if the source file was already missing before cleanup and no reliable replacement exists
- do not spend time repairing purely scratch embeds unless the scratch note itself is intended to stay active

## Source-audio deletion policy

Default rule:

- keep source audio unless the user explicitly wants it removed

Delete source audio only when all of the following are true:

- the transcript exists and is saved
- the meeting note is updated
- any retained references point at the transcript or the new asset path
- the user asked for deletion, or the local workflow already says the raw audio can be discarded after transcription

Never delete:

- `.firstpass.txt` transcripts
- the canonical meeting note
- daily or weekly notes

## Recommended close-out report

When the workflow is finished, report:

- which meeting note was updated or created
- which daily note and weekly todo were updated
- which files were moved off the Desktop
- whether source audio was retained or removed
