# Project Routing & Integration

Load this when analyzing a transcript to decide which project(s) a meeting
belongs to, how to keep identities correct, and how to fold decisions back into
the project specs. This is the vault-specific knowledge kept out of `SKILL.md`.

> **Adapt this for your vault.** The routing table below, the `01-projects/` /
> `02-areas/` PARA folder names, the project list, and the named people are all
> specific to the original (Katherine's) vault. For any other vault, replace the
> signal→folder map and identity rules with your own; the pipeline scripts do not
> depend on these names.

## Route the meeting to project(s)

Read the whole transcript, work out what is actually going on, then map it to the
portfolio. A single meeting can touch several projects — capture all of them.

| Signal in transcript | Project / folder |
|---|---|
| ROI files, segments, overrides, masking, panels, transcripts, Reference Pulse, the website/UI, Matt's DB tables, CBI handoff | `01-projects/roi/` |
| Mascot / Mascot-Plus, CNV calling, mapability, truth set, ML calling, UMAP/noise filter | `01-projects/cnv-calling-optimization/` |
| DeepVariant, GIAB, Parabricks, make_examples, training/retraining, Qian Zeng | `01-projects/deep-variant/` |
| BPmatch, QA to director sign-off to prod | `01-projects/bpmatch/` |
| Sanger bypass, manifest, coverage tracking | `01-projects/sanger-manifest-coverage/` |
| Whole-team / cross-project status, Angela leading the room | `02-areas/bioinformatics-team/` |

## Identity & transcription hygiene

Apply the `kat` skill's identity rules every time:

- "Catherine" = Katherine (the owner). Do not introduce a separate person.
- "Chen" resolves to "Qian" (Qian Zeng) *only* in Deep-Variant / Katherine's-genome
  contexts. If the speaker self-corrects (e.g. "Ken and Chen... Ken and Jen"),
  follow the correction; do not force Qian.
- Flag every low-confidence name/site/panel as `[unclear]` with a "verify" note,
  rather than guessing.

## Integrate decisions into each project's spec / docs

For every project the meeting touched, turn decisions and requests into durable
project knowledge so insight does not die in a meeting note:

- Map requests/decisions to the spec. For ROI/Reference Pulse the specs live in
  `01-projects/roi/aws-phase-3-plan/specs/` (e.g. `02-ui-website.md`) and
  architecture/scope notes in the wiki. For other projects use that project's
  `spec.md` / `docs/` / `tasks/`.
- State the delta explicitly: is each item already in the spec, a gap (new
  requirement), or a scope question? Reference the exact spec section.
- Create a doc when there is not one — a short proposal/decision note under the
  project's `docs/`, or a spec backlog block. Keep edits minimal and additive;
  preserve existing frontmatter.
- Do not silently expand scope. When something sits on a scope boundary (e.g.
  run-performance vs. reference data), record it as an open question for the
  owner instead of adding it.
- For anything risky (editing a handoff package, a shared spec, or sending to
  Matt's team), propose the edit and get a green light rather than committing it
  unasked.
