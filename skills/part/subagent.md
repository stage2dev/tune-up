# Part as a subagent of /tune-up:phase - what changes

Only the differences; everything else in SKILL.md stands.

- No AskUserQuestion (removed from subagents): wherever the skill asks the owner (prerequisite, push, pitfall drafts in Step 6, any doubt), return `names.need_you` + the question, options (a)/(b), your recommendation and why, and STOP. The phase chat asks the owner and resumes THIS same agent with SendMessage; continue from where you stopped, never redo finished items (check git and progress first).
- No Workflow tool (removed from every subagent): dispatch by hand with Agent, one agent at a time, every call with explicit `subagent_type` (tune-up:*), `model` and `effort` from `info.models`; parallel only between items with no file in common.
- Plugin root and scratchpad: if `${CLAUDE_PLUGIN_ROOT}` or the scratchpad is not expanded/known, resolve them by `guarda.py info` (the context JSON) before any command.
- Talk/research mode: per session, shared with subagents; if `info` or the guard shows talk or research mode on, return `names.need_you` (ask the owner to turn it off) and stop.
- Push/PR: the line "push/PR authorized by the owner" in this Part's prompt counts as the owner's request for part Step 6 / the commit rule and for `/tune-up:ship` step 0; without that line, `names.need_you`. Never: merge, force push, push to main, push --delete, even with the line.
- Production: the Part never writes to production (SQL, migration, deploy, flags); leave those as "left with the owner" (the guard asks on every production write from a subagent anyway).
- Never chain another Part.
- Close: write `names.part_closed` in progress (only this Part's lines, as Step 6 says) and return ONLY the report from `${CLAUDE_PLUGIN_ROOT}/templates/part-report.md` (at most 20 lines), nothing else. Stopping early near ~80 steps or on a limit = the same report with state "stopped".
