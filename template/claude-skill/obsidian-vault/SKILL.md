---
name: obsidian-vault
description: Search, create, and cross-link design notes in this project's docs vault, kept as a strict index TREE (DOCS -> topic index -> sub-index -> leaf) with frontmatter, a head contract, and a lint script. Use when the user wants to find, create, organize, split, or link notes under the docs vault, sharpen domain terminology, or record an architectural decision.
---

# Docs vault

## Vault location

Canonical path: `{{VAULT_ROOT}}/` — always search and edit here. These are the design and
current-state notes for the project; keep them as the single source of truth and never fork
copies.

**Optionally** surfaced in Obsidian via a symlink inside an existing vault, e.g.
`~/Documents/Obsidian Vaults/<Name>/docs` → `{{VAULT_ROOT}}`. Obsidian is not required — the
vault is plain Markdown and everything below (index tree, lint, head contract) works without it.
Wikilinks are Obsidian-only syntax; they are harmless plain text elsewhere. Wikilinks resolve by
basename across the whole vault, so issue-numbered names avoid collisions.

If you do use Obsidian, the **live config** (graph color groups, appearance) lives at the **vault
root's** `.obsidian/`, not under `docs/.obsidian/` — paths in its `graph.json` queries are
vault-relative (`path:docs/...`). Obsidian caches these settings in memory and rewrites the file
on quit/interaction, so edit `graph.json` only while Obsidian is **closed**, or the change is
ignored/clobbered.

## The shape: a strict index tree

The vault is not a free-form wiki. Its **index layer is a literal tree** and the rules below are
mechanically enforced by `{{VAULT_ROOT}}/lint-tree.py`. That script is the executable copy of
these rules; if the two ever disagree, that is a bug — say so rather than picking a side.

Two kinds of file:

- **Indexes** — the single UPPERCASE-named note in a directory (`DOCS.md`, `EXAMPLE.md`, …). They
  are maps of content, not content.
- **Leaves** — every other note: the actual design docs, named `NNN-kebab-slug.md`.

### 1. Parent↔child edges only; at most 3 index levels

The only wikilinks allowed in the index layer run between a parent index and its own children
(either direction). **No sibling-index links.** When one index needs to mention a peer, write it
as prose naming the file — `see OTHER-TOPIC.md` — never as a wikilink. A sibling edge turns the
tree into a mesh and the graph back into a hairball.

Depth ceiling is **3 index levels**: `DOCS` → topic index → sub-index → leaf. Leaves are not a
level. Never a fourth index.

### 2. Indexes link downward only

A **leaf must never wikilink an index.** Name it in plain text instead:

```
Topic index: EXAMPLE.md
```

Rationale, because it is not obvious: a wikilink from a leaf to its index makes the index a
*child* of the leaf in the graph, inverting the tree — the map ends up hanging off the thing it
was supposed to map. The index reaches down to the leaf; the leaf points back only by name.

(An index may link its parent index — that is still a parent↔child edge, and the lint allows it.
The prohibition is specifically leaf → index.)

### 3. An index either MAPS or OWNS — never both

- A **mapping index** links only its child indexes and owns no leaves.
- An **owning index** links only the leaves in its own directory and has no child indexes.

`DOCS.md` maps (it lists topic indexes and owns no leaves); a topic index that has grown
sub-indexes maps too. **Every other index owns.** If an owning index needs a child index, its
leaves must first move down under a sub-index.

### 4. One directory per index — ownership is a filesystem fact

- Each index gets **its own directory**, whose name is the index name **lower-cased**
  (`EXAMPLE.md` in `example/`). `DOCS.md` at the docs root is the only exception.
- The index is the **only UPPERCASE-named file in its directory**.
- **A leaf's owner is its `dirname`.** Ownership needs no link-following and no convention: a
  leaf sits in exactly one directory, so it has exactly one owner, and the owning index must list
  it.

### 5. Index keyword rows are capped at 120 words

An index row answers exactly two questions: *is this the file I want, and is it still true?* So a
row carries status, relevant dates, and 5–10 distinguishing keywords — nothing else. The cap is
**120 words per row** (all cells after the first). Anything longer belongs in the leaf's own
abstract, not in the map. A status word appearing in a row must match the leaf's frontmatter
`status`.

### 6. Head contract on every leaf

Every leaf starts, in this exact order:

1. YAML frontmatter (see rule 7),
2. the `# H1` title,
3. a **2–4 sentence abstract** stating the **current truth** — what is true now, not what the doc
   originally set out to propose,

and only then the first `##` section. The point of the contract: `Read(file, limit=25)` must
*always* be enough to triage a doc — status, subject, and current state — without reading the
body. Update the abstract when reality changes; a stale abstract is worse than none.

### 7. Frontmatter fields

```yaml
---
status: shipped
updated: 2026-09-06
index: EXAMPLE
keywords: example leaf, head contract, index row, one-way link
tracker: https://github.com/<owner>/<repo>/issues/123
---
```

- `status` — one of exactly: `draft`, `spec`, `in-progress`, `shipped`, `superseded`,
  `reference`. Closed vocabulary; nothing else validates.
- `updated` — ISO date (`YYYY-MM-DD`).
- `index` — the **owning index's name** (must match the index in the leaf's directory).
- `keywords` — the search-hit list; what someone would grep for.
- `tracker` — optional, a **public** issue/PR URL.

No `title` (the H1 already carries it). No `tags` — tags would create a second, non-tree graph
alongside the index tree, which is the exact thing this architecture exists to prevent.

**Working documents in `specs/` and `issues/` carry `status:` and nothing else.** They sit outside
the graph (`SKIP_DIRS` in the lint) and owe no index, keywords or head contract — but the field is
required, from the narrower vocabulary `spec` | `in-progress` | `shipped` | `superseded`. It exists
so Obsidian's graph colours a slice by how far along it is: the colour groups query
`path:docs/ [status:X]` vault-wide, so the field alone is what makes a slice node take a colour
rather than the no-status grey. Do not add `index:` here — it would name an index that does not own
the file. A new slice lands `spec` and is moved on as the work does.

### 8. Leaf-to-leaf links are one-directional: dependent → dependency

Leaves may link each other, but **only from the dependent to the thing it depends on**, and
**never reciprocally**. Obsidian's backlinks pane already shows the reverse direction, so a
reciprocal pair is pure duplication — and it destroys the signal about which file is
authoritative.

- A sub-issue note links its spec. The spec does **not** list its sub-issues — that is the
  index's job.
- `## Related` on a leaf means **"what this doc depends on"**, never "what depends on this".

### 9. Two unlinked helper files at the docs root

Both live at `{{VAULT_ROOT}}/` and are deliberately **outside the graph**:

- **`GLOSSARY.md`** — zero edges in either direction. It links nothing and nothing links it;
  reference terms by plain name. A vocabulary page that links every note it defines a term for,
  and is linked back from each, is a hub that swamps the graph. Open it by name.
- **`MANIFEST.md`** — a flat search index of `path / status / updated / keywords` for every leaf.
  **Generated by `lint-tree.py --fix`; never hand-edit it.** Skim it when you don't yet know
  which topic owns a question; otherwise start at `DOCS.md` and walk the tree.

### 10. Split criteria: prefer `##` sections over new files

`##` sections inside an index are **free hierarchy** — they group leaves without costing an extra
file read. Promote an H2 section into its own **sub-index** only when **both** hold:

1. the index exceeds **~1500 tokens**, and
2. its leaves serve **separable readerships** (different people would open different halves).

Promoting means: new directory named after the new index, leaves moved into it, `index:`
frontmatter updated, and the old index converted from owning to mapping (rule 3). And never
exceed 3 index levels (rule 1) — if a split would need a fourth, restructure instead.

## Linking mechanics

- Use Obsidian `[[wikilinks]]` by **basename**: `[[001-example-note]]` (issue numbers are
  unique, so no folder path is needed).
- In index table cells, alias with an **escaped pipe** so the readable path survives the table:
  `[[001-example-note\|example/001-example-note.md]]`.
- Wikilinks are Obsidian-only syntax; they do **not** render as links on GitHub. If the vault is
  committed to a git repo whose host renders Markdown, keep that in mind — flag it if link
  behaviour matters for a given surface.

## Naming

**Issue-numbered filenames**: `NNN-kebab-slug.md`, where `NNN` is the tracking issue number (e.g.
`001-example-note.md`). Sub-task notes use their own `NNN-` sequence within the owning directory.
Do **not** flatten design-doc names to Title Case. Indexes are the exception: they are UPPERCASE
and named after their directory.

## Lint checkpoint (mandatory)

**Any session that edits the vault must run the lint before reporting the work done:**

```
{{VAULT_ROOT}}/lint-tree.py          # check only
{{VAULT_ROOT}}/lint-tree.py --fix    # also regenerate MANIFEST.md
```

It exits non-zero and prints `file:line  message` per violation, grouped by check name
(`one-index-per-directory`, `directory-mirrors-index`, `map-or-own`, `depth-ceiling`,
`index-links-tree-only`, `leaf-listed-by-owner`, `index-linked-by-parent`, `downward-only`,
`unresolved-link`, `orphan`, `one-directional`, `frontmatter`, `head-contract`, `row-cap`,
`row-status-agrees`, `glossary-unlinked`, `manifest-fresh`). Run `--fix` last so `MANIFEST.md`
matches the final frontmatter.

**Run it at the END of the task, not after each edit.** A correct refactor legitimately passes
through red intermediate states — a moved leaf is an orphan until its new index lists it; a new
sub-index breaks `map-or-own` until the old index stops owning leaves. Treating mid-refactor red
as a failure causes thrashing. Finish the change, then lint, then fix what's left.

## Workflows

### Search

1. Don't know which topic owns the question → skim `MANIFEST.md` (flat: path, status, updated,
   keywords).
2. Know the topic → open `DOCS.md`, follow the topic index, then the sub-index, then the leaf.
3. Grep/Glob over `{{VAULT_ROOT}}/` for anything else. Backlinks: grep for `[[Note Basename]]`.
4. Triage a candidate with `Read(file, limit=25)` — the head contract guarantees that's enough.

### Create a note

1. **Pick the owning index** and put the file **in that index's directory** — ownership is
   `dirname` (rule 4). Name it `NNN-kebab-slug.md`.
2. Write the **head contract**: frontmatter (`status`, `updated`, `index`, `keywords`, optional
   `tracker`) → `# H1` → 2–4 sentence abstract of the current truth → then sections.
3. Add `## Related` only for **dependencies** of this doc (dependent → dependency); never add a
   back-edge in the dependency, and never wikilink an index.
4. **Add a row to the owning index** — every leaf must be listed by the index in its directory,
   under 120 words, with a status word matching the frontmatter.
5. `DOCS.md` changes only when a whole new **topic index** appears (it maps; it never owns
   leaves).
6. Run the lint checkpoint, with `--fix`, before reporting done.

### Keep the graph healthy

- Cross-references between leaves: one edge only, dependent → dependency. If a note mentions
  another by issue number (`#NNN`) and genuinely depends on it, link it **one way**. Do not add a
  reciprocal link — the backlinks pane covers the other direction.
- An index growing past ~1500 tokens is a signal to check rule 10; the fix is usually `##`
  sections, not a new file.
- Keep row status in sync with leaf frontmatter, and bump `updated` when you change a leaf's
  substance.

## Domain terminology (ubiquitous language)

Cross-cutting terms that recur across notes live in **`docs/GLOSSARY.md`** (unlinked in both
directions — refer to it by name, never with a wikilink). It is the canonical definition for the
project-wide vocabulary that, if used loosely, causes real bugs.

- **Sharpen fuzzy terms.** When the user (or a draft note) uses vague or ambiguous wording for
  something that already has a canonical term, flag it and propose the precise term rather than
  silently going along with the loose usage.
- **Challenge conflicts.** If new wording contradicts an existing `GLOSSARY.md` definition,
  surface the conflict instead of quietly adding a second meaning — pick one, or split into two
  clearly-named terms.
- **Cross-check against reality.** When a term's stated behavior can be verified against code,
  config, or live data, check it; note contradictions in the relevant doc.
- **Add a term** when it's used across ≥2 notes, or is subtle enough to be misread. One line:
  `` **`term`** — definition. See `example/001-example-note.md`. `` Name the note in plain text
  (the glossary carries no edges) and keep it terse; the full story stays in the note.

## Architectural decisions (ADR discipline)

Design docs capture decisions **inline**, not in separate ADR files by default. Record a decision
**only** when it clears all three bars:

1. **Hard to reverse** — undoing it later is costly or disruptive.
2. **Surprising without context** — a future reader would ask "why did they do it *this* way?"
3. **Real trade-off** — a genuine alternative was rejected for a reason worth remembering.

Trivial or obvious choices don't earn an entry. When a decision qualifies, write it in the
**owning note** under a clear heading (e.g. `## Decision: <what>` or an inline "why" paragraph)
capturing the **alternatives rejected and why**, and capture it **immediately** as it
crystallizes rather than batching. If it changes what the note currently is, update the abstract
and `updated`; if it introduces or redefines a term, update `GLOSSARY.md` in the same pass.
