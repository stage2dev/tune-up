---
name: phase
description: Runs a whole planned phase in ONE chat: one fresh Opus subagent per Part (each follows /tune-up:part), only short reports come back. Use for "/tune-up:phase NNN", "run the phase", "rode a fase", "toca a fase toda", "fase inteira num chat".
argument-hint: "<NNN> [Parts]  e.g. 201 or 201 B C"
allowed-tools: Bash(sh "${CLAUDE_PLUGIN_ROOT}/scripts/py" scripts/guarda.py info), Bash(sh "${CLAUDE_PLUGIN_ROOT}/scripts/py" scripts/guarda.py review-pending:*)
---

# Run a phase in one chat

Context: !`sh "${CLAUDE_PLUGIN_ROOT}/scripts/py" scripts/guarda.py info`

Request: $ARGUMENTS

The JSON above is the context. Write to the user in its `language`, honoring `reply_style`. Use document names from `names` (`goal`, `progress`, `need_you`, `part_closed`, `part_report`), never literal.

You (main session, Opus, high effort, by default; Fable only when the owner opened the session in Fable; never switch to it yourself) are the phase chat: you do not edit code, run tests or read diffs; your context keeps only the Part reports.

Requires Claude Code v2.1.304 or later (SendMessage resumes a finished subagent with its full history); on older versions run each Part in a new conversation with `/tune-up:part`.

## Steps

1. Read the phase `names.goal` (Parts table, prerequisites, Execution) and the local `names.progress` (in `plans_dir`). Queue = the requested Parts or every Part not closed, in table order, one at a time (parallel Parts are not supported yet).
2. Before the first Part: if talk or research mode is on for this session (`info`), ask the owner to turn it off; it is shared with subagents and blocks code.
3. Before each Part: a prerequisite that depends on the owner (merge of a previous Part, migration in production, deploy, flag, decision) -> ask with AskUserQuestion "already done?" and stop if not. A pending review line of that Part (`review-pending`, `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py" scripts/guarda.py review-pending`) is the Part's own first job, not yours.
4. Each Part: ONE Agent call, foreground, with `subagent_type: "general-purpose"`, `model: "opus"`, `effort: "high"` explicit (without them the Agent guard fills them through updatedInput and auto mode may deny). Prompt: "/tune-up:part <NNN> <X> - subagent mode: invoke the part skill with the Skill tool and read skills/part/subagent.md first." Add the line "push/PR authorized by the owner: push of this Part's branch and gh pr create; never merge, force, push to main or push --delete." ONLY if the owner said so in this `/tune-up:phase` request or answered yes to your AskUserQuestion; never on your own. When a permission prompt from a Part appears, say in one line which Part is running.
5. The Part returns its report (`${CLAUDE_PLUGIN_ROOT}/templates/part-report.md`):
   - closed: write it at the top of `names.progress` under the heading `names.part_report` (newest first), without repeating the lines the Part already wrote; then the next Part.
   - `names.need_you`: ask the owner with AskUserQuestion (the Part's options, its recommendation first) and resume the SAME agent with SendMessage (to = the agentId it returned) passing the answer; never a new agent for the same Part.
   - stopped: report and stop.
6. At the end, or when a Part waits on the owner: answer in at most 12 lines: state of each Part, PRs, what is left with the owner (merge, plugin update, restart, owner proofs). Never merge.
