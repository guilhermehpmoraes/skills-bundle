---
name: branch-manager
description: Manage Git branches with git-flow in configured repositories. Use before editing in a git-flow repository and when asked to start or finish features, bugfixes, releases or hotfixes, or publish their results.
---

# Branch Manager

Use git-flow for branch creation, merging, tagging and deletion. Respect the configured production and development branch names and prefixes, rather than assuming names. The user's established convention is production `main`, development `sandbox`, and `feature/`, `bugfix/`, `release/`, `hotfix/` prefixes.

## Authorization and constraints

The user authorizes git-flow start and finish commands and, immediately after a successful finish, pushing the development branch; for a release or hotfix, also pushing the production branch and the tag created by that finish, in that order. Existing sandbox and approval requirements still apply. Never push work branches or other tags, or force push. Never manually create, merge, tag or delete branches to imitate git-flow. Use Git inspection, fetch, fast-forward-only pull, and the authorized pushes as needed. Set `GIT_MERGE_AUTOEDIT=no` for each start and finish.

## Mandatory Git Flow gate

This gate takes precedence over every other instruction in this skill. Before any task-specific work in a repository, run only these read-only checks:

- `git rev-parse --show-toplevel`
- `git flow version`
- `git config --local --get-regexp '^gitflow\.'`

Do not read project files or repository instructions, inspect status or history, fetch, plan the task, run tests, or edit anything until the gate passes. A branch name such as `main` or `sandbox` does not prove Git Flow is initialized. Only this repository's local Git Flow config counts; global config and another repository's setup do not.

Treat Git Flow as initialized only when the `git flow` command is available and the repository-local config contains the production and development branch keys plus the feature, bugfix, release, hotfix, and version-tag prefix keys. Respect the configured values; an empty version-tag prefix is valid.

If the repository-local config is missing or incomplete, stop and ask the user whether they want Git Flow initialized in this repository. Wait for a clear yes before doing any other work in that repository. If the user says no, stop the requested task. If the answer is unclear or absent, wait. Do not infer consent from urgency, task size, prior conventions, or silence.

If the `git flow` command is unavailable, stop and tell the user the CLI must be installed before this repository can be initialized; do not use plain Git commands as a substitute. After the CLI is available, repeat the gate.

After the user approves initialization, verify `origin` and the local production and development branches, configure production as `main`, development as `sandbox`, the standard prefixes, and an empty version-tag prefix, then run `git flow init -d`. Stop if prerequisites are missing or initialization fails. Continue task-specific work only after verifying the repository-local Git Flow config is complete.

| Excuse | Required response |
|--------|-------------------|
| “I’ll only inspect status or source first.” | Stop; those checks happen after the gate. |
| “The change is small or urgent.” | Stop; urgency and task size do not bypass the gate. |
| “The branch names look standard.” | Stop; branch names do not prove repository-local Git Flow config. |

**Red flags — stop:** reading `AGENTS.md`, checking `git status`, opening source files, running tests, or drafting a plan before asking when Git Flow is not initialized.

## Pre-check and work branches

After the gate passes, check `git rev-parse --abbrev-ref HEAD`, `git status --short`, and `git config --local --get-regexp '^gitflow\.'`. Read `gitflow.branch.master`, `gitflow.branch.develop`, and `gitflow.prefix.*`.

On a configured feature, bugfix, release or hotfix branch, work there and identify it. On any other branch, before editing, sync the base branches below and start a bugfix for a bug fix or a feature for other work, using a short English kebab-case name. In plan mode include that as the first step and execute it after plan approval. Uncommitted changes may follow the new branch: never stash or discard them; stop if Git cannot switch safely.

## Sync before start and finish

Run `git fetch origin`. For each configured production and development branch, compare `git rev-list --left-right --count <branch>...origin/<branch>`. If equal or only locally ahead, continue. If only behind, use `git pull --ff-only` when checked out, otherwise `git fetch origin <branch>:<branch>`. If diverged, missing, or a fast-forward fails, stop and report; never merge or rebase to sync. Before retrying a finish rejected solely because a base branch is behind, sync again and retry only if the repository state permits it safely.

## Finish and conflicts

Before each finish, stop if `git status --short` shows any pending files; list them. Do not commit, stash or discard them. Sync first. Treat a nonzero exit, `Fatal:`, or merge conflict output as failure and do not push or proceed to later steps.

On conflict, stop immediately. Leave the state untouched, including no conflict resolution, abort, checkout, stash or reset. Report the merge, conflicted files from `git status --short`, and remaining finish and pushes. When the user resolves and commits and asks to continue, inspect the state and git-flow output first; resume the same finish only if git-flow supports it and the state permits it. If uncertain, stop and report rather than assume it can resume.

## Operations

For every branch lifecycle operation while Git Flow is enabled, run the exact corresponding `git flow` command listed below. State the exact command before running it and report that command with its outcome afterward. Never replace a Git Flow start or finish with `git switch`, `git checkout`, `git merge`, `git tag`, or manual branch deletion. The explicit Git commands for synchronization, authorized pushes, and verification elsewhere in this skill remain in effect.

- Feature: `git flow feature start <name>` / `git flow feature finish <name>`; push development after finish.
- Bugfix: `git flow bugfix start <name>` / `git flow bugfix finish <name>`; push development after finish.
- Release: `git flow release start vX.Y.Z` / `git flow release finish -m "vX.Y.Z" vX.Y.Z`; push development, production, then the new tag.
- Hotfix: `git flow hotfix start vX.Y.Z` / `git flow hotfix finish -m "vX.Y.Z" vX.Y.Z`; push development, production, then the new tag.

Do not use git-flow `-p`/`--push`. Stop at the first failed push. Verify the new tag on origin with `git ls-remote --tags origin vX.Y.Z`, including its target when possible. If rejected or missing, report the output; never force, delete or recreate it.

## Version selection

Before starting a release or hotfix, find the latest version tag reachable from production with `git describe --tags --abbrev=0 --match 'v*' <production>`. Inspect subjects since that tag on development, or the relevant work for a hotfix. A breaking change (`💥` or conventional type with `!`) means major, otherwise a `feat` means minor, otherwise patch; a hotfix always means patch. Propose and obtain the user's confirmation of the version before start. If no suitable tag exists or the version is ambiguous, ask rather than inventing one. Check for existing local and remote tags before starting.

## Chained requests and reporting

Execute requested steps in order; stop at the first failure or required version confirmation. For example, finish a clean feature, push development, propose the release version, then after confirmation start and finish the release and push development, production and its tag.

Report the current branch, each git-flow command and outcome, pushes, and any tag and its remote verification. If stopped, identify the point and remaining work.
