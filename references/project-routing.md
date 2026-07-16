# Project Routing & Integration

Load this at the routing step (`SKILL.md` step 4) to decide which project(s) a
meeting belongs to and how to fold decisions back into project specs. The actual
routing map, folder layout, and identity rules live in the **vault config** (see
[../config/README.md](../config/README.md)) — this guide explains how to apply
them, and works for any vault without editing this file.

## Load the config

Read the active vault config (discovery order in `config/README.md`; the shipped
default is `config/vault.example.yaml`, and `config/vault.katherine.yaml` is a
filled-in real example). From it you get:

- `layout` — where notes, transcripts, daily notes, and the inbox live
- `routing[]` — signal→project rules
- `identity` — owner + transcription-hygiene rules

Inspect the resolved values with:

```bash
python3 scripts/pipeline_config.py --print
```

## Route the meeting to project(s)

Read the whole transcript, work out what is actually going on, then match it
against `routing[]`. For each rule, if the transcript hits one or more of its
`signals`, the meeting belongs to that `folder`:

- `root: projects` → file under `<projects_root>/<folder>/<meetings_subdir>/`
- `root: areas` → file under `<areas_root>/<folder>/<meetings_subdir>/`

A single meeting can match several rules — route it into all of them. If nothing
matches confidently, place the recording under `inbox_root` rather than guessing.

## Identity & transcription hygiene

Apply the config's `identity` block while reading the transcript:

- Resolve `aliases` (heard → canonical), honoring each alias's `context`
  (`always`, or a phrase that restricts when the correction applies). If the
  speaker self-corrects, follow the correction.
- Treat `owner` as who first-person speech ("I", "my") refers to in solo recordings.
- Follow `unclear_policy`: flag low-confidence names/sites/terms as `[unclear]`
  with a short "verify" note rather than guessing.
- If `identity_skill` is set and that skill is installed (e.g. `kat`), apply its
  rules too.

## Integrate decisions into each project's spec / docs

For every project the meeting touched, turn decisions and requests into durable
project knowledge so insight does not die in a meeting note:

- Map requests/decisions to the project's spec (`<project>/spec.md`, `docs/`, or
  `tasks/`). State each item as already-covered, a gap (new requirement), or a
  scope question, and reference the exact section.
- Create a short proposal/decision note when there is no spec to update. Keep
  edits minimal and additive; preserve existing frontmatter.
- Do not silently expand scope — record boundary items as open questions for the
  owner.
- For risky edits (a shared spec, a handoff package, anything sent to another
  team), propose the change and get a green light first.
