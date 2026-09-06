# docs-vault-kit

An installable starter for a **design-docs vault kept as a strict index tree** — the shape,
the invariant enforcer (`lint-tree.py`), and a Claude Code skill (`obsidian-vault`) that knows
how to work inside it. Drop it into any project and your design notes stay navigable instead of
decaying into a wiki hairball.

## Why an index tree

Free-form note collections rot: everything links to everything, and the graph tells you nothing.
This kit enforces a small set of rules that keep the structure legible for humans **and** agents:

- **A literal index tree** — `DOCS.md` → topic index → optional sub-index → leaves. Indexes map
  or own, never both; parent↔child edges only.
- **A head contract on every leaf** — frontmatter → H1 → a 2–4 sentence abstract, so
  `Read(limit=25)` is always enough to triage a doc.
- **One-directional leaf links** — dependent → dependency, never reciprocal.
- **A flat `MANIFEST.md`** generated from frontmatter for when you don't yet know which topic
  owns a question.

All of it is mechanically checked by `lint-tree.py`, which also regenerates `MANIFEST.md`. The
full rule set lives in `template/docs/DOCS.md` (and is mirrored, for agents, in the skill).

## Install

```sh
./install.sh <target-project-dir>
```

This will:

1. Copy the `docs/` vault skeleton into `<target>/docs/` (refusing to clobber an existing one).
2. Copy the `obsidian-vault` skill into `<target>/.claude/skills/`, with the vault's absolute
   path substituted in.
3. Append an idempotent pointer block to `<target>/CLAUDE.md` (creating it if absent) that
   `@`-includes `docs/DOCS.md`.
4. Run `docs/lint-tree.py --fix` to validate the result and generate `MANIFEST.md`.

Then skim `docs/DOCS.md` and add your own topics. To remove the shipped example, delete both the
`docs/example/` folder **and** its row in the `docs/DOCS.md` topic table, then re-run
`docs/lint-tree.py --fix`.

## What ships

```
template/
├── docs/
│   ├── DOCS.md              # root index: topic map + the 10 invariants
│   ├── GLOSSARY.md          # ubiquitous-language page (outside the graph)
│   ├── lint-tree.py         # the invariant enforcer / MANIFEST generator
│   ├── agents/              # how engineering skills consume the vault (lint-exempt)
│   │   ├── issue-tracker.md
│   │   └── domain.md
│   └── example/             # one tiny topic so the vault lints clean out of the box
│       ├── EXAMPLE.md
│       └── 001-example-note.md
└── claude-skill/obsidian-vault/   # the skill, with a {{VAULT_ROOT}} placeholder
    ├── SKILL.md
    └── agents/openai.yaml
```

`MANIFEST.md` is not shipped — it's generated on first `lint-tree.py --fix`.

## Obsidian (optional)

The vault is plain Markdown; Obsidian is only a viewer. To surface it in an existing Obsidian
vault, symlink the docs directory in:

```sh
ln -s <target>/docs "~/Documents/Obsidian Vaults/<Name>/docs"
```

Wikilinks then resolve across the vault, and you can add graph color groups keyed on
`path:docs/ [status:X]`. Edit `.obsidian/graph.json` only while Obsidian is **closed** — it
rewrites that file on quit and will clobber changes made while open.

## License

MIT — see `LICENSE`.
