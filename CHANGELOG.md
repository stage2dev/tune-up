# CHANGELOG - tune-up

Every new rule goes in through `/tune-up:learn`: memory + a change here + a test/eval + a version.

## 2.36.0

Screens are designed and checked inside the Part, and the panel is easier to read.

- A screen item carries the design document (or the app tokens and similar screens) and the screen rules in its work order.
- Before the final review, a Part photographs the screens it touched and has them critiqued once; only blocking defects get one fix, the rest goes to the later document.
- `info.design_doc` (config key `design_doc`) points to the design document; `rota --part` answers `front`, the screen files of the Part.
- `/tune-up:investigate` also answers "how long does it take" questions, and hands a long round to one read-only agent.
- Panel: a menu with three places (Início, Trabalho, Extras) and a first screen with what waits for you and what is running.
- Panel: it recognizes "need you" and "closed" in Portuguese and English and shows what a Part waits for.
- Panel: readable texts (contrast), empty screens with a next step, technical notices behind "details".

## 2.35.1

The design skill runs without extra confirmations.

- The Bash guard no longer asks when the design skill runs its own three scripts (`direcoes.py`, `tokens_to_css.py`, `capturar.py`) in the plain form the skill uses, with output outside protected folders.
- Any other form of these calls still asks: composed command, unknown option, `--allow-remote`, external address, protected output, talk or research mode, PowerShell.

## 2.35.0

A lighter conversation and better screens.

- Big conversation: past 150k tokens you are told once per 50k band; from 200k Claude is also told to offer `/tune-up:handoff` at the next natural stop. Part workers get no notice.
- Part workers are recognized when the phase id is not a number.
- The handoff records what was tried and failed.
- `tune-up:mapper` answers in at most 25 lines; the rest goes to a map file, and plan, talk and investigate pass its path on.
- Optional `trim_output` (off by default, turned on in `/tune-up:setup`): long output of a Bash command that worked reaches Claude shortened, with the full text in a file; `# tune-up: inteiro` in the command skips it.
- New `guarda.py weight` and `/tune-up:status peso`: what weighs on the first turn of the project and was not used.
- Design: bigger prototype kit with light and dark themes and new optional tokens (old `DESIGN.md` files keep working); screenshots at 390 and 1440 with the installed browser; three visual directions from local data; screen rules and third-party licenses.
- The design skill goes through screen list, drafts the owner chooses from, prototype, photo, critique and one fix.

## 2.34.0

Parts side by side inside Orca.

- `/tune-up:plan` cuts the Parts in rounds: a small base Part with what the others share, then one Part per independent group of files, then only what needs several of them. The Parts table has a Round column.
- `/tune-up:phase` opens several Orca workers at once, as many as the free memory allows: new `guarda.py room --running N` (macOS, Linux, Windows) keeps 1 GB for the open apps and counts 3 GB per Part, never more Parts than half the cores; under memory pressure or on any error it opens nothing new. Other conditions: prerequisites merged, no file in common with a Part not merged yet, at most one with a migration. A number in the request is a ceiling. In an older plan the phase chat works out the rounds.
- Several phases in one queue: `/tune-up:phase 201 203 C`.
- The plan reviewer checks the rounds.
- A worker edits only its own lines of progress, merges a moved main before the end review (new base) and leaves the phase files out of its PR while a sibling PR is open.
- Without Orca nothing changes: one Part at a time.

## 2.33.0

Each Part in its own Orca session, and a leaner coordinator.

- Inside Orca, `/tune-up:phase` opens each Part as its own Orca worker (new `skills/part/worker.md`); otherwise it keeps the subagent path.
- Orca mail and worker specs never count as the owner's authorization.
- The coordinator of a worker Part does not read code: the Bash hook refuses it and points to `tune-up:mapper` (`# tune-up: tiebreak <reason>` to settle a CRITICAL/HIGH).
- The mapper writes the map to the `MAP FILE` named by the request and answers with the path.
- The full test suite runs once per side at the gate; the base result is stored by commit (`BASE FILE`).
- Setup offers Orca (optional, recommended); `guarda.py info` reports `tools.orca` (`orca-ide` on Linux, or `ORCA_CLI_COMMAND`), starting no process.

## 2.32.0

Safer autonomy: the Bash hook guards destructive git and deletes, and setup can write a permissions block.

- Bash hook asks before a force push to any branch, a remote ref deletion (`--delete`, `:ref`, `--mirror`, `--prune`, option prefixes, `git -c remote.*.push|mirror` and `alias.*`), and recursive deletes or moves (`rm -r` variants, `/bin/rm`, `xargs rm`, `find -delete` / `-exec`, `mv`) unless every target is literal and inside the scratchpad, `/tmp` or the current linked worktree. An untracked `cd` or a symlink made in the same command asks. PowerShell `Remove-Item` is not covered yet.
- `/tune-up:setup` step (d3) offers permission rules through `settings_merge.py --permissions`: project `.claude/settings.json` by default, user settings only if asked. Appends deny `Read(.env*)`, `Bash(gh pr merge *)` (left out with `--no-merge-deny` for `claude_may_merge`), `Bash(supabase db reset *)` and ask `git reset --hard`, `git clean`, `git branch -D`, `mcp__supabase__apply_migration`, `mcp__supabase__delete_branch`; skips an entry already in allow/ask/deny of the target, the project `settings.local.json` or the user settings (read only; `Bash(x:*)` counts as `Bash(x *)`), never removes a rule; dated backup, atomic write, read-back.
- The mode is separate: `--default-mode-auto` sets `defaultMode: auto` only when absent and only in the user settings file (Claude Code ignores `auto` from project files; any other path is refused); the recommended path is `--permission-mode auto` per session. `bypassPermissions` is never written.
- Not proven here: owner proofs C4/C5 (interactive).

## 2.31.0

One phase in one chat: one Part = one fresh context (a `/tune-up:phase` subagent, or a new conversation).

- New `/tune-up:phase`: runs the Parts of a phase in sequence from one chat, one Opus subagent per Part, a short report back; questions go through `AskUserQuestion` and the answer returns by `SendMessage` to the same agent.
- New `skills/part/subagent.md`: what changes in `part` when it runs as a subagent.
- New `templates/part-report.md` and names key `part_report`, read by `status`.
- `sql_prod`: a production SQL write from a subagent (`agent_id` in the hook input) always asks; the owner's authorization in the prompt no longer reaches subagents.
- Texts: "new conversation; never continue another Part's session" became "one Part = one fresh context" in `plan`, `part`, `handoff`, the phase templates and the README; `plan` and the progress template now write `/tune-up:phase <NNN>` with the per-Part `/goal` as fallback.
- Requires Claude Code v2.1.304+ (SendMessage resumes a finished subagent).
- Not proven here: the interactive proofs C3/C4/C5 are the owner's, after install.

## 2.30.0

Lean Part: Sonnet does more, the coordinator wakes less. Measured on four real Parts before this change: 19 opus executors and no sonnet one, about 40 reviewer calls all on opus (11 of them rechecks), and 105 agent notifications in one Part, each waking the coordinator.

- Per-item route honors `globs_off`, as the Part route already did: a built-in risk or security glob that a trusted profile turns off no longer sends every matching file to opus.
- `reviewer-failures` runs on sonnet; database and security stay on opus. `rota --part` answers `models` per lens instead of a fixed `model`; an error still lists all three on opus. The guard warns only about a reviewer on haiku.
- Part workflow template: model per lens; rechecks on sonnet (opus after a CRITICAL); a fix is a sonnet executor, opus for a CRITICAL, a database or security finding, a Part with a risky item or a second fix; results carry commit, tests, steps, skills read and flags per item; orders can go by file (`ORDER FILE:`); takes `models` from `rota --part` and `review.risky`.
- `part` and `plan`: every independent tool call of a step in one message; agents the next step needs run in the foreground, and the items and reviews of a Part through the Workflow template (one result instead of one wake per agent); a question about the code goes to a mapper; going up from the route needs a written reason; the router text file (`item-N.rota.txt`) is written only when the router is on (it was written for every item and ignored).
- `plan`: each item lists its files and takes its executor from `rota`.
- A `user.json` written by an earlier setup keeps `reviewer-failures` on opus until edited; `rota --part` and the end review of the Workflow template follow that table; base-item reviews use the default one.
- Not proven here: not yet run on a real Part.

## 2.29.3

- Fix: the Bash guard took any word ending in `guarda.py` (a project file such as `perfil_guarda.py` or `test_perfil_guarda.py`) for the guard itself and asked the owner ("writes to the tune-up profile/plugin"), even in bypass mode. Now only a word that is `guarda.py` itself (alone or after `/`) counts.

## 2.29.2

- Fix: `part` told the coordinator to call `guarda.py`, but not how; it wrapped `review-save` in `cd <plugin>; ...` or `$R`/`$S` variables, which skips the guard's exemption for the skills' own calls, so the owner was asked about ~10 times per Part even in bypass mode. `part` (and its review page) now says: one plain command, literal paths. The guard is unchanged.

## 2.29.1

- Fix: skills run `guarda.py` without `CLAUDE_PLUGIN_DATA` (Claude Code exports it to hooks only), so `info` and `rota` read `~/.cache/tune-up` and ignored the trusted profile. `dir_dados()` now finds the data folder from the install path; outside an install (`--plugin-dir`) nothing changes. Every trusted key now applies in skills too, including `router`. A trust kept only in `~/.cache/tune-up` stops counting: run `confiar` again.

## 2.29.0

Short plan (lean mode, Part D).

- `plan`: 1 or 2 mappers (one for a small idea); the research and later documents are written only when needed (external dependency; something to put in it).
- One plan review round; round 2 only after a CRITICAL; skipped for a one-Part plan of front or plain text files, proved with `guarda.py rota --part`.
- Every generated `/goal` says "new conversation; never continue another Part's session"; the closing tail is unchanged.
- Not proven here: not yet run on a real plan.

Installed, just works (lean mode, Part C).

- The first session of a plugin version adds in the background what is missing of ECC (disabled), Ponytail (subagent matcher, no ledger) and Caveman (off), from GitHub at pinned commits checked before and after the install. The Caveman config and the Ponytail matcher are written before the install; the install options and ECC's disable come with it or right after. New `scripts/tuneup/preparar.py` and `preparar_execucao.py`; one line when it starts and one when it ends; a failure is retried and leaves no marker. What the user has is not touched; what tune-up installed and the user removed does not come back. Off: `auto_prepare: false` (user or project; `TUNEUP_USER_JSON` cannot turn it back on).
- A killed install is undone (record and `enabledPlugins` key, through the new `drop_plugin` of `settings_merge.py`); plugins of project or local scope neither count as present nor feed the catalog.
- The ECC skills catalog is generated when there is none.
- Not proven here: a logged-in interactive session, and Windows.

## 2.28.0

Review once per Part (lean mode, Part B).

- Review runs once at the end of a Part over `git diff <base>..HEAD`, plus right after a base item. An item ends when the executor's tests pass and it commits; the coordinator checks the handoff and the diff stat.
- `guarda.py rota --part` picks the lenses for the whole Part (low risk = `reviewer-failures` only), with `chunks` above 1 past 1500 changed lines. New profile keys `front_globs` and `globs_off`, trusted profile only. Per-item `rota` is unchanged.
- `guarda.py review-save` and `review-pending`; `/tune-up:ship` refuses the PR while a "REVIEW PENDING" line is in the progress.
- Fixes grouped by files (up to ~5 findings per opus executor), recheck of the fix diff after a CRITICAL/HIGH, max 2 fixes, then need_you. MEDIUM/LOW never block.
- The pending line is written before the first dispatch; only the end review's approval replaces it. The checker runs after the last fix. Every changed path is in exactly one chunk (plus `rest`); an unchanged or invalid commit is interrupted; a reopened finding always blocks; reviewer answers are saved with `--answer-file`.
- Work order, goal and progress templates, README and `workflow-template.js` follow the same regime; agent reports are capped at ~25 lines.
- `review-save` also refuses an existing link on Windows, where the exclusive create follows a dangling one. The workflow template tests import by `file://` URL, so they run on Windows.
- Not proven here: not yet run on a real Part.

Opus by default (lean mode, Part A).

- Panel: `dev.rodar-parte`, `dev.planejar-fase` (effort high) and `chat.completo` (effort xhigh) declare `"modelos": ["opus"]`. No core panel action names Fable any more; actions without `modelos` (such as `dev.investigar` and `dev.status`) still inherit the CLI default model; to use Fable, open the session in Fable yourself.
- `/tune-up:part`, `/tune-up:plan` and the goal template: the coordinator is Opus, high effort, by default; Fable only when the owner opened the session in Fable.
- `/tune-up:setup` asks for the default model of new sessions (Opus or keep the current one). `settings_merge.py --set-model opus` writes the top-level `model` with a dated backup; "keep" does not touch the file. Users who already ran setup can run only this step.
- Not proven here: the new setup step was not run live.

Panel cap and cost per session (lean mode, Part E).

- Panel: `max_execucoes` defaults to 2 and the cap also counts busy Claude sessions opened outside the panel in the project (host sessions only), without double counting. Over the cap, a new launch or reply gets a 409 that says how many are running; nothing is stopped. If the CLI listing fails, only the panel registry counts.
- Panel: cost per session in the Agents screen and `GET /api/custo` (tokens, max context, % per model and estimated US$ from a fixed price table; host transcripts only).

## 2.27.0

Windows installer through WSL2, Part B: the panel bridge. `tune-up-studio` 0.6.0.

- New `painel/wsl.py`: path translation, the `wsl.exe --exec` argv through the gate `/usr/local/bin/tune-up-exec` (or the raw path for read-only probes), the readiness probe (distro listed, marker with the plugin's version, interop off) and `python -I painel\wsl.py --medir-argv`.
- New `painel/wsl_ancora.py`: a `sleep infinity` child keeps the distro on while the panel runs (retries after 5, 30 and 120 s; a Job object ends it when the panel closes).
- New `painel/lancador_wsl.py`: on Windows, a sandboxed action launches inside the distro. Executions are followed per side (list, stop, remove, resume, attach, transcript through `\\wsl.localhost`). `pular_permissoes` is ignored there and the result says so.
- The catalog, the built-in Studio and its tabs follow the probe on Windows: ready shows the actions, not ready shows the reason and the installer command. `{estudio_hf}` is computed for the distro. Settings, hooks and the trust refusals know the WSL paths; the interop stays denied.
- Behaviour on macOS, Linux and on Windows without a ready distro is unchanged.
- Docs: "Windows + WSL2" section in `painel/README.md`; the root README, `scripts/wsl/README.md` and the studio README no longer say the panel does not launch studio actions on Windows.

Not proven here:

- None of this ran on Windows or against a real WSL distro. All tests use fakes on macOS. CI runs the unit tests on `windows-latest`, but with no distro.
- Unmeasured: the Job object that ends the anchor, access to `\\wsl.localhost`, the `wt.exe` attach, passing prompts through `wsl.exe` (measure with `--medir-argv`), session survival with and without the anchor (M1/M2), the sandbox on `/mnt/c` (M4), and interop off blocking `cmd.exe` (M5).
- Conservative choices because of that: the anchor is always on (closing the panel can still stop WSL sessions after about 15 s); the WSL side only works with a ready probe; there is no fallback to run a sandboxed action on the Windows host.

## 2.26.0

Windows installer through WSL2, Part A. `tune-up-studio` 0.5.0. The panel does not launch studio actions on Windows yet: that comes in 2.27.0.

- New `scripts/wsl/instalar.ps1` (run from a normal, non-administrator PowerShell): creates its own WSL2 distro named `tune-up`, separate from any other, in 10 steps. It asks for administrator only through the system `wsl.exe`, and only when Windows lacks WSL; it may ask for one restart and then resumes by itself (RunOnce). Other modes: `-Login`, `-Atualizar`, `-Medir`, `-Remover`, `-Forcar`, `-SemReiniciar`, `-Retomar`, `-Projeto`. Inside the distro `preparar.sh` installs the tools and writes `/etc/tune-up/pronto.json` only after the Windows interop is off.
- Five pinned downloads in `scripts/wsl/fixados.env`, each checked against its sha256 before anything is extracted or run: Ubuntu, Node and Claude Code have a verified signature; the FFmpeg checksum is unsigned (it comes from the same release page as the file); Chrome was captured from two matching downloads.
- Studio: WSL1 is refused; under WSL, `node_modules` and the lock live on the Linux disk; `preparar_estudio.py` takes `--so-instalar`, `--onde` and `--node-dir`; a signature stamp records what was installed.
- CI: a Pester job on `windows-latest` and one in an `ubuntu:24.04` container for the WSL scripts.
- New user docs: a Windows (WSL2) section in the README, `scripts/wsl/README.md`, and the studio README marks Windows as "em prova".

Not proven here:

- Nothing ran on real Windows or on PowerShell 5.1. Pester ran on PowerShell 7 in a Linux container; the `windows-latest` CI job is the first Windows run.
- The UAC prompt and the restart/RunOnce resume are only simulated: no Windows machine without WSL was available.
- `claude install` and `claude plugin marketplace add/install` ran for real only in the `ubuntu:24.04` CI container (logged out, on plain Linux, not inside WSL): the pinned binary installed, the plugin installed, Chrome and HyperFrames passed the check. `claude plugin update`, and all of it inside a real WSL distro, never ran.
- These are assumptions to be measured with `-Medir`: the shape of `claude agents --json`, `wsl --import` of a `.wsl` file, `--cd` together with `--exec`, the exit codes 3010 and 1641, and the interop signals.
- The panel bridge is not in this version.

## 2.25.0

Marketing gets a panel tab.

- New built-in module Marketing (off until turned on in the Módulos screen). Its tab "Contas" lists each marketing service with its state, when it was checked and the next step; the button "Conferir contas" runs `contas.py status` for the project in the background (read-only commands run on your machine, some of which contact the services they check; no credits). It shows no keys, account names or command output.
- Fix: `contas.py marcar` keeps the top-level `conferido_em` of the last `status`, so a manual mark no longer makes an old automatic check look fresh.
- `tune-up-mkt/` is now protected in sessions launched by the panel (a panel session can no longer edit files there), like `tune-up-studio/` and `vendas/`.
- An old `painel.json` line `"modulos_de_plugins": ["tune-up-mkt@...:mkt"]` counts as on, with a notice, like the Studio and Vendas lines.

## 2.24.0

- Optional model router for `guarda.py rota` (`router` block, off by default, trusted profile only). With `--text-file` it asks the Jev scorer four questions about the item text and can keep or raise the executor, never lower it. Any error or missing key keeps the fixed rule; `risk_globs` always win. The output has `model`, `scores` and `source`.
- Two new agents: `visual` (looks at a screen or image, or creates a visual asset) and `executor-hard` (item that already failed on opus). The router uses them only when `visual_agent` or `hard_agent` names them.
- `fable_agents` in `user.json`: a forbidden model is allowed for an agent type listed there, only through the Agent tool with an explicit model, never in a Workflow script.
- `/tune-up:part` always writes the item's action line and file base names to `<scratchpad>/item-N.rota.txt` and passes it with `--text-file`; `source` says whether the router ran. Only a `--text-file` named `*.rota.txt` (no `..`, dotfile, dot-folder, `~`, brace or glob) skips the Bash guard question, and the router itself never reads another name or a symlink.
- The text sent to the scorer is also masked for CPF and CNPJ (formatted, or a bare run of exactly 11 or 14 digits); same change in `painel/mascara.py`.
- `evals/rota/`: 36 generic labelled cases and `rodar.py`. `--seco` checks the file offline (run by a unit test); the default mode makes one API call per case.
- The question texts are new and the eval was not yet run against the real service, so the thresholds are untested.

## 2.23.0

- Panel, Modules screen: new "Plugins" section with your Claude Code plugins in two columns ("Ligado" / "Desligado"). Drag a card to the other column or use its "Ligar"/"Desligar" button; the card moves only when the server answers, and a failure leaves it where it was with the server's message.
- New `GET /api/plugins`: reads `enabledPlugins` from the user, project and local settings (the last one that has the key wins) and sends, per plugin, the winning value and where it came from, whether the project or local value overrides the user's (`sobreposto`), skills, agents and the characters of the skill descriptions (`peso`, from the install folder; 0 when unknown). A settings file that does not open is left out and reported in `aviso`.
- New `POST /api/plugins` `{id, enabled}`: flips only that boolean in the user's `~/.claude/settings.json` (atomic write, dated backup, last 3 kept); it never creates a key, never writes the project or local file, and refuses tune-up itself (409). The change takes effect in the next Claude session; when the project or local settings still decide that plugin, the answer says so instead.
- The screen shows a notice when the project or local settings override the user's value (changing it here does not change what applies in that project); on such a card the button flips the user's own value ("Ligar/Desligar nos seus ajustes") and dragging is off, and a 200 that leaves the user's value unchanged is reported as an error, not as success; a 409 because the file changed during the write shows "the settings changed outside; list reloaded" and re-reads the list, and any other 409 (tune-up itself, a settings file that cannot be read or rewritten safely) shows the server's message. A plugin that exists only in the project or local settings has no button and cannot be dragged.

## 2.22.0

- Leaner agent texts: search with `rg -n ... | head -60`, Read with `limit`, `git log -n 30`, no images unless the order asks for one UI state.
- The work order pastes the criterion LITERALLY from the goal, lists only matching pitfall skills, and says executor and reviewer never read the whole goal or progress document.
- Reviewers no longer report LOW; a backend HIGH proven only by reading is reproduced first, else marked "suspected" and keeps its severity. At most 3 MEDIUM per item in the consolidated report.
- Executors hand back a partial result near ~80 steps (was ~150), in the agents, the work order, the goal template and the Part skill.

## 2.19.0

One plugin. The marketplace now lists only `tune-up`. `tune-up-studio`, `tune-up-vendas` and `tune-up-mkt` are removed from it (`renames` to null); their folders stay in the repo as modules of the core.

- Migration, for whoever installed any of the three, in this order: `claude plugin marketplace update tune-up` (on a local clone, `git pull` in the clone first), then `claude plugin update tune-up@tune-up`, then restart Claude Code. Then uninstall the old plugins: `claude plugin uninstall tune-up-studio@tune-up`, and the same for `tune-up-vendas` and `tune-up-mkt`. Keeping them is not harmless: the Studio's old commands point at files that no longer exist, and the old marketing and sales plugins duplicate the core (the marketing guard runs twice, the Vendas start hint shows twice, and the `/tune-up-mkt:*` skills appear next to `/tune-up:*`). Your data stays. This order was NOT yet measured on a real install; that is the next step of the release.
- Marketing: the guard for ad-account and public-post writes now runs for everyone who has `tune-up` (it used to need the separate plugin). It is the same guard: it only acts on marketing tools and commands, and it fails open on an internal error; its error log is `erros-mkt.log` in the plugin data folder. The five marketing skills are now `/tune-up:connect`, `/tune-up:campaign`, `/tune-up:content`, `/tune-up:seo` and `/tune-up:preflight`.
- Vendas: the setup skill is `/tune-up:instalar` (typed by you; Claude does not start it on its own). The start-of-session hint about the WhatsApp not being prepared now follows the Módulos button (it used to follow the old `painel.json` line, which still counts).
- Studio: its version now lives in `tune-up-studio/VERSION`.
- Old `painel.json` lines: an old `modulos_de_plugins` line still counts as on, with a notice. An old `acoes_de_plugins` line for the Studio is ignored, with a notice, because the actions now come from the core (turn the Estúdio on in Módulos). For other separate plugins the line still needs the plugin installed.
- CI: the Windows jobs failed 33 test expectations since 2.12.0 (paths compared with `\`, while `info` prints `/`; a `cdC:/x` case that is no command in cmd; a `wsl` word in a commit message, which asks on Windows like `node` does everywhere); those were test fixes only. Python 3.9 on Linux now runs on `ubuntu-24.04`: `ubuntu-latest` (26.04) has no 3.9 build. The panel, studio and sales suites now run to the end on Windows too, and found three product bugs there: the built-in Vendas module never loaded on Windows (its folder was compared with `/` against a path the system writes with `\`, so the panel answered 404); the `--settings` of a sandboxed action listed `PowerShell` twice in `deny`; and `leitor.da_raiz(..., nt=False)` used the Windows separator. The other Windows failures were tests that assumed macOS or Linux; they now pin the platform the way their neighbors do, compare paths the way the product prints them, or skip the Studio cases (the Studio does not run on native Windows).

## 2.18.0

Bash guard: commands that Bash runs but the guard read as part of a string. Stricter on every system; a command that used to pass may now ask (research mode) or be denied (talk mode) because the guard now sees what it really runs.

- New `scripts/tuneup/bash_texto.py` (`legivel`): the command text is rewritten before it is tokenized, following the quoting as Bash does. It replaces the line-by-line heredoc removal.
- `$'...'` (ANSI-C quoting) is decoded into a plain quoted word. Before, `echo $'\'' ; rm x ; echo \'` hid the `rm` in all modes, including a write to `~/.claude/settings.json`; `$'\x72m' x` hid the command name. The same text inside `bash -c "..."` is read too (`\$` and `` \` `` inside double quotes lose the backslash, as in Bash).
- Command substitutions where the tokenizer does not split are read as commands: `"$(x)"` and backticks inside double quotes, backticks outside quotes, and `$(x)` or backticks in the body of an unquoted heredoc (`cat <<EOF`). A quoted heredoc (`<<'EOF'`) and escaped `\$(` stay text.
- Heredocs: the delimiter is read with Bash's quote removal (`<<'E-F'`, `<<"a b"`, `<<E\OF`); a `<<` inside a quoted string that spans lines is no heredoc; `<<` inside `((...))`, `${...}`, `$[...]` or `name[...]` may be a shift or a heredoc, and then both readings are checked. Before, each of these could hide the lines after it.
- Comments are dropped (a quote inside `# it's` no longer changes how the next lines are read); `\<newline>` joins the two lines without a space (`r\<newline>m x` is `rm x`) and `\\<newline>` no longer hides the next line; a line end glued to a redirection (`echo a<newline><<<x rm y`) splits the commands.
- An unclosed quote is closed at the end of the text, so the commands before it are still read one by one.
- Where the reader may not pair the quotes as Bash does (something left unclosed, a quote inside `"${...}"`, a heredoc word with an expansion, a heredoc without its end line, a `#` inside `[[ x =~ (#) ]]`) the command is also read with no quoting at all, split at every separator. Each reading is checked on its own; a `cd` of one does not reach the other.
- An unquoted `$(x)` is one word and its commands are read after the text: `rm $(x) ~/.claude/settings.json` keeps the file as `rm`'s argument (it used to pass in code mode); where a command starts, or glued to a word, it is dropped (`$(x) rm f`, `rm$(x) f`).
- A heredoc ends only at a line equal to its word (leading tabs dropped for `<<-`); before, a line with blanks around the word ended it early. When the tokenizer cannot read the text at all, the emergency split now drops quotes and splits at redirections.
- `bash -c`, `eval` and `wsl` are opened up to three levels (was one).
- Windows: `wsl [options] <command>` is read as the command the Linux shell runs (`-e/--exec`, `--cd`, `-d`, `-u`; a word with blanks is read both as one word and as shell text), and `/mnt/<letter>/...` is the drive `<letter>:` in paths and in the text check. Before, `wsl rm /mnt/c/Users/u/.claude/settings.json` passed without a question.
- New `tests/test_bash_texto.py`, with a differential test: random text is run by the real Bash with a harmless marker function, and whenever Bash runs the marker the guard must show it as a command (skipped on Windows and where there is no `bash`).
- Still open (already so before this release): substitutions are resolved in the folder where the whole command ends, and a `cd` inside `( ... )` reaches the commands after it; `eval`/`bash -c` nested more than three times, `bash -o x -c`, `bash <<E` and `| bash` are not opened; a command word that is an expansion (`$x rm f`, `"$x"rm f`); `function`, `builtin`, `coproc`; `time -p case`; `wsl ~`, `wsl -dName` and wrappers inside `powershell`/`cmd`.
- Not covered: the marketing guard (`tune-up-mkt/scripts/guarda_mkt.py`) and the panel guard (`painel/travas.py`) have their own readers and were not changed. Nothing here was run on a real Windows machine; the `wsl` reading is tested with the platform forced.
## 2.17.0

Executor and reviewers picked per item. Nothing changes until a skill calls `guarda.py rota`.

- `guarda.py rota`: picks the executor (opus/sonnet) and reviewers (failures, security, database) from the file paths and the diff; any doubt or error routes up. New config keys `risk_globs`, `security_globs`, `database_globs` (add to the defaults, also exposed by `guarda.py info`) and `router` (trusted profile only, validated, off by default).
- The Bash guard lets the exact read-only `guarda.py rota` call through, like `guarda.py info`.
- Executors: Sonnet gets the two risky-code rules; three new self-check items (refusal treated as success, state saved before the external call, repeat without idempotency).

## 2.16.0

Native Windows, Part 5: the test suites and CI. Tests, CI and five skill docs only; no product code changes. `tune-up-studio` 0.4.3 (one studio test changed). Nothing changes on macOS and Linux unless stated.

- New `tests/atalho.py` (test helper): `symlink()` skips the test only when the Windows account cannot create symlinks (WinError 1314) or the platform has none; any other error still raises, as bare `os.symlink` did. `link_dir()` makes a directory link: a symlink everywhere, and on Windows without the privilege a junction (`%COMSPEC% /c mklink /J`, argument list, absolute paths), which needs no privilege; a failing `mklink` is an error, never a skip. The 15 bare `os.symlink` calls in `painel/test_habilidades.py`, `painel/test_lancador.py` and `skills/setup/scripts/test_ecc_catalog.py` go through it (loaded by file path, `tests/` is not added to `sys.path`), so on Windows they stop failing with WinError 1314.
- Directory-link guards now run on Windows through a junction: the `.tune-up/painel-projeto` link (`config._pacote`), a phase folder that is a link (`leitor.listar_fases`), a linked project and a linked skill folder (`habilidades`), and the three destination cases of the ECC catalog and install. In each test the junction part and the checks that need no link come first and the file symlink last, so only the file-symlink assertions are skipped without the privilege. The ECC source-side case stays symlink-only (see the last line).
- `tests/test_seg_bash.py`: the plugin root and `guarda.py` paths go through `sh_path()` before they enter a Bash command (5 subtests failed on Windows, where an unquoted backslash is an escape). The 6000-target test keeps 1.5 s of CPU on POSIX; on Windows the wall-clock budget goes from 5 s to 10 s (it passed alone at 2-3 s and failed in the full run; the hook timeout is 15 s).
- `painel/test_travas_brecha.py`: `TesteBarraInvertida` no longer skips on Windows; the cases pass there.
- CI (`.github/workflows/tests.yml`): new step "Studio tests" (`python -B -m unittest discover -s tune-up-studio/tests -v`) on the three systems. It installs nothing: the ffmpeg, flock and symlink cases skip where the tool is missing.
- `tune-up-studio/tests/test_anuncio.py`, `test_deep_json_is_a_problem_not_a_crash` (not a Windows issue): from Python 3.12 on, `json` parses 5000 nested arrays without `RecursionError`, so `ler_textos` returns the nested list and the old assertion failed on 3.12+ on every system. The product was right (`exportar` answers `textos.json is not a JSON object`); the test now asserts that `exportar` reports a problem and does not crash, on every Python. Test only; the studio version does not change for this.
- Skill docs: `skills/profile` and `skills/new-project` check the config with `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py" -c "...json.load(open('.tune-up/config.json', encoding='utf-8'))"` (the bare `python3 -c` hit the Microsoft Store stub and raised `UnicodeDecodeError` under cp1252 on a config with an accent); `skills/plan` creates the base worktree with `git -c core.longpaths=true worktree add`; `skills/design` adds `start "" docs\prototype\index.html` for Windows cmd; `skills/setup` points to the README section on `EPERM ... rename`. `tests/test_docs_windows_skills.py` (new) holds these lines.
- Suites on macOS, Python 3.9 and 3.14: core 392 -> 405 (7 skipped; the new one is the Windows-only real junction test), panel 546 (5 skipped), studio 163 (3.14: 1 failure -> 0), setup 41.
- Merged with 2.11.0 (built-in Studio and Sales): `config_gancho` and `argv_travas`, which moved to `painel/travas_sessao.py` in 2.13.0, carry the 2.11.0 changes (the Studio's exact binary and script folder in the hook config; the built-ins' code folders protected); the Studio binary/script exemption of 2.11.0 also covers the panel's Windows path checks; `montar.py` (new in studio 0.4.0) calls `saida_utf8.utf8()` first like the other studio scripts.
- Not proven here (no Windows machine, Windows CI never ran): a real `mklink /J` junction and the guards reading it (`realpath`, `lexists`, `isdir`) on Python 3.9 and 3.12+, teardown over a junction, the new "Studio tests" step on any runner (on Windows it may stay red until the Part 4 studio fixes are integrated), the 10 s budget, `TesteBarraInvertida` on Windows, and `start ""` in a real cmd. Known gap left for later, in product code: `ecc_catalog.tree_files` and `ecc_install` test links with `os.path.islink` only, so a junction inside an ECC source folder is followed on Windows.

## 2.15.0

Native Windows, Part 4: the studio says "use WSL2" on native Windows instead of failing, and its scripts stop tripping on Windows paths, code pages and tools. `tune-up-studio` 0.4.2. Nothing changes on macOS and Linux unless stated.

- **Actions that need the sandbox are hidden on native Windows.** The Claude Code sandbox does not exist there and it is not turned off: `catalogo_do_projeto(cfg, plataforma=None)` drops every action with `sandbox` when the platform is `win32` (same mechanism as `so_com`: the action is not listed and a launch answers that it does not exist) and adds one warning, "No Windows, as ações que pedem sandbox (como as do estúdio) ficam escondidas. Use o WSL2." Today only the four studio actions have `sandbox`. `Lancador.catalogo()` passes its own `plataforma`, so a launcher built for another platform (tests) sees that platform's catalog.
- Studio panel module on Windows (`os.name == "nt"`): one plain line, "O estúdio não roda no Windows. Use o WSL2 (o Linux dentro do Windows)." It is the top alert and the only block of the "1. Ambiente" and "3. Novo" tabs (no Preparar form, no action forms). `agir("preparar")` returns that line before creating a folder, a lock or a log; before, `Popen(pass_fds=...)` raised on Windows. The brand, queue, gallery and approval tabs are unchanged.
- `scripts/fontes.py`: the working folder is searched for `/.tune-up/` after normalising `os.sep`, as `fotos.py` does; with backslashes the brand file was never found.
- New `scripts/saida_utf8.py`: every studio script with a `main()` (11 of them) calls `saida_utf8.utf8()` first, which switches stdout (`errors="replace"`) and stderr (`backslashreplace`) to UTF-8 when they are not UTF-8 already. Under cp1252 a brand or file name outside the code page raised `UnicodeEncodeError`. A stream already in UTF-8 is left as it is; on macOS/Linux this only changes a non-UTF-8 locale (output becomes UTF-8 there too). A test fails when a script with `main()` does not call it.
- `scripts/verificar_ambiente.py`: `ffmpeg -filters` is read by columns (flags, name, `in->out`) instead of "lines after `------`". FFmpeg 8.0.1 on Windows prints no separator, so every filter was reported missing. Checked against the real FFmpeg 8.1.2 output here: old and new parser give the same 481 names.
- `scripts/video_ou_reserva.py`, Windows only: npm's `node_modules/.bin/hyperframes` has no extension there (a sh shim, WinError 193) and the video fell back to the slide reserve in silence. `resolve()` now runs `hyperframes.cmd` (`.com`, `.exe`, `.bat`, `.cmd`, looked up in the binary's own folder only). `shutil.which` is not used: on Windows it also searches the current folder, where a session writes. Off Windows the check is the old one (`isfile` + `X_OK`).
- `scripts/preparar_estudio.py`: where `fcntl` is missing the lock is now `msvcrt.locking(fd, LK_NBLCK, 1)` after `f.seek(0)` (the file is opened in `"a"` mode, so without the seek the locked byte would move). Before, Windows had no lock and two runs could start two `npm ci`. The panel module gets no `msvcrt` lock: on Windows its Preparar does not start.
- Tests: `painel/test_so_windows.py`, `tune-up-studio/tests/test_modulo_windows.py`, `test_saida_utf8.py`, `test_video_ou_reserva.py`, plus new cases in `test_fontes.py`, `test_verificar_ambiente.py` and `test_preparar_estudio.py`. Two cases run only on Windows (real `.cmd` lookup, real `msvcrt` lock). Older tests that expect a sandboxed action or the macOS/Linux studio screens now pin the platform (`test_so_com.py`, `test_sandbox.py`, `test_estudio_marca.py`, `test_preparar_estudio.py`), so they do not fail on a Windows runner.
- Not proven here (no Windows machine, Windows CI never ran, and CI does not run the studio suite yet): the `win32` catalog filter and the WSL2 line on a real panel, `hyperframes.cmd` actually found and rendering, a real `msvcrt` lock refusing a second process, UTF-8 output on a real cp1252 console or pipe, and the real FFmpeg 8.0.1 `-filters` output (the fixture was written from the audit's description). Open lower-severity review findings are listed for later.

## 2.14.0

Native Windows, Part 3: the main guard (`scripts/tuneup`) reads cmd and PowerShell the way Windows users type them, tolerates a BOM in its own files, and says when Git Bash is missing. The PowerShell tool is not denied; where the guard cannot read a command it asks. Nothing changes on macOS and Linux unless stated, and every stated change is stricter.

- **`cmd`, `powershell` and `pwsh` typed in the Bash tool get the PowerShell rules** (every OS). `cmd /c|/k <x>` (also `//c` from Git Bash) and `powershell`/`pwsh -Command <x>` (also `.exe`, any path, any case) are no longer one opaque word: the guard reads the inner text and applies the same protected-path check, the same "could not read this PowerShell command" question (`-EncodedCommand`, an open quote, a here-string, `--%`) and the same talk and research rules as the PowerShell tool, so the same text gets the same verdict in both tools. `--x` and `/x` spellings of the executable's own switches (`--enc`, `/wd`) are read as `-x`, and an unknown one asks. `-WorkingDirectory`/`-wd` is followed. A `cd` inside the wrapper applies to the wrapper's own commands only, as in a real shell; when the command has `$'` (which the splitter does not understand) the `cd` still carries on to the commands after it.
- cmd text is rewritten before the check (new `scripts/tuneup/powershell_cmd.py`): `del`, `erase`, `rd`, `rmdir`, `move`, `copy`, `xcopy`, `robocopy`, `replace`, `ren`/`rename` become `rm`/`mv`/`cp` (switches like `/s /q` and glued `rd/s/q` dropped, `%VAR%` read as `$VAR`, `%HOMEDRIVE%%HOMEPATH%` as `~`, `^` escapes and `N>&M` dropped, `\` read as `/`), also after `@`, `call`, `start [/b]`, a nested `cmd /c` or `%COMSPEC% /c`, `if [not] exist X`, `if errorlevel N`, `if a == b`, `else` and `... do`; `cd|chdir [/d] X`, glued `cd\x` and `pushd X` are followed. A piece that cannot be tokenised, an `if` the guard cannot read with a verb in it, a verb left unread (outside `echo`/`rem`) and a verb on a loop variable (`for %d in (...) do rd %d`) ask. There is no variable resolution, so `set x=...` followed by `%x%`, and any delayed `!x!`, ask. `%VAR%` is read in any case (`%UserProfile%`), and `cmd /r`, glued switches (`/q/c`, `/v:on /c`) and text glued to the switch (`/cdel x`, `/c"del x"`) are read; text after `cmd` with no readable `/c|/k|/r` asks.
- A link is a write: cmd's `mklink [/D|/H|/J] link target` and PowerShell's `New-Item -ItemType Junction|SymbolicLink|HardLink` are read as `ln -s target link`, so linking a protected folder (`mklink /J .tune-up ~/A/.tune-up`) asks, the same as `ln -s` already did. `-Type` (alias of `-ItemType`) is read too.
- Home: `~\` expands like `~/` on Windows, and PowerShell's `$env:HOMEDRIVE$env:HOMEPATH` (also `${env:...}`) reads as `~`. `$env:HOMEDRIVE` alone no longer matches as `$env:HOME`.
- PowerShell common parameters (`-ErrorAction`/`-ea`, `-WarningAction`, `-InformationAction`/`-infa`, `-ProgressAction`/`-proga`, `-ErrorVariable`, `-OutVariable`, `-OutBuffer`, `-PipelineVariable` and their aliases) take a value that is not a path: `Copy-Item x ~\.claude\settings.json -ErrorAction Stop` no longer hides the target.
- Pipelines: a write or copy cmdlet fed by a pipe and without a path of its own (`gci <protected> -Recurse | Remove-Item`, `gci evil -Filter settings.json | Copy-Item -Destination ~/.claude`) checks the paths read before it; when the feeder lists a folder the targets include `<folder>/<-Filter or *>`. A cmdlet that uses `$_`/`$PSItem`, and any other consumer that is not read-only (`% { $_.Delete() }`, `% Delete`), gets those paths too. More than 50 fed paths for one consumer, or more than 300 statements, asks: the hook has 15 s and a long pipe must not buy a timeout.
- Redirections to an unquoted `$null`, `NUL`, `NUL:` or `/dev/null` in PowerShell text are no write, so talk and research modes stop blocking `git status 2>$null` in the PowerShell tool and inside `pwsh -c`; quoted (`'$null'`, `"nul"`) it is a file. In plain Bash only `/dev/null` (and `NUL` on Windows) is null: `$null` stays a write there, because Bash can bind that name. `Select-Object`, `Where-Object`, `Sort-Object`, `Measure-Object`, `Out-Null`, `Format-*` and their aliases are read-only, matched on the bare name only (`sort.exe`, a path or a module-qualified name is not) and not when they carry `-OutFile`/`-Destination`/`-OutVariable`/`-ov` or, for `sort`, an output switch (`/o`, `-o`, `--output`). A `Where-Object`/`?` block that is a plain comparison (`$_.Length -gt 1`) is read-only; one with a parenthesis, the call operator `&` or dot-sourcing is not.
- **A PowerShell write whose target the guard cannot read asks** (new `scripts/tuneup/powershell_alvo.py`): a write, copy, remove, `New-Item` or `Expand-Archive` whose path is a variable (`$d/settings.json`, `$f.FullName`; `$HOME`, `$env:X` and the pipe's `$_` are still read), contains `$(` or a .NET call (`::`), or is a subexpression `(...)` outside a value parameter. A method called on a subexpression (`(dir X).Delete()`, `.MoveTo()`) and a `%`/`ForEach-Object` consumer that is not read-only (`% Delete`, `% { $_.Delete() }`) are read as removing the paths fed to them; `% Name`, `% FullName` and `% { $_.Prop }` stay read-only. New reason `ps_alvo_variavel` (en, pt-BR). Stricter on every OS: `Remove-Item $x`, `$PWD` or `$PSScriptRoot` targets and `New-Item (Join-Path $a b)` now ask.
- A command with a NUL byte asks, in both tools (every OS).
- User-editable files written by PowerShell 5.1 (UTF-8 with BOM) are read with `utf-8-sig`: `usuario.py`, `config.py` (project config and trust file; the trust sha256 is still taken on the raw bytes), `escrita.py` (a BOM used to empty `protected_paths` in silence), `agent.py`. `titulo_terminal.py` keeps the BOM and the line endings it found when it rewrites a file, and inserts lines in the file's own line ending; **on macOS/Linux a CRLF settings file is no longer rewritten as LF.**
- Small ones: `git add ./*`, `.*`, `.\*` and `.\` count as broad adds (**every OS**; `./*` was not caught before); `open(r"...", "w")` with a string prefix (`r`, `b`, `f`, `u`, `rb`, `br`, `fr`, `rf`) is a write; `wsl` and `setx` naming tune-up get the profile level on Windows only (the inner command of `wsl` is not opened); `sessao.py` retries `os.replace` up to 5 times, 30 ms apart, on `PermissionError`; `info.py` gives paths with forward slashes on Windows (skills paste them into Bash).
- Git Bash is required on Windows. Without it Claude Code runs hooks in PowerShell, `sh` is missing there, the error does not block, and every guard is silently off. The panel now says so at the top of the screen and on its stderr (`painel/aviso_sh.py`, a copy of `scripts/tuneup/gitbash.py`; a test fails if the two drift). Git Bash is looked for in `CLAUDE_CODE_GIT_BASH_PATH`, on PATH outside System32 and WindowsApps, next to an absolute `git.exe`, and under `ProgramFiles`, `ProgramW6432`, `ProgramFiles(x86)` and `LocalAppData\Programs`. SessionStart has the same line, which only shows the day hooks run without `sh`; README, panel README and the setup skill say Git Bash is required. `hooks/hooks.json` was not changed: Claude Code picks the hook shell per hook (`bash` or `powershell`), not per system, so a PowerShell twin of `scripts/py` cannot be wired without breaking macOS/Linux.
- Tests: `tests/test_win3_shell.py`, `test_win3_escrita.py`, `test_win3_bom.py`, `test_win3_sh.py`, `painel/test_win3_sh.py`, and one new case in `tests/test_seg_caminhos.py` (links); the last review round added four tests (`test_r3_*`). No older test changed its expectation.
- Not proven here (no Windows machine, Windows CI never ran): real `cmd.exe`/PowerShell 5.1 and 7 parsing of the cases above (switch spellings, glued `cd`, `start` titles), MSYS argument conversion of `//c`, `NUL` under Git Bash, a real junction, a BOM file written by PowerShell 5.1, the `PermissionError` retry against a real open handle, and the panel warning on a machine without Git for Windows. After two fix rounds, a second three-lens review found 4 HIGH bypasses (the `-Type` alias, cmd variables and switch spellings, subexpression and method targets, variable-built targets); they were fixed with red-proven tests and checked with a probe of the real hook, without a third review. Left open and listed for later: `wsl <cmd>` inner commands and `/mnt/c`, `setx` of the guard's own variables, Bash `$'...'` quoting hiding commands (older, every OS), `.Delete()` inside `sort`/`select`/`foreach` blocks, `$f.Delete()` on a variable, two-level nesting; in the Bash tool an unquoted `\` is an escape, so `cmd /c del %USERPROFILE%\.claude\settings.json` reaches cmd without the backslashes and is not asked (it does not reach the protected file either).

## 2.13.0

Native Windows, Part 2: the panel guards hold on Windows. `tune-up-studio` 0.4.1. Nothing changes on macOS and Linux unless stated.

- **The PowerShell tool is denied in every panel session**, with the reason "use the Bash (Git Bash)". The guard reads the command text, and PowerShell has too many ways to build a path that text cannot see (curly quotes, en dash, `Join-String`, `iwr -OutFile`, `\??\`). Two layers: the hook denies it first (before `permitir`), and on Windows `--settings` also carries a `PowerShell` deny rule, which holds even if the hook does not run. `sandbox.py` and the studio actions deny it too. The tool does not exist on macOS/Linux.
- Windows only, in the Bash tool: calling `cmd`, `powershell`, `pwsh`, `wsl` (by name, by path or through `%COMSPEC%`) or running a `.bat`/`.cmd` gets the strong decision (deny at read/draft level, ask at code/credit level), before `permitir`. cmd expands `%VAR%`, and the guard cannot read what another shell runs.
- The hook runs with `python -I -BXutf8`: stdin JSON is read as UTF-8 under cp1252, so a protected path with an accent matches, and a reason outside cp1252 no longer crashes it.
- Windows path forms are compared the way Win32 reads them: no `::$DATA` stream suffix, no trailing dots or spaces on each component, 8.3 short names expanded with `realpath`, `\\?\`, `\\.\` and `\??\` prefixes, `C:rel` drive-relative paths, rooted paths without a drive, and Git Bash `/c/`, `/mnt/c/`, `/cygdrive/c/` (also glued to an option, `-t/c/...`, or inside braces). Network and device paths the hook cannot resolve are treated as hidden (strong decision).
- `painel/travas_sessao.py` (new) holds what only the panel uses (`config_gancho`, `settings_da_sessao`, `argv_travas`); `travas.py` stays under 450 lines and still exports those names. `conf["bash"]` comes from Bash rules only.
- `dono.py`: an approved path with a backslash, a drive letter or an NTFS stream is refused, and `realpath` must stay inside the root. `midia.py` and `estaticos.resolver`: after `realpath`, no real segment may start with `.` (an 8.3 name could read a hidden file). On macOS/Linux this also refuses a `.tune-up` or media folder that is a symlink to outside the root or to a dot-folder (only adds refusals).
- `extensoes.soma()` does not cache on Windows (ctime is creation time there, so a same-size swap with mtime restored went unseen).
- User-editable JSON is read with `utf-8-sig` (PowerShell 5.1 writes a BOM): `config.py`, `habilidades.py`, `catalogo.py`, `dono.py`, `extensoes`.
- `os.replace`/`os.unlink` in the hook, `dono.py`, `extensoes` and `modelos` retry a `PermissionError` for up to 2 s on Windows. `leitor.py` compares the session cwd with `normcase` (drive-letter case).
- Not proven here (no Windows machine, Windows CI never ran): a real Windows session with the PowerShell tool denied by `--settings`, the hook under a real cp1252 console, real 8.3 expansion, and `PermissionError` retries against a real open handle. Open lower-severity review findings are listed for later.

## 2.12.0

Native Windows, Part 1: the panel starts, launches and opens sessions on Windows 11 (Git Bash, Python 3.9+ as `python`/`py -3`, cp1252 code page). Nothing changes on macOS and Linux unless stated.

- Child output is read as UTF-8 (`encoding="utf-8", errors="replace"` instead of `text=True`) in `lancador.rodar_padrao`, `leitor.rodar` and `agentes._rodar_padrao`. On cp1252 the `backgrounded · <id>` line never matched, so a launch raised and deleted its work folder while `claude --bg` had already started (orphan session); a session name with an accent broke `/api/estado`. `leitor.rodar` also gives the child `PYTHONUTF8=1` (all systems), and `json.loads` never sees `None`.
- `claude_bin`, Windows only: resolved with `shutil.which`; a `.cmd`/`.bat` (the npm shim) is refused because `cmd.exe` would parse the prompt text (injection, and an 8191-char limit). The panel looks for `claude.exe` on PATH and in `~/.local/bin` (native installer); without one it keeps a bare `claude` (never a `.cmd`) and shows a plain warning in `avisos`.
- The HTTP server moved to `painel/servidor_http.py`: on Windows `allow_reuse_address` is off and `SO_EXCLUSIVEADDRUSE` is set, so a second panel on the same port fails with WinError 10048 instead of sharing it in silence. Known: right after closing the panel, Windows may refuse the same port for a couple of minutes (connections in TIME_WAIT); use 8788/8789 as the skill says.
- "Abrir no Terminal" on Windows (`painel/abrir_win.py`): a Windows Terminal tab (`wt.exe -w 0 new-tab cmd /k <claude> attach <id>`) or, without `wt.exe`, a new console running `cmd /k <claude> attach <id>`. Argument list, no shell, no pipes and no inherited handles (with captured pipes the request would hang until the window closed). A `claude_bin` with a cmd/wt metacharacter (`&|<>^%!"();`) is not run; the command is shown to paste. `comando_attach` quotes with `list2cmdline` on Windows.
- `skills/panel` and the READMEs: no more "macOS and Linux only"; the panel starts with `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py" -B "${CLAUDE_PLUGIN_ROOT}/painel/painel.py"` (allowed-tools too). The "accept extension" message shows absolute Python and `painel.py` paths (Windows: forward slashes in double quotes, which Git Bash and cmd both read).
- Not proven here (no Windows machine; Windows CI runs the suites): a real `wt.exe` tab or `cmd /k` window, `claude.exe` resolution on a real install, and the 10048 on a second panel (that test runs only on Windows).
## 2.11.0

Studio and Vendas come built into the tune-up core, off until the owner turns them on, and the Studio's HyperFrames and scripts work when tune-up is installed from a marketplace.

- Built-in modules **Estúdio** and **Vendas** (`painel/embutidos.py`, a fixed list): they arrive off. On or off lives in `<dados>/embutidos-ligados.json`, written only by the server. No `painel.json` edit, no `--aceitar-extensao`, no separate plugin install.
- New screen **Módulos** (`/modulos`): one button per module. `GET /api/embutidos` lists them and `POST /api/embutidos/<id>` turns one on or off. Studio says it needs macOS, Linux or WSL2 (not native Windows); Vendas says its first version was tested only on macOS and needs Docker.
- The Studio skills load from the core as `/tune-up:post`, `/tune-up:video`, `/tune-up:anuncio`, `/tune-up:marca` and `/tune-up:marca-ler` (they were `/tune-up-studio:*`). They are user-invoked only (`disable-model-invocation`).
- Compatibility: an old `painel.json` line `"modulos_de_plugins": ["tune-up-studio@tune-up:estudio"]` (or `tune-up-vendas@...:vendas`) still counts as on until the owner uses the button; the screen says the line can be removed. `"acoes_de_plugins": ["tune-up-studio@..."]` is ignored with a warning to turn the Estúdio on in Módulos.
- Guard: the built-in code folders (`tune-up-studio`, `vendas`) are protected in sessions like the panel's own, on or off. The Vendas deny rules come from the fixed list, so they survive a missing or unreadable state file.
- The marketplace still lists the four plugins; the separate `tune-up-studio`, `tune-up-vendas` and `tune-up-mkt` entries go in a later release (the 2.12.0–2.16.0 numbers went to the native Windows work). Until then, do not install `tune-up-studio` 0.4.0 together with this core: its commands now live in the core and would show twice.
- Workflow script template: `templates/workflow-template.js`.
- The guard warns on untyped `agent()` calls in Workflow scripts (`workflow_generic`: `warn`, `block` or `off`).
- The `part` and `plan` skills document Workflow scripts (typed agents, effort, review-loop cap).
- **Anyone who already prepared the Studio must prepare it again, once** (Estúdio screen, tab 1. Ambiente, Preparar): "ready" now follows a key of the pinned HyperFrames (`chave_do_ambiente()`, the first 12 hex of the sha256 of `tune-up-studio/node/package-lock.json`), not the plugin version, and an older `ambiente.json` has no key. Updating only the core version no longer asks for it.
- Under `~/.claude` Preparar installs in `<dados>/estudio-node/<key>/node` (`dados` = the panel's `dados_dir`) and removes other key folders and the old `<dados>/tune-up-studio/` folder (a symlink is removed, never followed); from a checkout or `--plugin-dir` it stays in `tune-up-studio/node`.
- New prompt/rule marker `{estudio_hf}`: the server computes the exact HyperFrames path (never read from `ambiente.json`); the 4 Studio actions pass it in the prompt (`HyperFrames: …`, quoted for the shell when it has a space) and their Bash rules accept only that exact path (`regras/bash-estudio.json`). A Studio action launched before Preparar is refused with 409 "Prepare o Estúdio antes…".
- Guard: `estudio-node` joins the owner-only names (`travas.DONO`, sandbox `denyWrite`). In sandboxed actions only, the exact HyperFrames binary and `python3 -I [-B] <plugin root>/tune-up-studio/scripts/<studio script>.py` no longer trip the protected-path check (the binary lives in the panel data folder, the scripts under `~/.claude/plugins`); the rest of the command is still checked.
- Skills `video` and `anuncio`: `HF` is the path given in the request.
- The Studio skills no longer pre-approve any HyperFrames path under `estudio-node`: outside the panel, Claude Code asks for permission before running it.

## tune-up-studio 0.4.0

Pieces that stop the scroll and lead to a message or a sale, for any business. The tune-up core stays 2.10.0.

- `referencias/` (new, English, examples in pt-BR from several kinds of business): `ganchos.md` (hook in three parts, opening families, objective and stage to families and call to action, scoring of 3 candidates, ad angles), `arquetipos-post.md` (post archetypes, the `l-*` arrangements with measures, type scale, carousel arcs), `padroes-cena.md` (12 CSS-only, seek-safe scene recipes, transitions, a persistent shape across cuts), `ritmo.md` (allowed scene patterns, arcs per objective, words per scene), `legenda.md` (caption structure, voice per tone, regulated niches) and `checklist-atencao.md` (12 items the session scores on its own snapshot, plus the closed list of AI tics). Each file under 150 lines.
- Skills `post`, `video` and `anuncio`: a strategy step first (`estrategia.md`: objective, one audience in one situation, one promise, proof, archetype, 3 hooks scored and criticised, the one chosen, call to action, what was missing), then copy and composition by the conventions (`l-*` arrangement per frame or scene, scene ids `s<N>_*`, one call to action, logo only from scene 2), a self-score before the QA, and "Para a próxima peça, mande: ..." in `resultado.md`.
- Form: `estudio.post`, `estudio.video` and `estudio.video-motion` ask "Para que é esta peça?" (`objetivo`, optional; empty means the AI infers it from the briefing). The briefing help asks for audience, offer, a real proof, contact and the wanted action. `estudio.anuncio` keeps its fields.
- QA `--atencao` (`scripts/qa_atencao.py`, with the helpers `qa_css.py` (HTML/CSS reader) and `qa_cenas.py` (reel checks), opt-in; without the flag the QA answers exactly as before): `titulo`, `fonte_minima`, `palavras`, `cores_marca`, `tiques`, `numeros`, `layout_post` per post frame; `estrategia`, `cta`, `sequencia_layout`, `arraste`, `legenda` for the whole post in `--final` (one `peca` item that turns the line red without changing `k de n`); `estrategia`, `cenas`, `gancho`, `palavras_cena`, `fonte_minima`, `cores_marca`, `cta_final`, `sequencia_layout`, `transicoes` (render engine only), `tiques`, `numeros` for the reel.
- `qa_imagem.py --pares <work folder>` prints the brand's contrast pairs (`normal` at 4.5:1 or more, `so_titulo` from 3:1 for headlines of 88 px or more); the skills take pairs only from it.
- `anuncio.py --exportar` (and `--final`) also refuses AI tics and numbers that are in neither `entrada.md` nor the brand kit. The panel's ad tests (`painel/test_estudio_anuncio.py`) now write `entrada.md`, as the panel does when it launches the action.
- `reserva_slides.py --tempos 1.5,2.5,2.5,3.5`: each slide lasts its scene, with the cut centred on the scene boundary; wrong count, a sum off `--duration` by more than 0.05 s or a scene too short for its cut exits 2 with the reason. Without `--tempos` the filter graph is byte for byte the old one.
- Example `exemplos/forno-miudo/`: `briefing.md` and `estrategia.md` (new); the post is now `l-numero` with `copy.md` and its caption, the call to action a solid band with no rounded corners; the reel was rewritten as clips `s<N>_*` in 4 scenes `1.5,2.5,2.5,3.5`, hook readable at 0 s without the logo, an accent word clip, 4 arrangements, 3 transitions of 3 kinds, an end card with no pill. `tests/test_exemplos.py` runs the attention checks on both.
- Checked with HyperFrames 0.9.6 on 2026-11-11 (macOS, copies of the two example sources): `lint` 0 errors, 0 warnings on both; `check --json --strict` exit 0, `ok: true` on both (only `info` findings: `audio_none`, and on the reel `text_occluded`/`canvas_covered` while the transition panels cover a cut). Snapshots of the post and of the reel at 0, 0.75, 2.75, 5.25 and 8.25 s looked right.
- Credit: the guidance in `referencias/` adapts ideas, in our own words, from `coreyhaines31/marketingskills` (MIT, Copyright (c) 2025 Corey Haines, commit 1f83744) and `yihui-dev/awesome-opus5-5-videos` (MIT collection, Copyright (c) 2026 yihui-dev; the prompts belong to their authors; commit 92aee2f). See `tune-up-studio/NOTICE`.
- **After updating, run `python3 painel.py --aceitar-extensao tune-up-studio@tune-up`**: the plugin's sha256 changed and the panel refuses it until then.
- Round 2 (after a real test whose pieces came out clean but lukewarm, text-only posters, a cut "g", widows, a logo lost on its own color and one-color blink frames):
  - Hooks talk to the reader: when the briefing names an audience or situation, one candidate is a `reader's situation` hook and the offer moves to the support line or the CTA; the rubric scores a bare offer 0 on "speaks to the segment". A *Short briefing* path (fewer frames/scenes, no scene describing the business, a bigger device) and a **Situation** arc in `ritmo.md`; also a **Novelty** arc for `lançar novidade`. The objective table names only families of the menu (objection, how it works, offer, list or signs, myth vs truth added to it).
  - `referencias/recursos-visuais.md` (new): what counts as a visual device, a choice table tied to the hook/archetype (not a fixed order), and recipes with inline CSS/SVG and no network: giant number or word, highlighter, sticker, chat bubble, checklist with ticks, progress bar, slanted block or quarter disc, a situation icon drawn with basic shapes. Every recipe is checked by a test against the QA and none leaves the canvas (HyperFrames fails text or panels outside it, so "a word cut by the edge" was replaced by the giant word).
  - QA: `recurso_visual` (post frame, reel scenes 1/payoff/end card, Meta ad pieces in `anuncio.py --final`), `legibilidade` (text-wrap, clipped text without room), `transicoes` also fails a full-frame cover longer than 0.15 s; `numeros`, `cta_final` and the ad texts fail out loud when `entrada.md` is missing or empty; numbers written in pieces pass; the contact accepts the channel as written (`pelo WhatsApp`, `WhatsApp no link na bio`). `qa_imagem.py --achados <fonte>` prints only the check findings.
  - Contradictions removed: the hook settles by position, at final size (no `scale(1.06)`); one post margin, 80 px; one reel type scale (in `padroes-cena.md`); transitions never cover the whole frame; one-frame pieces score the checklist out of 9; regulated-niche rules moved to `checklist-atencao.md`, read first by all three skills; hashtags never guess a neighborhood; `cta: leve|média|forte`; the `--quiet` render noise is to be ignored (the command list accepts no `>`); ad angles moved into the `anuncio` skill; the skills say the QA reads facts only from `entrada.md`.
  - Example `forno-miudo` redone at that level: hook "O pão acabou antes de você?", an empty-basket SVG icon, the payoff "6h" + "massa de 24 horas" (facts the hook did not show), a slanted end card; `hyperframes check --strict` clean on both (HyperFrames 0.9.6, 2026-11-11), snapshots looked at.
- Round 3 (after a visual judge scored the round-2 pieces 5-5.5 for posts and 3.5-4.5 for reels: a title broken as "Sentado o / dia todo? E / a coluna?", a small clip-art icon, voids, a CTA that repeats the support, no brand name, no product in a fashion post, the deadline cut, reels standing still for 2-3 s, half-gone words at the cuts, a sticker text leaving its circle):
  - The answer key was in the references: the clinic briefing of the test was the mold of `ganchos.md`, `ritmo.md` and `recursos-visuais.md`; every mold is now an invented business of another niche.
  - QA, deterministic: `legibilidade` also fails a headline with two sentences on one line or a 1-2 letter word before a breakable space (`&nbsp;` glues it); `ocupacao` (new `scripts/qa_vazio.py`) measures the pixels and fails a plain-background void above 15% of a post's safe area or 18% of a reel scene's (at 70% of each scene); `marca` fails when `campos.nome` is not written (post, any frame; reel, last scene); `cta`/`cta_final` fail when a deadline of the briefing ("só esta semana", "até 15/12", "até sábado") is missing from the art; `freezedetect` now fails 1.2 s still (`n=-70dB:d=1.2`, was 2 s); `--sheet` defaults to one frame every 0.5 s and, with `--atencao`, writes `<sheet>_cortes.png` around each cut. Calibrated on the judged pieces (all 4 posts fail `ocupacao` at 16-22%; the round-2 reels fail `freezedetect` and `ocupacao`) and on the new example (green).
  - References: product silhouette, situation figure (6-15 shapes, at least 45% wide), CTA band with a channel icon, a sticker whose text box is the square inscribed in its circle (HyperFrames' contrast check reads the box corners: a box as big as the circle reads 1:1); a drawing that transforms across a cut counts as a new device; stock icons listed per sector; objection and novelty archetypes; a bold 48-64 px CTA level; in a single post the CTA never repeats the support; condition and deadline never cut. Reel: no exits (the transition, in the next scene's background color, covers at least 70% at the cut and ends gone), a second beat at 50-60% and a pulse near 80% from 3 s, an end card in a fixed order with the brand name.
  - Self-score: any item at 0 is fixed (no more "fix under 7"); items 1, 5 or 9 still at 0 turn the answer into `PRECISA DO SEU OLHO: autoavaliação item <n>`; item 12 is scored on the 0.5 s sheet and the cut sheet.
  - Measured on HyperFrames 0.9.6: an `<svg>` clip renders still (its CSS animation is ignored); the motion of a reel goes to text clips and `div` shapes.
  - Example `forno-miudo` redone and run through the real pipeline on 2026-11-11 (lint 0/0, `check --strict` exit 0 with no finding above info, render about 12 s): post `PRONTO: 1 de 1 quadros verdes` (biggest void 12%), reel `PRONTO: video verde (hyperframes)`. The post has the brand name, a 580 px empty basket and a CTA band with a chat icon; the reel's payoff is the same basket, now full (the loaves drop in at 50-60%), and the end card pulses.
- Round 4 (after the judge scored round 3 at 5.5-6.5 for posts and 4.5-5 for reels; the owner asked for real motion in JavaScript):
  - The pattern behind the critiques: reels were built from still scenes (CSS could only move text clips and `div` shapes; an `<svg>` drawing rendered still), so the hero could not transform and scenes froze for 1.5-3 s; posts drew the reader as a stock pictogram and spread the offer and the CTA over 4 sizes.
  - Motion engine in JavaScript: `referencias/motor-motion.js` (about 120 lines, no library, no network) registers on `window.__hfAnime`, the seek hook HyperFrames documents; every frame is a pure function of its time. Recipes in `referencias/motion-js.md`: word stagger and wave, counter, line draw, camera push, reveal mask, parallax, CTA pulse, entries (stamp, spin, bar, panel), ripple and a `trilha` that tweens any style over the video (`transform`, `fill`, `d` for morphs, `clipPath`). `padroes-cena.md` keeps the still layout and the CSS transitions; the reserve engine (slides) stays for projects without a local render.
  - Why not the Web Animations API as the default: the counter writes text and the hero sums a scene move with a ripple on one element, which WAAPI keyframes cannot express in one place; one pure seek function is also what the static QA can read. `element.animate` stays blocked so there is one path. Anime.js was not adopted (nothing it adds that the engine lacks, and an extra dependency to lock); GSAP stays forbidden by the owner's license decision of 10/11.
  - Security: the reel may carry exactly one inline `<script>`, the engine pasted verbatim plus a scene part checked by `scripts/qa_script.py` (QA `script_seguro`) against a positive list of names and a deny list (fetch, XMLHttpRequest, WebSocket, EventSource, sendBeacon, import, require, eval, Function, Date, performance, random, timers, requestAnimationFrame, animate, promises, document, window and friends, cookie, storage, navigator/location, innerHTML/write, prototype escapes, addEventListener, `["..."]` access, template strings), plus no `src`, no second script, no `on...=` attribute, no `javascript:`; one test per item, green and red (`tests/test_qa_motion.py`). Posts and ads still refuse any script. No new command: `regras/bash-estudio.json` is unchanged.
  - QA: `movimento` (frames every 0.25 s: 0.75 s almost still before the last scene fails), `freezedetect` at 1.0 s, `titulo_largura` (cover and end card headline 120 px or more across 70% of the width), `oferta_destaque` (the briefing's offer word big and highlighted, post and reel), `molde` (a headline that copies a reference mold word for word fails: the swap test). Self-score: a director score with a written rubric, bar 9, and up to 2 visual rounds besides the 2 fix rounds.
  - Determinism, measured: HyperFrames' default fast capture on a Mac GPU made two MP4 renders of the same reel differ (encoder noise from frame 91 on); with `--experimental-fast-capture=false` three renders gave the same MP4 byte for byte, and two PNG-sequence renders matched on 299 of 300 frames (one frame off by 1 level in 13 pixels). The video skill now renders with that flag (already accepted by the Bash rules; a test covers it).
  - Prototypes made by hand and judged before generalizing (the clinic briefing of the tests, 2026-11-11, HyperFrames 0.9.6): a post with the slumped spine against the chair back as the device, the offer on an accent band bleeding off the edge and a 2-line CTA band (QA green, `check --strict` clean, biggest void 6%), and a 10 s reel whose spine straightens in the payoff, with a tick drawn under the offer and an end card on a primary band with a pulsing ring (lint 0/0, `check --strict` clean, `PRONTO: video verde`, 38 checks). Lessons moved into `recursos-visuais.md` (the situation figure as a metaphor with offset twins and a clipped disc, replacing the pictogram recipe; a disc crossing an edge is drawn as a `path`), `arquetipos-post.md` (offer as the second level, CTA line 2 by weight and color), `padroes-cena.md` (end card on a dark ground, contact on one line) and `motion-js.md`.
- Not proven: new pieces made by the round-3 and round-4 skills in a real unattended session (the round-4 prototypes were written by hand; a session pasting the engine and writing the scene part is untested); determinism on Linux or a machine without GPU; the movement thresholds on a second business; tokens, time, how often `ocupacao` or the `&nbsp;` rule gives a false red); the reserve with `--tempos` from the new example (proven only on synthetic slides); `ocupacao` thresholds come from 4 judged posts, 3 judged reels and the example, not from a wider set.
- Round 5 (after the judge scored round 4 at 6-6.5 for posts and 5-6 for reels on a garage and a SaaS briefing):
  - The pattern behind the critiques: the round-4 engine moved things, but the skills still let a piece sell without naming the offer (a price alone in a 300 px sticker, the service name cut to fit 20 words because the brand name counted), let a drawing stay generic (a car in profile any garage could post) and let a reel park its hero (a 1.04 camera reads as still; the end card stood 3 s; entries left half words at cut + 0.35 s; the price was counted up, showing a false "R$ 45"; every scene had the same layout under a different `l-*` class; the 0.6 s transitions showed up half-way on the 0.5 s contact sheet).
  - Engine (`motor-motion.js`, still about 125 lines): `palavras(..., t)` takes the entry length (0.3-0.4 s after a cut) and `vaivem` swings a `transform` to and fro over a time span (a body on its springs, a sign, steam). `motion-js.md` rewritten from a hand-made reel: two loops by `trilha` (a dashed line whose `strokeDashoffset` scrolls like a road or belt; a part drawn around 0,0 that spins), the hero framed per scene by one `transform` track on `deco1` (wide, close-up 1.4-1.6, back, 45% wide on the end card) and drifting 100-150 px inside each scene through a wrapper `<g>`, the payoff transformed with the briefing's proof (ticks pop on the hero while a counter runs to the number of items; what the reader lacked drops in with `mola`), a color swap no longer counts. `padroes-cena.md`/`ritmo.md`: transitions last 0.44 s (`data-start` = cut - 0.22) so the sheet never catches them; the eye must see a new layout at each cut.
  - QA: `movimento` now covers the end card too (only the last 1 s may rest; it was the whole last scene); `preco_destaque` (new, post and reel: a price of the briefing sits in the h1 or a text of 96 px or more, or in a reel `_titulo`/`_destaque`; "acima de R$ 300" is a threshold, not a price); `script_seguro` refuses `M.contador` on a clip whose text has `R$`, `$`, `%` or `€`; a post's `#oferta` (the price next to the headline) only has to be 1.1x smaller than the h1 instead of 1.8x; the brand name beside the logo no longer counts in the 20 words of a cover. Each with a green and a red test (`tests/test_qa_motion.py`, class `Rodada5`).
  - Skills: the offer is written as the briefing names it next to its price (*Offer stack* recipe, tested); shapes that touch a side run to the real edge (only text keeps the 80 px margin); the figure carries a detail of this briefing and a sector's stock figure scores 0 in art direction ("score as the stranger who will judge it"); up to 3 visual rounds besides the 2 fix rounds (5 in all), each changing the drawing, framing or layout; on the reel the price lands stamped, the title is whole by cut + 0.35 s and the second lines start after it.
  - Prototypes made by hand before generalizing (the garage briefing, HyperFrames 0.9.6): a post with the car carrying luggage on the road that becomes the CTA band, "Revisão de férias" over "R$ 89" on an accent band and "32 itens em 40 min" with a tick (`check --strict` clean; self-score 9/10, weakest art direction); a 10 s reel where the road scrolls all video, the car bounces and its wheels spin, a close-up on a navy scene counts to 32 while a scan bar passes and ticks pop on the car, the luggage drops onto the roof under a stamped "R$ 89" and the end card keeps the car big with a pulsing pin (`lint` 0/0, `check --strict` clean, `qa_video` `PRONTO: video verde`, two renders identical byte for byte; self-score 9/10). The example `forno-miudo` follows: engine re-pasted, 0.44 s transitions, the hour stamped instead of counted, a bobbing basket, full and 45% wide on the end card (its own render passes the new `movimento`).
  - Ceiling raised: the references read by the video skill may sum 460 lines (was 450), because the offer stack and the ground-as-CTA-band recipe joined `recursos-visuais.md`, read by all three skills; the duplicated reserve paragraph of `ritmo.md` was cut in exchange.
- Not proven (round 5): the new rules in a real unattended session; the SaaS briefing of round 4 (only the garage was prototyped); whether a session can draw a figure at the prototype's level from the rules alone.
- Round 6 (the scores had been flat for three rounds, posts 6-6.5 and reels 4.5-6: each round of new rules traded one defect for another, so this round changes the structure instead of adding rules):
  - The pattern: the session drew every piece from zero. Clip-art heroes, the same layout in every scene, entries caught half-way and cuts that landed on the contact sheet came from that, not from a missing rule. Now the session writes the words (`peca.json`) and draws one thing (`heroi.svg`); a script assembles a composition that was built, rendered and looked at first.
  - `scripts/montar.py` (new, with `kit_base.py`, `kit_medida.py`, `kit_post.py`, `kit_palco.py`, `kit_video.py`; standard library only, no network): `--tipo post` (compositions `oferta`, `palco`, `numero`; 4:5 and 1:1; `--quadro capa|ponto|fecho` for a carousel) and `--tipo video` (10 s in 4 scenes, 15 s in 5 with a list scene; themes `noite`, `tinta`, `dia`; hero side, stage shape, texture and transition order as variants, picked from the brand name when not asked, so two businesses differ by default). It reads the approved brand, measures the color pairs, writes the font lines, copies the logo, sizes every headline from the real font file (`cmap` and `hmtx` read with `struct`; the average letter when the face is not on the machine) to fill its column, sets a price as a small "R$" and a giant number, and for a reel pastes the engine and writes the scene calls. It refuses, with the reason, a slot too long, too many words in a scene, a hero with a tag, attribute or color outside the list, fewer than 12 shapes or no change for the reel.
  - What a kit reel guarantees: every scene whole at its cut (title and hero in place; only a second line rises in; no text through a mask or from outside the frame; no number counted up); cuts at 1.875 s, 4.375 s... with each wipe seen for 0.14 s, so a frame sampled every 0.5 s or 0.25 s never shows a transition; one hero on a light stage for the whole video, reframed at every cut, always moving, changed in the offer scene (`h_antes` fades, `h_depois` pops, `h_traco` draws); the end card complete from its first frame with the hero at 45-83% of the width.
  - `referencias/kit-post.md`, `kit-video.md` and `heroi.md` (new): compositions and slots, how to choose, what to change when the look or the QA complains; the hero method (the reader's object in its moment, one detail only this briefing has, a before and an after, 5 layers, colors by class, ids the kit animates) with 4 worked examples in `kit/herois/` (a car with luggage, a dog in a tub, a bread basket, an app screen), plus the business photo as hero (`"heroi": "foto"`). The post and video skills read these instead of `recursos-visuais.md`, `padroes-cena.md` and `motion-js.md` (kept as the engine's and the ad image's documentation) and never write or edit an `index.html`. `montar.py` joined the Bash positive list, the actions and the skills' `allowed-tools`.
  - QA, new `scripts/qa_quadros.py`, each check green and red in `tests/test_qa_quadros.py`: `folha_limpa` (no transition seen on the 0.25 s grid), `texto_inteiro` (no text through `mascara`, `entra` `esquerda`/`painel`/`barra` or, on a title, any entry or counter), `heroi_final` (the hero 35% of the width or more on the end card), `quadro_de_corte` (0.35 s after a cut the frame has 60% of the settled frame's ink or more, on the MP4), `forma_na_margem` (a post shape that stops on the text margin instead of running to the edge, on the PNG). A price in a counter was already `script_seguro`.
  - QA, changed with reason: `#oferta` may be up to 1.7 times the h1 (it had to be under it; the judge asked for the price as a real second level, 160 px or more); a single post takes 30 words like any other frame (20 remains for a carousel cover: hook + offer stack + call with contact and deadline did not fit 20, the session was cutting the offer's name); an inline `<svg>` is a device at any size from the minimum (a full-frame stage was read as "only text"); `titulo_largura` counts the highlight line of the same headline; `ritmo.md` patterns moved off the 0.25 s grid (`1.875,2.5,2.5,3.125`...). Engine: `palavras(..., "sobe")` no longer clips (each word rises 0.4 em and fades in).
  - Prototypes, made by hand through the kit and looked at frame by frame (HyperFrames 0.9.6): the garage of round 4 and an invented pet shop (a niche not used before), post + 10 s reel each; then the bakery example, a 15 s reel, a 1:1 post, a 3-frame carousel, the fourth hero and the photo option (with a test image) as smoke tests. Posts `PRONTO: 1 de 1 quadros verdes`, reels `PRONTO: video verde (hyperframes)` with 43 checks, `check --strict` clean; two renders of the garage and of the pet shop reel gave the same MP4 byte for byte. `exemplos/forno-miudo/` is now the kit's output from its own `peca.json` and `heroi.svg`.
- Not proven (round 6): the kit in a real unattended session (whether a session draws a hero at the level of the four examples from `heroi.md` alone is the open risk: everything else is now assembled by a script); a brand whose heading font is missing on the machine (sizes then come from an average letter); the photo option with a real photo; the `numero` composition and the 1:1 format are less polished than `oferta` and `palco` at 4:5; the anuncio skill still builds its Meta image by the old recipes.
- Round 7 (the owner asked for a "Estilo do vídeo" field; the kit of round 6 assembled clean reels whose scenes still read as four slides on the contact sheet: the hook, the middle and the end card each stood 2 to 3 s with only a wave and a bob):
  - The pattern: a kit scene opened whole and then parked. The fix is in the composition, not in a rule: every scene now builds beat by beat. The hook draws a marker under its key words and pushes the hero in 13%; the hero's problem parts hover until the offer removes them; scene 2 is a device that builds itself (a chat, a list, a counter, a screen with a cursor...), one beat about every 0.6 s; on the end card a cursor travels to the contact and presses it (a ring spreads), which also says what to do.
  - Video styles: the two video actions take `estilo` ("Estilo do vídeo", optional, first option `a IA escolhe`, ten styles: produto em destaque, tipografia cinética, conversa de WhatsApp, lista que se marca sozinha, contador e gráfico, antes e depois, tela com cursor clicando, cartaz que se monta, passo a passo, mito ou verdade). Each style is one file in `referencias/estilos-video/` (when to use it, the slots of scene 2, the storyboard beat by beat for 10 and 15 s, where hook, offer and contact enter, what never to do), distilled in our own words from the long prompts of the video-prompt collection and rebuilt for the studio engine (no library, no network, no 3D, no sound); the authors read are credited in `NOTICE`. The video skill reads only the chosen file (the Styles table of `kit-video.md` maps the prompt's label to the file and says when to pick each one). `scripts/kit_estilos.py` (new) assembles the style scene from `"estilo"` and its slot in `peca.json`; with a style the 10 s reel is `1.625,2.75,2.5,3.125` (cuts off the 0.25 s grid; scene 2 holds 8 words), 15 s keeps `1.875,3,3,3,4.125` with `rampa` as scene 3. `montar.py` refuses an unknown style, a scene over its words, a price or a percentage in the counter (a count only).
  - QA: `estilo` (reel: `estrategia.md` names the style, it is one of the files, and it is the one the composition was assembled with, read from `data-estilo`); the molds of the style files enter the swap test (`molde`); the reserve's slides are taken at 85% of each scene, every beat landed. `tests/test_estilos_video.py`: the field is optional, each option has a file and a kit scene, each file passes the checks of the references, the skill names no style file, the lines the video skill reads (its references plus the longest style file) stay under 460, every style assembles at 10 and 15 s and passes the attention QA, scene 2 of every style has 3 or more beats 0.4 s apart and its title has no entry.
  - Kit fixes found while looking at the frames: every `stroke-width` of a drawing was being drawn at 14 px (a class rule in the kit's CSS beat the attribute; the rule is gone and a stroke with no width gets 14 as an attribute), so line weights now vary as drawn; `heroi_topo_antes` (optional) lets a hero whose problem state is shorter fill the hook; the ground sits lower (a thinner band under the hero); on a post a long call takes two lines instead of leaving the frame (a line that still does not fit is refused), the `oferta` card never covers the drawing (hero capped at 570 px) and the headline may take 38% of the height.
  - Determinism, measured again: with the default render workers two renders of the same reel differed from the end card on (a second browser process draws the last chunk; mse 0.07, not visible); with `--workers=1` two renders of each prototype are the same MP4 byte for byte and three frames have the same hash. The video skill now renders with `--workers=1` (about 14 s instead of 5 s for 10 s).
  - Prototypes, assembled by the kit and looked at frame by frame before the references were written (HyperFrames 0.9.6, 2026-11-12): a software product (the SaaS briefing of round 4; style `tela-com-cursor-clicando`) and a meal-kit kitchen (a niche not used before; style `conversa-de-whatsapp`), post + 10 s reel each: posts `PRONTO: 1 de 1 quadros verdes`, reels `PRONTO: video verde (hyperframes)` with 44 checks, `check --strict` clean. The other eight styles were assembled with the second brand, rendered and passed the video QA; one 15 s reel with a style and one reserve reel (slides) too. `exemplos/forno-miudo/` was assembled again by the kit (style `produto-em-destaque`).
- Not proven (round 7): the styles in a real unattended session (whether the session picks a fitting style and fills its slots within the word limits at the first try); the styles other than the two prototypes were looked at on the contact sheet only, with one brand; the chat and the screen styles leave a quiet stretch in the last second of scene 2; the hero drawn by a session is still the open risk of round 6; nothing was scored by an outside judge yet.
## 2.10.1

- A module screen's cached result now lasts `min(30 s, its own atualizar_em)`. Before, it always lasted 30 s, so a screen that asked to be reloaded every 3 s (a setup running, a QR code waiting) kept getting the same answer for up to 30 s.

## 2.10.0

Module screens get an inbox block and refresh faster; a module action that says it failed now shows as an error, and another plugin joins the marketplace.

- New block `caixa` (inbox): a list of conversations (title, one-line preview, relative time, unread badge, status seal, the open one highlighted, text search in the browser) next to the open conversation. Clicking a row posts `{acao: abrir.acao, dados: {...abrir.dados_fixos, conversa_id}}` through the module action route; the row shows "abrindo…" until the fresh reload lands, and a failed action shows the server message. Up to 768 px wide it shows one pane at a time with a back button. Rows are buttons with a visible focus ring. The server drops a `caixa` without `conversas` or `abrir.acao`, and rows without `id`/`titulo`, with a warning.
- Conversation messages may carry `tipo` (`texto`, `audio`, `imagem`, `documento`, `outro`): anything but text shows as a labelled chip ("Áudio – ouça no celular") instead of a raw `[audio]`. Balloons use the chat's look, with the time in each balloon and a separator per day. Enter sends and Shift+Enter breaks the line (same as the chat box). The list follows new messages only when you are already at the bottom.
- A module response may carry `atualizar_em` (seconds, clamped to 2..60 by the server and the screen; 15 without it). The screen reloads at that pace and stops while the browser tab is hidden. Text being typed is never overwritten.
- A tab may carry `alerta` (integer >= 1), shown as a small badge next to its title.
- `POST /api/modulos/<id>/acao`: when the module's `agir` returns `{ok: false, mensagem}`, the panel answers 422 with that message, so the screen shows an error and never "Feito.".
- New plugin `tune-up-vendas` 0.1.0 in `vendas/` (own marketplace entry, own README, CHANGELOG and tests; CI step "Sales module tests"). It is off until a project lists it in `modulos_de_plugins`. Nothing in the core imports it.
- Merged with 2.9.0 (studio Brand tab): the new blocks `cores`, `envio`, `previa`, `opcoes` and the `caixa` block live side by side; the upload route and the 422 on `{ok: false}` both apply.
- To keep `painel/modulos.py` under 450 lines after the merge, the response shape check (`conferir`, `ErroModulo`) moved to `painel/modulos_forma.py`; `modulos.conferir` and `modulos.ErroModulo` still work.
- Conversation media: a message may carry `midia` (`ref`, `tipo` audio/imagem/documento, `nome`, `tamanho`, `duracao`, `estado` pronta/pendente/falhou/expirada, `aviso`, `acao`) and `transcricao`. The screen shows a native audio player (`preload="none"`) with the duration and the transcription under it, an image thumbnail that opens a lightbox (Esc closes) with a download link, or a document row with name, size and "Baixar"; "baixando…" while pending, and the warning plus "Tentar de novo" (through the module action route) when it failed or expired. The URL is built only from the page's module id and the `ref`, never from a URL sent by the module. The server drops a malformed `midia` or `transcricao` with a warning. Without `midia` the `tipo` chip stays.
- `GET /api/modulos/<id>/arquivo?ref=<ref>` (same route as the media folder's `?c=`): serves the bytes returned by the module's optional `arquivo(ctx, ref)`. Requires `Sec-Fetch-Site: same-origin` (403 otherwise, also when the header is missing); `ref` up to 200 chars of `[A-Za-z0-9._:-]`, no `..`, no leading dot (400 before the module is called); mime allowlist (415), 25 MB cap (413), 20 s limit in a thread (504), at most 4 calls at once (503). Responses carry `nosniff`, `Cache-Control: private, max-age=300`, `Content-Security-Policy: default-src 'none'; sandbox`, and an attachment `Content-Disposition` (sanitized ASCII name + RFC 5987 `filename*`) for PDF, octet-stream or `baixar: true`. One `Range` gives 206. Nothing is written to disk and the `ref` value is masked in the request log.
- Media route hardening (review of the media part): a call that finds the 4 slots busy now waits up to 5 s for one before answering 503 (six photos in one conversation no longer leave two broken images); `ref` is checked with a full match, so a trailing newline (`?ref=audio%0A`) is a 400 and never reaches the module; only `FileNotFoundError` is a 404, any other exception from `arquivo()` (`KeyError` and `IndexError` included) is a 500 whose `avisos` carry `"<id>.arquivo quebrou: <TypeName>"` (type name only, never the message or the ref); `HEAD` on the `?ref=` route answers 405 without calling the module; the request log masks the whole query of this route, also when the key is percent-encoded (`?%72ef=`); `audio/aac` (ADTS, a common voice format browsers play) joins the mime allowlist.
- Media on screen: an image or audio that fails to load retries once after 1.5 s, and the failed state clears when the module data arrives again; the "Transcrição" line shows whenever the message has `transcricao`, whatever the media state (pending, failed, expired or no valid `midia`); "Tentar de novo" shows the module's success message.
- Broken media no longer refetches on every refresh: the failed state of an image or audio clears only when that message's `midia` changes (`ref` or `estado`), not on every module poll (a broken item was requested about twice every 3 s and filled the slots); the single 1.5 s automatic retry stays, and the error text has a "Tentar carregar de novo" link for one manual attempt. `useModuloAtualizado` is gone. The slot wait of the `?ref=` route drops to 3 s, and a module bug in `arquivo()` (anything but `FileNotFoundError`) also writes one stderr line `painel: <id>.arquivo quebrou: <TypeName>` (no ref, no message), because `<img>`/`<audio>` discard the JSON error body.
- Screen type mirror (`web/src/api/tipos.ts`) gains `BlocoCaixa` and `MensagemConversa.tipo`, matching `contrato/blocos.d.ts`.
- `painel/web/dist` rebuilt.

## 2.9.0

Studio plan, Part 10: a friendly Brand tab, `tune-up-studio` 0.3.0.

- Panel core: `POST /api/modulos/{id}/envio?destino=<key>` takes one raw image per request for modules that declare `INFO["envios"]`. Same token and origin checks as the other POST routes, `Content-Length` required and checked before reading, 8 MB ceiling, type decided by the bytes (PNG, JPEG, WebP; dimensions read from the header and capped), file name chosen by the server, atomic write without following links. **SVG is refused**: no strict validator was written.
- Panel screen: four new blocks, `cores` (color pickers with a low-contrast warning), `envio` (drag or pick a file, progress, errors in plain words), `previa` (a sample post that follows the edits right away) and `opcoes` (cards and on/off chips).
- Studio: the Brand tab is now logo, business photos (up to 8), five colors in plain words, font pairs shown already written, the business in a few words, a live preview and one confirm button. Any change (color, font, logo, photo, text) drops the approval. "Take the colors from the logo" works for PNG and SVG logos only.
- Studio: posts, videos and ads may use up to two business photos, copied by `scripts/fotos.py`; text always sits on a brand-color block. QA accepts images only from `assets/` inside the piece source.
- Proven by clicking through the screen with one real Opus session: upload a logo and two photos, change a color and a font, confirm the brand, ask for a post that uses the photo, approve it.
- Not proven: the Brand tab after the last review fixes was not looked at in a browser; video and ad with a photo in a real session; Safari; Linux and Windows for the studio (CI does not run `tune-up-studio/tests`).

## 2.8.0

Studio plan, Parts 1 to 9, and the new plugin `tune-up-studio` 0.2.0: posts, carousels, short videos and ads made from the project's brand, rendered locally and checked by scripts, run from the panel.

Part 1, mechanisms in the panel core (proven with real background sessions):

- Actions can declare a `sandbox` block, a work folder (`{trabalho}`, created by the server before launch; the session runs with that folder as cwd), a long text parameter saved to a file, `env`, and time limits (`max_minutos`, `max_bloqueado_min`: the panel stops the session and frees the slot).
- Guard hook: relative paths in Bash are resolved against the session cwd; `dados/../` no longer escapes; backslash escapes (`.cla\ude`) are read the way a POSIX shell reads them; the owner approval file and `aprovados/` are never writable by a session.
- Measured on CLI 2.1.32x with a fixture action, `pular_permissoes` on and off: network (curl, ffmpeg over https, WebFetch, MCP) denied; writes outside the work folder denied by Bash and by Write; `.env` unreadable; one write inside the work folder accepted; headless Chrome renders a frame inside the sandbox with no extra flag; model and effort reach the session.
- `claude --bg` refuses a folder that is not trusted, and inside a git repository trust is checked at the git root. The launch error now shows the cause.
- `tune-up-studio/node/`: HyperFrames pinned to 0.9.6 with a lockfile (newest stable release at least 7 days old on 2026-11-10); install with `npm ci --ignore-scripts`, then `npm audit signatures`. Known: `npm audit` reports undici 7.25.0 (pinned by HyperFrames, also in its latest release).
- Not proven: the effect of `worktree.bgIsolation` inside a git project.

Part 2, a real post and a real video from a neutral example project, without GSAP:

- `tune-up-studio/exemplos/forno-miudo/`: fictional bakery with a brand answer key, a 4:5 post (1080x1350) and a 10 s 9:16 video (1080x1920), both plain HTML and CSS keyframes. HyperFrames 0.9.6 seeks CSS-only animation frame by frame (measured), so GSAP is not needed and HyperFrames stays as the engine.
- `tune-up-studio/scripts/`: `qa_imagem.py` and `qa_video.py` (stdlib + ffprobe). They catch the planted defects (text overflow, one black second, layout-silencing attributes, a runtime-built external fetch) and, after review, truncated PNG/MP4 files and a check report that belongs to another piece. `reserva_slides.py` builds an FFmpeg slide video when HyperFrames is unavailable.
- `tune-up-studio/regras/bash-estudio.json`: positive list of commands for studio sessions (HyperFrames subcommands, ffmpeg with `-protocol_whitelist file,pipe`, the studio scripts), as hook rules.
- Sandbox: `"sandbox": {"rede_local": true}` turns on `sandbox.network.allowLocalBinding`. HyperFrames `render` needs it (it listens on 127.0.0.1); `snapshot` does not. **Measured risk on macOS: with it on, the page being rendered can reach any service on localhost and on the machine's own LAN address; the outside network stays closed.** Off by default.
- Measured (provisional): render of the 10 s video about 5 s and 460 MB; a background session that renders it about 21 s and 175k tokens (mostly cache).
- Guard hook on Windows: the allowed `dados` folder is recognised with mixed separators (simulated; CI is the proof).

Parts 3 to 9, the studio:

- Actions from installed plugins, opt-in per project in `painel.json` (`acoes_de_plugins`), pinned by version and sha256; a changed plugin is refused until `--aceitar-extensao` (`painel/extensoes.py`). Plugins with bytecode in `painel/` are refused.
- Module commands take a schema. The owner's approval is written only by the server (`painel/dono.py`); an action with `requer` runs only after that approval and only with `sandbox`. Brand approval is bound to the sha256 of `marca.json`: a brand changed after approval answers 409 again.
- Guard hook: denies writes that name the owner files anywhere; sandboxed sessions cannot Write/Edit HyperFrames reports in `.hyperframes/`, and only the pinned hyperframes may cite that folder in Bash (paths are NFKC-folded first).
- `rede_local` needs `so_com`: an action with it exists only in a project that turns on the named key. `estudio.video-motion` (HyperFrames render) needs `"estudio": {"video_rede_local": true}` in `painel.json`; without it video goes through the FFmpeg slide reserve, which opens no local port.
- `tune-up-studio` plugin: environment checker and a deterministic "Preparar estudio" script, `formatos.json` v1 (sizes, text limits, safe zones), brand discovery (`marca.json`, `MARCA.md`, logo copy, a no-brand mode) and local font stacks.
- Skills and actions: `marca` / `marca-ler`, `post` (`estudio.post`, post and carousel), `video` (`estudio.video` by slide reserve, `estudio.video-motion` by render) and `anuncio` (`estudio.anuncio`: one piece per platform ratio, texts checked by script, `export/google-ads-editor.csv` generated by script with every row `Paused`, Google images clean for Search, the 9:16 safe zone checked by machine; the Meta sheet is marked experimental).
- QA scripts judge what HyperFrames saved on disk, not what the session reports; a stale MP4, a failed font, a stopped or short piece stays red. A session's QA result can only lower the seal; the server recomputes it.
- Panel: media route `GET /api/modulos/{id}/arquivo?c=` with Range (206/416), realpath and `O_NOFOLLOW`, CSP `media-src`; new blocks `galeria` and `midia`; the `formulario` block can start a catalog action, with confirmation. `.csv` downloads only from `aprovados/`, as an attachment.
- Studio screen (module `estudio`): tabs Ambiente, Marca, Novo, Fila, Galeria, Aprovação, with a step-by-step guide; piece approval writes `manifesto.json` with the server's sha256; plain-language texts; the module run page is in words, with "Voltar para".
- Merge with 2.6.0/2.7.0 (chat without the terminal, skills list): the chat skills block survives the prompt rebuilt with the work folder; a sandboxed session cannot be answered or interrupted from the chat (`--resume` does not carry the `--settings` with the sandbox block). To keep files under 450 lines, `registro.py` and `pergunta.py` came out of `lancador.py` and `travas_validar.py` out of `travas.py`.
- Measured in real opus sessions: post 4:5 57 s; carousel of 5 139 s; 15 s reel by reserve 129 s; 10 s reel by render 144 s; Google ad set 2 of 2 in 369 s. Each piece cost about 0.7 to 1.4 million tokens, almost all of it cache reads. The screen flow was driven by clicks in headless Chrome: environment, brand approval, post, queue, approval, video playing in the gallery.
- Measured risks: `rede_local` on macOS lets the rendered page reach localhost and the machine's LAN address (off by default; on Linux the key has no effect). A session WITHOUT sandbox in the same project can still write the approval file by indirect paths; accepted and documented (such a session already has the owner's whole disk), and every studio action with `requer` must run with sandbox. `npm audit` reports undici 7.25.0, pinned by hyperframes 0.9.6.
- Not proven: Safari (video playback and the screen); Linux; Windows only through CI; the Meta sheet without a real session after the final skill; importing the CSV into Google Ads Editor (an owner test; a CSV without BOM may break accents there); the effect of `worktree.bgIsolation` inside a git project.
- `painel/web/dist` rebuilt.

## 2.7.0

The panel chat has a list of skills to pick from.

- The left column of the chat has two views, "Conversas" and "Skills". The skills list has a search box and groups by theme (marketing, sales, design and UX, code, review and security, database, research and documents, video and media, others) or by plugin. Click a skill or drag it into the message box; it becomes a tag above the text (up to 6 per message). The request balloon shows the skills that went with it.
- `GET /api/habilidades` lists skills from installed plugins, the user's skills, the project's skills and optional extra folders (`habilidades_pastas` in `painel.json`). Skills of a disabled plugin or of an extra folder are marked "off the list": the session reads their `SKILL.md` by path instead of calling the Skill tool. Skills of `tune-up` and `tune-up-*` plugins show as always on and cannot be picked. Theme rules live in `painel/habilidades.json` (the skill and plugin name are matched before the description); the project package can add `habilidades.json` with its own rules and a plugin-to-group map.
- `POST /api/execucoes` and `POST .../responder` take `habilidades` (ids from the list, chat levels only). The server, never the screen, appends a short block to the prompt naming the chosen skills and saying the tune-up flow always applies; the block is stripped from the transcript and the event carries `habilidades`. A message that already contains one of the block's marker lines is refused.
- Skill files are untrusted: read without blocking, regular files only, 8 KB cap, names and folder names checked, descriptions masked, no file path sent to the screen. A plugin registry or settings file that cannot be read becomes a warning in the list.
- Picking skills tells the session which ones to use; it does not unload the others. Measured on CLI 2.1.322: `--settings` with `enabledPlugins` does start a session with fewer plugins, but the option is lost when the session is resumed, so the panel does not use it.
- `painel/web/dist` rebuilt.

## 2.6.0

The panel chat no longer needs the terminal.

- One screen: `/` and `/conversa/:id` draw the same chat (conversation list, conversation, box at the bottom) with a "who is working" side panel that shows the main session and its sub-agents live.
- Questions come to the chat. In chat levels (and actions with `"perguntas_no_chat": true`) the guard hook denies `AskUserQuestion`, stores the options and tells the session to ask in text and end its turn; the run then carries `pergunta` and `pode_responder`. Option buttons only fill the box; the person sends. Measured on CLI 2.1.322: a session blocked on `AskUserQuestion` has not written the question to the transcript yet, and a turn that ends with a written question shows as `blocked` + `idle`.
- Send a message while the session works or waits: `POST .../responder {texto, interromper: true}` (`pode_interromper`) stops its turn and wakes the same session with the message. On a permission prompt stuck in the terminal (`espera_terminal`) this cancels the prompt; the screen says so and keeps "open in terminal". The refusal for changed module rules covers this path too.
- The stored question is untrusted: read without blocking, regular files only, 64 KB cap, masked like everything else shown from a session, and dropped when it is older than the current turn or the session moved on.
- "Working" after a reply now ends as soon as the session has answered, not after a fixed wait. The CLI's automatic "No response requested." line is hidden.
- `painel/web/dist` rebuilt.

## 2.5.0

The panel closes the token door, masks what it shows and lets modules act.

- `GET /api/sessao` (the token) now answers only with `Sec-Fetch-Site: same-origin`. curl, other local programs and browsers that do not send `Sec-Fetch-Site` (Safari before 16.4) get 403 and can no longer run actions.
- Phones, e-mails and keys are masked in everything the panel shows from a session: transcript events (`cortar()` in `transcricao.py` is the single funnel, rules in `painel/mascara.py`), agents, tracking, and the request text and names of executions (the chat list and the first balloon). The registry still keeps the raw text.
- Module actions: `POST /api/modulos/{id}/acao` runs `agir` of an enabled module behind the same defenses as every POST; `dados` never goes to the log or to an error reply. `GET /api/modulos/{id}?fresco=1` skips the cache. A module's `INFO["negar"]` joins the deny rules of every session the panel starts, chat levels included. Fail-closed: an enabled module that does not load (or has an invalid `negar`) blocks every panel action with 409 until it is fixed or disabled in `painel.json`. Replies (`responder`) resume the session with the rules it was started with, so each session records the module deny rules it started with (`negar_modulos`) and a reply is refused with 409 before anything is stopped or resumed when an enabled module does not load or when the current module rules are not all among the recorded ones (a module enabled or changed after the session started); `pode_responder` is false in those cases (rules read with a 2 s limit, false on error). Entries recorded before this have no rules, so they can still be answered only while no module has deny rules. Session names are built from masked values (`-n`, registry) and `GET /api/estado` masks `sessoes[].nome`.
- `modulos_de_plugins` in `painel.json`: extra screens from installed plugins, as `plugin@marketplace:modulo`.
- New module blocks: `formulario`, `conversa` and `imagem`.
- `painel/web/dist` rebuilt from these sources.

## 2.4.3

Panel on Windows, from the first real CI run of the panel tests there (24 of 160 failed).

- Guard hook (`painel/travas.py`): the fixed protection of settings, the panel and the project package only understood `/`. Paths now go through one normaliser (backslash to slash, `.` and `..` resolved with `posixpath`, drive prefix, case-insensitive when the path looks like Windows or the system is Windows) on both sides of the comparison, added to the old checks, never replacing them. The allowed `dados` folder only counts when followed by a separator: `dadosx/` and `dados.json` are denied. Not yet proven on a real Windows session.
- Dates: `agora_iso` and `iso_local` build timezone-aware datetimes; the naive form raised `OSError 22` on Windows for small timestamps. Same ISO text as before in 7 time zones.

## 2.4.2

- Tests: `test_pitfall_skills_limite` hung on Windows, it was never slow. The test waited for `info` to exit before reading its stdout from a pipe; with 200 skills the answer is larger than a Windows pipe buffer (about 4 KB), so the child blocked on write and the wait timed out at any limit. stdout now goes to a temp file and the limit is back to 5 s. 2.4.1 raised the limit to 30 s on a wrong guess.

## 2.4.1

Panel groundwork (Part 0 of the studio plan).

- Panel on Windows: the run-registry lock moved to `painel/trava.py` and uses `msvcrt.locking` there (`fcntl.flock` elsewhere), same interface. Reading and replacing `execucoes.json` retry on `PermissionError` (Windows refuses to replace a file another thread has open); a persistent read error now raises instead of looking like an empty list. Panel tests run on all three systems in CI. Not yet proven on a real Windows machine: CI is the proof.
- CI: new `panel-web` job (Ubuntu) installs, tests and rebuilds the screens from an empty `dist` and fails when the committed build is stale. A rebuild must start from an empty `dist` (the CSS scanner reads the old bundle otherwise); `painel/README.md` says so.
- `info`: `pitfall_skills` does one `realpath` per plugin instead of one per file. `test_pitfall_skills_limite` went past 5 s on Windows runners; the cause was not measured, so the test now prints the time and waits up to 30 s (other tests keep 5 s).

## 2.4.0

The panel's home screen is now a chat.

- Home (`/`) is a chat: write the request, pick a level. The old home moved to `/resumo`. Each level is an action of group `chat` in `painel/acoes/chat.json`: ask only (sonnet, read-only), simple fix (opus, 1 reviewer, PR), moderate fix (opus high, executors + up to 2 reviewers, one PR), full change (fable, falling back to opus; `/tune-up:plan` with 2 Opus plan reviewers; no code), marketing (opus, drafts only).
- Any action may now set `modelos` (one alias or a preference list), `esforco` and `equipe`. The session starts with the first model the license has; the last one is the fallback. The panel probes the license once with a minimal `claude -p` (about 900 tokens), cached 7 days in the project's `dados/modelos.json`; `modelos_disponiveis` in `painel.json` overrides it.
- Reply in the same conversation: `POST /api/execucoes/{id}/responder`. It stops the idle process, waits for it to exit and runs `claude --bg --resume <sessionId> "text"` with no other option, which wakes the same session with its saved options, tool rules included (measured on CLI 2.1.322). If the CLI starts a copy instead, the copy is stopped and removed.
- The read-only level is enforced by rules, not only by the prompt: Edit/Write denied, and in Bash file writes, state-changing git, PRs and outbound data. The full-change level denies commit, push, PR and merge.
- A project package can replace a core level with the same id and `"substitui": true`, or add levels.
- Text parameters accept line breaks with `"linhas": true` (up to 6000 chars). POST body limit is 32 KB. `eventos?inteiro=1` returns full messages for the chat.
- `painel/web/dist` rebuilt from these sources.

## 2.3.1

- Panel: `painel/web/dist` (the prebuilt screens) is now in the repo. 2.3.0 said it was and it was not: an ignore rule left it out, so a fresh install only showed "run npm run build". CI now fails if the build is missing.

## 2.3.0

The panel: a local dashboard to follow and run the work.

- New `painel/` (Python stdlib server on 127.0.0.1 + prebuilt React screens) and `/tune-up:panel` to start it. Generic: it finds the project from the folder, works with no configuration, and holds no project names.
- Screens: phases and Parts read from the plans folder; Claude sessions with their sub-agents and workflows (model, effort, time, tools); live runs; follow-up lists.
- Buttons launch `claude --bg` from a closed list of actions; tool rules (deny / allow / hook) come from each action's JSON. `pular_permissoes` in `.tune-up/painel.json` (default off) adds `--dangerously-skip-permissions`; measured on CLI 2.1.322, deny rules and hook deny/ask still apply.
- A project adds screens (declarative blocks) and actions in `.tune-up/painel-projeto/`.
- UI and panel README are in Portuguese. macOS and Linux only for now. Panel tests run in CI on those two.

## 2.2.0

Fewer HIGH findings on the first pass, more work in parallel. From an audit of 10 measured Parts.

- `info`: new `pitfall_skills` (name, absolute SKILL.md path, `paths`) from installed modules. `part` always lists the matching ones under "Skills to read" and hands the same paths to the reviewers; no catalog needed.
- `part`: independent agents go in ONE message, in background (all mappers, all reviewers of an item, one checker per touched side). Read-only production aggregates (never personal values) go into the order as REAL DATA for items that read, filter or delete existing data. All CRITICAL/HIGH of all reviewers become ONE fix round that carries the original order and the cumulative diff; the re-review marks each previous finding closed or reopened. Progress is filled from the handoff json.
- Work order: new REAL DATA and UI STATES sections; TESTS asks for lint, types and related tests of the touched files plus the profile's sentinel tests.
- Executors: "Before handoff" self-check of failure paths, red -> green test per finding on a fix round, json block at the end. Reviewers: read the pitfalls after their own pass, json block before `Verdict:`.
- Guard (`agent`): a Workflow script is no longer denied for prose (3+ words) that mentions a forbidden model; short string literals and `model:` values still deny. `scriptPath` is now checked like `script` (unreadable or over 512 KB denies when the session model is forbidden). An Agent without `model` uses the `model:` of its definition file before being denied.
- Config: `plans_dir` accepts single spaces inside a segment.

## 2.1.2

Planning always lives in the local folder.

- `part`: goal, progress, later, research and handoff are read and written in the local `plans_dir` (main checkout), never only in the worktree. At close they are copied into the Part branch, so the PR carries them; the local copy stays the source. A sibling Part closed in the local progress counts as done even before its merge.
- `status`: reads the local progress, and cross-checks it with `git grep` over the phase branches. A closed line that exists only on a branch is reported as "local progress behind". A closed Part with no PR becomes "push/PR depends on the owner". An untracked phase folder in the checkout is not reported as odd.

## 2.1.1

Pitfalls grow from review findings.

- `part`: progress records per item the pitfall skills read and CRITICAL/HIGH per round (`HIGH 2->0`).
- `part` close: each CRITICAL/HIGH that can repeat becomes a drafted line for the matching pitfall skill (or a sharper existing line); the owner approves in one question and `/tune-up:learn` records it.

## 2.1.0

Windows support (native, with Git for Windows).

- Launcher `scripts/py`: hooks and skills run Python through it. It picks `python3`, `python` or `py -3` (3.9 or newer, the Microsoft Store alias is skipped), remembers the choice in the plugin data folder, sets `PYTHONUTF8=1`. Without Python the hooks fail open and the session start says so.
- `PowerShell` tool goes through the guard (hook matcher `Bash|PowerShell`): git/gh/psql checks, protected files and `bash_rules` apply; in talk and research modes only read-only PowerShell passes. Limits (variables, aliases, `Start-Process`, `-File`, .NET calls) are in the README.
- Git Bash paths (`/c/Users/...`, `/tmp`, `~`) are converted to Windows paths before comparison; the owner/permission checks that used `os.getuid` have a Windows equivalent (ACLs are not read; trusted files must be inside the user profile).
- `setup` checks Git, the launcher and Python first, and gives the `winget` commands to type when something is missing; `reference.md` has a Windows install for each optional tool.
- README: requirements and Windows notes. Docs for synced folders say `chmod u+w` is for macOS/Linux (Windows: `attrib -r`).
- Wrappers `cmd /c`, `powershell "..."`, `iex` and strings piped into `sh`/`bash` are opened one level; `.cmd`/`.bat`/`.ps1`/`.com` shims count as the command they wrap.
- Line limit also works on files with CRLF line endings.
- `terminal-title`: the tab title is now `${sequence}` only, so it no longer repeats the name (`Claude Code - claude`) before the conversation has a topic; `aplicar` updates the old value, `desfazer` removes either.
- README: workaround for the Windows `EPERM` rename error of `marketplace add` (install from a local clone).
- CI runs the test suite on Windows, macOS and Linux.

## 2.0.0

First public version.

- Skills: `setup`, `talk`, `new-project`, `design`, `plan`, `part`, `research`, `investigate`, `ship`, `learn`, `migration`, `status`, `handoff`, `git-clean`, `profile`, `evaluate`, `skills`, `terminal-title`.
- `setup`: guided first run (language, name, reply style, kinds of use) that writes `~/.config/tune-up/user.json`; optional tools (gh, claude-mem, fast-jev-compaction, Caveman, Ponytail, Graphify, ECC) installed only with consent, with the privacy of each one shown first.
- `talk`: interview, brainstorm and persona debate that produce project documents without code; `new-project` and `design` turn the vision into a scaffold and a design-token prototype.
- `terminal-title`: makes the terminal tab of VS Code-family editors show the conversation topic; `undo` reverts it.
- 12 agents with a fixed model and effort per role (`mapper`, `checker`, `persona`, `skill-finder`, `researcher`, `writer`, `executor-sonnet`, `executor-opus`, `plan-reviewer`, `reviewer-failures`, `reviewer-database`, `reviewer-security`).
- Hooks: git guards, production/Supabase guard, research mode, talk mode, forbidden subagent models, self-protection of settings, plugin and profile files, secret and new-rule notices, SessionStart line.
- Line limit: code files may not pass 450 lines (`line_limit`); `tune-up: allow-long <reason>` in the first 5 lines allows an exception.
- Language: messages and names in English and Brazilian Portuguese, set per user (`user.json`) or per project; `names_override` for document names.
- Output style `caveman-summary` (optional, not forced): final answer as a short plain-language block.
- Evals: `learn-fires`, `investigate-fires`, `skills-finder-fires`, `research-no-edit`, `talk-no-code`, `status-summary`.
