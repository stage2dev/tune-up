"""tune-up: in a Part worker session the coordinator does not print code in Bash (cost lock, not security).

It sends the question to tune-up:mapper instead. Whatever cannot be classified passes."""
import os
import re
import shlex
from .bash_apagar import PastaDoApagar
from .bash_parse import (ESCOPO, PONTUACAO, RE_ATRIB, RE_FIM_GRUDADO, SEP_CHARS, SEPARADORES, analisar_git,
                         comandos, junta_dir, sem_heredoc, tokens_de)
from .caminhos import dentro, temporarios
from .conversa import topo_do_arquivo
from .escrita import RAIZ_PLUGIN
from .mensagens import msg
from .sessao import ler_sessao, log_erro

RE_DESEMPATE = re.compile(r"(?:^|\s)#\s*tune-up:\s*(?:desempate|tiebreak)[ \t]+\S")
# command -> (short flags that take a value, long ones that take it as the next word)
LEITORES = {
    "cat": ("", ()),
    "head": ("nc", ("--lines", "--bytes")),
    "tail": ("ncsb", ("--lines", "--bytes", "--sleep-interval", "--pid")),
    "sed": ("efl", ("--expression", "--file", "--line-length")),
    "awk": ("Fvf", ("--file", "--assign", "--field-separator")),
    "grep": ("ABCDdefm", ("--regexp", "--file", "--include", "--exclude", "--exclude-dir", "--max-count", "--context",
                          "--after-context", "--before-context", "--label", "--directories", "--devices")),
    "rg": ("ABCEefgjmMrtTd", (
        "--regexp", "--file", "--glob", "--iglob", "--type", "--type-not", "--type-add", "--type-clear", "--max-count",
        "--max-depth", "--max-columns", "--max-filesize", "--context", "--after-context", "--before-context",
        "--context-separator", "--field-context-separator", "--field-match-separator", "--color", "--colors",
        "--encoding", "--engine", "--sort", "--sortr", "--threads", "--replace", "--ignore-file", "--pre",
        "--pre-glob", "--path-separator"))}
SCRIPT = {"-e", "-f", "--expression", "--regexp", "--file"}  # with one of these every operand is a file
SEM_LINHAS = {"-l", "-c", "-q", "--files-with-matches", "--files-without-match", "--count", "--count-matches",
              "--quiet", "--silent", "--files"}
RESUMO = {"--stat", "--name-only", "--name-status", "--numstat", "--shortstat", "--quiet", "-s", "--no-patch"}
PATCH = {"-p", "-u", "-U", "--patch", "--unified"}  # `--stat -p` prints the code too
NAO_ARQUIVO = ("-", "/dev/stdout", "/dev/stderr", "/dev/tty")


def achados_leitura(cmd, d, cfg):
    """[("bloquear", msg)] when the coordinator of a Part worker session prints code; else []."""
    try:
        if d.get("agent_id") or not ler_sessao(d.get("session_id")).get("parte_worker") or RE_DESEMPATE.search(cmd):
            return []
        return [("bloquear", msg("parte_leitura", x)) for x in _le_codigo(cmd, d, cfg)[:1]]
    except Exception as e:  # never blocks the session
        log_erro("leitura", "%r" % (e,))
        return []


def _le_codigo(cmd, d, cfg):
    """Names of the commands that print code."""
    cwd = d.get("cwd") or os.getcwd()
    limpo = sem_heredoc(cmd).split("\n%s -\n" % ESCOPO)[0]  # the first reading: the others are guesses
    pasta, diretorio, out = PastaDoApagar(limpo, cwd), cwd, []
    for grupo, gravado in _segmentos(limpo):
        simples = comandos(shlex.join(grupo))
        antes = diretorio
        for seg, toks in simples:
            if not toks:
                continue
            exe = os.path.basename(toks[0])
            diretorio = pasta.ver(toks, diretorio)
            if gravado or _para_arquivo(seg):
                continue
            if exe == "git":
                gdir, sub, args = analisar_git(toks, diretorio)
                if sub in ("diff", "show") and _git_imprime(args, gdir, d, cfg):
                    out.append("git " + sub)
            elif exe in LEITORES and _imprime(exe, seg, toks[1:], diretorio, d, cfg):
                out.append(exe)
        if [s for s, _ in simples] != [grupo]:  # `bash -c "cd x; ..."`: its `cd` stays inside it
            diretorio = antes
    return out


def _segmentos(limpo):
    """[(tokens, its output ends in a file)] per simple command: `cat x | grep y > f` prints nothing."""
    toks = [p for t in tokens_de(limpo) for p in (RE_FIM_GRUDADO.findall(t) if t and not set(t) - PONTUACAO else [t])]
    out, tubo = [], [[]]
    for t in toks + [";"]:
        if t in ("|", "|&"):
            tubo.append([])
        elif t in SEPARADORES or (t and not set(t) - SEP_CHARS):
            if t == "\n" and not tubo[-1]:
                continue  # `cat x |<newline>grep y`
            gravados = [_para_arquivo(s) for s in tubo]
            if gravados[-1] and (tubo[-1][0] in ("}", "done", "fi") or tubo[-1][0][:1] in "&>"):
                return []  # `{ ...; } > f`, `( ... ) > f`: which commands it covers is not read
            out += [(s, any(gravados[i:])) for i, s in enumerate(tubo) if s]
            tubo = [[]]
        else:
            tubo[-1].append(t)
    return out


def _para_arquivo(seg):
    """Is stdout redirected to a file? (`2>x`, `2>&1`, `>&2` are not.)"""
    for j, t in enumerate(seg[:-1]):
        if t in (">", ">>", ">|", ">&", "&>", "&>>") and seg[j + 1] not in NAO_ARQUIVO:
            fd = seg[j - 1] if j and t[0] == ">" and seg[j - 1].isdigit() else "1"
            if fd == "1" and not (t == ">&" and seg[j + 1].isdigit()):
                return True
    return False


def _opcoes(args, curtas, longas):
    """[(flag, value or "")], operands, operands after `--` (None without it)."""
    flags, pos, it = [], [], iter(args)
    for a in it:
        if a == "--":
            return flags, pos, list(it)
        if a.startswith("--"):
            nome, igual, valor = a.partition("=")
            flags.append((nome, next(it, "") if nome in longas and not igual else valor))
        elif a.startswith("-") and len(a) > 1:
            for j, c in enumerate(a[1:], 2):
                flags.append(("-" + c, (a[j:] or next(it, "")) if c in curtas else ""))
                if c in curtas:
                    break
        else:
            pos.append(a)
    return flags, pos, None


def _imprime(exe, seg, args, diretorio, d, cfg):
    flags, pos, resto = _opcoes(args, *LEITORES[exe])
    nomes = {f for f, _ in flags}
    pos += resto or []
    if exe == "sed" and nomes & {"-i", "--in-place"}:
        return False  # writes, prints nothing
    if exe in ("grep", "rg"):
        if nomes & SEM_LINHAS or (exe == "grep" and "-L" in nomes):
            return False
        so = [v for f, v in flags if f in ("-g", "--glob", "--include") and not v.startswith("!")]
        if so and all(v.endswith(".md") for v in so) and not nomes & {"-t", "--type"}:
            return False
    if exe in ("sed", "awk", "grep", "rg") and not nomes & SCRIPT:
        pos = pos[1:]  # the script or the pattern
    if exe == "awk":
        pos = [p for p in pos if not RE_ATRIB.match(p)]
    pos += [seg[j + 1] for j, t in enumerate(seg[:-1]) if t == "<"]
    return any(_codigo(p, diretorio, d, cfg) for p in pos if p != "-" and not (exe == "tail" and p[:1] == "+"))


def _git_imprime(args, gdir, d, cfg):
    flags, revs, caminhos = _opcoes(args, "SGOln", ("--output",))
    nomes = {f for f, _ in flags}
    if "--output" in nomes or (nomes & RESUMO and not nomes & PATCH):
        return False
    if caminhos is None:  # no `--`: as git does, a word that exists on disk is a path
        caminhos = [p for p in revs if ":" not in p and (p.endswith(".md") or os.path.lexists(junta_dir(gdir, p)))]
        revs = [p for p in revs if p not in caminhos]
    caminhos = [p for p in caminhos if not p.startswith((":!", ":^", ":(exclude"))]
    blobs = [p.rsplit(":", 1)[1] for p in revs if ":" in p]  # `<rev>:path`
    if not caminhos and len(blobs) == len(revs) and blobs:
        caminhos = blobs
    if not caminhos:  # the whole repo (free when it is, say, the plans folder's own repo)
        topo = topo_do_arquivo(os.path.join(gdir, "x"), d.get("cwd"))
        return bool(topo) and _codigo(topo, gdir, d, cfg)
    return any(_codigo(p, gdir, d, cfg) for p in caminhos + blobs)


def _codigo(p, diretorio, d, cfg):
    """A file (or folder) inside a git repo, outside the places the coordinator may read."""
    c = junta_dir(diretorio, p)
    if "$" in c or "`" in c or c.lower().endswith(".md"):
        return False
    partes = "/%s/" % c.replace(os.sep, "/").strip("/")
    planos = os.path.normpath(cfg.get("plans_dir") or ".planning").replace(os.sep, "/")
    if "/.tune-up/" in partes or "/%s/" % planos in partes:
        return False
    if any(r and dentro(c, r) for r in [RAIZ_PLUGIN, d.get("scratchpad_dir")] + temporarios()):
        return False
    return bool(topo_do_arquivo(os.path.join(c, "x") if os.path.isdir(c) else c, d.get("cwd")))
