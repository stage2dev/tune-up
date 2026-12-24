---
name: investigate
description: Investigates a bug, pasted error, "stopped answering", failed booking or customer conversation. Read-only first, cause with proof, smallest fix. Use for "find out why", "investigar", "descobre o porquê", "how long does it take", "why is it slow", "quanto demora", "por que está lento".
argument-hint: "<symptom, error, identifier or conversation>"
allowed-tools: Bash(sh "${CLAUDE_PLUGIN_ROOT}/scripts/py" scripts/guarda.py info)
---

# Investigate - find the cause before touching anything

Context: !`sh "${CLAUDE_PLUGIN_ROOT}/scripts/py" scripts/guarda.py info`

Symptom: $ARGUMENTS

The JSON above is the context. Write to the user in its `language`, honoring `reply_style`; final answer short. Use document names from `names`, never literal. Models/effort per role from `models`; if missing use the defaults below.

## Rules

- First pass is READ ONLY: no edits, no re-enabling, no production writes, no customer messages.
- Read the project profile (`profile_path`): "diagnostic sources", production, pitfalls.
- If a project module has its own investigation skill (for example a conversation one), use it in place of step 3.
- A real customer is never a test subject.
- Secret or personal data seen in a log: do not repeat it in the answer, a file or memory.
- Long round (more than ~10 database/log/trace queries, or raw log/trace output expected): ONE agent does the whole round, code reading included. Not clear at the start: estimate again at the 5th query. Below that, do it yourself (a generic agent costs about 3x a `tune-up:*` one to open; the mapper has no MCP tools).
  - Also when a module skill replaces step 3: pass that SKILL.md path to the agent.
  - One foreground Agent call, `subagent_type: general-purpose`, `model: sonnet`, `effort: medium` (never a model in `forbidden_subagent_models`). It returns at most 25 lines: conclusion, numbers with sample size and window, the query that proves each number, the path of the file with the rest.
  - EVERY such request carries this block, copied literally (fill only the path):
    ```text
    READ ONLY: SELECT and log/trace reads only. No insert/update/delete, migration, function that writes, message sending, re-enabling, deploy, commit or `.env`. The only file you may write is <absolute scratchpad path>. If a write seems needed, stop and report it. No secret or personal data (name, phone, e-mail, message text) in the reply or the file. Write queries with `<identifier>` in place of the value; cite internal ids or the phone suffix only.
    ```
  - The conversation itself reruns the deciding query and, when the cause is in the code, reopens the excerpt. Until then the agent's conclusion is an "assumption". A production write never goes to this agent.

## Method

Measurement request ("how long", "why slow"): only the window is required; skip steps 2, 5 and 7; the answer is numbers, sample size, window.

1. **Identifier and window.** Get what identifies the case (phone suffix, id, e-mail, request) and the time window in the project's time zone. Missing one: ask ONCE, together with the partial answer you already have.
2. **Triage.** P0 = customer affected now or today; P1 = affects several, no urgency; P2 = pre-existing or cosmetic. Do P0 first.
3. **Sources.** Query those in the profile (logs, traces, database, errors) in parallel, read only. Code sweep: `tune-up:mapper` (haiku, medium unless `models` says otherwise) on today's `origin/<main>`, each request with a `MAP FILE: <scratchpad>/map-<subject>.md` (`.planning/` when the map must survive the session; a new name each time) line; pass that path on, never paste the map. You open only the documents this skill names and excerpts by line range; a search or reading of more than ~3 files goes to the mapper. A request never repeats what the agent's own file says; a second use goes by file path; a blocked Workflow is resent by `scriptPath`, not pasted again. Check a trace/log exists before promising to find it.
4. **Timeline.** Build customer -> system, with the time of each event. Mark where the chain breaks.
5. **Classify the cause.** Code x data x configuration/prompt x external service. Say which and why; if undecidable, say what is left to measure.
6. **Hypothesis with proof.** Cite `file:line` from today's `origin/<main>` and the data that confirms it. A hypothesis without proof is marked "assumption".
7. **Smallest possible fix.** A few lines + 1 test that fails without the fix. No refactor.
8. **Phase in progress?** If a phase is being planned, ask in one line: "goes into phase NNN's plan, or fix now?"
9. **Fix only on order.** With an order: new branch from main, PR through `/tune-up:ship`. Re-enabling a conversation, resending a message and production writes need the owner's request in the turn.
10. **Memory.** Transient, external or closed cause: record it with "do NOT reinvestigate" and the evidence, so the next session does not redo it.

## Answer

- Cause in 1-2 sentences (or "not found; missing X").
- Timeline in 3-6 lines.
- Proposed minimal fix and what depends on the owner.
- Where the report is (absolute scratchpad path), if one was written.
