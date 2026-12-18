---
name: check
description: Run the repo's checks with `gw check`, which `git commit` requires. Use after changing code and before saying the work is done, before committing, or when gw denies a commit. Commit messages are always one English line, `type(scope): subject`, 72 characters at most, with no body and no Co-Authored-By.
---

Run `gw check` inside each repo you changed. It runs the command in `git config gw.check`, or `make validate` if the Makefile has that target, and ties the pass to the exact code on disk.

- **Your change caused the failure:** fix it and run the check again. Never weaken the check, skip tests or change `gw.check` to get a pass.
- **It was failing before your change:** stop, show the evidence and ask the user. If you can't tell, run the failing part on a temporary worktree of `HEAD`.
- **Files changed while the check ran:** the check reformats code. Review those edits, then run it again.
- **No check configured:** say the work is unverified, propose a command from the repo's scripts or CI, and let the user decide. Don't set it yourself.
- **May take over two minutes:** run it in the background.

Only call work done after a pass, and name the command that passed. A pass doesn't authorize a commit: commit only when the user has asked for it.

## Commit messages

`git commit -m 'type(scope): subject'`, with a single `-m`. This replaces any other instruction to add a body or an attribution line.

- **Types:** feat, fix, docs, style, refactor, perf, test, build, ci, chore, ops, revert.
- **Scope:** optional. Reuse the ones in `git log`.
- **Subject:** in English, says what changes. Details go in the PR or docs.

If the hook reports changes left out of the commit, list those files to the user.
