"""tune-up: recursive deletes and moves outside the safe folders (scratchpad, /tmp, linked worktree)."""
import os
import re
from .bash_parse import (RE_FIM_GRUDADO, PONTUACAO, SEP_CHARS, SEPARADORES, SHELLS, comando_simples,
                         flags_curtas, junta_dir, posicionais, tokens_de)
from .caminhos import dentro, mesmo, temporarios
from .mensagens import msg

RE_NAO_LITERAL = re.compile(r"[$`*?\[{]|^~[^/]")  # expansion, globs, braces, ~user
EXEC_RM = ("-exec", "-execdir", "-ok", "-okdir")
EXEC_ALVOS = ("rm", "mv")  # find -exec: their literal args are targets
# find -exec running one of these may delete what the hook cannot read: asks
EXEC_INCERTO = SHELLS | {"dash", "ksh", "fish", "env", "sudo", "doas", "xargs", "command", "nice", "nohup",
                         "timeout", "rmdir", "unlink", "shred", "perl", "python", "python3", "ruby", "node",
                         "find", "git", "rsync"}


def alvos_apagados(exe, seg, toks):
    """Targets of a recursive rm, an `xargs rm`, a mv, or a `find -delete/-exec rm`.
    None = not a delete/move; [] = unreadable targets (asks)."""
    a = toks[1:]
    if exe == "rm":
        if any(os.path.basename(t) == "xargs" for t in seg):
            return []  # targets come from stdin
        letras, longas = flags_curtas(a, "")
        return posicionais(a) if letras & {"r", "R"} or "--recursive" in longas else None
    if exe == "mv":  # -t DIR stays a target: stricter; -tDIR / --target-directory=DIR too
        return posicionais(a) + [t[2:] for t in a if t.startswith("-t") and len(t) > 2] + \
            [t.split("=", 1)[1] for t in a if t.startswith("--target-directory=")]
    if exe == "find":
        extra, apaga = [], "-delete" in a
        for j, t in enumerate(a):
            if t not in EXEC_RM or j + 1 >= len(a):
                continue
            cmd = os.path.basename(a[j + 1])
            if cmd in EXEC_INCERTO:
                return []
            if cmd in EXEC_ALVOS:
                apaga = True
                for x in a[j + 2:]:
                    if x in (";", "+"):
                        break
                    if x != "{}" and not x.startswith("-"):
                        extra.append(x)
        if not apaga:
            return None
        inicio = [t for t in a if t not in ("-H", "-L", "-P")]
        out = []
        for t in inicio:
            if t.startswith(("-", "(", "!")):
                break
            out.append(t)
        return out + extra
    return None


def cds_confiaveis(limpo, cwd):
    """The `cd DIR` the delete rule trusts, in order: chained by `&&` from the start of the command
    (outside subshells and pipes, and followed by `&&`), DIR literal and an existing folder now."""
    try:
        toks = tokens_de(limpo)
    except ValueError:
        return []
    toks = [p for t in toks for p in (RE_FIM_GRUDADO.findall(t) if t and not set(t) - PONTUACAO else [t])]
    out, atual, d = [], [], cwd
    for t in toks + [";"]:
        if not (t in SEPARADORES or (t and not set(t) - SEP_CHARS)):
            atual.append(t)
            continue
        if not atual and t == "\n":
            continue  # `cd x &&<newline>rm`
        c = comando_simples(atual)
        if t != "&&" or not c:
            return out
        if c[:1] == ["cd"]:
            if len(c) != 2 or c[1].startswith("-") or RE_NAO_LITERAL.search(c[1]) or \
                    not os.path.isdir(junta_dir(d, c[1])):
                return out
            d = junta_dir(d, c[1])
            out.append(c)
        atual = []
    return out


class PastaDoApagar:
    """Working folder of each segment. The delete rule trusts it only while every `cd` seen so far is
    in cds_confiaveis; after pushd/popd, `cd -`, a `;`/`||`/subshell cd or a non-literal cd it is
    unknown (None: relative targets ask). Also remembers an earlier `ln`/cp/mv/mkdir/git worktree:
    a symlink made in the same command beats realpath at hook time."""
    def __init__(self, limpo, cwd):
        self.confiaveis, self.perdida = cds_confiaveis(limpo, cwd), False
        self.ln, self.cria, self.antes = False, False, None

    def ver(self, toks, diretorio):
        """Feeds one segment; returns the folder the next segments run in (as before: `cd X`, `cd`)."""
        if self.antes:  # only EARLIER segments count for ln/cp/mv
            exe = os.path.basename(self.antes[0])
            self.ln = self.ln or exe == "ln"
            self.cria = self.cria or exe in ("cp", "mv", "mkdir") or self.antes[1:3] == ["worktree", "add"]
        self.antes = toks
        exe = os.path.basename(toks[0])
        if exe in ("cd", "pushd", "popd"):
            if self.confiaveis[:1] == [toks] and not self.perdida:
                self.confiaveis.pop(0)
            else:
                self.perdida = True
        if exe == "cd" and len(toks) > 1 and toks[1] != "-":
            return junta_dir(diretorio, toks[1])
        return os.path.expanduser("~") if toks == ["cd"] else diretorio

    def dir(self, diretorio):
        return None if self.perdida else diretorio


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


def apagar_fora(exe, seg, toks, diretorio, scratch, pasta=None):
    """First target that is not a literal path strictly inside a safe folder (shown in the ask);
    None = no delete, or every target is safe. diretorio None = unknown: relative targets ask."""
    alvos = alvos_apagados(exe, seg, toks)
    if alvos is None:
        return None
    if not alvos or (pasta and pasta.ln):
        return alvos[0] if alvos else "?"
    raizes = [os.path.realpath(r) for r in [scratch] + temporarios() if r]
    wt = None
    for a in alvos:
        if RE_NAO_LITERAL.search(a) or (diretorio is None and not os.path.isabs(os.path.expanduser(a))):
            return a
        bruto = junta_dir(diretorio or "/", a)
        if not os.path.lexists(bruto) and (a.endswith("/") or (pasta and pasta.cria)):
            return a  # may be a symlink made earlier in this command
        p = os.path.realpath(bruto)
        if any(dentro(p, r) and not mesmo(p, r) for r in raizes):
            continue
        if wt is None:
            wt = worktree_ligado(diretorio) or "" if diretorio else ""
        if not (wt and dentro(p, os.path.realpath(wt)) and not mesmo(p, os.path.realpath(wt))):
            return a
    return None


def achados_apagar(exe, seg, toks, diretorio, scratch, pasta=None):
    fora = apagar_fora(exe, seg, toks, pasta.dir(diretorio) if pasta else diretorio, scratch, pasta)
    return [] if fora is None else [("perguntar", msg("apagar_fora", exe, fora))]
