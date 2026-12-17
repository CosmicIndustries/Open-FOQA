# Rollback

| Point | Commit |
|---|---|
| Before event analysis (branch `fdlas-event-analysis`) | `b1ad188` |
| Before the docs files | `cce2cd0` |
| Before the timekeeping work | `ea3530a` |
| Before the FDLAS reframe (upstream Open-FOQA state) | parent of `4e16330` |

Undo one change: `git revert <commit>`. Inspect an older state: `git switch -c check <commit>`. Resetting `main` and force-pushing needs an explicit OK.

The event-analysis work is on branch `fdlas-event-analysis` and touches no existing module except the schema (three optional `flight_state` fields) and docs. To drop it before merge, delete the branch; after a squash merge, `git revert <merge commit>`.

The one-folder read lock is its own commit on that branch, after `a2d68c5`. To remove only the lock, `git revert` that commit; the analyzer then reads any path again and `tests/test_data_folder.py` goes with it.
