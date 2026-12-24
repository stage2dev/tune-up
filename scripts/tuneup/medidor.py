"""tune-up: leitura do fim do transcript e aviso de conversa cheia (uma vez por faixa)."""
import json
import os
import re
from .mensagens import msg
from .sessao import arquivo_sessao, criar_dir, ler_sessao, log_erro

JANELA_TRANSCRIPT = 2 * 1024 * 1024
FAIXA_INICIAL = 150000
PASSO_FAIXA = 50000
FAIXA_CLAUDE = 200000  # from here on Claude is also told


def registros_do_fim(caminho, marcas):
    """JSON objects of the transcript tail, last one first; only lines holding one of `marcas` (bytes)."""
    if not caminho or not os.path.isfile(caminho):
        return
    with open(caminho, "rb") as f:
        f.seek(0, 2)
        tam = f.tell()
        f.seek(max(0, tam - JANELA_TRANSCRIPT))
        bloco = f.read()
    linhas = bloco.split(b"\n")
    if tam > JANELA_TRANSCRIPT:
        linhas = linhas[1:]
    for linha in reversed(linhas):
        if not any(m in linha for m in marcas):
            continue
        try:
            obj = json.loads(linha.decode("utf-8", "replace"))
        except ValueError:
            continue
        if isinstance(obj, dict):
            yield obj


def tokens_da_sessao(caminho):
    """Context size at the last model call of the main thread; None when unknown or just compacted."""
    for obj in registros_do_fim(caminho, (b'"assistant"', b'"compact_boundary"')):
        if obj.get("type") == "system" and obj.get("subtype") == "compact_boundary":
            return None
        m = obj.get("message")
        if obj.get("type") != "assistant" or obj.get("isSidechain") or not isinstance(m, dict):
            continue
        uso = m.get("usage")
        if not isinstance(uso, dict) or m.get("model") == "<synthetic>":
            continue
        # compaction copies old messages after the boundary with the usage zeroed
        total = sum(uso.get(k) or 0 for k in
                    ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        if total:
            return total
    return None


def marcas_da_sessao(sid):
    """{band: path} of the notices already given: `sessoes/<sid>.ctx<band>`, one file each because
    parallel hooks rewriting the session JSON could lose `auth_prompt_id`."""
    base = arquivo_sessao(sid)[:-len(".json")]
    pasta, nome = os.path.split(base)
    try:
        nomes = os.listdir(pasta)
    except FileNotFoundError:
        return {}
    achados = (re.fullmatch(re.escape(nome) + r"\.ctx(\d+)", n) for n in nomes)
    return {int(m.group(1)): os.path.join(pasta, m.group(0)) for m in achados if m}


def esquecer(sid):
    """After compact/clear the notices start over."""
    try:
        for p in marcas_da_sessao(sid).values():
            os.remove(p)
    except Exception as e:
        log_erro("medidor", "could not remove the markers: %r" % (e,))


def aviso(d):
    """(text for the owner, text for Claude or None) when the session enters a new band; else None."""
    try:
        if d.get("agent_id"):
            return None
        total = tokens_da_sessao(d.get("transcript_path"))
        if not total or total < FAIXA_INICIAL:
            return None
        faixa = int(total // PASSO_FAIXA * PASSO_FAIXA)
        sid = d.get("session_id")
        if any(f >= faixa for f in marcas_da_sessao(sid)) or ler_sessao(sid).get("parte_worker"):
            return None
        mil = faixa // 1000
        textos = msg("conversa_cheia", mil), msg("conversa_cheia_claude", mil) if faixa >= FAIXA_CLAUDE else None
        marca = "%s.ctx%d" % (arquivo_sessao(sid)[:-len(".json")], faixa)
        criar_dir(os.path.dirname(marca))
        try:
            os.close(os.open(marca, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
        except FileExistsError:  # a parallel hook already warned
            return None
        return textos
    except Exception as e:  # the notice never changes the hook answer
        log_erro("medidor", "%s: %s" % (type(e).__name__, e))
        return None


def com_aviso(evento, d, saida):
    """The hook answer `saida` (or None) plus the notice; what was already there stays."""
    a = aviso(d)
    if not a:
        return saida
    saida = saida or {}
    saida["systemMessage"] = "\n".join(t for t in (saida.get("systemMessage"), a[0]) if t)
    if a[1]:
        h = saida.setdefault("hookSpecificOutput", {"hookEventName": evento})
        h["additionalContext"] = "\n".join(t for t in (h.get("additionalContext"), a[1]) if t)
    return saida
