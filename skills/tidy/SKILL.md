---
name: tidy
description: Review the branch's changes for redundant comments, duplication and needless complexity, propose cleanups, and edit only the ones the user approves.
argument-hint: "[path or git range, default = the branch against its base, plus uncommitted changes]"
disable-model-invocation: true
allowed-tools: Read, Grep, Glob, Edit, Bash(gw check), Bash(gw change), Bash(git diff *), Bash(git status *), Bash(git ls-files *)
---

Scope: `$ARGUMENTS`. If it is empty, run `gw change` and use `git diff <base>` with the base it prints, plus the untracked files in `git status --short`. This covers the branch's commits and the uncommitted changes. If `gw change` fails, use `git diff HEAD` and the untracked files instead.

Propose changes only inside the scope. Searching the rest of the repo for code to reuse is expected. Read each file in scope in full, skipping lockfiles and generated or vendored files. The repo's CLAUDE.md and any skill that covers the area win over the rules below.

## 1. Propose (read only)

Don't edit anything in this step. Find issues with these rules, list them and stop.

1. **Unnecessary comments.** Comments that restate the code, narrate the change ("added X", "now handles Y") or label obvious blocks. Keep only those that explain a non-obvious why: a constraint, a workaround, a gotcha. In long design notes, trim what the code already says. Measurements, benchmark numbers and dated results belong in docs or the PR, not in comments: flag every copy. Flag stale and commented-out code.
2. **Duplication.** For each helper, type or constant added in the scope, search the repo for an existing one to reuse. The same small helper created in several files belongs in the place the repo already uses for shared code. This includes test fixtures, stubs and factories copied into several test files, and near-copies with a different signature.
   - **Deliberate divergence:** if two copies differ on purpose (a comment says so, or they differ in signature, fields or meaning), don't propose merging them. List them under "needs your call" with the difference. Unrelated functions that share a name aren't duplication.
3. **Complexity.**
   - Nested `if`s: guard clauses with an early return.
   - Nested, long or chained ternaries: `if` with an early return, or a lookup map.
   - Single-use wrappers, pass-through functions, abstractions with one caller: inline them.
   - Needless intermediate variables, null checks the types already rule out, try/catch that only rethrows or swallows.

Behavior must not change: a cleanup that isn't clearly safe goes under "needs your call". Match the surrounding style and don't reformat unrelated lines.

List the findings grouped by rule, as `N. file:line: what, and the replacement in one line`, with a short before and after only when it isn't obvious. Then the "needs your call" list. If nothing is found, say so and stop.

Ask which items to apply: all, some by number, or none. Stop until the user answers.

## 2. Apply (only after approval)

Edit only the approved items. Then follow the gw-sdlc:check skill. Report one line per change (`file:line: what`), the check result, and any approved item you skipped with the reason.
