---
name: commit-message
description: Analyze all staged, unstaged, and untracked repository changes, group them into logical gitmoji-prefixed Conventional Commits, and create the commits when the user asks to commit or finish local changes. Also use for commit-message requests; when the user asks only to generate commit messages, report the proposed plan without mutating Git.
---

# Commit Message

Analyze the repository's complete local change set in one run, divide it into
cohesive commits, create every authorized commit, and report the result.

## Authorization

A request to commit, run `commit-message`, or finish local changes authorizes
local commits. A request only to generate, suggest, or review commit messages
does not: perform the analysis and report the plan, but do not change the index
or create commits. Never infer authorization to push.

## Capture the change snapshot

At the start, run these commands in order:

1. `git rev-parse --abbrev-ref HEAD`
2. `git status --short`
3. `git diff --staged --stat`
4. `git diff --stat`
5. `git ls-files --others --exclude-standard`

The snapshot covers staged changes, unstaged tracked changes, and untracked
files. If it contains no local changes, stop with `Nothing to commit.` Inspect
the full diffs and relevant untracked-file contents before clustering. Treat
the initial state as the snapshot for the entire run unless the working tree
changes during execution.

For an authorized commit run, normalize the index once with
`git restore --staged :/` after capturing the snapshot. Do not alter worktree
content. Build clusters from the complete snapshot, regardless of what was
initially staged.

## Plan logical commits

Put files in the same cluster only when they serve the same user-facing or
maintenance goal, share one dominant repository scope, and can be accurately
described by one specific subject. Split clusters when their scopes or intent
are unrelated, when optional tooling, prompts, documentation, or tests are not
required by another change, or when one cluster could be reverted independently.

Before mutating the index for a cluster, present the complete ordered plan. For
each cluster include its proposed gitmoji, `type(scope)`, subject, and file
list. If the snapshot changes before the first commit, rebuild it and recluster
once. If it changes again, stop and explain that concurrent changes prevent a
safe commit run.

Infer the type from the diff:

| Signal | Gitmoji | Type |
| --- | --- | --- |
| New endpoint, route, component, or public API | `✨` | `feat` |
| Bug fix, defensive change, or corrected logic | `🐛` | `fix` |
| Behavior-preserving restructuring | `♻️` | `refactor` |
| Test-only changes | `✅` | `test` |
| Documentation-only changes | `📝` | `docs` |
| Build configuration, dependencies, or packaging | `📦️` | `build` |
| CI workflow changes | `👷` | `ci` |
| Measurable performance optimization | `⚡️` | `perf` |
| Formatting or whitespace only | `🎨` | `style` |
| Revert of an earlier commit | `⏪️` | `revert` |
| Tooling, hooks, root configuration, instructions, prompts, or skills | `🔧` | `chore` |

Choose exactly one leading Unicode gitmoji from the dominant intent of the
staged diff. Use the table as the default mapping, but prefer a more specific
official gitmoji when the whole cluster clearly matches it: `💥` for a breaking
change, `🔒️` for a security or privacy fix, `🚑️` for a critical hotfix, `💚`
for repairing CI, `➕`/`➖` for adding or removing a dependency, `⬆️`/`⬇️` for
upgrading or downgrading dependencies, `🚚` for moving or renaming resources,
and `🔥` for removing code or files. The gitmoji expresses intent and does not
replace or change the independently inferred Conventional Commit type.

Read repository guidance and recent commit subjects to identify established
scopes. When the repository defines an allowed scope enum, use only that enum.
Otherwise choose the concise dominant component or area represented by the
cluster.

## Compose and create commits

Use this message structure:

```text
gitmoji type(scope): subject

- bullet summarising change #1
- bullet summarising change #2
```

For example: `✨ feat(api): add recipe analysis`.

Never add co-authorship or attribution trailers such as `Co-Authored-By:`,
`Generated with`, or tool signatures. End the message with the bullet body or,
when applicable, the `BREAKING CHANGE:` footer.

The subject must be imperative English, lowercase or sentence case, with no
trailing period. Keep the entire header, including the gitmoji and separating
space, at 100 characters or fewer. Always add a bullet body; keep each bullet
at 80 characters or fewer.

Use `💥`, add `!` after the scope, and add a `BREAKING CHANGE:` footer when the
diff drops or renames an exported symbol, changes a table or column name, or
changes an HTTP contract. Describe the migration impact in the footer.

For each cluster in planned order:

1. Stage exactly its paths with `git add -- <cluster paths>`.
2. Generate the final message from the staged diff.
3. Run `git commit`, passing the header and bullet body with `-m` arguments.
4. Capture the hash with `git rev-parse --short HEAD`.

If any commit fails, stop immediately, report the failure and current index
state, and do not attempt later clusters.

## Report

Report created commits as a flat list. Each line must contain the cluster
label, short hash, and final subject. If no commit was created, state why.

Never ask the user to stage files first. Include unstaged and untracked changes,
avoid vague mega-commits, and write all commit prose in English. Do not discard
work, stash, amend, rebase, force-push, or use `git reset --hard` or
`git checkout --`.
