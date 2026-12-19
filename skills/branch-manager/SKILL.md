---
name: branch-manager
description: Manage Git branches with git-flow in configured repositories. Use before editing in a git-flow repository and when asked to start or finish features, bugfixes, releases or hotfixes, or publish their results.
---

# Branch Manager

Use git-flow for branch creation, merging, tagging and deletion. Respect the configured production and development branch names and prefixes, rather than assuming names. The user's established convention is production `main`, development `sandbox`, and `feature/`, `bugfix/`, `release/`, `hotfix/` prefixes.

## Authorization and constraints

The user authorizes git-flow start and finish commands and, immediately after a successful finish, pushing the development branch; for a release or hotfix, also pushing the production branch and the tag created by that finish, in that order. Existing sandbox and approval requirements still apply. Never push work branches or other tags, or force push. Never manually create, merge, tag or delete branches to imitate git-flow. Use Git inspection, fetch, fast-forward-only pull, and the authorized pushes as needed. Set `GIT_MERGE_AUTOEDIT=no` for each start and finish.

## Pre-check and work branches

Before planning or editing, check `git rev-parse --abbrev-ref HEAD`, `git status --short`, and `git config --get-regexp '^gitflow\.'`. Read `gitflow.branch.master`, `gitflow.branch.develop`, and `gitflow.prefix.*`. If git-flow is not initialized, do not initialize it without asking. If the user approves initialization, verify `origin` and the local production and development branches, configure main, sandbox, the standard prefixes and an empty version tag prefix, and use `git flow init -d`. Stop if prerequisites are missing.

On a configured feature, bugfix, release or hotfix branch, work there and identify it. On any other branch, before editing, sync the base branches below and start a bugfix for a bug fix or a feature for other work, using a short English kebab-case name. In plan mode include that as the first step and execute it after plan approval. Uncommitted changes may follow the new branch: never stash or discard them; stop if Git cannot switch safely.

## Sync before start and finish

Run `git fetch origin`. For each configured production and development branch, compare `git rev-list --left-right --count <branch>...origin/<branch>`. If equal or only locally ahead, continue. If only behind, use `git pull --ff-only` when checked out, otherwise `git fetch origin <branch>:<branch>`. If diverged, missing, or a fast-forward fails, stop and report; never merge or rebase to sync. Before retrying a finish rejected solely because a base branch is behind, sync again and retry only if the repository state permits it safely.

## Finish and conflicts

Before each finish, stop if `git status --short` shows any pending files; list them. Do not commit, stash or discard them. Sync first. Treat a nonzero exit, `Fatal:`, or merge conflict output as failure and do not push or proceed to later steps.

On conflict, stop immediately. Leave the state untouched, including no conflict resolution, abort, checkout, stash or reset. Report the merge, conflicted files from `git status --short`, and remaining finish and pushes. When the user resolves and commits and asks to continue, inspect the state and git-flow output first; resume the same finish only if git-flow supports it and the state permits it. If uncertain, stop and report rather than assume it can resume.

## Operations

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
