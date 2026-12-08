# When `scoop update` stalls: check the Git buckets

> Type: troubleshooting
> Status: needs-review
> Updated: 2026-12-08
> Tags: windows, scoop, git

If a Scoop update stops at a sign-in prompt or says local changes would be
overwritten, diagnose the bucket first. Scoop's buckets are Git repositories,
so the fix may be a URL, an access change, or a working-tree cleanup. These are
two different failures. Fixing one doesn't rule out the other.
[Source: Scoop's bucket guide](https://github.com/ScoopInstaller/Scoop/wiki/Buckets).

Run the examples in PowerShell. Bucket names, paths and output below are
illustrative.

## 1. Find the bucket that needs attention

Run `scoop bucket list`. Then point `$buckets` at the folder containing the
bucket checkouts. The default is shown below; change it for a custom installation.
[Source: Scoop folder layout](https://github.com/ScoopInstaller/Scoop/wiki/Scoop-Folder-Layout).

```powershell
$buckets = Join-Path $HOME 'scoop\buckets'
```

Check the remote and working tree independently. The probe reports only the
directory name and statuses, not repository URLs, credentials, or raw errors.

```powershell
$oldPrompt = $env:GIT_TERMINAL_PROMPT
$oldInteractive = $env:GCM_INTERACTIVE
try {
    $env:GIT_TERMINAL_PROMPT = '0'
    $env:GCM_INTERACTIVE = 'false'

    foreach ($bucket in Get-ChildItem -LiteralPath $buckets -Directory) {
        if (-not (Test-Path -LiteralPath (Join-Path $bucket.FullName '.git'))) {
            continue
        }

        $changes = git -C $bucket.FullName status --porcelain=v1 2>$null
        $localExit = $LASTEXITCODE
        git -C $bucket.FullName ls-remote --exit-code origin HEAD *> $null
        $remoteExit = $LASTEXITCODE

        [pscustomobject]@{
            Bucket = $bucket.Name
            Local = if ($localExit -ne 0) { 'Error' }
                    elseif ($changes) { 'Dirty' } else { 'Clean' }
            Origin = switch ($remoteExit) {
                0 { 'HEAD found' }
                2 { 'No HEAD advertised' }
                default { "Check failed (exit $remoteExit)" }
            }
        }
    }
} finally {
    $env:GIT_TERMINAL_PROMPT = $oldPrompt
    $env:GCM_INTERACTIVE = $oldInteractive
}
```

This doesn't fetch or change branches, files, or remotes. It makes network
requests and may consult cached credentials. `GIT_TERMINAL_PROMPT=0` suppresses
terminal prompts; `GCM_INTERACTIVE=false` suppresses Git Credential Manager
interaction. Neither disables a separately configured askpass helper, SSH
prompting, or network waits. Use Ctrl+C if a probe stops responding.
[Git environment variables](https://git-scm.com/docs/git#Documentation/git.txt-codeGITTERMINALPROMPTcode)
· [Git Credential Manager settings](https://github.com/git-ecosystem/git-credential-manager/blob/main/docs/environment.md#gcm_interactive)
· [`git ls-remote` exit codes](https://git-scm.com/docs/git-ls-remote).

## 2. If a bucket asks you to sign in

The last name printed by Scoop isn't proof of which repository caused the
prompt. Inspect the flagged bucket's configured URL and retry it directly:

```powershell
$bucket = Join-Path $buckets 'example-bucket'
git -C $bucket remote get-url origin
git -C $bucket ls-remote --exit-code origin HEAD
```

Do not paste the raw URL or error into a ticket without checking for embedded
credentials, private names, and paths. A canceled login prompt does not prove
your credentials expired: the URL could be wrong, the repository could have
moved or become private, or transport could be failing. A public control is
`git ls-remote --exit-code https://github.com/ScoopInstaller/Main.git HEAD`.

- **Expected private bucket:** verify the URL and access with the maintainer,
  then sign in through your normal credential helper.
- **Moved or retired bucket:** confirm the replacement or removal first.
  Back up any local changes before removing or re-adding a bucket.

## 3. If Git says local changes would be overwritten

Use the flagged directory, even if its filenames look disposable. A tracked
cache CSV is still a tracked file, not necessarily Scoop's download cache.

```powershell
git -C $bucket status --short --branch
git -C $bucket diff
git -C $bucket diff --cached
```

If local changes should be kept, stash them in **that one bucket**. If status
shows a merge or rebase in progress, stop and resolve that operation first.

```powershell
git -C $bucket stash push --include-untracked -m 'Before Scoop bucket update'
git -C $bucket stash list
git -C $bucket status --short
```

Check the stash succeeded and the bucket is clean before retrying
`scoop update`. The stash stays in that checkout, so save a separate backup
if you plan to remove or recreate it. Ignored files aren't included by
`--include-untracked`. To recover edits, use `git stash apply` on the
appropriate stash in that bucket or a separate worktree; it keeps the stash
available if applying conflicts. Long-lived manifest edits belong in a
separate worktree or your own bucket, not on top of the checkout Scoop updates.
[Source: Git stash documentation](https://git-scm.com/docs/git-stash).

**Finish:** rerun `scoop update` to refresh Scoop and its buckets. When that
works, run `scoop status` to see what still needs updating. Avoid resetting
every bucket or clearing your global Git credentials: a problem in one bucket
doesn't justify touching the others.
