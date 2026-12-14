"""tune-up: recursive deletes and moves outside the safe folders (scratchpad, /tmp, linked worktree)."""
import os
import re
from .bash_parse import flags_curtas, junta_dir, posicionais
from .caminhos import dentro, mesmo, temporarios
from .mensagens import msg

RE_NAO_LITERAL = re.compile(r"[$`*?\[{]|^~[^/]")  # expansion, globs, braces, ~user
EXEC_RM = ("-exec", "-execdir", "-ok", "-okdir")


def alvos_apagados(exe, seg, toks):
    """Targets of a recursive rm, an `xargs rm`, a mv, or a `find -delete/-exec rm`.
    None = not a delete/move; [] = unreadable targets (asks)."""
    a = toks[1:]
    if exe == "rm":
        if any(os.path.basename(t) == "xargs" for t in seg):
            return []  # targets come from stdin
        letras, longas = flags_curtas(a, "")
        return posicionais(a) if letras & {"r", "R"} or "--recursive" in longas else None
    if exe == "mv":
        return posicionais(a)  # -t DIR stays a target: stricter
    if exe == "find":
        apaga = "-delete" in a or any(t in EXEC_RM and j + 1 < len(a) and
                                      os.path.basename(a[j + 1]) == "rm" for j, t in enumerate(a))
        if not apaga:
            return None
        inicio = [t for t in a if t not in ("-H", "-L", "-P")]
        out = []
        for t in inicio:
            if t.startswith(("-", "(", "!")):
                break
            out.append(t)
        return out
    return None


def worktree_ligado(diretorio):
    """Toplevel of the repo at `diretorio` when it is a LINKED worktree (git-dir != common dir)."""
    import subprocess
    from .bash import restante
    from .sessao import log_erro
    try:
        r = subprocess.run(["git", "-C", diretorio, "rev-parse", "--git-dir", "--git-common-dir",
                            "--show-toplevel"], capture_output=True, text=True, timeout=restante(3))
        linhas = r.stdout.strip().splitlines()
        if r.returncode != 0 or len(linhas) != 3:
            return None
        gdir, comum = (os.path.realpath(junta_dir(diretorio, x)) for x in linhas[:2])
        return linhas[2] if gdir != comum else None
    except Exception as e:
        log_erro("bash", "rev-parse --git-common-dir: %r" % (e,))
    return None


def apagar_fora(exe, seg, toks, diretorio, scratch):
    """First target that is not a literal path strictly inside a safe folder (shown in the ask);
    None = no delete, or every target is safe."""
    alvos = alvos_apagados(exe, seg, toks)
    if alvos is None:
        return None
    if not alvos:
        return "?"
    raizes = [os.path.realpath(r) for r in [scratch] + temporarios() if r]
    wt = None
    for a in alvos:
        if RE_NAO_LITERAL.search(a):
            return a
        p = os.path.realpath(junta_dir(diretorio, a))
        if any(dentro(p, r) and not mesmo(p, r) for r in raizes):
            continue
        if wt is None:
            wt = worktree_ligado(diretorio) or ""
        if not (wt and dentro(p, os.path.realpath(wt)) and not mesmo(p, os.path.realpath(wt))):
            return a
    return None


def achados_apagar(exe, seg, toks, diretorio, scratch):
    fora = apagar_fora(exe, seg, toks, diretorio, scratch)
    return [] if fora is None else [("perguntar", msg("apagar_fora", exe, fora))]
