## Working alongside other sessions

Other sessions may work in this checkout at the same time. Guard against the collisions below; otherwise don't mention their work.

- **Ownership:** a handover's `Active:` line names who is working on the task, as tool and model, plus a short session label when two sessions of one tool could run at once. Set it when you start or resume a task, and to `none` when you stop. Update only handovers you are active on, and ask {{USER}} before changing a task someone else is active on. A task passes to you when {{USER}} says so, or when it is `Active: none`.
- **Before editing:** check `git status`. Don't revert, reformat or stage changes you didn't make, and ask {{USER}} before editing a file that has them.
- **Before committing:** review the index and unstage anything that doesn't belong; planning, scratch and test files from `.local/` never do. Stage only your own files, by explicit path. If the current branch is the `Branch:` of a task you are not working on, ask {{USER}} whether the commit belongs there.