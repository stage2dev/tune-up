# Painel tune-up (v2)

Página local para acompanhar as fases do tune-up, as sessões e sub-agentes do Claude Code que estão rodando e as listas de trabalho, e para **rodar ações numa sessão do Claude Code em segundo plano** (um botão = um `claude --bg`).

O núcleo (esta pasta) é genérico e serve a qualquer projeto. O que é de um projeto mora fora dele:

- `<raiz>/.tune-up/painel.json`: configuração (tudo opcional);
- `<raiz>/.tune-up/<pacote>/` (padrão `painel-projeto`): ações extras, telas extras (módulos) e dados.

Sem `painel.json` e sem pacote o painel sobe do mesmo jeito, com as telas Chat, Resumo, Agentes, Fases, Execuções e Acompanhamento e avisos dizendo o que falta.

## Rodar

```sh
sh <plugin>/scripts/py -B <painel>/painel.py      # http://127.0.0.1:8787/
sh <plugin>/scripts/py -B <painel>/painel.py --projeto /meu/projeto --port 8790 --plans-dir /meu/projeto/.planning
```

Raiz do projeto, nesta ordem: `--projeto`, a variável `TUNEUP_PAINEL_PROJETO`, a primeira pasta com `.tune-up/` subindo a partir do cwd, ou dois níveis acima da pasta do painel (quando ele mora em `<raiz>/.tune-up/painel`).

No Windows o Git Bash é obrigatório: sem ele o Claude Code roda os hooks no PowerShell e todas as travas do tune-up ficam desligadas, sem erro nenhum. O painel avisa no topo da tela e no stderr. Correção: instale o Git for Windows ou defina `CLAUDE_CODE_GIT_BASH_PATH` com o `bash.exe` dele.

Testes: `python3 -B -m unittest` (nesta pasta; no Windows, `python` ou `py -3`). Python 3.9, só biblioteca padrão.

A tela em React mora em `web/` (`npm run build` gera `web/dist`). Sem `web/dist`, a raiz mostra só um aviso pedindo a build.
Em modo dev (Vite em 5173 com proxy para 8787), ponha `"origens_extras": ["http://127.0.0.1:5173"]` no `painel.json`, senão os POST dão 403.

## Tela compilada

`painel/web/dist` (a tela em Vite) vai commitada no repo. Toda PR que mexe em `painel/web/src` refaz o `dist` na mesma PR:

```
cd painel/web && npm ci && rm -rf dist && npm run build
```

Apague o `dist` antes: o Tailwind lê o `dist` antigo em busca de classes e, sem isso, o CSS sai diferente. O CI roda os testes, refaz o build e falha se o `dist` commitado estiver velho.

## `painel.json`

Tipos em `contrato/api.d.ts` (`PainelJson`). Caminho relativo vale a partir da raiz. Valor ruim vira aviso e cai no padrão.

| campo | padrão |
|---|---|
| `nome` | nome da pasta raiz |
| `repo` | a raiz, se tiver `.git`; senão a 1ª subpasta com `.git` |
| `plans_dir` | `<repo>/.planning` (se tiver `phases/`), senão `<raiz>/.planning` |
| `claude_bin` | `claude` |
| `max_execucoes` | 2 (1 a 10). Conta também as sessões do Claude ocupadas neste projeto abertas fora do painel |
| `pular_permissoes` | `false`. Com `true`, toda sessão sai com `--dangerously-skip-permissions`: os pedidos comuns de permissão somem, mas as regras de negar e o gancho de cada ação continuam valendo (medido no CLI 2.1.322). Uma regra que "pergunta" ainda para a sessão em "precisa de você". |
| `porta` | 8787 |
| `guarda` | `guarda.py` do plugin tune-up achado em `~/.claude/plugins/installed_plugins.json`; sem plugin, segue com aviso |
| `origens_extras` | nenhuma |
| `pacote` | `painel-projeto` (nome simples de pasta dentro de `.tune-up`; atalho para fora é ignorado) |
| `modulos` | `[]` (ids de telas extras do pacote que ficam ligadas) |
| `modulos_de_plugins` | `[]` (telas extras de plugins instalados, no formato `plugin@marketplace:modulo`; ver Módulos) |
| `acoes_de_plugins` | `[]` (ações de plugins instalados, no formato `plugin@marketplace`; ver Botões) |
| `modelos_disponiveis` | nada: o painel sonda a licença. `{"fable": false}` (ou `true`) vence a sonda |
| `areas_acompanhamento` | nenhuma: toda lista cai em "geral" |
| `projeto_mem` / `claude_mem_db` | nome da pasta raiz / `~/.claude-mem/claude-mem.db` |

Exemplo:

```json
{
  "nome": "Minha Loja",
  "pacote": "painel-projeto",
  "modulos": ["vendas"],
  "areas_acompanhamento": [
    {"id": "vendas", "titulo": "Vendas", "regex": "^(vendas-|crm-)"},
    {"id": "dev", "titulo": "Desenvolvimento", "regex": ".*"}
  ]
}
```

Chave que o núcleo não conhece é ignorada, mas chega aos módulos em `ctx["config"]`.

## Pacote do projeto

```
.tune-up/<pacote>/
  acoes/*.json            ações extras (mesmo formato de acoes/dev.json, com "grupo")
  modulos/<id>/modulo.py  telas extras declarativas
  dados/                  arquivos gravados pelas ações; também o registro das execuções
```

### Módulos embutidos (Estúdio, Vendas e Marketing)

O Estúdio, o Vendas e o Marketing vêm dentro do próprio tune-up (`embutidos.py`, lista fixa) e chegam desligados. A tela **Módulos** (`/modulos`) tem um botão para cada um; ligado ou desligado fica em `<dados>/embutidos-ligados.json`, que só o servidor grava. Não precisa editar `painel.json`, usar `--aceitar-extensao` nem instalar plugin separado. `GET /api/embutidos` lista os três e `POST /api/embutidos/<id>` (`{"ligado": true|false}`) liga ou desliga. A mesma tela tem a seção **Plugins**: `GET /api/plugins` lista os plugins do Claude Code (`enabledPlugins` do usuário, do projeto e do local) e `POST /api/plugins` (`{"id": ..., "enabled": true|false}`) troca só o booleano no settings do usuário, com backup; vale na próxima sessão e o tune-up não se desliga por aqui. A linha antiga `"modulos_de_plugins": ["tune-up-studio@...:estudio"]` (`tune-up-vendas@...:vendas` ou `tune-up-mkt@...:mkt`) ainda conta como ligado até o dono usar o botão, e a tela avisa que a linha pode ser removida; `acoes_de_plugins: ["tune-up-studio@..."]` é ignorada com um aviso para ligar o Estúdio em Módulos. As pastas `tune-up-studio/`, `vendas/` e `tune-up-mkt/` ficam protegidas das sessões lançadas pelo painel (uma sessão não edita arquivos ali), ligadas ou não. O Marketing mostra o estado das contas e tem o botão "Conferir contas", que roda `scripts/contas.py status` em segundo plano. O `--aceitar-extensao` vale só para módulos e ações de plugins de terceiros.

### Módulos (telas extras)

`modulo.py` expõe `INFO = {"id", "titulo", "icone"}` e `montar(ctx) -> dict`, com `ctx = {"raiz", "pacote", "dados", "config", "hoje"}`. A resposta tem `alertas` (`{nivel: info|atencao|critico, texto}`) e `abas` (`{id, titulo, blocos}`); cada bloco tem um `tipo`: `kpis`, `tabela`, `lista`, `serie`, `texto` ou `acoes` (botões das ações de um grupo). Tipos exatos em `contrato/api.d.ts`.

- Só carrega ids listados em `modulos` (`^[a-z0-9_-]{1,40}$`), e só se o arquivo real fica dentro de `<pacote>/modulos/<id>/` (atalho para fora é recusado).
- Módulos de plugin (opt-in): `"modulos_de_plugins": ["plugin@marketplace:vendas"]` carrega `<installPath>/painel/modulos/vendas/modulo.py` do plugin instalado (`installed_plugins.json`; com várias versões vale a de `lastUpdated` mais recente). Rotas, menu e API usam só o id curto (`vendas`). Mesma checagem de caminho real (dentro de `painel/modulos/<id>/`) e mesmo `ctx`. Entrada malformada, plugin não instalado, arquivo ausente, atalho para fora, id repetido ou igual a um módulo de `modulos` é recusada com aviso e o painel segue. **Segurança:** ligar um módulo de plugin roda o código Python desse plugin dentro do processo do painel; por isso só vale se o projeto nomeia o plugin e o marketplace exatos.
- O módulo pode importar arquivos irmãos (`import util`). O import é isolado: cada módulo vê os seus irmãos, mesmo com nome igual a um arquivo do núcleo (`config.py`) ou de outro módulo, e nada fica no `sys.path` do servidor. Faça esses imports no topo do arquivo; import dentro de função não acha os irmãos.
- `montar()` roda com tempo limite de 20 s; exceção ou demora vira 500 só daquele módulo. Resultado fica 30 s em cache. `GET /api/modulos/{id}?fresco=1` monta de novo sem olhar o cache.
- Ações do módulo (opcional): `INFO["acoes"]` lista os nomes aceitos e `agir(ctx, acao, dados) -> dict` faz a ação; a tela chama `POST /api/modulos/{id}/acao` com `{"acao": texto, "dados": objeto}` e recebe `{"ok": true, "resultado": {...}}`. `dados` chega intacto ao módulo (pode levar um código de uso único digitado na tela) e o painel nunca registra esse conteúdo nem o devolve por conta própria; o `resultado` de `agir` volta como veio, então `agir` não pode ecoar segredo. Respostas: 400 se `acao` não está em `INFO["acoes"]`, falta ou `dados` não é objeto; 404 se o módulo não existe, não está ligado ou não tem `agir`; 500 se `agir` quebra (sem o texto da exceção, só o tipo); 200 com `resultado: {}` e um aviso se `agir` voltou sem erro mas com algo que não é objeto JSON (a ação já aconteceu); 422 `{"erro": mensagem}` se `agir` devolve `{"ok": false, "mensagem": texto}` (a tela mostra o erro, não "Feito."; o cache da tela é apagado como em qualquer ação que voltou); 504 se passa de 20 s, com o texto "A ação ainda está rodando. Não repita; atualize a tela para ver o resultado." (a ação segue rodando; quando termina, apaga o cache da tela); 409 se outra ação do mesmo módulo ainda roda. A trava das ações é separada da de `montar()` (uma tela montando não barra uma ação). Ação que volta sem erro apaga o cache da tela, e um `montar()` que já estava rodando não grava o resultado velho.
- Esquema do comando (opcional): `INFO["esquemas"] = {acao: {campo: tipo}}`, tipo `texto` (até 2000), `booleano` ou `numero`. Para a ação com esquema, campo fora dele ou com outro tipo dá 400 (o texto não repete o campo) e `agir` não roda; esquema malformado dá 500. Ação sem esquema recebe `dados` intacto, como antes.
- Aprovação do dono: o ctx de `agir` (nunca o de `montar`) traz `ler_dono()` e `gravar_dono(chave, valor)`, que grava `valor` + `gravado_em` em `<dados>/<id>-dono.json` (escrita atômica). Só vale para módulo cujo arquivo está em `sandbox.DONO` (hoje `estudio-dono.json`), porque esse arquivo é negado a toda sessão; para outro módulo `gravar_dono` levanta `ValueError`. Arquivo que não abre nunca é sobrescrito.
- `agir` tem de ser idempotente para um id que o cliente manda em `dados` (o bloco de conversa manda `id_cliente`, um por mensagem, o mesmo nas novas tentativas): o mesmo id não pode fazer o efeito duas vezes. `agir` tem de ter tempo limite próprio em toda chamada de rede: o painel não consegue parar a thread, e um `agir` que nunca volta deixa o módulo em 409 até o painel reiniciar.
- Regras de negar do módulo (opcional): `INFO["negar"]` é uma lista de textos no formato do `negar` de uma ação (regra de permissão, ex. `"mcp__servico__apagar"`). O núcleo junta as regras de todos os módulos ligados no `permissions.deny` de **toda** sessão que o painel dispara. Só o `INFO` é lido (`montar()` não roda nem precisa existir), antes das travas do lançador e com tempo limite de 20 s. Fecha na dúvida: se um módulo ligado (do projeto ou de plugin) não carrega, passa do tempo no import, some do disco ou tem `INFO["negar"]` inválido (uma entrada ruim basta), **nenhuma** ação dispara: `POST /api/execucoes` responde 409 "A tela <id> não carregou; corrija ou desligue-a em painel.json antes de rodar ações." e `GET /api/acoes` mostra o aviso. Módulo sem a chave `negar` não muda nada.
- O servidor confere a forma mínima (alerta fora do formato, aba sem `id`/`blocos` e bloco sem `tipo` saem com aviso); o resto do bloco passa como veio.
- Caixa de entrada: o bloco `caixa` traz `conversas` (`{id, titulo, detalhe?, quando?, selo?, nao_lidas?, ativa?}`), `abrir: {acao, dados_fixos?}` e, opcional, a `conversa` aberta (mesmo formato do bloco `conversa`, sem `tipo`). Clicar numa linha chama `abrir.acao` com `{...dados_fixos, conversa_id}`; o `agir` marca a conversa como aberta e a releitura mostra. O servidor descarta a caixa sem `conversas` ou sem `abrir.acao` e as linhas sem `id`/`titulo`, com aviso. Mensagem com `tipo` (`audio`, `imagem`, `documento`, `outro`) vira uma etiqueta na tela.
- Ritmo: a resposta pode ter `atualizar_em` (segundos; o servidor prende em 2..60, sem ele a tela relê a cada 15 s; com a aba do navegador escondida, para). Uma aba pode ter `alerta` (inteiro >= 1), um selo pequeno no título; outro valor some.

## Chat (tela inicial)

A tela inicial é um chat: a pessoa escreve o pedido e escolhe o **nível**. Cada nível é uma ação do grupo `chat` (`acoes/chat.json`), com um único parâmetro de texto `pedido` (aceita várias linhas, até 6000 letras) e três campos que qualquer ação pode ter:

- `modelos`: apelido do CLI ou lista em ordem de preferência (`["fable", "opus"]`). A sessão sai com o primeiro que a licença tem; o último é a reserva e nunca é sondado. Sem o campo, vale o modelo padrão do CLI.
- `esforco`: `low`, `medium`, `high`, `xhigh` ou `max` (vira `--effort`).
- `equipe`: texto curto para a tela ("1 a 2 agentes").
- `requer`: `"<modulo>.<chave>"` ou lista de até 8. O servidor recusa disparar (409) enquanto a entrada em `<dados>/<modulo>-dono.json` não tiver `"aprovado": true`; arquivo ausente, ilegível ou atalho conta como sem aprovação. Só um comando de módulo grava esse arquivo (ver Módulos); o que a sessão escreve em outro lugar (ex. `marca.json`) não libera nada. Ação com `requer` sem `sandbox` ligado é recusada no catálogo, com aviso. Sessões sem sandbox do mesmo projeto (dev, chat com pular permissões) têm o disco do dono: a aprovação só é garantida contra sessões com sandbox.
- `so_com`: chave do `painel.json` (ex. `"estudio.video_rede_local"`, vale `{"estudio": {"video_rede_local": true}}` ou a chave plana). Sem ela valendo `true`, a ação some do catálogo do projeto: não aparece na tela e o disparo responde que ela não existe. Serve para a ação que precisa de `"sandbox": {"rede_local": true}` ficar desligada até o dono ligar.

| nível | modelo · esforço | o que a sessão faz |
|---|---|---|
| Só perguntar | sonnet · medium | responde lendo; travado de verdade: Edit/Write negados e, no Bash, escrita em arquivo, git que muda, PR e envio de dados |
| Ajuste simples | opus · medium | faz a mudança, 1 revisor Opus, abre a PR |
| Ajuste moderado | opus · high | mini-plano, executores Sonnet/Opus, até 2 revisores Opus por item, uma PR |
| Mudança completa | opus · xhigh | `/tune-up:plan` com 2 revisores Opus do plano; commit, push, PR e merge negados por trava (não mexer no código do produto é pedido no prompt); as Partes rodam na tela Fases |
| Marketing | opus · medium | rascunho em arquivo; nunca posta, anuncia ou gasta |

O pacote do projeto pode acrescentar níveis (ações com `grupo: "chat"`) ou trocar um do núcleo: mesmo `id` e `"substitui": true` (ex.: Marketing com as travas das ferramentas do projeto). Sem `substitui`, id repetido segue ignorado com aviso.

**Licença.** `GET /api/modelos` diz, para cada modelo preferido, `sim`, `nao`, `verificando` ou `nao_sei`. A sonda é um `claude -p --safe-mode --tools "" --system-prompt ok --model <apelido>` (uns 900 tokens e 10 s, medido no CLI 2.1.322), guardada em `<pacote>/dados/modelos.json`: "tem" vale 7 dias, "não tem" 1 dia, falha de rede não é guardada (tenta de novo depois de 10 min e, enquanto isso, a sessão sai com a reserva).

**Continuar a conversa.** `POST /api/execucoes/{id}/responder {texto}` manda outra mensagem para a mesma sessão quando ela terminou a vez dela. Medido no CLI 2.1.322: `claude --bg --resume <sessionId> "texto"` sem nenhuma outra opção acorda a sessão com as opções guardadas (nome, modelo, esforço, `--settings` das travas) e o mesmo id; com o processo antigo ainda vivo, ou com qualquer opção a mais, o CLI abre uma cópia com outro id. Por isso o painel roda `claude stop <id>` antes, não passa opção e, se mesmo assim vier outro id, para e apaga a cópia e devolve erro. Pedido de permissão preso no terminal ainda pede "abrir no terminal" (ou uma mensagem com `interromper`). Como a sessão acorda com as travas de quando começou, o painel guarda no registro as regras de negar dos módulos daquele momento (`negar_modulos`) e recusa a resposta com 409, sem parar nem acordar nada, se um módulo ligado não carrega ou se há regra de módulo que a sessão não levou ("As regras das telas mudaram depois que esta conversa começou. Comece uma conversa nova."); nesses casos `pode_responder` e `pode_interromper` vêm `false`. `motivo_fechada` diz à tela por que a caixa está fechada (`sem_sessao`, `sem_lista`, `sandbox`, `regras`; vazio se não está), só como código.

**Skills do pedido.** `GET /api/habilidades` lista as skills dos plugins instalados (`plugin:skill`; plugin desligado em `enabledPlugins` aparece como "fora da lista"), de `~/.claude/skills`, de `.claude/skills` do projeto e das pastas extras de `painel.json` (`"habilidades_pastas": [{"titulo": "...", "pasta": "..."}]`), agrupadas por tema pelas regras de `habilidades.json` (o pacote pode ter o seu `<pacote>/habilidades.json` com `regras`, que entram antes, e `plugins: {"nome-do-plugin": "grupo"}`). Cada SKILL.md é lido como dado não confiável (só arquivo comum, sem bloquear, até 8 KB); a lista guarda 60 s e nunca mostra caminho. `POST /api/execucoes` e `.../responder` aceitam `"habilidades": [id, ...]` (até 6, só nos níveis do chat): o servidor acrescenta no fim do pedido um bloco `[skills escolhidas pelo dono no painel]` ... `[fim das skills]` pedindo para usar essas skills junto com o fluxo do tune-up, que vale sempre (as skills do tune-up são fixas e não se escolhem). A conversa mostrada na tela vem sem o bloco, com `habilidades` no evento.

**Sem terminal.** A conversa inteira acontece na tela (`/` e `/conversa/:id` são a mesma tela: lista de conversas, conversa, caixa embaixo e o painel "Quem está trabalhando", que lê `GET /api/agentes?sessao=<id>`).

- Pergunta de múltipla escolha: nos níveis do chat (e em ação com `"perguntas_no_chat": true`) o gancho de `travas.py` barra o `AskUserQuestion`, grava as opções em `<pacote>/dados/perguntas/<sessionId>.json` e manda a sessão escrever a pergunta como texto e terminar a vez. A execução sai com `pergunta` e `pode_responder`; as opções viram botões que só põem a resposta na caixa (quem envia é a pessoa). O arquivo fica numa pasta em que a sessão escreve, então é lido como dado não confiável: só arquivo comum, sem bloquear, até 64 KB, texto mascarado. Pergunta velha não volta: o gancho apaga o arquivo quando a sessão usa outra ferramenta, e o painel ignora arquivo mais velho que o começo da vez ou com a conversa seguindo mais de 120 s depois dele. Medido no CLI 2.1.322: com a sessão presa no `AskUserQuestion` a pergunta ainda não está na conversa gravada, por isso o gancho.
- Vez que acaba com pergunta escrita aparece no CLI como `state: blocked` + `status: idle` (sem `waitingFor`): o painel mostra `precisa_de_voce` com `pode_responder: true`.
- Mandar mensagem com a sessão trabalhando ou esperando: `POST .../responder {texto, interromper: true}` (`pode_interromper`). A vez dela para e a mensagem entra na mesma sessão. Num pedido de permissão preso no terminal (`espera_terminal`) isso cancela o pedido, não aprova: a tela diz isso e mantém "abrir no terminal". A fala automática "No response requested." que o CLI grava nessa hora não aparece.

## Botões (ações)

O catálogo é `acoes/dev.json` do núcleo (grupo `dev`: Rodar Parte, Planejar fase, Investigar, Status) mais `<pacote>/acoes/*.json`. Id repetido é ignorado com aviso. Cada ação tem `grupo` (`^[a-z0-9_-]{1,40}$`; `area` ainda vale como nome antigo), `risco` (`leitura`, `rascunho`, `codigo`, `credito`) e um modelo de prompt com `{param}`.

- Ações de plugin (opt-in): `"acoes_de_plugins": ["plugin@marketplace"]` soma `<installPath>/painel/acoes/*.json` do plugin instalado (nome e marketplace exatos em `installed_plugins.json`) depois do núcleo e do pacote. Ação de plugin nunca substitui a do núcleo (`substitui` só vale no pacote); id repetido é ignorado com aviso.
- Trava de extensões (`extensoes.py`, vale para `acoes_de_plugins` e `modulos_de_plugins`): na primeira vez que um plugin é usado, a versão do registro e o sha256 da pasta instalada (sem `node_modules`, `.git` e `__pycache__`) ficam em `<pacote>/dados/extensoes.json`. Se a versão ou o conteúdo mudar, nada desse plugin carrega e a tela mostra um aviso até a pessoa confirmar no terminal: `sh <plugin>/scripts/py painel/painel.py --aceitar-extensao plugin@marketplace` (a mensagem do painel já traz o comando com o Python certo). Arquivo ilegível recusa todas as extensões até ser apagado.
- O navegador só manda `{acao, params}`. **O prompt é montado no servidor**; o cliente nunca manda comando.
- Validação: a ação existe; fase e Parte existem no estado atual e a Parte não está fechada; texto sem caractere de controle (quebra de linha só em parâmetro com `"linhas": true`), até o limite, e nunca começando com `-`; escolha só entre as opções; campo desconhecido é recusado.
- Disparo: `claude --bg -n "NOME" [--model M] [--effort E] --settings <travas> "PROMPT"` com lista de argumentos, sem shell, `cwd` = raiz e **sem modo que pula permissão** (a não ser com `pular_permissoes`). Rodar Parte usa o nome `Fase N Parte X`, que o leitor liga à Parte.
- Regras-objeto de `negar`/`permitir` aceitam regex de até 1000 caracteres (no JSON; dá para escrever lista do que pode com lookahead negativo, ex. `mcp__servidor__(?!(get_\\w+|list_\\w+)$).*`).
- Ação de risco `codigo` ou `credito` sempre pede confirmação na tela.
- A mesma ação com os mesmos campos rodando dá 409; passar do teto (`max_execucoes`) também dá 409, com a mensagem dizendo quantas rodam. O teto conta as execuções do painel ("rodando" e "precisa de você") mais as sessões ocupadas abertas fora dele na raiz ou abaixo dela (`vagas.py`; só as da máquina, não as da distro WSL), sem contar a mesma duas vezes. Só recusa o disparo novo: nada é parado. Se a lista do CLI falhar, conta só o registro.
- Registro em `<pacote>/dados/execucoes.json` (pasta 0700, arquivo 0600, escrita atômica, trava de arquivo). Na subida, se só existir o registro da versão antiga (`<painel>/dados/execucoes.json`, do mesmo projeto), ele é copiado uma vez, com aviso em `/api/estado`.

### Travas da sessão (`travas.py`)

As travas vêm do JSON da própria ação, nunca de código do núcleo:

- `"negar"` / `"permitir"`: listas (até 200 cada). **Texto** vira regra de permissão do Claude Code (`permissions.deny` / `permissions.allow`), ex. `"mcp__servico__apagar"`, `"Bash(publicar *)"`. **Objeto** vira regra do gancho `PreToolUse`, que olha o conteúdo da chamada: `{"ferramenta": regex do nome inteiro, "campo"?: campo da entrada, "entrada"?: regex nesse campo (ou na entrada inteira em JSON), "decisao"?: "deny"|"ask", "motivo"?: texto}`. Regra de `permitir` que casa cala o gancho antes das de `negar`.
- Proteção fixa em toda ação: mexer em `.claude/settings*.json`, `.claude/hooks/`, `painel.json`, no núcleo ou no pacote (menos `<pacote>/dados/`) nega em `leitura`/`rascunho` e pergunta em `codigo`/`credito`. Se o gancho falhar, nega em `leitura`/`rascunho` e pergunta no resto.

### Estado de cada execução

Cruza o registro com `claude agents --json --all` (cache de 3 s). Medido no CLI 2.1.322:

| CLI | painel |
|---|---|
| `state: working` (status vazio ou `busy`) | rodando |
| `state: blocked`, `status: waiting` (pergunta ou permissão pendente) | precisa_de_voce |
| `state: done` (com `status: idle` enquanto o processo vive) | terminou |
| `state: stopped` | parada |
| some da lista nos primeiros 45 s | rodando (ainda subindo) |
| some depois (`claude rm`) | sumiu (ou terminou/parada, se já era) |

"Parar" roda `claude stop <id>`. "Abrir" abre o Terminal do macOS em `claude attach <id>`: o AppleScript é fixo e o comando vai como argumento, com o id validado. Fora do macOS só devolve o comando.

### Conversa da execução

`GET /api/execucoes/{id}/eventos?desde=N` lê `~/.claude/projects/<cwd com não-letras trocadas por ->/<sessionId>.jsonl` aos pedaços (`desde` = posição em bytes). Mostra fala do usuário, fala do assistente, ferramenta usada (com um resumo do alvo), resultado com erro e subagente disparado. Textos são cortados em 600 letras e o que parece segredo (Bearer, chave, token, senha=..., JWT, URL com senha) vira `***`.

## Windows + WSL2

No Windows, as ações do estúdio (as que têm `sandbox`) rodam dentro da distro `tune-up` criada por `scripts\wsl\instalar.ps1`. Todo o resto continua no Windows.

**Quando aparecem.** A sonda confere, nesta ordem: a distro `tune-up` está na lista do `wsl.exe`; a marca `/etc/tune-up/pronto.json` existe e tem a mesma versão do plugin do painel; o interop com o Windows está desligado. Só com os três a sonda diz "pronta" e as ações do estúdio aparecem. O resultado fica em cache (60 s se pronta, 15 s se não). Ações com `so_com` e `sandbox` continuam escondidas no Windows.

**Como roda.** Toda chamada ao `wsl.exe` usa `--exec` e uma lista de argumentos montada por `painel/wsl.py`. Passam pelo portão `/usr/local/bin/tune-up-exec` só o que começa trabalho: lançar, retomar, o Preparar do estúdio e o `ffprobe` do selo. O resto usa o caminho cru (`wsl.argv_cru`), sem o portão: a sonda, a hora da distro, a lista (`claude agents`), o `claude stop` e o `claude rm`, o `attach`, a âncora e a conferência do HyperFrames. Nunca há texto de shell. Sem sonda pronta, a ação recusa com 409; não há plano B no Windows.

**Cada lado.**
- Lista e estado: o painel lê `claude agents --json --all` do Windows e o da distro e junta os dois. O lado vem do registro (`lado`, `cwd_wsl`). Sem a lista do WSL (sonda não pronta, falha, painel reiniciado), as execuções do WSL já terminadas mantêm o estado dos marcadores.
- Parar, remover e retomar: rodam do lado da execução. No WSL, parar e remover usam o caminho cru (não começam trabalho); retomar passa pelo portão e garante a âncora antes.
- Abrir: o botão abre o Windows Terminal (`wt.exe`) ou o `cmd` num `wsl.exe --exec claude attach <id>`; o campo de comando mostra a mesma linha.
- Conversa: o `.jsonl` é lido pelo Windows em `\\wsl.localhost\tune-up\home\tuneup\.claude\projects` (ou `\\wsl$\...`), na pasta do `cwd_wsl`.
- `{estudio_hf}` (HyperFrames) é calculado a partir da chave do estúdio e conferido dentro da distro; não vem do `ambiente.json`.

**Âncora.** O painel mantém um `wsl.exe ... sleep infinity` rodando para a VM não desligar. Ele só sobe depois de uma sonda nova dizer "pronta"; se cair, tenta de novo após 5 s, 30 s e 120 s. No Windows o filho entra num Job object que o encerra quando o painel fecha. Consequência: fechar o painel pode parar as sessões do WSL depois de uns 15 segundos, porque o WSL desliga uma distro ociosa. A âncora fica sempre ligada; ainda não foi medido se ela é necessária (M1/M2).

**`pular_permissoes`.** É ignorado nas execuções do WSL: a sessão pede as permissões de sempre, e o resultado da ação avisa.

**Dono do estúdio.** `estudio-dono.json` fica em `<dados_dir>`, no Windows, e só o servidor grava. Nenhuma sessão, do WSL ou não, escreve nele. O painel não edita `.wslconfig` nem `~/.claude.json`.

**Quando não está pronto.** O catálogo mostra um aviso com o motivo e some com as ações do estúdio; a tela do Estúdio manda rodar o instalador. Para corrigir, num PowerShell normal:
- distro ausente (ou sem a marca): o instalador completo, `powershell -ExecutionPolicy Bypass -File scripts\wsl\instalar.ps1` (sem opção);
- marca de outra versão do plugin: `... instalar.ps1 -Atualizar`;
- interop ainda ligado: `... instalar.ps1 -Login` (ou o instalador completo); se persistir, procure o suporte;
- login expirado: `... instalar.ps1 -Login`.

**Medir o argv.** `python -I painel\wsl.py --medir-argv` (só no Windows, com a distro pronta) passa textos difíceis (`R$99`, `$(id)`, crase, aspas) pelo `wsl.exe --exec` e mostra o que chegou. Serve para conferir a passagem de prompts; ainda não foi rodado.

## Segurança

- Escuta só em `127.0.0.1`; `Host` precisa ser `127.0.0.1` ou `localhost` (421).
- Todo POST exige: `X-Painel-Token` igual ao token (nasce a cada subida; comparação em tempo constante), `Origin` igual ao próprio endereço, `Sec-Fetch-Site` ausente ou `same-origin`, `Content-Type: application/json` e corpo até 32 KB (413).
- `GET /api/sessao` (que entrega o token) exige `Sec-Fetch-Site: same-origin`: sem o cabeçalho (curl, outro programa local) ou vindo de outro site dá 403. Limite aceito: navegador que não manda `Sec-Fetch-Site` (Safari antes do 16.4) não consegue mais abrir o painel.
- CSP: só `'self'` (estilo inline permitido).
- Arquivos: `/assets/*` com cache longo, `index.html` sem cache, outra rota que não seja `/api` cai no `index.html`. Nada de `..`, ponto inicial, barra invertida, byte nulo ou atalho que saia de `web/dist`.
- O leitor não segue atalho para fora do `plans_dir`, e nome de arquivo vindo do perfil (`goal`, `progress`, `later`) só vale se for nome simples.
- Módulos e ações do pacote: só dentro do pacote, sem atalho para fora.
- Mídia do módulo (opcional): `INFO["midia"] = "pasta"` (relativa a `<dados>`) libera `GET /api/modulos/{id}/arquivo?c=<caminho relativo>`. Só png, jpg, webp, mp4 e webm; `..`, ponto no começo, barra invertida, caminho absoluto e atalho que sai da pasta dão 404. `Range` de um intervalo dá 206 (inclusive `bytes=-N`); fora do arquivo, 416; vários intervalos, 200 com o arquivo inteiro.
- `POST /api/modulos/{id}/acao` passa pelas mesmas defesas de todo POST; o corpo e os `dados` nunca vão para o log nem para a resposta de erro.
- Arquivo por referência (opcional, `arquivo_ref.py`): `def arquivo(ctx, ref)` devolve `{"mime", "dados": bytes, "nome"?, "baixar"?}` (ou levanta `FileNotFoundError` = 404; qualquer outra exceção, `KeyError` e `IndexError` inclusive, é defeito do módulo = 500 com só o nome do tipo em `avisos`, ex. `"vendas.arquivo quebrou: KeyError"`, e a mesma linha, só com id e tipo, vai para o stderr do painel, porque `<img>`/`<audio>` descartam o corpo do erro) e libera `GET /api/modulos/{id}/arquivo?ref=<ref>`, que a tela usa para o `midia` das mensagens de conversa (áudio, imagem, documento). A página não fala com o serviço do módulo (CSP `connect-src 'self'`): os bytes passam pelo painel. Serve dado pessoal, então: além do `Host`, exige `Sec-Fetch-Site: same-origin` (sem o cabeçalho também dá 403; `<audio>`, `<img>` e `<a download>` da própria página mandam); `ref` só `[A-Za-z0-9._:-]`, até 200 letras, sem `..` nem ponto no começo, e um único `ref` (400, sem chamar o módulo; quebra de linha no fim também); mime só da lista (`audio/ogg`, `audio/mpeg`, `audio/mp4`, `audio/aac` (ADTS, formato comum de voz que o navegador toca), `audio/wav`, `image/jpeg`, `image/png`, `image/webp`, `application/pdf`, `application/octet-stream`; outro = 415, SVG e HTML inclusive); até 25 MB (413); `arquivo()` roda numa thread com 20 s (504) e no máximo 4 de uma vez (o pedido seguinte espera até 3 s por uma vaga e só então dá 503, sem chamar o módulo; a vaga só volta quando a thread termina); `HEAD` dá 405 sem chamar o módulo. Resposta com `nosniff`, `Cache-Control: private, max-age=300`, `Content-Security-Policy: default-src 'none'; sandbox` e, para PDF, octet-stream ou `baixar: true`, `Content-Disposition: attachment` com nome ASCII limpo e `filename*` UTF-8. Um `Range` dá 206. O painel não grava os bytes em disco, a query inteira desta rota sai mascarada do registro (também com a chave codificada, `?%72ef=`) e o texto da exceção do módulo nunca vai na resposta (500 genérico).
- Envio de imagem (opcional, `envio.py`): `INFO["envios"] = {"chave": {"pasta": "fotos", "tipos": ["png", "jpeg", "webp"], "max_bytes": N, "max_arquivos": N, "gancho": true}}` libera `POST /api/modulos/{id}/envio?destino=<chave>` com os bytes crus da imagem no corpo (não é multipart). Mesmas defesas de todo POST (token, `Origin`, `Sec-Fetch-Site`, `Host`); o token só sai para a página do painel, então sessões do Claude não chamam a rota. `Content-Length` é obrigatório (411) e conferido contra `max_bytes` (teto global de 8 MB) antes de ler qualquer byte (413, e a conexão fecha sem ler o resto: a tela confere o tamanho antes de mandar). A leitura vai em blocos até o tamanho declarado; corpo curto dá 400. O tipo vem dos bytes (assinatura e cabeçalho: largura e altura), nunca do nome nem do `Content-Type`; PNG precisa terminar no `IEND`, JPEG precisa de um SOF, WebP de um RIFF coerente; outro tipo, bytes que mentem e imagem com mais de 8192 px de lado ou 40 milhões de pixels dão 415. **SVG é recusado** (um validador estrito de SVG não cabe pequeno, e a rota de mídia não serve SVG). O nome é do servidor: 16 letras do sha256 + `.png`/`.jpg`/`.webp`; o mesmo conteúdo enviado de novo responde 200 com `repetido: true` e não duplica. A pasta é relativa a `<dados>`, criada pedaço a pedaço sem seguir atalho (atalho no caminho dá 409), e o arquivo é escrito num temporário oculto com `O_CREAT|O_EXCL|O_NOFOLLOW` e trocado de uma vez. Passar de `max_arquivos` (teto 500) dá 409. Depois de gravar, com `"gancho": true`, o painel chama `agir(ctx, "envio.recebido", {"destino", "caminho"})` (não precisa estar em `INFO["acoes"]`, e por isso a tela não consegue forjar esse comando por `/acao`; falha do gancho vira aviso, o arquivo fica) e sempre apaga o cache da tela. A resposta traz `caminho` (relativo a `<dados>`) e `c` (para a rota de mídia, se a pasta estiver em `INFO["midia"]`).
- Timeout de conexão de 15 s; subprocessos com lista e timeout.

**Modelo de ameaça:** o painel dispara sessões do Claude com as permissões normais do seu usuário e executa o código Python dos módulos do pacote. Quem consegue mandar POST com o token é tratado como você. Um site de fora não consegue (origem, `Sec-Fetch-Site` e token). Um programa local não recebe o token num pedido simples a `/api/sessao`, mas pode forjar o cabeçalho `Sec-Fetch-Site`: a barreira é contra pedido descuidado, não contra outro programa decidido a atacar rodando como você. Quem escreve no pacote escreve código que o painel roda: trate o pacote como parte do projeto.

## Rotas

Tipos exatos em `contrato/api.d.ts`.

| rota | o que faz |
|---|---|
| `GET /api/sessao` | token, nome do projeto, versão |
| `GET /api/estado` | projeto, fases, Partes, PRs, sessões e avisos (inclusive os da configuração) |
| `GET /api/agentes[?sessao=<id>&todos=1]` | sessões do Claude neste projeto e os sub-agentes delas (`agentes.montar`) |
| `GET /api/custo?sessao=<uuid>` | por sessão (repita `sessao`, até 60): tokens, contexto máximo, % por modelo e US$ estimado por uma tabela fixa de preços; só leitura, só conversas da máquina (não as da distro WSL) |
| `GET /api/acoes` | catálogo de botões |
| `POST /api/execucoes` | roda uma ação (201, 400, 409) |
| `GET /api/execucoes` | execuções, mais novas primeiro |
| `GET /api/execucoes/{id}/eventos?desde=N[&inteiro=1]` | conversa aos pedaços (`inteiro=1`: falas com até 12000 letras, para o chat) |
| `POST /api/execucoes/{id}/responder` | outra mensagem na mesma sessão (200, 400, 404, 409) |
| `GET /api/modelos` | o que a licença tem, para os modelos preferidos das ações |
| `GET /api/habilidades` | skills que dá para escolher no chat, por grupo (sem caminho de arquivo) |
| `POST /api/execucoes/{id}/parar` | `claude stop` |
| `POST /api/execucoes/{id}/abrir` | Terminal em `claude attach` |
| `GET /api/acompanhamento` | listas do claude-mem separadas por área |
| `GET /api/embutidos` | Estúdio e Vendas: título, descrição, se estão ligados e avisos |
| `POST /api/embutidos/{id}` | liga ou desliga um módulo embutido (`{"ligado": bool}`) |
| `GET /api/modulos` | telas extras ligadas e quantos alertas cada uma tem |
| `GET /api/modulos/{id}[?fresco=1]` | conteúdo de uma tela extra (`fresco=1` ignora o cache de 30 s) |
| `POST /api/modulos/{id}/acao` | ação de uma tela extra (`agir`): 200, 400, 404, 409, 422, 500, 503 |
| `GET /api/modulos/{id}/arquivo?c=` | imagem ou vídeo da pasta que o módulo declara em `INFO["midia"]`: 200, 206, 404, 416 |
| `GET /api/modulos/{id}/arquivo?ref=` | bytes de `arquivo(ctx, ref)` do módulo (mídia de mensagem); só `Sec-Fetch-Site: same-origin`: 200, 206, 400, 403, 404, 405 (HEAD), 413, 415, 500, 503, 504 |
| `POST /api/modulos/{id}/envio?destino=` | imagem crua (png, jpeg, webp) para a pasta de `INFO["envios"]`: 200, 201, 400, 403, 404, 409, 411, 413, 415 |

## De onde vêm os dados de `/api/estado`

- `guarda.py info` do plugin tune-up, para os nomes dos marcadores (e a pasta de planejamento, se o `painel.json` não disser). Sem o plugin, usa os nomes padrão.
- `phases/NNN-*/GOAL.md`: a tabela `| Parte | ... |` (ou os títulos `### Parte X`).
- `PROGRESS.md`: fechada em português (`Parte X fechada`, `- **X — FECHADA`) ou em inglês (`Part X closed`, `- **X — CLOSED`); "preciso de você" em português (`PRECISO DE VOCÊ:`, ou a variação antiga `PRECISO DO <NOME>:`) ou em inglês (`NEED YOU:`); os nomes do perfil também valem; `OPEN QUESTIONS` e as linhas de achados por volta.
- `DEPOIS.md`: as caixas `- [ ]` abertas.
- `gh pr list` (cache de 60 s) e `claude agents --json --all` (cache de 10 s).
