---
name: close-the-worktree
description: Deterministic, fail-closed git worktree teardown (`ctw` / Close The Worktree) with primary-checkout guards, clean/merge/upstream/stash/lock preflight, repo pre-clean hook, and external-cwd removal.
---

# Close The Worktree (`ctw`)

Run this deterministic 5-step teardown workflow when asked to close a secondary linked Git worktree.

**Fail-Closed Contract:** Never fall back to `rm -rf`, `git worktree remove --force`, or `git branch -D` without explicit user authorization, and never assume an unverified branch is merged when offline.

## Step 1 — Identity & Primary-Repo Guard

```bash
git rev-parse --show-toplevel
git rev-parse --git-common-dir
git branch --show-current
git worktree list --porcelain
```

- Refuse immediately if the active checkout is the primary repository root or checked out on `main`.
- In an ephemeral remote sandbox with no linked secondary worktree, explain cleanly and suggest `ssc` instead.

## Step 2 — Fail-Closed Safety Preflight

STOP and report every blocking item if ANY check fails:
1. `git status --porcelain --ignore-submodules=none` is non-empty (staged, unstaged, untracked files, or dirty submodule state).
2. `git fetch origin main` fails (merge status unverified).
3. `HEAD` is neither an ancestor of `origin/main` (`git merge-base --is-ancestor HEAD origin/main`) nor cleanly pushed to upstream (`git rev-list --count @{u}..HEAD == 0`).
4. `git stash list` contains work belonging to this branch, or local servers/background tasks still hold files or ports inside the worktree.
5. An open `in-progress:*` queue issue is still locked to this branch.

## Step 3 — Repo-Specific Sandbox Cleanup (If Configured)

If the repository defines a worktree cleanup command (e.g. `dev.sh clean` / `dev.ps1 clean` to unlink junctions, clear build artifacts, release port slots, or drop temp indices), run it from inside the worktree and halt if it exits non-zero. Verify zero dangling symlinks/reparse points remain before Step 4.

## Step 4 — Safe Worktree & Branch Removal (From Primary Repo Root)

Execute removal with cwd outside the worktree (using `-c core.longpaths=true` for Windows compatibility):

- **If the worktree contains initialized Git submodules (e.g. `.rule0`):** First verify `git status --porcelain --ignore-submodules=none` is empty and the branch is verified merged. Do **not** run `git submodule deinit --all` from the linked worktree (in repos without `extensions.worktreeConfig`, `deinit` removes `submodule.<name>.url` from the shared primary `.git/config` and silently unregisters the submodule in the primary checkout). Instead, once clean + merged verification succeeds, pass `--force --force` so Git cleanly removes the worktree and its admin `modules/` dir without mutating the primary repo's `.git/config`:
  ```bash
  git -C "<main_repo_root>" -c core.longpaths=true worktree remove --force --force "<worktree_path>"
  ```
- **Otherwise (no submodules):**
  ```bash
  git -C "<main_repo_root>" -c core.longpaths=true worktree remove "<worktree_path>"
  ```
- Then prune:
  ```bash
  git -C "<main_repo_root>" worktree prune
  ```

If `<branch_name>` is non-empty and verified merged into `origin/main` in Step 2:
```bash
git -C "<main_repo_root>" branch -d "<branch_name>"
```
Otherwise retain the branch (never `-D` without explicit authorization).

## Step 5 — Post-Removal Verification

Run `git -C "<main_repo_root>" worktree list`, confirm `<worktree_path>` is gone, and report removed path, branch disposition (`deleted -d` vs. `retained`), repo cleanup notes, and `ssc` reminder.
