#!/usr/bin/env python3
"""
Check the docs vault against the index-tree invariants, and regenerate MANIFEST.md.

    ./lint-tree.py          check only; non-zero exit and file:line per violation
    ./lint-tree.py --fix    also rewrite MANIFEST.md from frontmatter

The invariants are stated for humans in DOCS.md. This file is the executable copy, and the
two must agree — if a rule changes, change it in both.

An index is the single UPPERCASE-named note in a directory; every other note there is a leaf
it owns. Ownership is therefore a filesystem fact: a leaf has exactly one owner because it
sits in exactly one directory, and `dirname` answers "which index owns this?" without reading
a single link.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROOT_INDEX = "DOCS"
GLOSSARY = "GLOSSARY"
MANIFEST = "MANIFEST.md"
SKIP_FILES = {"lint-tree.py", MANIFEST}
# Not vault leaves: agent-skill config, ADRs, specs and their split issue files. No index, no
# keywords and no wikilink obligations. Specs and issues are working documents of the
# to-spec/to-issues flow; a leaf only joins the graph when it is filed under a topic index in its
# own right. They do carry a bare `status:` frontmatter block, which is all `check_working_docs`
# below asks of them — see WORKING_DIRS.
SKIP_DIRS = {"agents", "adr", "specs", "issues"}

# Working documents that carry `status:` and nothing else, so Obsidian's graph colours them from
# the same vault-wide `path:docs/ [status:X]` queries the leaves use.
WORKING_DIRS = {"specs", "issues"}
WORKING_STATUSES = ["spec", "in-progress", "shipped", "superseded"]

STATUSES = ["draft", "spec", "in-progress", "shipped", "superseded", "reference"]
REQUIRED_FIELDS = ["status", "updated", "index", "keywords"]  # `tracker` is optional
ROW_WORD_CAP = 120
MAX_ABSTRACT_SENTENCES = 6  # the rule is 2-4 sentences; the extra slack keeps the check quiet
MAX_INDEX_DEPTH = 3  # DOCS -> topic -> sub-index
MANIFEST_KEYWORDS = 3  # leading terms per row; the leaf's frontmatter keeps the full list

# `[[target|alias]]` / `[[target]]`; in-page anchors (`[[#Heading]]`) are not edges.
WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:\\?\|[^\]]*)?\]\]")
INLINE_CODE = re.compile(r"`[^`]*`")  # a backtick span is a code illustration, not an edge
IS_INDEX_NAME = re.compile(r"[A-Z][A-Z0-9-]*")
SENTENCE_END = re.compile(r"[.!?](?:\s|$)")
CELL_SPLIT = re.compile(r"(?<!\\)\|")


@dataclass
class Note:
    path: Path
    stem: str
    is_index: bool
    lines: list[str]
    frontmatter: dict[str, str] = field(default_factory=dict)
    fm_end: int = 0  # 1-based line number of the closing `---`, 0 if no frontmatter
    links: list[tuple[str, int]] = field(default_factory=list)  # (target, 1-based line)

    @property
    def rel(self) -> str:
        return str(self.path.relative_to(ROOT))

    @property
    def owner_dir(self) -> Path:
        return self.path.parent


class Lint:
    def __init__(self) -> None:
        self.problems: list[tuple[str, str]] = []  # (check, "rel:line  message")
        self.notes: dict[str, Note] = {}
        self.index_of_dir: dict[Path, Note] = {}
        # Stems of notes in SKIP_DIRS: not graph nodes, but a leaf may legitimately name one as a
        # link target (a sub-issue → its spec), so links to them must resolve rather than 404.
        self.skip_stems: set[str] = set()

    def fail(self, check: str, note: Note, line: int, msg: str) -> None:
        where = f"{note.rel}:{line}" if line else note.rel
        self.problems.append((check, f"{where}  {msg}"))

    # ---------------------------------------------------------------- loading

    def load(self) -> None:
        for path in sorted(ROOT.rglob("*.md")):
            if path.name in SKIP_FILES or ".obsidian" in path.parts:
                continue
            if SKIP_DIRS & set(path.parts):
                self.skip_stems.add(path.stem)  # a valid link target, not a graph node
                continue
            stem = path.stem
            lines = path.read_text(encoding="utf-8").splitlines()
            note = Note(
                path=path,
                stem=stem,
                is_index=bool(IS_INDEX_NAME.fullmatch(stem)) and stem != GLOSSARY,
                lines=lines,
            )
            self.parse_frontmatter(note)
            self.parse_links(note)
            # Wikilinks resolve by basename across the whole vault (Obsidian and this lint alike),
            # so two notes sharing a stem are ambiguous — and the second would silently evict the
            # first from self.notes, letting a whole doc escape every check with a false green.
            if stem in self.notes:
                self.problems.append(
                    (
                        "duplicate-basename",
                        f"{note.rel}:1  shares its basename with {self.notes[stem].rel}; "
                        "wikilinks resolve by basename, so names must be vault-unique",
                    )
                )
                continue
            self.notes[stem] = note

        for note in self.notes.values():
            if not note.is_index:
                continue
            first = self.index_of_dir.get(note.owner_dir)
            if first is not None:
                self.fail(
                    "one-index-per-directory",
                    note,
                    1,
                    f"second index in {note.owner_dir.relative_to(ROOT)}/ "
                    f"(already {first.stem}); split them into separate directories",
                )
            else:
                self.index_of_dir[note.owner_dir] = note

    def parse_frontmatter(self, note: Note) -> None:
        if not note.lines or note.lines[0].strip() != "---":
            return
        for i, line in enumerate(note.lines[1:], start=2):
            if line.strip() == "---":
                note.fm_end = i
                return
            if ":" in line and not line.startswith(" "):
                key, _, value = line.partition(":")
                note.frontmatter[key.strip()] = value.strip()
        note.fm_end = 0  # unterminated block: treat as absent

    def parse_links(self, note: Note) -> None:
        # A doc that documents the vault will show `[[example]]` inside code as an illustration;
        # those are not graph edges. Skip fenced blocks, and blank inline-code spans per line so
        # line numbers for the real links stay accurate.
        in_fence = False
        for i, line in enumerate(note.lines, start=1):
            if line.lstrip().startswith(("```", "~~~")):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for target in WIKILINK.findall(INLINE_CODE.sub("", line)):
                note.links.append((target.strip().rstrip("\\"), i))

    # ------------------------------------------------------------ tree shape

    def parent_index(self, note: Note) -> Note | None:
        """The index owning this index: the one in the nearest ancestor directory."""
        for parent_dir in note.owner_dir.parents:
            if parent_dir == ROOT.parent:
                break
            found = self.index_of_dir.get(parent_dir)
            if found is not None:
                return found
        return None

    def child_indexes(self, note: Note) -> list[Note]:
        return [
            other
            for other in self.notes.values()
            if other.is_index and self.parent_index(other) is note
        ]

    def owned_leaves(self, note: Note) -> list[Note]:
        return [
            other
            for other in self.notes.values()
            if not other.is_index
            and other.stem != GLOSSARY
            and other.owner_dir == note.owner_dir
        ]

    def check_tree(self) -> None:
        for note in self.notes.values():
            if not note.is_index:
                continue

            # 4. directory name is the index name lower-cased
            if note.stem != ROOT_INDEX:
                expected = note.owner_dir.name
                if expected != note.stem.lower():
                    self.fail(
                        "directory-mirrors-index",
                        note,
                        1,
                        f"lives in {expected}/ but should live in {note.stem.lower()}/",
                    )

            # 3. an index either maps or owns leaves, never both
            children, leaves = self.child_indexes(note), self.owned_leaves(note)
            if children and leaves:
                self.fail(
                    "map-or-own",
                    note,
                    1,
                    f"maps {len(children)} sub-index(es) and also owns "
                    f"{len(leaves)} leaf/leaves ({', '.join(sorted(l.stem for l in leaves)[:3])}…); "
                    "move the leaves under a sub-index",
                )

            # 1. depth ceiling
            depth, walk = 1, note
            while (up := self.parent_index(walk)) is not None:
                depth, walk = depth + 1, up
            if depth > MAX_INDEX_DEPTH:
                self.fail("depth-ceiling", note, 1, f"index level {depth} exceeds {MAX_INDEX_DEPTH}")

            parent = self.parent_index(note)
            allowed = {c.stem for c in children} | {l.stem for l in leaves}
            if parent:
                allowed.add(parent.stem)

            for target, line in note.links:
                if target == GLOSSARY:
                    continue  # reported by check_glossary
                if target not in allowed:
                    kind = "unknown note" if target not in self.notes else (
                        "sibling index" if self.notes[target].is_index else "leaf it does not own"
                    )
                    self.fail(
                        "index-links-tree-only",
                        note,
                        line,
                        f"links [[{target}]] — {kind}; an index links only its children, "
                        "its own leaves, and its parent",
                    )

            # 6. every leaf in the directory is listed by that directory's index
            listed = {t for t, _ in note.links}
            for leaf in leaves:
                if leaf.stem not in listed:
                    self.fail(
                        "leaf-listed-by-owner",
                        note,
                        1,
                        f"does not list {leaf.rel}, which sits in its directory",
                    )

            # 11. every index is linked by its parent
            if parent and note.stem not in {t for t, _ in parent.links}:
                self.fail("index-linked-by-parent", parent, 1, f"does not link child index [[{note.stem}]]")

    def check_leaves(self) -> None:
        for note in self.notes.values():
            if note.is_index or note.stem == GLOSSARY:
                continue

            # 5. a leaf never wikilinks an index
            for target, line in note.links:
                if target == GLOSSARY:
                    continue
                if target in self.notes and self.notes[target].is_index:
                    self.fail(
                        "downward-only",
                        note,
                        line,
                        f"links index [[{target}]]; name it in plain text instead "
                        "(indexes link downward only)",
                    )
                elif target not in self.notes and target not in self.skip_stems:
                    self.fail("unresolved-link", note, line, f"[[{target}]] resolves to nothing")

            # 2. an owning index must exist for this leaf
            if self.index_of_dir.get(note.owner_dir) is None:
                self.fail("orphan", note, 1, "no index in its directory owns it")

            self.check_head_contract(note)

        # 8. one-directional leaf links
        edges = {
            (n.stem, t)
            for n in self.notes.values()
            if not n.is_index
            for t, _ in n.links
            if t in self.notes and not self.notes[t].is_index
        }
        for source, target in sorted(edges):
            if (target, source) in edges and source < target:
                note = self.notes[source]
                line = next((l for t, l in note.links if t == target), 1)
                self.fail(
                    "one-directional",
                    note,
                    line,
                    f"reciprocal pair with {target}; keep dependent → dependency only "
                    "(Obsidian shows backlinks already)",
                )

    def check_working_docs(self) -> None:
        """`status:` on every spec and issue file, from the four-value working vocabulary.

        These directories are outside the graph and `load()` skips them, so nothing else here
        applies — no head contract, no index, no keywords. The one obligation is the field the
        graph colours by: without it a slice renders in the no-status grey, indistinguishable
        from an index.
        """
        for name in sorted(WORKING_DIRS):
            for path in sorted((ROOT / name).glob("*.md")):
                rel = str(path.relative_to(ROOT))
                lines = path.read_text(encoding="utf-8").splitlines()
                status = None
                if lines and lines[0].strip() == "---":
                    for line in lines[1:]:
                        if line.strip() == "---":
                            break
                        key, _, value = line.partition(":")
                        if key.strip() == "status":
                            status = value.strip()
                if status is None:
                    self.problems.append(
                        (
                            "working-doc-status",
                            f"{rel}:1  no `status:` frontmatter; one of "
                            f"{', '.join(WORKING_STATUSES)}",
                        )
                    )
                elif status not in WORKING_STATUSES:
                    self.problems.append(
                        (
                            "working-doc-status",
                            f"{rel}:1  status '{status}' is not one of "
                            f"{', '.join(WORKING_STATUSES)}",
                        )
                    )

    def check_head_contract(self, note: Note) -> None:
        # 7. frontmatter
        if not note.fm_end:
            self.fail("frontmatter", note, 1, "no YAML frontmatter block")
        else:
            for key in REQUIRED_FIELDS:
                if key not in note.frontmatter:
                    self.fail("frontmatter", note, 1, f"missing `{key}:`")
            status = note.frontmatter.get("status")
            if status and status not in STATUSES:
                self.fail(
                    "frontmatter",
                    note,
                    1,
                    f"status `{status}` outside the vocabulary ({'|'.join(STATUSES)})",
                )
            declared = note.frontmatter.get("index")
            owner = self.index_of_dir.get(note.owner_dir)
            if declared and owner and declared != owner.stem:
                self.fail(
                    "frontmatter",
                    note,
                    1,
                    f"declares index `{declared}` but sits in {owner.stem}'s directory",
                )

        # 6. frontmatter -> H1 -> abstract, in that order
        body = note.lines[note.fm_end:]
        idx = next((i for i, l in enumerate(body) if l.strip()), None)
        if idx is None or not body[idx].startswith("# "):
            self.fail("head-contract", note, note.fm_end + 1, "first content line is not an H1")
            return
        rest = body[idx + 1:]
        start = next((i for i, l in enumerate(rest) if l.strip()), None)
        if start is None or rest[start].startswith("#"):
            self.fail(
                "head-contract",
                note,
                note.fm_end + idx + 2,
                "no abstract between the H1 and the first section heading",
            )
            return
        para: list[str] = []
        for line in rest[start:]:
            if not line.strip() or line.startswith("#"):
                break
            para.append(line)
        sentences = len(SENTENCE_END.findall(" ".join(para)))
        if sentences > MAX_ABSTRACT_SENTENCES:
            self.fail(
                "head-contract",
                note,
                note.fm_end + idx + start + 2,
                f"abstract is {sentences} sentences, over the {MAX_ABSTRACT_SENTENCES} ceiling; "
                "the rule is 2-4, so that Read(limit=25) suffices",
            )

    def check_rows(self) -> None:
        for note in self.notes.values():
            if not note.is_index:
                continue
            for i, line in enumerate(note.lines, start=1):
                if not line.startswith("|") or set(line) <= set("|-: "):
                    continue
                # Split on unescaped pipes only: an alias pipe (`[[a\|b]]`) belongs to its cell,
                # and splitting on it would both miscount words and misidentify the row's doc.
                cells = [c.strip() for c in CELL_SPLIT.split(line.strip().strip("|"))]
                if not any(WIKILINK.search(c) for c in cells):
                    continue  # header or a prose row
                words = len(" ".join(cells[1:]).split())
                if words > ROW_WORD_CAP:
                    self.fail(
                        "row-cap",
                        note,
                        i,
                        f"{words} words > {ROW_WORD_CAP}; a row says only whether this is the "
                        "right file — move detail into the leaf's abstract",
                    )
                # The row is *about* the doc named in its first cell; later links are cross-references.
                target = next(iter(WIKILINK.findall(cells[0])), None)
                leaf = self.notes.get(target.strip().rstrip("\\")) if target else None
                fm_status = leaf.frontmatter.get("status") if leaf else None
                if not fm_status:
                    continue
                text = " ".join(cells[1:]).lower()
                stated = [s for s in STATUSES if re.search(rf"\b{re.escape(s)}\b", text)]
                if stated and fm_status not in stated:
                    self.fail(
                        "row-status-agrees",
                        note,
                        i,
                        f"row says {'/'.join(stated)} but {leaf.rel} declares status: {fm_status}",
                    )

    def check_glossary(self) -> None:
        glossary = self.notes.get(GLOSSARY)
        if glossary is None:
            return
        for target, line in glossary.links:
            self.fail("glossary-unlinked", glossary, line, f"links [[{target}]]; the glossary has no edges")
        for note in self.notes.values():
            for target, line in note.links:
                if target == GLOSSARY:
                    self.fail(
                        "glossary-unlinked",
                        note,
                        line,
                        "links [[GLOSSARY]]; name `GLOSSARY.md` in plain text instead",
                    )

    # ---------------------------------------------------------------- manifest

    def manifest_text(self) -> str:
        rows = []
        for note in sorted(self.notes.values(), key=lambda n: n.rel):
            if note.is_index or note.stem == GLOSSARY:
                continue
            fm = note.frontmatter
            # Skimmability is the whole point: a manifest that costs more to read than walking
            # the tree is worse than no manifest. Keep the leading terms and let grep on the
            # leaf's own `keywords:` line serve exhaustive search.
            terms = [t.strip() for t in fm.get("keywords", "").split(",") if t.strip()]
            keywords = ", ".join(terms[:MANIFEST_KEYWORDS])
            if len(terms) > MANIFEST_KEYWORDS:
                keywords += ", …"
            rows.append(
                f"| `{note.rel}` | {fm.get('status', '?')} | {fm.get('updated', '?')} "
                f"| {keywords} |"
            )
        return "\n".join(
            [
                "# Manifest — flat search index",
                "",
                "**Generated by `lint-tree.py --fix`. Do not edit by hand.**",
                "",
                "One row per design doc, from its frontmatter. This file is a search index, not part",
                "of the knowledge graph: it has no wikilinks and nothing links to it. Skim it when you",
                "do not yet know which topic owns a question — otherwise start from `DOCS.md` and walk",
                "the tree.",
                "",
                "| Doc | Status | Updated | Keywords |",
                "|-----|--------|---------|----------|",
                *rows,
                "",
            ]
        )

    def check_manifest(self, fix: bool) -> None:
        path = ROOT / MANIFEST
        want = self.manifest_text()
        have = path.read_text(encoding="utf-8") if path.exists() else None
        if want == have:
            return
        if fix:
            path.write_text(want, encoding="utf-8")
            print(f"regenerated {MANIFEST}")
        else:
            self.problems.append(
                ("manifest-fresh", f"{MANIFEST}  out of date; run ./lint-tree.py --fix")
            )

    # ------------------------------------------------------------------- run

    def run(self, fix: bool) -> int:
        self.load()
        self.check_tree()
        self.check_leaves()
        self.check_working_docs()
        self.check_rows()
        self.check_glossary()
        self.check_manifest(fix)

        if not self.problems:
            leaves = sum(1 for n in self.notes.values() if not n.is_index and n.stem != GLOSSARY)
            print(f"ok — {len(self.index_of_dir)} indexes, {leaves} leaves, tree intact")
            return 0

        by_check: dict[str, list[str]] = {}
        for check, message in self.problems:
            by_check.setdefault(check, []).append(message)
        for check in sorted(by_check, key=lambda c: -len(by_check[c])):
            hits = by_check[check]
            print(f"\n{check} ({len(hits)})")
            for message in sorted(hits):
                print(f"  {message}")
        print(f"\n{len(self.problems)} violation(s)")
        return 1


if __name__ == "__main__":
    sys.exit(Lint().run(fix="--fix" in sys.argv[1:]))
