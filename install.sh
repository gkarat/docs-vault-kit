#!/usr/bin/env bash
#
# docs-vault-kit installer — scaffold an index-tree docs vault into a target project.
#
#   ./install.sh <target-project-dir>
#
# Copies the docs/ vault skeleton and a path-correct obsidian-vault skill into the target,
# appends an idempotent pointer block to the target's CLAUDE.md, and validates the result.
# Refuses to touch an existing docs/ — remove it or pick another target.

set -euo pipefail

die() { echo "install: $*" >&2; exit 1; }

[ "$#" -eq 1 ] || die "usage: $0 <target-project-dir>"

command -v python3 >/dev/null 2>&1 || die "python3 is required (it runs the vault's lint-tree.py)"

KIT_DIR=$(cd "$(dirname "$0")" && pwd)
TEMPLATE="$KIT_DIR/template"
[ -d "$TEMPLATE" ] || die "kit template not found at $TEMPLATE"

[ -d "$1" ] || die "target directory does not exist: $1"
TARGET=$(cd "$1" && pwd)

VAULT="$TARGET/docs"
[ -e "$VAULT" ] && die "refusing to clobber existing $VAULT — remove it or pick another target"

SKILL_DEST="$TARGET/.claude/skills/obsidian-vault"

echo "Installing docs-vault-kit into $TARGET"

# 1. docs/ vault skeleton
cp -R "$TEMPLATE/docs" "$VAULT"
echo "  + $VAULT"

# 2. obsidian-vault skill, with the vault path substituted in.
# Done in Python (plain string replace) so a target path containing sed-special
# characters (&, |, \) can't corrupt the substitution.
mkdir -p "$SKILL_DEST"
cp -R "$TEMPLATE/claude-skill/obsidian-vault/." "$SKILL_DEST/"
find "$SKILL_DEST" -type f -print0 | while IFS= read -r -d '' f; do
  python3 -c 'import sys
f, vault = sys.argv[1], sys.argv[2]
s = open(f, encoding="utf-8").read()
if "{{VAULT_ROOT}}" in s:
    open(f, "w", encoding="utf-8").write(s.replace("{{VAULT_ROOT}}", vault))
' "$f" "$VAULT"
done
echo "  + $SKILL_DEST (vault path substituted)"

# 3. idempotent CLAUDE.md pointer block
CLAUDE="$TARGET/CLAUDE.md"
MARK_START="<!-- docs-vault-kit:begin -->"
MARK_END="<!-- docs-vault-kit:end -->"
if [ -f "$CLAUDE" ] && grep -qF "$MARK_START" "$CLAUDE"; then
  echo "  = $CLAUDE already has the docs-vault-kit block — left as is"
else
  {
    printf '\n%s\n' "$MARK_START"
    printf '## Design docs vault\n\n'
    printf 'Design and current-state notes live in `docs/`, kept as a strict index tree.\n'
    printf 'Read `docs/DOCS.md` for the invariants and the topic map before touching the vault,\n'
    printf 'and run `docs/lint-tree.py --fix` before reporting any vault work done.\n\n'
    printf '@docs/DOCS.md\n'
    printf '%s\n' "$MARK_END"
  } >> "$CLAUDE"
  echo "  + docs-vault-kit block appended to $CLAUDE"
fi

# 4. validate the freshly installed vault + generate MANIFEST.md
python3 "$VAULT/lint-tree.py" --fix >/dev/null || die "lint failed on freshly installed vault (unexpected — please report)"
echo "  + lint passed; $VAULT/MANIFEST.md generated"

cat <<EOF

Done. Next steps:
  1. Skim docs/DOCS.md — the invariants and the topic map.
  2. Delete the example topic once you've read it — remove the folder AND its row
     in docs/DOCS.md's topic table, then re-lint:
       rm -r "$VAULT/example"
       \$EDITOR "$VAULT/DOCS.md"   # delete the EXAMPLE row
       python3 "$VAULT/lint-tree.py" --fix
  3. Add your first topic with the obsidian-vault skill (now under .claude/skills/).
  4. (Optional) Surface the vault in Obsidian — see the kit README "Obsidian" section.
EOF
