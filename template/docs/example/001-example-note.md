---
status: reference
updated: 2026-09-06
index: EXAMPLE
keywords: example leaf, head contract, index row, one-way link, frontmatter
---

# Example leaf

A minimal leaf that satisfies the head contract: frontmatter, this H1, then a 2–4 sentence
abstract stating what is true *now* — so `Read(limit=25)` is enough to triage the doc. Everything
below the abstract is the body; the abstract is what a reader (or an agent) sees first. This note
exists only to demonstrate the shape, and should be deleted with the rest of `example/`.

## Anatomy

- **Filename** is `NNN-kebab-slug.md`, where `NNN` is usually the tracking issue number.
- **Frontmatter** carries `status`, `updated`, `index` (the owning index's name — `EXAMPLE`
  here, matching this file's directory), `keywords`, and optional `tracker` (a public issue URL).
- **The owning index** (`EXAMPLE.md`, in this same directory) lists this leaf in a row. The leaf
  never links back up to the index — name it in plain text if you must: this topic's index is
  `EXAMPLE.md`.

## Related

`## Related` lists only what this doc *depends on*, one-directionally (dependent → dependency),
and never a reciprocal pair — Obsidian's backlinks pane already shows the reverse. There are no
other leaves in the kit to depend on, so this section is illustrative and otherwise empty.
