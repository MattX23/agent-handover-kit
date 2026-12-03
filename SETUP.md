# Setting up agent-handover-kit

These instructions are for the AI coding agent (Claude Code or Codex) that the user has asked to set the kit up in a project. Follow the steps in order. Explain each change before making it, and change nothing until the user approves the dry run in step 4.

`<kit>` below is the folder containing this file. `<project>` is the root of the user's git repository.

## 1. Read the kit

Read `README.md`, every file in `rules/` and `install.py`, so you can explain what will change and answer questions about it.

## 2. Check the project

Check, and note for the user:

- `<project>` is a git repository and `python3` runs.
- Whether `AGENTS.md` and `AGENTS.override.md` exist at the root, and whether `AGENTS.override.md` is tracked (`git ls-files --error-unmatch AGENTS.override.md`).
- Whether `.local/` exists. If it exists without `.local/tools/config.json`, the kit did not create it: stop and ask the user what to do with it.
- Whether this is an update: `.local/tools/config.json` exists. If so, go to "Updating" below.
- Whether you can read your own plan usage and context use, through a tool or command available to you. Say what you found; the rules cover both cases.

## 3. Ask the user

Ask these in one message, with the defaults shown, so the user can answer briefly:

1. **Name:** what agents should call them in handovers, such as their first name.
2. **Tools:** Claude Code, Codex, or both in this project.
3. **Orchestration:** do they want a stronger model to plan and review while a cheaper model implements through subagents (for example Opus with Sonnet in Claude Code, or one Codex model managing another)? Default: no. It adds rules and a brief template, and can be added later.
4. **Base branch:** propose the one `git symbolic-ref refs/remotes/origin/HEAD` gives, or `origin/main`.
5. **Usage thresholds:** default: wrap up at 90% of a plan limit or 80% of the context window, and stop at 95%.
6. **Claude Code only:** the kit adds a SessionStart hook to the project's `.claude/settings.local.json`, because Claude Code does not read `AGENTS.override.md` by itself. Skip it if they already load that file another way.

## 4. Dry run, then install

Run the installer with their answers and `--dry-run`:

```sh
python3 <kit>/install.py --project <project> --user "<name>" --tools <claude|codex|both> [--orchestration] [--base <ref>] [--plan-warn 90] [--plan-stop 95] [--context-warn 80] [--no-claude-hook] --dry-run
```

Show the user the list of changes and any notes, and explain anything they ask about. When they approve, run the same command without `--dry-run`.

If the installer refuses (an `.local/` it did not create, a tracked `AGENTS.override.md`, damaged kit markers or invalid settings JSON), tell the user its message and ask what they want. Don't work around it.

Then tell the user:

- **Claude Code:** the rules load from the next session onwards. Running `/hooks` lists the new hook.
- **Codex:** Codex reads `AGENTS.override.md` from the next session onwards. In each folder, Codex reads `AGENTS.override.md` *instead of* `AGENTS.md`, so the rules tell it to read `AGENTS.md` too.

## 5. The handover drill

The drill proves that a fresh session can continue a task from the handover alone. It is read-only for the project.

1. Create `.local/work/kit-drill/HANDOVER.md` from `.local/tools/HANDOVER_TEMPLATE.md`:
   - Title: Kit handover drill. Branch: the current branch. `Done when:` both steps below are recorded.
   - Goal: step 1, list the project's top-level folders with a few words on what each holds; step 2, count the project's test files and record the count and the exact command used.
2. Do step 1 only and record the result under Current state. Write step 2, with the exact command, as the next action. Set `Active: none` and the `Updated:` line, then run `python3 .local/tools/work_status.py`.
3. Ask the user to open a new session in this project (in the other tool, if they use both) and say only: **"Continue the kit-drill task."**

The drill passes when that session finds the task, completes step 2 from the handover without asking what to do, records the result, and then asks whether to archive the finished task. The user should agree, which also tests archiving.

If it fails, the usual cause is that the new session did not load the rules. In Claude Code, check that the hook is listed in `/hooks` and that `.local/tools/claude-session-start.sh` is executable. In Codex, ask the new session which instruction files it loaded. Fix the cause and repeat from step 3.

## 6. Report

Tell the user what was installed, the drill result, and that `README.md` covers day-to-day use, updates and removal.

## Updating

The user has pulled a newer kit, or wants to change an option.

- **Same options:** run `python3 <kit>/install.py --project <project> --update --dry-run`, show the changes, then run it without `--dry-run` on approval.
- **Changed options:** ask the questions in step 3 again (offer the saved answers from `.local/tools/config.json` as defaults), then follow step 4. A full command line replaces all saved options.

Updates rewrite only the kit block in `AGENTS.override.md` and the kit's files in `.local/tools/`. Task folders, the archive and text outside the kit markers are untouched. No drill is needed after an update.

## Uninstalling

1. Run `python3 <kit>/install.py --project <project> --uninstall --dry-run` and show the user the changes and notes.
2. On approval, run it without `--dry-run`.
3. The installer leaves `.local/` in place. Tell the user it holds their handovers and ask whether to delete it. Delete it only if they say yes in this session, then run the uninstall command once more to remove its git exclusion.

Tell the user the rules stop applying from the next session.
