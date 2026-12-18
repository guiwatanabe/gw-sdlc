# gw-sdlc

A Claude Code plugin that keeps an agent honest through the development cycle.

| Command | What it does |
|---|---|
| `/gw-sdlc:start <issue or description>` | Creates a worktree, plans the task with you, then builds it until checks pass. With a task name, resumes it |
| `/gw-sdlc:check` | Runs the repo's checks. Claude also uses it on its own |
| `/gw-sdlc:tidy [path or range]` | Proposes cleanups to the branch's changes and applies the ones you approve |
| `/gw-sdlc:pr-review [PR or branch]` | Reviews a PR, or your branch before you open one, and reports in chat |
| `/gw-sdlc:pr [task]` | Opens a draft PR for the branch, or one per repo of a task, after showing you a preview |
| `/gw-sdlc:finish <task>` | Removes a merged task's worktrees and local branches, and archives its task file |

## Tasks

`/gw-sdlc:start` creates a branch `type/slug`, a worktree in `~/.gw/worktrees/<repo>/<task>`, and a task file in `~/.gw/tasks/<task>.md` so another session can resume. Claude writes no code until you approve the plan, and stops before committing.

When a task spans several repos, the plan also fixes the contract between them and the release order. One approval covers all of them. Pushing and PRs wait for `/gw-sdlc:pr`; merging and deploying stay with you.

`gw finish` refuses if there are uncommitted changes or work not in the base branch. To drop a task you won't merge, remove its worktree and branch yourself.

## PR review

`/gw-sdlc:pr-review 42` reviews a PR; with no argument it reviews the current branch against its base. It only reads: it never checks out the PR, runs its code or writes to GitHub. Uncommitted changes aren't reviewed.

## Opening PRs

`/gw-sdlc:pr` shows a draft title and body (`type(scope): subject (ISSUE-ID)`) and pushes only after you approve. It never force-pushes, marks a PR ready or merges.

## Commits

Claude can't run `git commit` until the repo's checks pass on the exact code on disk. Any edit after a pass needs a new one. Messages are one line, `type(scope): subject`, up to 72 characters, with no body or trailers. Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `ops`, `revert`.

## Settings

All of them are git config, so nothing is added to your repos.

| Setting | Example | Without it |
|---|---|---|
| `gw.issue` | `git config --global gw.issue 'linear issue view {id}'` | You paste the issue |
| `gw.setup` | `git config gw.setup 'npm ci'` | Dependencies aren't installed |
| `gw.check` | `git config gw.check 'npm run lint && npm test'` | `make validate`, if the Makefile has it |

Set `GW_HOME` to use a folder other than `~/.gw`.

## Install

Needs Python 3.9+ and git 2.38+. In Claude Code:

```
/plugin marketplace add guiwatanabe/gw-sdlc
/plugin install gw-sdlc@gw-sdlc
```

To try a local copy: `claude --plugin-dir /path/to/gw-sdlc`.

## Limits

- It guards against an agent forgetting, not against one working around it: `bash -c`, scripts and git aliases that commit aren't detected.
- Files ignored by git, such as `.env`, don't invalidate a pass.
- To let Claude read worktrees and task files without asking, add `/Users/you/.gw` to `permissions.additionalDirectories` in `~/.claude/settings.json`.

## Develop

`make validate` runs the tests and validates the plugin.

## License

MIT
