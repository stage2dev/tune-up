"""tune-up: encurta a saída longa de um Bash que deu certo; o texto inteiro fica num arquivo.

Na dúvida entre economizar e esconder, não esconde: qualquer erro ou exceção devolve a saída original."""
import json
import os
import re
from .mensagens import msg
from .sessao import abrir_privado, criar_dir, dir_dados, log_erro
from .usuario import ler_usuario

MINIMO, MAXIMO = 10001, 30000  # above MAXIMO Claude Code itself saves the output to a file
PONTA = 4000  # kept at each end
MEIO_LINHAS, MEIO_TOTAL, MEIO_LINHA = 20, 600, 200
TETO = 9000
CORTE = "\n[...]\n"
RE_ERRO = re.compile(r"erro|fail|falh|traceback", re.I)
RE_WARNING = re.compile(r"warning", re.I)
# the last two are the folders of the saved outputs: a `cat` of the file must not be trimmed again
NAO_CORTAR = ("guarda.py", "# tune-up: inteiro", "tool-results", "saidas")


def cortavel(d):
    """The stdout to shorten, or None when it must arrive whole."""
    r, cmd = d.get("tool_response"), (d.get("tool_input") or {}).get("command")
    if d.get("tool_name") != "Bash" or d.get("agent_id") or not isinstance(r, dict) or not isinstance(cmd, str):
        return None
    s = r.get("stdout")
    if not isinstance(s, str) or not MINIMO <= len(s) <= MAXIMO:
        return None
    # hiddenRunFailure: a failure hidden by a pipe (`pytest | tail`); not in the docs, seen in transcripts
    if any(r.get(k) for k in ("persistedOutputPath", "hiddenRunFailure", "isImage", "interrupted")):
        return None
    if any(x in cmd for x in NAO_CORTAR) or not ler_usuario()[0]["trim_output"]:
        return None
    try:
        json.loads(s)
        return None
    except ValueError:
        return s


def linhas_do_meio(meio, antes=0):
    """(lines worth showing, number of error lines left out): errors first, warnings with the room left.

    `antes`: characters of the 1st line already in view; an error after them is preferred."""
    fica, resta, fora = [], MEIO_TOTAL, 0
    linhas = meio.split("\n")
    erros = [(x, RE_ERRO.search(x, 0 if i else antes) or RE_ERRO.search(x)) for i, x in enumerate(linhas)]
    avisos = [(x, RE_WARNING.search(x)) for x, e in erros if not e]
    for grupo, conta in ((erros, 1), (avisos, 0)):
        for x, m in grupo:
            if not m:
                continue
            ini = max(0, min(m.start() - MEIO_LINHA // 2, len(x) - MEIO_LINHA))  # keeps the word in view
            x = x[ini:ini + MEIO_LINHA]
            if len(fica) < MEIO_LINHAS and len(x) < resta:
                fica.append(x)
                resta -= len(x) + 1
            else:
                fora += conta
    return fica, fora


def encurtar(s, caminho):
    # whole lines: one that crosses a cut enters complete, one that ends or starts right at it is already in view
    fim = len(s) - PONTA
    ini = PONTA if s[PONTA] == "\n" else s.rfind("\n", 0, PONTA) + 1
    if s[fim - 1] != "\n":
        fim = (s + "\n").index("\n", fim)
    fica, fora = linhas_do_meio(s[ini:fim], PONTA - ini)
    faltam = len(s) - 2 * PONTA - sum(map(len, fica))
    return "".join((s[:PONTA], CORTE, "\n".join(fica) + CORTE if fica else "", s[-PONTA:], "\n",
                    msg("saida_cortada", faltam, fora, caminho)))


def destinos(d):
    """Files for the full text, best first: Read opens the session folder without asking."""
    tid, t = d.get("tool_use_id"), d.get("transcript_path")
    if not isinstance(tid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", tid):
        return []
    pastas = [os.path.join(dir_dados(), "saidas")]
    if isinstance(t, str) and t.endswith(".jsonl") and os.path.isfile(t):
        pastas.insert(0, os.path.join(t[:-len(".jsonl")], "tool-results"))
    return [os.path.join(p, tid + ".txt") for p in pastas]


def guardar(caminho, s):
    try:
        criar_dir(os.path.dirname(caminho))
        with abrir_privado(caminho, "w") as f:
            f.reconfigure(newline="")  # Windows: the text exactly as it came
            f.write(s)
        return True
    except (OSError, ValueError) as e:
        log_erro("saida", "could not save the full output: %s" % type(e).__name__)
        return False


def com_corte(d, saida):
    """The hook answer `saida` (or None) plus the shortened stdout; what was already there stays."""
    try:
        s = cortavel(d)
        for caminho in destinos(d) if s else ():
            curto = encurtar(s, caminho)
            if len(curto) <= TETO and guardar(caminho, s):
                saida = saida or {}
                h = saida.setdefault("hookSpecificOutput", {"hookEventName": "PostToolUse"})
                h["updatedToolOutput"] = dict(d["tool_response"], stdout=curto)
                break
    except Exception as e:
        log_erro("saida", type(e).__name__)
    return saida
