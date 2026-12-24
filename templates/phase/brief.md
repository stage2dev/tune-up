# Coordinator brief - Phase NNN (for the writer)

Folder: `<absolute path of the phase folder>`. Base: `origin/<main>` <hash>.
Templates: `<absolute path of templates/phase/>` (goal.md, progress.md; research.md only with an external dependency; later.md only when there is already something for it).
Inputs: `<absolute paths of map-*.md, research-*.md, original-request.md>`.
Output names: `{{names.goal}}`, `{{names.progress}}`, plus `{{names.research}}` (only with an external dependency) and `{{names.later}}` (only if there is content) (from `info`).
Limit: goal <= <N> lines; progress <= 40.

## 1. Target sentence and today/after table

<bold sentence; table rows with measured numbers>

## 2. What the research changed

1. <overturned premise + proof>

## 3. Criterion that governs the design

<rule>

## 4. Acceptance criteria (C0...Cn)

- C1: `<query/command>` - today: X - target: Y.

## 5. Patterns to mirror (and what NOT to copy)

- <file:line> - <why>; do not copy <X> (reason).

## 6. Waves and items

For each item: number, size S/M/L, Files (owned paths, existing and new), executor (`tune-up:executor-sonnet` or `tune-up:executor-opus`, as `guarda.py rota --files <the item's files>` answers), Action (concrete table/column/function/route names), Mirror, Validate (C#), Base item yes/no (yes: database, RPC, migration, or an item another item of the same Part depends on), Skills (the matched `info.side_skills`; no match: from `tune-up:skill-finder`).

## 7. Parts

| Part | Round | Waves | Prerequisite (what it uses) | Gate | Command |

Rounds: A | B, C | D (<N> Parts, <N> rounds). Files owned by each Part of a round, to prove none is shared: <list>.

## 8. Open questions (with recommendation) and decisions already made

- Qn - <question> (blocks Part X): (a)/(b); I recommend (a) because ...

## 9. Out of scope, risks, deploy order

## 10. What the writer does NOT decide

<list of points where it must stop and report instead of choosing>
