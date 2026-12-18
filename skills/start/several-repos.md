# Tasks that span repos

You coordinate: you plan, launch agents, keep the task file and talk to the user. You are the only one who edits the task file.

## Plan

Work out which repos are involved and what depends on what, from the code and any skill that covers the chain. This is always a larger plan, and one approval covers all of it. On top of the usual content, it has:

- **Repos:** what changes in each, and why it's needed there.
- **Contract:** everything that crosses between repos, precise enough to build both sides without talking: routes, parameters, fields with type and nullability, errors, table columns. Say what happens at the edges, such as null, zero and empty. Include one example payload for each shape.
- **Order:** what can be built in parallel, and the order to release in. Prefer additive changes. Renaming or removing something in use takes separate releases: add the new one, move its users, then remove the old one.

Put the contract in the task file under `## Contract`, after **Plan**.

## Workspaces

After approval, run `gw add <task>` in each of the other repos. It creates the same branch there and adds the repo to the task file. If this session is inside a worktree, leave it with ExitWorktree, action `keep`, so that agents can write in all of them.

## Build

Launch one `gw-sdlc:builder` agent per repo whose part is more than a handful of edits, at most three at a time. Give each one the task file path, its worktree and which part of the plan is its own. Make a smaller part yourself, in its worktree with absolute paths, and finish it with a passing `gw check`. Build in parallel whenever the contract is enough to work from. Wait for a repo only if another needs its real output, such as generated code.

After each report, update **Progress** in the task file. Run `gw check` in that worktree yourself: if it says the code already passed, the report holds. If the repo has no check, tell the user at the end that it is unverified.

**If an agent is blocked**, let the others finish, then ask the user one question that covers everything: what is blocked, why, your proposal, and which repos it affects. A contract change always needs the user's approval. Then update the contract, and send the change only to the affected agents with SendMessage, or to new ones if they are gone.

## Review

When every repo passes, launch one `gw-sdlc:reviewer` agent with the task file path and nothing about what you expect. Check each finding against the code yourself.

- **Real problems:** send them to that repo's builder, or fix them yourself if you made that part, then have the reviewer look again at what changed. If problems remain after two rounds, stop and show them to the user.
- **Contract problems:** ask the user, as above.

## Finish

Set `Status: ready to commit` and stop. Show the user:

- each repo: what changed and its check result
- the contract, and that the reviewer confirmed both sides, or what it couldn't confirm
- that the repos were not run together, if they weren't
- the release order, with the scripts and settings the user has to run and when

Once the user approves, commit each repo in release order, staging and then committing as separate `git -C <worktree>` calls. Then set `Status: committed`, and replace what is now out of date in **Progress** with the commits and the release order. Stop there: pushing, PRs, merging, deploying and database scripts are the user's.
