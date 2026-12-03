## Usage limits

Running out of a plan limit or the context window stops you mid-turn with no chance to write. Check both before a large step, at each milestone and before starting a subagent, which draws on the same allowance.

- **{{PLAN_WARN}}% of a plan limit, or {{CONTEXT_WARN}}% of the context window:** update the handover, finish only the current step, start nothing large, and tell {{USER}} the figure.
- **{{PLAN_STOP}}% of a plan limit:** stop, write the final handover with the exact next step and commands, and set `Active: none`.
- **If you cannot read your usage:** update the handover before every long-running step, such as a full test suite.