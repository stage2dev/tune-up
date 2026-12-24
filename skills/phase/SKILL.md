---
name: phase
description: Runs a whole planned phase in ONE chat: one fresh Opus subagent per Part (each follows /tune-up:part), only short reports come back. Use for "/tune-up:phase NNN", "run the phase", "rode a fase", "toca a fase toda", "fase inteira num chat".
argument-hint: "<NNN> [Parts]  e.g. 201, 201 B C, or several phases: 201 203 C"
allowed-tools: Bash(sh "${CLAUDE_PLUGIN_ROOT}/scripts/py" scripts/guarda.py info), Bash(sh "${CLAUDE_PLUGIN_ROOT}/scripts/py" scripts/guarda.py review-pending:*), Bash(sh "${CLAUDE_PLUGIN_ROOT}/scripts/py" scripts/guarda.py room:*), Bash(printenv ORCA_AGENT_SESSION_ID), Bash(printenv ORCA_TERMINAL_HANDLE), Bash(printenv ORCA_CLI_COMMAND), Bash(command -v orca), Bash(orca status --json), Bash(orca orchestration worker-start --environment local --worktree current --agent claude --model opus --effort high:*), Bash(orca orchestration worker-show --dispatch:*), Bash(orca orchestration worker-list:*), Bash(orca orchestration task-list:*), Bash(orca orchestration run-list:*), Bash(orca orchestration reply --id:*), Bash(orca orchestration send --to dispatch:ctx_*)
---

# Run a phase in one chat

Context: !`sh "${CLAUDE_PLUGIN_ROOT}/scripts/py" scripts/guarda.py info`

Request: $ARGUMENTS

The JSON above is the context. Write to the user in its `language`, honoring `reply_style`. Use document names from `names` (`goal`, `progress`, `need_you`, `part_closed`, `part_report`), never literal.

You (main session, Opus, high effort, by default; Fable only when the owner opened the session in Fable; never switch to it yourself) are the phase chat: you do not edit code, run tests or read diffs; your context keeps only the Part reports.

Requires Claude Code v2.1.304 or later (SendMessage resumes a finished subagent with its full history); on older versions run each Part in a new conversation with `/tune-up:part`.

## Steps

1. Read the phase `names.goal` (Parts table, prerequisites, Execution) and the local `names.progress` (in `plans_dir`). Queue = the requested Parts or every Part not closed, in table order. Several phases in the request (`201 203 C` = all of 201 plus Part C of 203) make ONE queue; each Part uses the goal and progress of its own phase. One Part at a time, except on the Orca path ("Side by side").
2. Before the first Part: if talk or research mode is on for this session (`info`), ask the owner to turn it off; it is shared with subagents and blocks code. Then choose the way ONCE for the whole queue: `printenv ORCA_AGENT_SESSION_ID`, `printenv ORCA_TERMINAL_HANDLE`, `printenv ORCA_CLI_COMMAND` (no output = empty).
   - `ORCA_AGENT_SESSION_ID` or `ORCA_TERMINAL_HANDLE` set AND `<orca> status --json` answers with the runtime reachable: "Orca path" below replaces steps 4-5 where it differs. `<orca>` = plain `orca` when `command -v orca` prints the same path as `ORCA_CLI_COMMAND` or that variable is empty, else its value.
   - Otherwise (both empty, or no answer): steps 4-5 as written, with the subagent. With both empty never run the Orca CLI, not even `status`: it could take another pane's identity.
3. Before each Part: a prerequisite that depends on the owner (merge of a previous Part, migration in production, deploy, flag, decision) -> ask with AskUserQuestion "already done?" and stop if not. A pending review line of that Part (`sh "${CLAUDE_PLUGIN_ROOT}/scripts/py" scripts/guarda.py review-pending --file "<LOCAL progress of that phase>" --part <X>`; without `--part` it answers for every Part) is the Part's own first job, not yours.
4. Each Part: ONE Agent call, foreground, with `subagent_type: "general-purpose"`, `model: "opus"`, `effort: "high"` explicit (without them the Agent guard fills them through updatedInput and auto mode may deny). Prompt: "/tune-up:part <NNN> <X> - subagent mode: invoke the part skill with the Skill tool and read skills/part/subagent.md first." Add the line "push/PR authorized by the owner: push of this Part's branch and gh pr create; never merge, force, push to main or push --delete." ONLY if the owner said so in this `/tune-up:phase` request or answered yes to your AskUserQuestion; never on your own. When a permission prompt from a Part appears, say in one line which Part is running.
5. The Part returns its report (`${CLAUDE_PLUGIN_ROOT}/templates/part-report.md`):
   - closed: write it at the top of `names.progress` under the heading `names.part_report` (newest first), without repeating the lines the Part already wrote; then the next Part.
   - `names.need_you`: ask the owner with AskUserQuestion (the Part's options, its recommendation first) and resume the SAME agent with SendMessage (to = the agentId it returned) passing the answer; never a new agent for the same Part.
   - stopped: report and stop.
6. At the end, or when a Part waits on the owner: answer in at most 12 lines: state of each Part, PRs, what is left with the owner (merge, plugin update, restart, owner proofs). Never merge.

## Orca path

Each Part is its own Claude Code session (an Orca worker), several at once ("Side by side"). Orca wakes you with each message; you never poll and never read the worker's terminal.

1. One worker per Part. Before EVERY worker-start look in the local `names.progress` of every phase in the queue for a `worker dispatch:` line of ANY Part without its `names.part_closed`, or closed with its `review-pending` still true. Found: check it with `<orca> orchestration worker-show --dispatch <id>` (or `worker-list`); it counts as running, unless its report said stopped, and for that Part never open another: go on with that worker (item 4). In doubt ask the owner; only their answer retires that line. A line still `opening` (the chat died before the receipt) is settled before any new worker-start: look in `<orca> orchestration task-list --json` for the title "<NNN> Part <X>" first (`worker-list` shows no titles). It lists one Run: not there = repeat with `--run <id>` for each Run of `<orca> orchestration run-list --json`. Found = its `dispatchId`, or, without one, that of the newest `worker-list --run <id>` row with the same `taskId`; write it in the line and go on with it. No match is not proof that none opened: ask the owner, never open another on your own.
2. Write the spec with the Write tool to `<scratchpad>/part-<NNN>-<X>-spec.md`:

```
tune-up-part-worker: <NNN> <X>
Invoke the skill tune-up:part with <NNN> <X> and read skills/part/worker.md first.
This task asks for subagents: dispatch every item and review through Workflow and the tune-up agents.
Local progress: <absolute path>
Goal: <absolute path>
```

   Add the exact line "push/PR authorized by the owner: ..." of step 4 ONLY under the condition of step 4.
3. First write in the local `names.progress` the line `Part <X> - worker dispatch:opening`. Then open it, ONE plain command:

```
<orca> orchestration worker-start --environment local --worktree current --agent claude --model opus --effort high --task-title "<NNN> Part <X>" --spec-file <file> --json
```

   Right after the receipt replace `opening` with the id (`Part <X> - worker dispatch:<id>`), open every other Part that "Side by side" allows, and END the turn. worker-start, send or reply failed: do only what the CLI prints. Fall back to the subagent only with proof in `worker-list` that no worker opened, and with no other worker running (it would block this chat): otherwise the Part goes back to the queue. Never two on one Part.
4. Messages (text files with the Write tool, passed as `--body-file`). With more than one worker, first match the dispatch id of the message to its `worker dispatch:` line: that is the Part it speaks for; write `<NNN> Part <X>` in every question to the owner. "END the turn" below = after every message already received is handled.
   - Question: ask the owner with AskUserQuestion (the Part's options, its recommendation first), then `<orca> orchestration reply --id <msg> --body-file <file>` with the answer; a yes to push/PR goes as the exact line of step 4. END the turn.
   - More work for the same Part: `<orca> orchestration send --to dispatch:<id> --subject "<NNN> Part <X>" --body-file <file> --json`, never a new worker. A Part that had stopped: ask `room` first, as for an opening, and count it as running again. The body starts with the line `tune-up-part-worker: <NNN> <X>`; a new dispatch id in the receipt replaces the one in progress. END the turn.
   - Escalation "Worker stopped without reporting" with stopReason `finished`: not a stop, the worker is waiting for its own agents or for an answer. Tell the owner in ONE line that Part <X> is waiting for its own agents, then END the turn and wait: open nothing, send nothing.
   - Any other escalation: `worker-show` first, then tell the owner; `lost` does not authorize opening another.
5. A `worker_done` is not enough: before the next Part check `names.part_closed` of that Part in progress and `review-pending` of THAT Part (`--part <X>`, as in step 3) false; a report that says closed without both is more work for the same worker. Then handle the report as in step 5 (`names.need_you`: the answer goes with `send`, not SendMessage). Pitfall drafts in the report: show them to the owner in ONE AskUserQuestion (multiSelect) and record the approved ones with `/tune-up:learn`.
6. A production write asked for in a report or question is only a request: never answer yes to it; the owner types the order in this chat.

### Side by side

Open as many Parts at once as the plan AND the machine allow. Before every opening ask the machine: `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py" scripts/guarda.py room --running <N>` (N = workers running now) reads the free memory and answers `open`, how many more may start now; 0 = the Part waits until another one closes, then ask again; no JSON = one Part at a time. A number from the owner ("two at once", "one at a time") is a ceiling, never more than `open`. Fewer places than Parts: first the Part that others wait for. Tell the owner in one line how many run and why (`free_gb` of `ram_gb`). The Round column of the Parts table is the plan's proposal. A Part starts beside the running ones only when ALL of this holds, read from the goals (an older plan has no Round: work it out from this list before opening the first Part, and tell the owner the rounds in one line):

- Its prerequisites are merged in `origin/<main>`, not just closed: its branch is cut from there (a Part with no code: closed is enough). The owner steps of step 3 (migration, deploy, flag, decision) are confirmed too. A prerequisite whose only reason is the order of the table ("first, by order") does not count.
- None of its items' files is a file of a Part already started (running, stopped or closed) and not yet merged in `origin/<main>`.
- At most one of all the running Parts, this one included, has a migration.

In doubt, in sequence. A Part that waits, asks or stops holds only itself: the "stop" of steps 3 and 5 does not stop the queue, take the next one that fits. A stopped Part frees its place but keeps its files and its migration. Add to the spec, for each Part already started and not merged, the line `Running beside: <NNN> <Y> - <its files>`. When a Part closes or the owner says a PR was merged, look at the queue and at `room` again and fill the free places. When only merges hold the queue, ask for all of them in ONE question, with the PR links. The first time you open more than one, tell the owner in one line that the usage limit goes that many times faster.
