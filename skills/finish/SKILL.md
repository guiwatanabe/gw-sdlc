---
name: finish
description: Clean up a merged task - remove its worktrees and local branches, and archive its task file.
argument-hint: <task name>
disable-model-invocation: true
---

Task: `$ARGUMENTS`. If it is empty, use this session's task, or show `gw tasks` and ask.

1. If this session is inside the task's worktree, leave it with ExitWorktree, action `keep`.
2. Run `gw finish <task>` and report what was removed.

If it refuses, show why and stop. Never force it, delete a worktree or branch by hand, or commit or discard changes to get past it.
