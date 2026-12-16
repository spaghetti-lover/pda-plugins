---
name: resolve-conflict
description: Bring the local main/master up to date with origin, then rebase the current branch onto it and resolve conflicts, so one run replaces pulling the base and the branch separately
disable-model-invocation: true
argument-hint: "[base branch, if not main/master]"
---

# Resolve conflicts

One run leaves both branches current: the local base branch matches its remote, and the current branch is rebased onto it with every conflict resolved, so its MR/PR can be merged and the user never pulls the base separately.

Use the user's invocation text as the arguments. In Claude Code this is
`$ARGUMENTS`; in Codex, use the text accompanying the skill invocation.
If the arguments name a branch, use it as the base. Otherwise detect the base from
`git remote show origin` (or `origin/HEAD`), which is usually `master` or `main`.

## Before rebasing

1. Stop and ask the user how to proceed if the base cannot be determined. If the current branch **is** the base, do only step 4 and report.
2. Run `git status`. If the working tree is dirty, set it aside with `git stash push -u -m "resolve-conflict-<branch>"`, note the entry's SHA from `git stash list --format='%H %gs'`, and after the rebase restore it with `git stash apply <sha>` and drop that entry; say that you did.
3. Create a backup branch at the current tip: `git branch <branch>-backup-prerebase`. Tell the
   user its name and SHA — it is their rollback if the rebase goes wrong.
4. **Update the local base.** `git fetch origin`, then bring the local `<base>` (if it exists) up to `origin/<base>`:
   - No local-only commits (`git rev-list origin/<base>..<base>` is empty): fast-forward it. `git branch -f <base> origin/<base>` when it is not checked out; when `git worktree list` shows it checked out elsewhere, `git -C <that worktree> merge --ff-only origin/<base>` if that tree is clean, otherwise report it and leave it.
   - Local-only commits: rebase them onto `origin/<base>` in a temporary worktree (`git worktree add <tmp> <base>`), resolving conflicts by the rules under Resolving, then `git worktree remove <tmp>`. Report those commits; never push the base.
5. Review what is about to collide:
   - `git log --oneline origin/<base>..HEAD` — your commits.
   - `git log --oneline HEAD..origin/<base>` — what landed upstream.
   - The files touched by both sides, which is where conflicts will be:
     `comm -12 <(git diff --name-only <merge-base>..HEAD | sort) <(git diff --name-only <merge-base>..origin/<base> | sort)`
   - Migration/schema directories on both sides, to catch duplicate numbering early.
6. Record a test baseline **before** touching anything: run the repo's test suite and note the
   result. Without it you cannot tell a rebase breakage from a pre-existing failure.

## Resolving

7. Run `git rebase origin/<base>`, so only commits already on the remote base enter the branch. For each conflict, read the surrounding code on **both** sides
   before editing — enough to know what each side was trying to do.
8. Resolve by intent, not by picking a side. Taking `--ours` or `--theirs` wholesale is almost
   always wrong when both sides changed real behaviour. The common hard case: upstream rewrote or
   moved the code your change lived in, so git shows your whole block as an addition. Then port
   only your *semantic* change into the new upstream structure, and drop your copy of the
   structure itself.
9. After resolving each file, grep it for leftover `<<<<<<<`, `=======`, `>>>>>>>` markers, and
   check that every symbol touched by the resolution still exists and is still used.
10. `git add` the resolved files and `git rebase --continue`. If a conflict is genuinely ambiguous
   — two plausible resolutions with different behaviour — stop and ask rather than guessing.

## Verifying

11. Re-run the test suite and compare against the step 6 baseline.
12. If a test now fails, do not assume it is your conflict resolution. Check out `origin/<base>`
    clean and run the same test there. A failure that reproduces on the base branch is
    pre-existing or environmental (network, containers, missing services) — say so explicitly and
    do not try to fix it. Only a failure unique to the rebased branch is yours.
13. If a test fails because upstream changed behaviour your branch depends on, fix it, then tell
    the user plainly: what upstream changed, what you did about it, and that the fix touches
    upstream behaviour inside their commit. Offer to split it into its own commit.
14. Run project-specific consistency checks that a rebase can silently break — schema/migration
    drift checks, lockfile or dependency checks, codegen. Distinguish new drift from drift that
    was already there.
15. Confirm no unrelated or local-only files rode along in the rebase:
    `git diff --name-only origin/<base>..HEAD`. Watch for lockfiles pointing at local paths,
    config holding credentials, editor/agent settings, and scratch files.

## Finishing

16. Force-push only with `--force-with-lease`, and only when the branch is **not** `main`,
    `master`, or the detected base. On any of those, stop and tell the user.
17. Report: where the local base moved (old and new SHA, and any local-only commits), the conflicts and how each was resolved, the test result against the baseline, any
    failure shown to be pre-existing, anything upstream changed that affected the branch, and the
    backup branch name.

Never run `git rebase --skip` — it silently drops a commit. Never `git add -A` during a rebase.
Never add a `Co-Authored-By` trailer or any other mention of the assistant to a commit message.
