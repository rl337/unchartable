---
name: github-plugin
description: Use the GitHub plugin for Unchartable repository operations, publishing commits, branches and pull requests instead of gh CLI. Applies when interacting with remote GitHub state, not ordinary local Git work.
---

# GitHub plugin preference

For this project, prefer the connected GitHub plugin over `gh` for remote reads
and writes. Discover its current tools before selecting a workflow. Local `git`
remains appropriate for status, diffs, commits and object verification.

- Use the plugin's authentication; do not require `gh auth login` or repair CLI
  credentials when the plugin can perform the requested operation.
- If a necessary capability is unavailable, explain the specific gap and use a
  suitable fallback within the user's authorization. Honour explicit tool choices.
- This preference does not authorize publishing, merging or messaging by itself.
  Continue already-authorized work without asking for the same permission again.

## Publishing local commits through the plugin

Prefer a native push capability if available. If using Git tree/commit/ref APIs:

1. Inspect the remote branch head and local pending history. Preserve unrelated
   remote work; do not replace a branch from a stale local snapshot.
2. Upload the intended committed changes, preserving paths, executable modes,
   file bytes and deletions. Exclude untracked/generated files unless explicitly
   included in the intended commit. Handle binary files with the appropriate API.
3. Verify each resulting tree SHA against the corresponding local tree before
   publishing. API-created commits may have new IDs because metadata differs;
   do not claim the original commit IDs were pushed.
4. Move the remote ref with the observed head as an expected-SHA lease and no
   force. On a lease conflict, inspect the new remote head before proceeding.
5. Confirm the remote head. Reconcile local history only after verifying tree
   equality and preserving the original commits on a backup branch. Prefer a
   normal fetch of the published objects. If exact objects cannot be obtained
   and verified, report local divergence rather than inventing or guessing refs.
6. Report what was published and any remaining local synchronization issue.

Keep sandbox/Git-metadata permissions distinct from GitHub authentication.
A working plugin does not grant local filesystem permissions. Respect approval
rejections and do not route around them with another tool.
