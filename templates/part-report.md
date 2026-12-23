# Part report template

Write in the user's `language` (from `info`). The Part subagent or Orca worker returns ONLY this, at most 20 lines. The phase chat copies it under the heading `{{names.part_report}}` at the top of `{{names.progress}}`, without repeating the Part's own progress lines.

```
Part <X> — closed | stopped | need you     (use the {{names.part_closed}} / {{names.need_you}} wording in `language`)
Done: <items, 1 line each>
How: <executor per item; reviews (lens, model) and CRITICAL/HIGH per round, fixed findings>
PR: <url or "not opened: reason"> | Checks: <before -> after (suite counts)>
Review findings: <CRITICAL/HIGH left = 0, MEDIUM/LOW counted, path of {{names.later}}>
Left with the owner: <merge, deploy, migration, owner proofs>
Pitfall drafts: <Orca worker only: module + 1 line each, for the owner to approve; or "none">
Next: <1 line: next Part or the question>
```

State values:
- closed: marker `{{names.part_closed}}` written.
- stopped: near ~80 steps or limit hit; say what is missing.
- need you: `{{names.need_you}}` + the question, options (a)/(b), recommendation and why.
