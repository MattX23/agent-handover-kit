## Working across Claude Code and Codex

Both tools follow this file and share `.local/`. Neither can see the other's conversation, memory or settings, so anything the other needs goes in the task folder.

- **Handing over:** when you stop with work left, whether at a usage limit, at the end of a part or because {{USER}} asks, set `Active: none` and write a next action the other tool can start without asking. {{USER}} then tells the other tool to continue the task.
- **Reviews:** a review by one tool is a file in the task folder, such as `REVIEW-<topic>.md`. The author answers each finding in that file: fixed (with the commit), disputed (with evidence) or deferred (with where it is recorded). Judge each finding on its evidence, not on which tool raised it.
- **Prompts for the other tool** are files too, written to work for either tool's models.
- Keep shared rules in this file, not in either tool's own memory, so both stay in step.