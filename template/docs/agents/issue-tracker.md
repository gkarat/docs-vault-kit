# Issue tracker: the docs vault (`docs/`)

Issues, specs and PRDs for this project live as **notes in the Obsidian vault at `docs/`**. The
vault is the shared surface for design and current-state knowledge; treat it as the internal
tracker.

If the project mirrors work to an external tracker (GitHub issues, Jira, …), a vault note names
its external item in the `tracker:` frontmatter field. Read that item for context; don't create,
comment on, or close one unless the user asks.

## Conventions

- **Notes are issue-numbered and topic-filed**: `docs/<topic>/<number>-<slug>.md`. Each topic is
  a directory with an UPPERCASE index that owns the leaves in it.
- **Create**: use the `obsidian-vault` skill. Frontmatter (`status`, `updated`, `index`, `keywords`,
  optional `tracker`) → H1 → 2–4 sentence abstract of what is true *now*. Link the leaf from its
  owning index, then run `./lint-tree.py --fix` in `docs/` — don't report vault work done until it
  passes.
- **Find**: `docs/MANIFEST.md` (flat generated search index) when you don't know which topic owns a
  question; `docs/DOCS.md` → topic index → leaf when you do.
- **Read**: `Read(limit=25)` on a leaf suffices to triage it — the frontmatter plus abstract state
  current status.
- **Update status**: edit the leaf's `status` / `updated` frontmatter; frontmatter is the source of
  truth, index rows follow it.
- **Spec and slice files** in `docs/specs/` and `docs/issues/` stay outside the graph — no index, no
  keywords, no head contract — but each carries **`status:` alone**, one of `spec`, `in-progress`,
  `shipped`, `superseded`. That is what colours it in Obsidian's graph, so a new slice lands with
  `status: spec` and moves on as the work does. `lint-tree.py` requires it.
- Full invariants are in `docs/DOCS.md` and enforced by `docs/lint-tree.py`. Read them before
  restructuring.

## When a skill says "publish to the issue tracker"

Create a vault leaf in the matching topic folder and link it from that folder's index.

## When a skill says "fetch the relevant ticket"

Find the note (via `MANIFEST.md` or the topic index) and read it. If it has a `tracker:` field,
also open the external item it names.

## External-tracker side-rules

- Keep external comments and issue bodies short.
- Never reference vault paths or internal doc numbering in commit messages, PR text, or committed
  code comments — public tracker refs only.
