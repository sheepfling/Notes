# Moving commits off `master`

A branch is a pointer to a commit. If the commits are still local, give the current tip a new branch name, then move `master` back. The commits keep their original IDs.

## Commits not pushed

Start on local `master`. Fetch and inspect both sides before moving any branch.

```sh
git status --short --branch
git fetch origin
git log --oneline --left-right origin/master...master
```

In the simple case, every line in the log is marked `>`: these are local commits that belong on the feature branch. If there are any `<` lines too, the branches have diverged. Preserve the local tip on a feature branch and reconcile it with the updated remote separately.

```sh
git switch -c feature/my-work &&
  git branch -f master origin/master &&
  git push -u origin feature/my-work
```

```text
Before: A──B──C──D──E  master
           ↑
           origin/master

After:  A──B──C──D──E  feature/my-work
           ↑
           master, origin/master
```

`git branch -f` moves the local pointer without changing your working tree. It refuses if `master` is checked out in another linked worktree. Uncommitted changes are not included in the push.

If only the last three commits should move, use `git branch -f master <last-good-sha>` instead. `HEAD~3` is shorthand for three first-parent steps, not a count of all reachable commits. Inspect the history first; if you leave older local commits on `master`, a PR against `origin/master` may include them too.

## Commits already pushed to a shared branch

Prefer a revert. This example assumes the accidental commits form a contiguous, linear range at the remote tip. For interleaved work, identify and revert the individual commits. Merge commits require separate treatment.

From a clean working tree:

```sh
git fetch origin
git switch -c revert/accidental-work origin/master
git log --oneline --graph --decorate -15

good=REPLACE_WITH_LAST_GOOD_COMMIT_SHA
git log --oneline "$good"..HEAD
```

Once that range contains only the commits you want to undo:

```sh
git revert --no-commit "$good"..HEAD &&
  git commit -m "Revert changes committed directly to master" &&
  git push -u origin revert/accidental-work
```

Open the revert PR. After it merges, branch from the updated `origin/master` and revert the actual revert commit on `master`:

```sh
git fetch origin
git switch -c feature/my-work origin/master
revert_commit=REPLACE_WITH_MERGED_REVERT_COMMIT_SHA
git revert "$revert_commit" &&
  git push -u origin feature/my-work
```

If the revert PR was squash-merged, use the squash commit only if it contains just the revert. The original commits are still ancestors of `master`, so branching at their old tip won't reintroduce the changes. Reverting the revert adds a new diff for the feature PR.

## Commits already pushed, and rewriting is safe

Use this only when rewriting is permitted and you've confirmed nobody relies on the existing remote history. A lease checks the remote tip; it cannot tell who has pulled it.

Fetch, inspect the exact tip you mean to replace, and select the last good commit:

```sh
git fetch origin
remote_tip=$(git rev-parse refs/remotes/origin/master)
good=REPLACE_WITH_LAST_GOOD_COMMIT_SHA
git log --oneline --graph --decorate "$good..$remote_tip"
```

From a clean working tree, branch at the inspected remote tip and publish the feature branch **first**. Run the final push only if these checks succeed.

```sh
git merge-base --is-ancestor "$good" "$remote_tip" &&
  git switch -c feature/my-work "$remote_tip" &&
  git push -u origin feature/my-work &&
  git ls-remote --exit-code origin refs/heads/feature/my-work
```

Verify the SHA printed by `ls-remote` matches `$remote_tip`. Then, still on the feature branch:

```sh
git branch -f master "$good" &&
  git push --force-with-lease=refs/heads/master:"$remote_tip" \
    origin refs/heads/master:refs/heads/master
```

The explicit lease refuses the rewrite if remote `master` moved since the inspected tip. If refused, stop and inspect the new history; don't refresh the lease and retry blindly.

Substitute `main` for `master` throughout if that's your default branch.

References: [git branch](https://git-scm.com/docs/git-branch), [git revert](https://git-scm.com/docs/git-revert), [git push](https://git-scm.com/docs/git-push).
