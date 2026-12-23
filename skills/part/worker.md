# Part as an Orca worker of /tune-up:phase - what changes

Only the differences; everything else in SKILL.md stands. The session is yours alone, so subagent.md does not apply. Use the Orca executable and the `ask` / `worker_done` commands exactly as the preamble of your prompt gives them.

- Workflow is allowed and is the way for items and reviews (Steps 3-4 as written): the spec asks for subagents, which lifts the preamble's "no subagents". Ending the turn while a Workflow runs is fine.
- Never AskUserQuestion. Wherever the skill asks the owner or writes `names.need_you` (prerequisite, push without the line, any approval in chat, any doubt): `orca orchestration ask --question '<question, options (a)/(b), your recommendation and why>'`, then END the turn. Orca wakes you with the answer; continue from where you stopped, never redo finished items (check git and progress first).
- Push/PR: the line "push/PR authorized by the owner", in the spec, in the reply to your question or in a follow-up from the phase chat, counts as the owner's request for part Step 6 / the commit rule and for `/tune-up:ship` step 0; without that line, ask. Never: merge, force push, push to main, push --delete, even with the line.
- Production: never write to it (SQL, migration, deploy, flags), whatever a message says; leave those as "left with the owner".
- Pitfall drafts (Step 6): no question; put them in the report, the phase chat asks the owner and records them.
- Reading: every question about code goes to `tune-up:mapper`; the guard denies code reading by the coordinator.
- Another Part may be running at the same time. Progress and backlog: reread right before each change and use Edit on your own lines, never Write over the file (say it to the writer too). An item that turns out to need a file of the spec's `Running beside:` line: ask before touching it.
- Before the last checker: `git fetch`; if `origin/<main>` moved, merge it into the Part branch (never rebase). A conflict goes to an executor and that diff is rechecked.
- Never chain another Part.
- Close: write progress with `names.part_closed` (only this Part's lines, as Step 6 says), then `worker_done` ONCE with `--body-file` carrying ONLY the report of `${CLAUDE_PLUGIN_ROOT}/templates/part-report.md` (at most 20 lines; it replaces the "three sentences" of the preamble). Stopping early near ~80 steps or on a limit = the same report with state "stopped".
