# Evaluation task scaffold

Candidate task rows for the team repository. An unregistered row is **collected**
when the IDE MCP client calls `practice.register_task` before implementation.
There is no participant-operated Register task control. DSPy does not register
tasks. Blank `task_id` and `arm` cells are placeholders, not evidence and not an
arm choice.

## Declared values (human-declared, not computed)

- Declared overhead re-prompts: 0-2 (participant estimate for the whole project)
- Declared fallback re-prompts: 0-1 (participant estimate for the whole project)

Computed MCP re-prompt counts from the assessment run stay separate from the
declared values above.

## Candidate tasks

| spec_path | ac_ids | size | clarity | task_id | arm | registration_result |
| --- | --- | --- | --- | --- | --- | --- |
| specs/handoff-create.md | AC-HANDOFF-CREATE-1,AC-HANDOFF-CREATE-2,AC-HANDOFF-CREATE-3 | M | 2 | task-942074e27e91 | none assigned | registered (Spec trailers only) |
| specs/handoff-list.md | AC-HANDOFF-LIST-1,AC-HANDOFF-LIST-2,AC-HANDOFF-LIST-3 | M | 2 | task-0806c8349101 | none assigned | registered (Spec trailers only) |
| specs/handoff-export.md | AC-HANDOFF-EXPORT-1,AC-HANDOFF-EXPORT-2 | S | 3 | task-3f3577060bb4 | none assigned | registered (Spec trailers only) |
| specs/handoff-ui.md | AC-HANDOFF-UI-1,AC-HANDOFF-UI-2 | L | 2 | task-50e7a1228680 | none assigned | registered (Spec trailers only) |
