## Planning, implementing and reviewing with subagents

When {{USER}} asks for this split, a stronger model plans and reviews, an orchestrator runs the parts, and a cheaper model implements each part from a brief that leaves it no design decisions.

- **Plans and briefs are files** in the task folder. The planner writes the plan and one brief per part from `.local/tools/BRIEF_TEMPLATE.md`. {{USER}} passes a pointer to the file, never its text.
- **Name the model for every agent you start**, and start workers without the parent conversation so they work from the brief alone. Confirm which model actually runs. If you cannot start the named model, stop and give {{USER}} the brief to run in a separate session; never implement the part yourself instead.
- **Workers stop at their stop conditions** and report. They don't widen scope or make design decisions; a defect outside the brief is recorded, not fixed.
- **Gate each part** before the next: the orchestrator checks the result against the brief and runs the checks it lists. A failed gate gets a short fix-round brief. A part that has passed its gate is not rechecked later.
- **The planner reviews the finished whole** against the plan, in a file in the task folder, rating findings by their real effect on users.
- **Keep reading lean:** briefs name the handover sections a worker needs, found with `grep -n`; workers never read a large handover whole.

Tool notes, to check against your version: Codex starts subagents only when asked, so name the worker model in the request and check the running agents (for example with `/agent`). Claude Code starts subagents with its Agent tool; pass the model explicitly.