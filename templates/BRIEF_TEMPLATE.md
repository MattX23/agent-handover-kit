# Brief: <task> — <part>

Written: <YYYY-MM-DD> by <planner tool and model>
Implementer model: <exact model name; the orchestrator starts this model and no other>
Task folder: `.local/work/<task-slug>/`

<!-- A brief leaves the implementer no design decisions. If a section would need judgement to fill in, the plan is not finished. -->

## Read first

- This brief, in full.
- Handover sections, found with `grep -n '^## ' .local/work/<task-slug>/HANDOVER.md`: <section names>. Do not read the handover whole.
- <other files, by exact path>

## Goal

<one or two sentences on what this part delivers>

## Allowed edits

Only these files may change. Anything else is a stop condition.

- `<path>`: <what changes>

## Changes

<exact classes, functions, signatures, rules and behaviour, in order>

## Tests

<tests to add or change, with the cases and values they must cover>

## Checks

Run these and record each result:

```sh
<exact commands>
```

## Stop conditions

Stop and report, without working around it, if:

- a change is needed outside the allowed edits;
- the brief is ambiguous or conflicts with the code;
- a check fails for a reason outside this part;
- <part-specific conditions>

## Report

When finished or stopped, update the handover's current state and next action, then reply with: what changed, check results, anything recorded as a defect, and any stop condition met.

## Out of scope

- <things the implementer must not do, even if they look like improvements>
