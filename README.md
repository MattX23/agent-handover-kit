# agent-handover-kit

Keeps AI coding work on track across sessions, usage limits and tools. Works with Claude Code, Codex, or both.

## The problem

The state of the work lives in the conversation. When a chat is compacted, hits a usage limit or ends, the next session starts from nothing, and you copy feedback back and forth by hand.

## What it does

- **A task folder per piece of work** in `.local/work/<task>/`, excluded from git. Its `HANDOVER.md` holds the current state, decisions, check results and the single next step. Agents keep it current without being asked, so any new session continues from that file alone.
- **Files, not pasted text.** Plans, briefs and reviews live in the task folder. You tell an agent "read X and do it".
- **A status script** that lists tasks and flags ones that look finished, stale, too large, or files left loose.
- **Usage-limit rules.** Near a limit the agent writes the handover and stops cleanly, so a cut-off loses nothing.
- **Ownership rules,** so parallel sessions don't overwrite or commit each other's work.
- **Optional orchestration:** a stronger model plans and reviews, an orchestrator gates each part, and a cheaper model implements from a brief that leaves it no design decisions.
- **Optional cross-tool rules** when Claude Code and Codex share the work: handing over, and reviews answered finding by finding.

## What it isn't

- **The agents don't talk to each other.** You still start each turn; everything they need is in a file, not your clipboard.
- **Not a task tracker.** It records where each piece of work stands. For a backlog, use something like [Beads](https://github.com/steveyegge/beads) or [Backlog.md](https://github.com/MrLesk/Backlog.md) alongside it.

## Requirements

git, `python3` and Claude Code and/or Codex. Nothing to install.

## Set up a project

1. Clone this repository anywhere, for example:

   ```sh
   git clone https://github.com/MattX23/agent-handover-kit.git ~/Code/agent-handover-kit
   ```

2. Open your project in Claude Code or Codex and say:

   > Read SETUP.md in ~/Code/agent-handover-kit and set this project up.

The agent asks which tools you use and a few other questions, shows you a dry run, installs only the parts that apply, and runs a short drill to prove that a fresh session can pick up a task from the handover alone.

## Day to day

| You want to | Say |
|---|---|
| Start work | Just ask. The agent creates a task folder when the work will outlive the session. |
| Resume | "Continue the `<task>` task." |
| Stop cleanly | "Update the handover and stop." |
| Switch tools | In the other tool: "Continue the `<task>` task." |
| Plan for an implementer | "Plan `<work>` as a task, with a brief per part for `<model>`." |
| Orchestrate | "Run part A from `<brief file>` with `<model>`, gate it, and stop." |
| Review | "Review the `<task>` branch and write `REVIEW-<topic>.md` in its folder." |
| Tidy up | Agents ask before archiving finished tasks; say yes or no. |

## What gets installed

- `.local/` with `work/`, `archive/` and `tools/` (status script, handover and brief templates, `config.json`).
- The rules, in a marked block in `AGENTS.override.md` at the project root. Codex reads this file itself; in each folder it reads it instead of `AGENTS.md`, so the rules tell it to read `AGENTS.md` too.
- For Claude Code: a SessionStart hook in `.claude/settings.local.json` that loads `AGENTS.override.md`.
- `.local/`, `AGENTS.override.md` and `.claude/settings.local.json` are added to `.git/info/exclude`, so nothing reaches git.

Nothing else in the project changes. The installer refuses, and the agent asks you, if it finds an `.local/` it didn't create or a tracked `AGENTS.override.md`.

## Update

Run `git pull` in the kit, then tell your agent: "Update agent-handover-kit in this project, following SETUP.md." It reuses your saved answers, shows a dry run, and replaces only the kit's block and tools. Task folders are never touched.

## Remove

Tell your agent: "Uninstall agent-handover-kit from this project, following SETUP.md." Or run it yourself, adding `--dry-run` first to see the changes:

```sh
python3 ~/Code/agent-handover-kit/install.py --project . --uninstall
```

It removes the kit's rules from `AGENTS.override.md` (deleting the file if nothing else is in it), the hook from `.claude/settings.local.json`, and the kit's lines in `.git/info/exclude`. It leaves `.local/` and its handovers, and keeps `.local/` excluded from git while it exists. Delete `.local/` yourself when you no longer need it, then run the command again to remove that last exclusion.

## Limitations

- **macOS and Linux only.** The Claude hook is a bash script and the kit calls `python3`. Windows users would need WSL.
- **One project at a time.** Each project gets its own setup.
- **Git worktrees** each get their own `.local/`, because excluded files aren't shared between worktrees. Keep a task's handover in the checkout where you work on it.
- **Instruction size.** Claude Code's hook loads the rules whole up to 9,000 characters and otherwise tells Claude to read the file. Codex stops reading instruction files beyond 32 KiB by default (`project_doc_max_bytes`). The installer warns about both.
- **Merge detection** spots branches merged with a merge commit, and branches deleted after merging. A squash or fast-forward merge is only noticed once the branch is deleted.
- **Dropping Claude Code** (rerunning setup for Codex only) leaves the hook entry in `.claude/settings.local.json`; remove that entry by hand.
- **Tool details change.** The orchestration rules name general behaviour (how each tool starts subagents and chooses their model). Check them against your version.

## Licence

MIT. See [LICENSE](LICENSE).
