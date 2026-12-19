## Git branches (git-flow)

- In a repository where `gitflow.branch.develop` is configured, check the current branch when planning and before editing files. If it does not use a configured feature, bugfix, release, or hotfix prefix, follow the `branch-manager` skill and start a feature or bugfix before making changes.
- Manage branches only with git-flow, as described in the `branch-manager` skill.
- The user authorizes pushing the configured development branch after a git-flow finish; after a release or hotfix finish, also push the configured production branch and the tag just created, in that order. Never push work branches. Sandbox and approval requirements still apply.
