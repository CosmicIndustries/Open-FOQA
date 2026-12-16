# Rollback

| Point | Commit |
|---|---|
| Before the docs files | `cce2cd0` |
| Before the timekeeping work | `ea3530a` |
| Before the FDLAS reframe (upstream Open-FOQA state) | parent of `4e16330` |

Undo one change: `git revert <commit>`. Inspect an older state: `git switch -c check <commit>`. Resetting `main` and force-pushing needs an explicit OK.
