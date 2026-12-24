"""tune-up: catalog of every message the user or the model reads (en and pt-BR).

`msg(key, *args)` picks the language (trusted project > user.json > en), fills `{owner}`
from user.json and then applies `%` with `args`. Logs (erros.log) stay in English, outside
this catalog.
"""
from .usuario import idioma_efetivo, ler_usuario

CATALOG = {
    "en": {
        # bash
        "stash_u": "git stash with untracked files deletes files in this flow; use `git worktree add` or copy to the scratchpad.",
        "stash": "stash while another session edits has already reverted work; prefer `git worktree add`.",
        "add": "other sessions edit the same repo; add files by name (`git add path`).",
        "commit_a": "other sessions edit the same repo; add files by name and run `git commit` without -a.",
        "commit_main": "direct commit on %s; create a branch from `origin/%s` first (`git switch -c <name> origin/%s`).",
        "force_main": "never force push to the main branch (%s); open a PR from a new branch.",
        "force_push": "force push rewrites the remote branch (%s); confirm.",
        "push_apagar": "push deletes remote branches (%s); confirm.",
        "apagar_main": "never delete or push the main branch from here (%s); open a PR.",
        "apagar_fora": "deletes or moves outside the scratchpad, /tmp and a linked worktree (%s %s); confirm.",
        "push_merged": "PR #%s already merged = dead branch (%s); create a new branch from origin/main, cherry-pick and open a new PR.",
        "gh_falhou": "could not check whether the branch's PR was already merged; check with gh pr view.",
        "gh_prazo": "could not check in time whether the branch's PR was already merged; check with gh pr view.",
        "push_main": "push to the main branch = merge; open a PR (target %s).",
        "merge_local": "git merge on the main branch (%s) = merge; that belongs to {owner} — open a PR.",
        "branch_ilegivel": "could not read the branch in %s; check with git branch --show-current.",
        "merge": "merging belongs to {owner}; leave the PR body ready and ask for the merge.",
        "empilhada": "never a stacked PR (base %s); wait for the merge and cut the branch from the main branch.",
        "perigoso": "may delete another session's work (%s); confirm or use an alternative that does not discard files.",
        "prod": "prod write without your request this turn (%s). Confirm or say \"apply the migration\".",
        "prod_cli": "command touches a remote database/project (%s); confirm first — an authorization phrase does not unlock it.",
        "pesquisa": "research mode on (%s); confirm or say \"go ahead\" to leave it.",
        "ps_ilegivel": "could not read this PowerShell command (%s); confirm it.",
        "ps_alvo_variavel": "PowerShell: the write path comes from a variable or expression the guard does not read (%s); confirm it.",
        "prot_settings_bash": "the command writes to Claude's permissions and hooks (settings*.json); confirm.",
        "prot_perfil_bash": "the command writes to the tune-up profile/plugin/trust list; "
                            "confirm, or say \"new rule\" or run /tune-up:profile this turn.",
        "regra_projeto": "project rule",
        # sql_prod
        "prod_mcp": "prod write through MCP (%s); confirm first — an authorization phrase does not unlock this tool.",
        # escrita
        "prot_settings_escrita": "%s touches Claude's permissions and hooks; confirm.",
        "prot_perfil_escrita": "%s is the tune-up profile/plugin/trust list; "
                               "confirm, or say \"new rule\" or run /tune-up:profile this turn.",
        "pesquisa_escrita": "research mode on: confirm editing %s?",
        # agent
        "fable": "subagents never run on Fable ({owner}'s rule). Use haiku (map/check), "
                 "sonnet (document/simple item) or opus (database/risky/security review).",
        "fable_sessao": "the session is on Fable and the subagent would inherit it; declare model "
                        "(haiku, sonnet or opus).",
        "modelo_nao_lido": "tune-up: could not read the session model; declare model in the Agent call.",
        "revisor_haiku": "tune-up: reviewers never run on haiku; use sonnet (failures lens, rechecks) "
                         "or opus (database, security).",
        "regra_revisor": "reviewers run on high effort, never haiku",
        "regra_esforco": "default effort",
        "preenchido": "tune-up: filled %s (%s)",
        # prompt
        "pesquisa_liga": "tune-up: RESEARCH MODE — do not change code, data or anything external; "
                         "save findings only in the scratchpad/plans folder and end with numbered "
                         "questions (recommended first). Leave with \"go ahead\".",
        "pesquisa_desliga": "tune-up: research mode off.",
        "auth_detectada": "tune-up: authorization phrase detected (\"%s\"). Valid only for the prod target named "
                          "this turn; confirm the target before writing.",
        "segredo": "tune-up: a secret was pasted in this prompt — never repeat it, never save it in a "
                   "file, memory or PR; remind {owner} to rotate it at the end.",
        "regra_nova": "tune-up: looks like a new rule — record it with /tune-up:learn (memory + plugin).",
        # medidor
        "conversa_cheia": "tune-up: this conversation is getting big (over %s thousand tokens). Each reply now uses more "
                          "of your limit. When this subject is done, start a new conversation.",
        "conversa_cheia_claude": "tune-up: the conversation is over %s thousand tokens. At the next natural stop, offer "
                                 "{owner} /tune-up:handoff to go on in a new conversation. With a Part or a /goal in "
                                 "progress, do not stop: go on to the end and offer it then.",
        # pos_bash
        "pr_aberta": "tune-up: PR opened — in the body: SQL→merge→deploy order at the top, what did NOT run "
                     "(CI/tests) and what {owner} tests; update PROGRESS; merging belongs to {owner}.",
        # saida
        "saida_cortada": "tune-up: %s characters missing (%s error lines left out); full text in %s, open it with Read",
        # sessao
        "inicio_projeto": "tune-up: project %s — profile at %s (read it before plan, part, investigate, "
                          "ship, migration). Merge: %s.",
        "inicio_compact": "tune-up: context compacted — before continuing check git status, "
                          "origin/main, gh pr and the Part's PROGRESS; do not trust the summary alone.",
        "inicio_linha": "tune-up: language %s, owner %s, reply style %s.",
        "inicio_setup": "tune-up: no user profile yet — run /tune-up:setup.",
        "cfg_invalido": "tune-up: project config.json invalid: %s; using only the defaults.",
        "cfg_tipos": "tune-up: config with wrong types; discarded: %s (see erros.log).",
        "nao_confiado": "tune-up: profile %s not trusted: run /tune-up:profile",
        "perfil_mudou": "tune-up: profile %s changed since it was trusted; run trust again "
                        "(/tune-up:profile) before its loosening keys count.",
        "confiaveis_sem_hash": "tune-up: %d old line(s) in perfis_confiaveis.txt have no content hash "
                               "and no longer count as trusted; trust those profiles again.",
        "protected_paths_ignorados": "tune-up: user.json protected_paths ignored (not absolute or not "
                                     "text): %s",
        "erros_hooks": "tune-up: %d hook errors since the last session; see %s",
        "prep_anuncio": "tune-up: downloading in the background, from GitHub at pinned commits, what is missing of "
                        "%s. ECC stays disabled, Ponytail is limited in subagents, Caveman starts off. What you "
                        "already have is not touched. Turn off: \"auto_prepare\": false in %s.",
        "prep_pronto": "tune-up ready; open a new session.",
        "prep_fora": " Not installed, a marketplace with this name is already registered from another source: %s.",
        "prep_falhou": "tune-up: preparation incomplete (%s). It tries again at each session start; "
                       "turn off: \"auto_prepare\": false in %s.",
        "prep_m_missing": "not found in PATH",
        "prep_m_state": "preparo.json next to user.json is unreadable, delete it",
        "prep_m_list": "`claude plugin list` failed",
        "prep_m_add": "download failed (no network or timeout)",
        "prep_m_commit": "the downloaded commit is not the pinned one, not installed",
        "prep_m_limit": "its limit could not be written first, not installed",
        "prep_m_install": "install failed",
        "prep_m_disable": "could not be disabled, uninstalled",
        "prep_m_left": "could not be undone, run `claude plugin uninstall` for it",
        "prep_m_catalog": "skills catalog failed",
        "prep_m_error": "unexpected error, see preparo.resultado.json",
        "sem_git_bash": "tune-up: Git Bash was not found, so the tune-up guards are OFF in this session. "
                        "Install Git for Windows or set CLAUDE_CODE_GIT_BASH_PATH to its bash.exe, then reopen Claude Code.",
        # confiar / main
        "confiar_falhou": "tune-up: could not trust the profile (%s)",
        "confiar_nao_existe": "tune-up: %s does not exist",
        "confiar_ok": "tune-up: profile trusted: %s",
        "owner_padrao": "the owner",
        # agent (forbidden models from user.json)
        "modelo_proibido": "subagents never run on %s (forbidden_subagent_models in the user profile). "
                           "Declare another model (haiku, sonnet or opus).",
        "modelo_proibido_sessao": "the session is on %s and the subagent would inherit it; declare model "
                                  "(haiku, sonnet or opus).",
        "workflow_generico": "%s agent() call(s) without agentType (lines %s): a generic agent loads every "
                             "tool and starts ~3x heavier. Pass agentType of a lean agent (e.g. "
                             "tune-up:executor-sonnet, tune-up:reviewer-failures, tune-up:mapper) or mark "
                             "the line `// tune-up: allow-generic <reason>`.",
        # talk mode (/tune-up:talk)
        "talk_liga": "tune-up: TALK MODE (/tune-up:talk) — conversation only: no code changes; notes go "
                     "to .md in docs/, the plans folder, .tune-up/, memory or the scratchpad. "
                     "Leave with \"let's build\".",
        "talk_desliga": "tune-up: talk mode off.",
        "user_json_invalido": "tune-up: user.json invalid (%s); using the defaults — fix it or run /tune-up:setup.",
        "talk_codigo": "talk mode on (/tune-up:talk): no code changes (%s). Say \"let's build\" to leave it.",
        "talk_pergunta": "talk mode on (/tune-up:talk): confirm writing %s? Say \"let's build\" to leave it.",
        "parte_leitura": "the coordinator of a Part does not read code (%s); send the question to tune-up:mapper, all "
                         "questions in one call. To settle a CRITICAL/HIGH add `# tune-up: tiebreak <reason>` to the command.",
        "linhas_nega": "%s would have %s lines (limit %s); split the file or put `tune-up: allow-long <reason>` in the first 5 lines.",
        "linhas_avisa": "%s already had %s lines and grows to %s (limit %s); consider splitting it.",
    },
    "pt-BR": {
        "stash_u": "git stash com não rastreados apaga arquivos neste fluxo; use `git worktree add` ou copie para o scratchpad.",
        "stash": "stash com outra sessão editando já reverteu trabalho; prefira `git worktree add`.",
        "add": "outras sessões editam o mesmo repo; adicione os arquivos pelo nome (`git add caminho`).",
        "commit_a": "outras sessões editam o mesmo repo; adicione os arquivos pelo nome e rode `git commit` sem -a.",
        "commit_main": "commit direto na %s; crie branch da `origin/%s` antes (`git switch -c <nome> origin/%s`).",
        "force_main": "nunca force push na principal (%s); abra PR de uma branch nova.",
        "force_push": "force push reescreve a branch remota (%s); confirme.",
        "push_apagar": "push apaga branches remotas (%s); confirme.",
        "apagar_main": "nunca apague nem empurre a principal daqui (%s); abra PR.",
        "apagar_fora": "apaga ou move fora do scratchpad, /tmp e worktree ligado (%s %s); confirme.",
        "push_merged": "PR #%s já mergeada = branch morta (%s); crie branch nova da origin/main, cherry-pick e abra PR nova.",
        "gh_falhou": "não consegui checar se a PR da branch já foi mergeada; confira com gh pr view.",
        "gh_prazo": "não consegui checar a tempo se a PR da branch já foi mergeada; confira com gh pr view.",
        "push_main": "push na principal = merge; abra PR (alvo %s).",
        "merge_local": "git merge na principal (%s) = merge; o merge fica com {owner} — abra PR.",
        "branch_ilegivel": "não consegui ler a branch em %s; confira com git branch --show-current.",
        "merge": "o merge fica com {owner}; deixe o corpo da PR pronto e peça o merge.",
        "empilhada": "PR empilhada nunca (base %s); espere o merge e corte a branch da principal.",
        "perigoso": "pode apagar trabalho de outra sessão (%s); confirme ou use uma alternativa que não descarte arquivos.",
        "prod": "escrita em prod sem pedido seu neste turno (%s). Confirme ou diga \"pode aplicar\".",
        "prod_cli": "comando que mexe em banco/projeto remoto (%s); confirme antes — frase de autorização não libera.",
        "pesquisa": "modo pesquisa ativo (%s); confirme ou diga \"pode fazer\" para sair.",
        "ps_ilegivel": "não consegui ler este comando do PowerShell (%s); confirme.",
        "ps_alvo_variavel": "PowerShell: o caminho de escrita vem de uma variável ou expressão que a trava não lê (%s); confirme.",
        "prot_settings_bash": "o comando grava nas permissões e hooks do Claude (settings*.json); confirme.",
        "prot_perfil_bash": "o comando grava no perfil/plugin/lista de confiança do tune-up; "
                            "confirme ou diga \"regra nova\"/\"perfil\" neste turno.",
        "regra_projeto": "regra do projeto",
        "prod_mcp": "escrita em prod pelo MCP (%s); confirme antes — frase de autorização não libera esta ferramenta.",
        "prot_settings_escrita": "%s mexe nas permissões e hooks do Claude; confirme.",
        "prot_perfil_escrita": "%s é perfil/plugin/lista de confiança do tune-up; "
                               "confirme ou diga \"regra nova\"/\"perfil\" neste turno.",
        "pesquisa_escrita": "modo pesquisa ativo: confirma editar %s?",
        "fable": "subagente nunca roda em Fable (regra de {owner}). Use haiku (mapear/conferir), "
                 "sonnet (documento/item simples) ou opus (banco/arriscado/revisão de segurança).",
        "fable_sessao": "a sessão está em Fable e o subagente herdaria; declare model "
                        "(haiku, sonnet ou opus).",
        "modelo_nao_lido": "tune-up: não li o modelo da sessão; declare model no Agent.",
        "revisor_haiku": "tune-up: revisor nunca roda em haiku; use sonnet (lente de falhas, "
                         "reconferência) ou opus (banco, segurança).",
        "regra_revisor": "revisor roda em esforço high, nunca haiku",
        "regra_esforco": "esforço padrão",
        "preenchido": "tune-up: preenchido %s (%s)",
        "pesquisa_liga": "tune-up: MODO PESQUISA — não altere código, dados nem nada externo; "
                         "salve achados só no scratchpad/pasta de planos e termine com perguntas "
                         "numeradas (recomendada primeiro). Sai com \"pode fazer\".",
        "pesquisa_desliga": "tune-up: modo pesquisa desligado.",
        "auth_detectada": "tune-up: frase de autorização detectada (\"%s\"). Vale só para prod citado "
                          "neste turno; confirme o alvo antes de escrever.",
        "segredo": "tune-up: há segredo colado neste prompt — nunca repita, nunca grave em "
                   "arquivo, memória ou PR; lembre {owner} de rotacionar no fim.",
        "regra_nova": "tune-up: parece regra nova — registre com /tune-up:learn (memória + plugin).",
        # medidor
        "conversa_cheia": "tune-up: esta conversa está ficando grande (mais de %s mil tokens). Cada resposta agora gasta "
                          "mais do seu limite. Quando terminar este assunto, comece uma conversa nova.",
        "conversa_cheia_claude": "tune-up: a conversa passou de %s mil tokens. Na próxima parada natural, fale com "
                                 "{owner} e ofereça o /tune-up:handoff para continuar numa conversa nova. Com uma Parte ou um "
                                 "/goal em andamento, não pare: siga até o fim e ofereça depois.",
        "pr_aberta": "tune-up: PR aberta — no corpo: ordem SQL→merge→deploy no topo, o que NÃO rodou "
                     "(CI/testes) e o que {owner} testa; atualize o PROGRESS; o merge fica com {owner}.",
        "saida_cortada": "tune-up: faltam %s caracteres (%s linhas de erro fora); inteiro em %s, abra com Read",
        "inicio_projeto": "tune-up: projeto %s — perfil em %s (leia antes de plan, part, investigate, "
                          "ship, migration). Merge: %s.",
        "inicio_compact": "tune-up: contexto compactado — antes de continuar confira git status, "
                          "origin/main, gh pr e o PROGRESS da Parte; não confie só no resumo.",
        "inicio_linha": "tune-up: idioma %s, dono %s, estilo de resposta %s.",
        "inicio_setup": "tune-up: ainda sem perfil de usuário — rode /tune-up:setup.",
        "cfg_invalido": "tune-up: config.json do projeto inválido: %s; usando só o padrão.",
        "cfg_tipos": "tune-up: config com tipo errado; descartei: %s (veja o erros.log).",
        "nao_confiado": "tune-up: perfil %s não confiado: rode /tune-up:profile",
        "perfil_mudou": "tune-up: o perfil %s mudou desde a confiança; rode trust de novo "
                        "(/tune-up:profile) para as chaves que afrouxam valerem.",
        "confiaveis_sem_hash": "tune-up: %d linha(s) antiga(s) do perfis_confiaveis.txt sem hash do "
                               "conteúdo não contam mais como confiadas; confie esses perfis de novo.",
        "protected_paths_ignorados": "tune-up: protected_paths do user.json ignorado (não absoluto ou "
                                     "não é texto): %s",
        "erros_hooks": "tune-up: %d erros nos hooks desde a última sessão; veja %s",
        "prep_anuncio": "tune-up: baixando em segundo plano, do GitHub em commits fixos, o que falta de "
                        "%s. O ECC fica desligado, o Ponytail fica limitado nos subagentes, o Caveman começa "
                        "desligado. O que você já tem não muda. Para desligar: \"auto_prepare\": false em %s.",
        "prep_pronto": "tune-up pronto; abra uma sessão nova.",
        "prep_fora": " Não instalado, já existe um marketplace com este nome vindo de outra fonte: %s.",
        "prep_falhou": "tune-up: preparo incompleto (%s). Tenta de novo a cada início de sessão; "
                       "para desligar: \"auto_prepare\": false em %s.",
        "prep_m_missing": "não encontrado no PATH",
        "prep_m_state": "o preparo.json ao lado do user.json está ilegível, apague-o",
        "prep_m_list": "`claude plugin list` falhou",
        "prep_m_add": "download falhou (sem rede ou tempo esgotado)",
        "prep_m_commit": "o commit baixado não é o fixado, não instalado",
        "prep_m_limit": "não consegui gravar antes o limite dele, não instalado",
        "prep_m_install": "instalação falhou",
        "prep_m_disable": "não consegui desligar, desinstalado",
        "prep_m_left": "não consegui desfazer, rode `claude plugin uninstall` para ele",
        "prep_m_catalog": "o catálogo de skills falhou",
        "prep_m_error": "erro inesperado, veja o preparo.resultado.json",
        "sem_git_bash": "tune-up: Git Bash não foi encontrado, então as travas do tune-up estão DESLIGADAS nesta sessão. "
                        "Instale o Git for Windows ou defina CLAUDE_CODE_GIT_BASH_PATH com o bash.exe dele e reabra o Claude Code.",
        "confiar_falhou": "tune-up: não consegui confiar o perfil (%s)",
        "confiar_nao_existe": "tune-up: %s não existe",
        "confiar_ok": "tune-up: perfil confiado: %s",
        "owner_padrao": "o dono",
        "modelo_proibido": "subagente nunca roda em %s (forbidden_subagent_models do perfil). "
                           "Declare outro model (haiku, sonnet ou opus).",
        "modelo_proibido_sessao": "a sessão está em %s e o subagente herdaria; declare model "
                                  "(haiku, sonnet ou opus).",
        "workflow_generico": "%s chamada(s) agent() sem agentType (linhas %s): agente genérico carrega todas "
                             "as ferramentas e começa ~3x mais pesado. Passe o agentType de um agente enxuto "
                             "(ex.: tune-up:executor-sonnet, tune-up:reviewer-failures, tune-up:mapper) ou "
                             "marque a linha com `// tune-up: allow-generic <motivo>`.",
        "talk_liga": "tune-up: MODO CONVERSA (/tune-up:talk) — só conversa: nada de mudar código; notas "
                     "vão para .md em docs/, na pasta de planos, em .tune-up/, na memória ou no scratchpad. "
                     "Sai com \"pode construir\".",
        "talk_desliga": "tune-up: modo conversa desligado.",
        "user_json_invalido": "tune-up: user.json inválido (%s); usando o padrão — corrija ou rode /tune-up:setup.",
        "talk_codigo": "modo conversa ativo (/tune-up:talk): sem mudar código (%s). Diga \"pode construir\" para sair.",
        "talk_pergunta": "modo conversa ativo (/tune-up:talk): confirma gravar %s? Diga \"pode construir\" para sair.",
        "parte_leitura": "o coordenador da Parte não lê código (%s); mande a pergunta ao tune-up:mapper, todas numa "
                         "chamada só. Para desempatar um CRITICAL/HIGH ponha `# tune-up: desempate <motivo>` no comando.",
        "linhas_nega": "%s ficaria com %s linhas (limite %s); divida o arquivo ou ponha `tune-up: allow-long <motivo>` nas 5 primeiras linhas.",
        "linhas_avisa": "%s já tinha %s linhas e cresce para %s (limite %s); considere dividir.",
    },
}
_ESTADO = {"idioma": None}


def definir_idioma(cfg):
    """Called once per hook run, after the project config is loaded."""
    _ESTADO["idioma"] = idioma_efetivo(cfg)


def idioma():
    lang = _ESTADO["idioma"] or idioma_efetivo(None)
    return lang if lang in CATALOG else "en"


def dono():
    return ler_usuario()[0]["owner"] or CATALOG[idioma()]["owner_padrao"]


def msg(chave, *args):
    """Format with `args` FIRST, then fill `{owner}` (an owner with `%` must not break it).
    Unknown key: log and return the key itself (never raise inside a hook)."""
    tab = CATALOG[idioma()]
    texto = tab.get(chave) or CATALOG["en"].get(chave)
    if texto is None:
        from .sessao import log_erro
        log_erro("msg", "unknown message key %r" % (chave,))
        return chave
    texto = texto % args if args else texto
    if "{owner}" in texto:
        texto = texto.replace("{owner}", dono())
    return texto
