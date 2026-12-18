---
name: pr
description: Open a draft pull request for the current branch, or for each repo of a task, following the standard title and body. Commits leftover changes through the gate, shows a preview and pushes only after approval.
argument-hint: "[task name, default = current branch]"
disable-model-invocation: true
---

Open PRs for: `$ARGUMENTS`

If it names a task, its repos are the worktrees listed in its task file. Otherwise it is the current repo and branch. PRs need the [GitHub CLI](https://cli.github.com): if `gh auth status` fails, or `gh repo view --json url` can't find the repo on GitHub, say so and stop before changing anything.

**Several repos:** go one repo at a time, in the release order from the task file, or the order the others depend on. Finish one PR, link shown, before starting the next.

## 1. Commit what is left

If `git status` shows changes, list them. Commit them following the gw-sdlc:check skill: the gate and the message standard apply. Running this command is the request to commit. Stage files by name, never with `git add -A` or `.`, and ask first about anything that looks unrelated to the task, generated, or secret, such as `.env`.

On the default branch, or on the target branch itself, stop: the work needs its own branch.

## 2. Check for an open PR

`gh pr view <branch> --json url,state`. If one is open, show its link and move to the next repo. Don't edit it.

## 3. Ask

Ask, in one go:

- **Target branch:** offer `dev` if `origin/dev` exists, then the default branch.
- **Review first:** whether to run `/gw-sdlc:pr-review` on the branch before opening. If yes, run it against the chosen target and show the report. If it finds problems, ask whether to fix them first or open the PR anyway.

## 4. Draft

Read the commits and the diff against the chosen target, the task file if `gw tasks` lists one for this branch, and the issue (`gw issue <id>`) if there is one.

**Title:** one English line, `type(scope): subject (ISSUE-ID)`, 72 characters at most, same types as commit messages. Leave out the id if there is no issue.

**Body,** in English, in this order. An empty section is one line, such as "None".

```
## Summary
<what this does and why, in a short paragraph>

## Issue
<link or id, or "None">

## What changed
- <behavior, not files>

## Breaking changes
<what breaks, who is affected, release order; or "None": say what was checked>

## Testing
- <the check that passed, with its command>
- <what was tested by hand, and what wasn't>

## Risks
- <what could go wrong after merging, and what to run or set when deploying>
```

For a task across repos, add `## Related` with the PRs already opened for it, and its place in the release order.

Never put secrets, `.env` values or personal data in the body.

## 5. Preview

Show the repo, `branch → target`, that it will be a draft, the commits, the title and the body exactly as they will be sent. Ask for approval and stop until a clear yes. If the user asks for changes, show the new preview and ask again.

## 6. Open

Only after the yes:

1. `git push -u origin <branch>`. If it is rejected, show why and stop: never force-push or rebase to get past it.
2. `gh pr create --draft --base <target> --head <branch> --title '<title>' --body-file <file>`, with the body in a temporary file outside the repo.

Add reviewers, labels or assignees only if the user asked for them. Never mark the PR ready, merge it, or watch CI.

Show the link. If there is a task file, add the PR link under **Progress** and set `Status: PR open` once every repo has one.
