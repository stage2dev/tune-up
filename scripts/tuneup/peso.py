"""`guarda.py weight [--days N]` - what weighs in the current project's 1st turn and was not used; stdlib only.

Reads the top-level transcripts, writes nothing and prints names and numbers only: every name in the
output comes from a loaded-list record, never from conversation text."""
import json
import os
import re
import time

from .config import carregar_config
from .mensagens import definir_idioma, idioma
from .preparar_execucao import pasta_claude

CAR_POR_TOKEN = 2.3  # calibrated on real sessions; `/context` is the official number
SEM_USO, COM_USO = 20, 5  # origins listed of each kind; the rest goes to `omitted`
CARREGA = ("skill_listing", "agent_listing_delta", "deferred_tools_delta", "mcp_instructions_delta", "instructions")
TEXTOS = {
    "en": {"unused": "0 uses in %d days, ~%s thousand tokens (estimated)",
           "estimate": "tokens are an estimate (characters / 2.3); `/context` is the official number",
           "plugin": "a skill without use does not mean a plugin without use (it may have hooks)",
           "empty": "no transcripts of this project in the period"},
    "pt-BR": {"unused": "0 uso em %d dias, ~%s mil tokens (estimado)",
              "estimate": "tokens são estimativa (caracteres / 2,3); o número oficial é o do `/context`",
              "plugin": "skill sem uso não quer dizer plugin sem uso (ele pode ter hooks)",
              "empty": "nenhuma conversa deste projeto no período"},
}
RE_SKILL = re.compile(r"^- ([\w.-]+(?::[\w.-]+)*)(?::|\s*$)")
RE_COMANDO = re.compile(r"<command-name>/?([\w.:-]+)</command-name>")
RE_AGENTE_WF = re.compile(r"""agentType["']?\s*:\s*["']([\w.:-]+)""")


def _servidor(nome):
    """MCP server -> origin. Tool names use the server name with other characters as `_`."""
    s = re.sub(r"[^A-Za-z0-9_-]", "_", nome)
    # shortcut: a plugin name with `_` is cut at it; revisit if such a plugin shows up
    return ("plugin", s[7:].split("_")[0]) if s.startswith("plugin_") else ("connector", s)


def _nomeado(tipo, nome):
    """Skill or agent name -> origin (`plugin:name` belongs to the plugin)."""
    return ("plugin", nome.split(":")[0]) if ":" in nome else (tipo, nome)


def _usos(d):
    """Origins used by one transcript record: tool calls and typed slash commands."""
    conteudo = (d.get("message") or {}).get("content")
    if d.get("type") == "user":  # a command record starts with the tag; quoted text does not count
        if isinstance(conteudo, str) and conteudo.startswith("<command-") and not d.get("isMeta"):
            for n in RE_COMANDO.findall(conteudo):
                yield _nomeado("skill", n)
        return
    if d.get("type") != "assistant":
        return
    for b in conteudo if isinstance(conteudo, list) else []:
        if b.get("type") != "tool_use":
            continue
        nome, entrada = b.get("name") or "", b.get("input") or {}
        if nome.startswith("mcp__"):
            yield _servidor(nome.split("__")[1])
        elif nome == "Skill":
            yield _nomeado("skill", str(entrada.get("skill") or "").lstrip("/"))
        elif nome in ("Agent", "Task"):
            yield _nomeado("agent", str(entrada.get("subagent_type") or ""))
        elif nome == "Workflow":
            for n in RE_AGENTE_WF.findall(str(entrada.get("script") or "")):
                yield _nomeado("agent", n)


def _ler(caminho, usos, pulados):
    """Count uses into `usos`; return the loaded-list records that come before the 1st assistant turn."""
    primeiro, respondeu = {}, False
    with open(caminho, "rb") as f:
        for linha in f:
            if not linha.endswith((b"}\n", b"}\r\n", b"}")):  # truncated or garbage, without parsing
                pulados["lines"] += bool(linha.strip())
                continue
            if not (b'"tool_use"' in linha or b"<command-name>" in linha or
                    not respondeu and (b'"attachment"' in linha or b'"assistant"' in linha)):
                continue
            try:
                d = json.loads(linha)
                if d.get("isSidechain"):
                    continue
                a = d.get("attachment")
                if d.get("type") == "assistant":
                    respondeu = True
                elif d.get("type") == "attachment" and not respondeu and a.get("type") in CARREGA:
                    # a listing with isInitial false is a late delta, not the loaded list
                    if a.get("isInitial", True):
                        primeiro.setdefault(a["type"], []).append(a)
                for chave in _usos(d):
                    usos[chave] = usos.get(chave, 0) + 1
            except (ValueError, TypeError, AttributeError, KeyError):
                pulados["lines"] += 1
    return primeiro


def _tamanhos(carregado):
    """{(origin, name): characters} of the loaded lists."""
    tam = {}

    def soma(chave, n):
        tam[chave] = tam.get(chave, 0) + n

    for a in carregado.get("skill_listing", []):
        nomes, atual = set(a.get("names") or []), None
        for linha in str(a.get("content") or "").split("\n"):
            m = RE_SKILL.match(linha)
            if m and (not nomes or m.group(1) in nomes):
                atual = _nomeado("skill", m.group(1))
            if atual:  # a description may run over several lines
                soma(atual, len(linha) + 1)
    for a in carregado.get("agent_listing_delta", []):
        nativos = set(a.get("builtInTypes") or [])  # nothing the owner can cut
        for nome, linha in zip(a.get("addedTypes") or [], a.get("addedLines") or []):
            if nome not in nativos:
                soma(_nomeado("agent", nome), len(linha) + 1)
    for a in carregado.get("deferred_tools_delta", []):
        for nome, linha in zip(a.get("addedNames") or [], a.get("addedLines") or []):
            if nome.startswith("mcp__"):
                soma(_servidor(nome.split("__")[1]), len(linha) + 1)
    for a in carregado.get("mcp_instructions_delta", []):
        for nome, bloco in zip(a.get("addedNames") or [], a.get("addedBlocks") or []):
            soma(_servidor(nome), len(bloco))
    for a in carregado.get("instructions", []):
        for arq in a.get("files") or []:
            soma(("memory", re.split(r"[\\/]", arq.get("path") or "?")[-1]), len(arq.get("content") or ""))
    return tam


def pesar(pasta, dias, lingua):
    textos = TEXTOS[lingua]
    pulados, usos, carregado, arquivos = {"files": 0, "lines": 0}, {}, {}, []
    try:
        nomes = os.listdir(pasta)
    except FileNotFoundError:
        nomes = []
    for nome in nomes:
        if not nome.endswith(".jsonl"):
            continue
        caminho = os.path.join(pasta, nome)
        try:
            mtime = os.path.getmtime(caminho)
        except OSError:
            pulados["files"] += 1
            continue
        if mtime >= time.time() - dias * 86400:
            arquivos.append((mtime, caminho))
    sessoes = 0
    # Loaded size is NOT summed over sessions: each record type comes from the newest session that has it.
    # Uses are counted over every file modified in the period.
    for _, caminho in sorted(arquivos, reverse=True):
        try:
            primeiro = _ler(caminho, usos, pulados)
        except OSError:
            pulados["files"] += 1
            continue
        sessoes += 1
        for tipo, registros in primeiro.items():
            carregado.setdefault(tipo, registros)
    origens = []
    for (origem, nome), car in _tamanhos(carregado).items():
        tokens = round(car / CAR_POR_TOKEN)
        item = {"origin": origem, "name": nome[:100], "chars": car, "tokens": tokens}
        if origem != "memory":  # memory is always read; there is no "use" to count
            item["uses"] = usos.get((origem, nome), 0)
            if not item["uses"]:
                mil = "%.1f" % (tokens / 1000)
                item["suggestion"] = textos["unused"] % (dias, mil.replace(".", ",") if lingua == "pt-BR" else mil)
        origens.append(item)
    origens.sort(key=lambda i: (i.get("uses") != 0, -i["chars"]))  # unused first, heaviest first
    parados = sum(i.get("uses") == 0 for i in origens)
    lista = origens[:parados][:SEM_USO] + origens[parados:][:COM_USO]
    total = sum(i["tokens"] for i in origens)
    saida = {"days": dias, "sessions": sessoes, "skipped": pulados,
             "notes": [textos["estimate"], textos["plugin"]], "origins": lista, "total_tokens": total,
             "omitted": {"count": len(origens) - len(lista), "tokens": total - sum(i["tokens"] for i in lista)}}
    if not sessoes:
        saida["message"] = textos["empty"]
    return saida


def roda_peso(argv):
    """Always prints one JSON line."""
    try:
        dias = int(argv[1]) if len(argv) == 2 and argv[0] == "--days" else 30 if not argv else 0
        if not 0 < dias <= 3650:
            raise ValueError("usage: weight [--days N], N from 1 to 3650")
        definir_idioma(carregar_config(os.getcwd()))
        # Claude Code's folder of the project: every non letter/digit of the cwd becomes `-`
        pasta = os.path.join(pasta_claude(), "projects", re.sub(r"[^A-Za-z0-9]", "-", os.getcwd()))
        saida = pesar(pasta, dias, idioma())
    except Exception as e:  # the message of an OSError carries a path, never conversation text
        saida = {"error": "%s: %s" % (type(e).__name__, e)}
    print(json.dumps(saida))
