# Domain Docs

How the engineering skills should consume this project's domain documentation when exploring the
code. Layout is **single-context**: one shared glossary and one ADR directory for the whole
project.

## Before exploring, read these

- **`docs/GLOSSARY.md`** — the cross-cutting vocabulary (the project-wide terms that cause real
  bugs when used loosely). This is the glossary; there is no root `CONTEXT.md`.
- **`docs/adr/`** — read ADRs touching the area you're about to work in.
- **The topic leaf that owns the area** — reach it via `docs/DOCS.md` → topic index, or
  `docs/MANIFEST.md` if you don't know the topic. Current-state facts and rejected alternatives
  live there, not in the glossary.

If any of these don't exist yet, **proceed silently**. Don't flag their absence or suggest
creating them upfront. `/domain-modeling` creates them lazily, when a term or decision actually
gets resolved.

## File structure

```
<project>/
├── CLAUDE.md                  ← points at the vault (see docs-vault-kit block)
└── docs/
    ├── DOCS.md                ← top-level map over topic indexes + the invariants
    ├── GLOSSARY.md            ← the glossary (outside the index tree)
    ├── MANIFEST.md            ← flat generated search index
    ├── lint-tree.py           ← the invariant enforcer
    ├── adr/                   ← ADRs: NNNN-slug.md (lint-exempt, not vault leaves)
    ├── agents/                ← this skill config (lint-exempt)
    └── <topic>/               ← UPPERCASE index + issue-numbered leaves
```

`docs/adr/`, `docs/agents/`, `docs/specs/` and `docs/issues/` are excluded from `lint-tree.py`, so
they don't need vault frontmatter, an owning index, or wikilinks. Everything else under `docs/`
does.

## Use the glossary's vocabulary

When your output names a domain concept (a note title, a refactor proposal, a hypothesis, a test
name), use the term as defined in `docs/GLOSSARY.md`. Don't drift to synonyms it explicitly
avoids.

If the concept you need isn't there yet, that's a signal — either you're inventing language the
project doesn't use (reconsider), or there's a real gap (note it for `/domain-modeling`).

## Flag ADR conflicts

If your output contradicts an existing ADR, surface it explicitly rather than silently overriding:

> _Contradicts ADR-0007 (event-sourced orders) — but worth reopening because…_

The same applies to a topic leaf's recorded decision: name the leaf and say why you'd reopen it.
