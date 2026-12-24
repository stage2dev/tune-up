"""tune-up: Bash that reaches the guard by indirection (trust, symlinks, protected text) and
the commands that talk mode denies inside the project."""
import os
import re
from .bash_parse import TEXTO_PS, analisar_git, junta_dir, posicionais
from .caminhos import NT, nome
from .config import achar_perfil, home_real
from .escrita import RAIZ_PLUGIN, alvos_de_escrita, contem_protegida, protecao_da_guarda, raizes_protegidas, tar_extrai, valor_de

RE_EXECUTOR = re.compile(
    r"(?<![\w.-])(python[\d.]*|py|exec|xargs|node|nodejs|perl|ruby|deno|bun|osascript)(?![\w-])")
# Windows only: wsl runs any Linux command on these files; setx writes persistent env vars
RE_EXECUTOR_NT = re.compile(r"(?<![\w.-])(wsl|setx)(?![\w-])")
RE_CAMINHO = re.compile(r"\S*[/.]\S*")  # a path-like word: its name is not a trust word
RE_ATRIBUI = re.compile(r"[A-Za-z_]\w*=")
RE_CONFIAR = re.compile(r"(?<![\w-])guarda\.py|perfis_confiaveis|(?<![\w-])(tuneup|confiar|trust)(?![\w-])")
RE_META = re.compile(r"[;&|<>$`()\n\\{}*?\[~]")  # operators, redirection, expansion, globs
RE_URL_LOCAL = re.compile(r"https?://(localhost|127(\.[0-9]{1,3}){3})(:[0-9]{1,5})?(/.*)?")
# skills/design/scripts: script -> (options with a value, flags); capturar's --allow-remote is left out on purpose
DESIGN = {"direcoes.py": ((), ()), "tokens_to_css.py": (("--prototype", "--out"), ()),
          "capturar.py": (("--out", "--espera-texto"), ("--full-page",))}
SAIDAS_NULAS = {"/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty"}


def executor(texto):
    """The (casefolded) command text runs an interpreter on its arguments."""
    return bool(RE_EXECUTOR.search(texto) or NT and RE_EXECUTOR_NT.search(texto))


def resolvidos(toks, diretorio):
    """Real paths of the arguments that are symlinks (`ln -s guarda.py g; python3 g trust`)."""
    out = []
    for t in toks:
        if not t or t.startswith("-") or len(t) > 4096:
            continue
        p = junta_dir(diretorio, t)
        try:
            if os.path.islink(p):
                out.append(os.path.realpath(p))
        except (OSError, ValueError):
            pass
    return out


def grava_algo(seg, toks, diretorio):
    """The simple command writes some file (a redirection or a write verb; PowerShell code)."""
    if toks[:1] == [TEXTO_PS]:
        return True
    return any(a not in SAIDAS_NULAS for a in alvos_de_escrita(seg, toks, diretorio))


def ln_da_guarda(toks, diretorio, cwd):
    """`ln [-s]` whose source or target is guarda.py or a protected path: guard level."""
    if not toks or os.path.basename(toks[0]) != "ln":
        return None
    nivel = None
    for p in posicionais(toks[1:], "t"):
        c = junta_dir(diretorio, os.path.expandvars(p))
        if "guarda.py" in (nome(c), nome(os.path.realpath(c))):
            nivel = nivel or "turno"
        n = contem_protegida(c, cwd)  # `ln -s ~/A/.tune-up .tune-up` hands over a whole profile
        if n == "sempre":
            return n
        nivel = nivel or n
    return nivel


def expandido(texto):
    """Text with ~ and $HOME (Windows: also $USERPROFILE) expanded, casefolded, then `_nt`."""
    for h in {os.path.expanduser("~"), home_real()}:
        texto = texto.replace("${HOME}", h).replace("$HOME", h)
        if NT:
            texto = texto.replace("${USERPROFILE}", h).replace("$USERPROFILE", h)
        texto = re.sub(r"(?<![\w/~])~(?=/|\s|$|['\"]%s)" % (r"|\\" if NT else ""),  # Windows: also `~\`
                       lambda _m, h=h: h, texto)  # h is a path, not a template
    return _nt(texto.casefold())


def _nt(t):
    """Windows: text and roots compared alike: `/` for `\\`, no `//?/` prefix, Git Bash `/c/` and WSL `/mnt/c/` as
    `c:/`, and no trailing dot after a name (`settings.json.` opens settings.json). Elsewhere: t."""
    if not NT:
        return t
    t = t.replace("\\", "/").replace("//?/", "").replace("//./", "")
    t = re.sub(r"(?<![\w/:.~$-])(?:/mnt)?/([a-z])(?=/)", r"\1:", t)  # also WSL's `/mnt/c/`
    return re.sub(r"(?<=\w)\.+(?=[/'\"\s:]|$)", "", t)


def citacoes(seg, toks, diretorio, alvos):
    """(executor words, their symlink arguments, write text) of a simple command. A root or a
    trust word counts only as an executor's argument (python, node, xargs...) or in the write
    text: the write targets and the VAR=value words (`D=~/.config/tune-up; cp a $D/user.json`)."""
    if toks[:1] == [TEXTO_PS]:  # PowerShell code: its words are executor words and write text
        return toks[1:], [], " ".join(toks[1:])
    escrita = " ".join(alvos + [t for t in seg if RE_ATRIBUI.match(t)])
    if not executor(" ".join(seg).casefold()):
        return [], [], escrita
    return list(seg), resolvidos(toks, diretorio), escrita


def nivel_do_texto(executor, links, cwd, escrita):
    """Guard level read from the command (after heredocs are dropped):
    - executor words citing guarda.py, tuneup, confiar, trust, perfis_confiaveis or the plugin
      root -> 'turno' (trust by indirection); a path-like word (`scripts/trust.py`) is no
      trust word;
    - write text (targets, VAR=value; empty when nothing is written) citing a protected root ->
      that root's level.
    `links`: real paths of the executors' symlink arguments. Words are matched before ~ expands
    (a HOME path must not count as a citation); roots after."""
    palavras = " ".join([x for x in executor if not RE_CAMINHO.fullmatch(x) or
                         re.search(r"(?<![\w-])guarda\.py|perfis_confiaveis", x, re.I)] +
                        [os.path.basename(x) for x in links]).casefold()
    t = expandido(" ".join(executor + links))
    raizes = {_nt(os.path.normpath(r).casefold()) for r in (RAIZ_PLUGIN, os.path.realpath(RAIZ_PLUGIN))}
    if executor and (RE_CONFIAR.search(palavras) or cita(t, raizes)):
        return "turno"
    if not escrita:
        return None
    t = expandido(escrita)
    homes = {os.path.expanduser("~"), home_real()}
    for h in homes:
        if re.search(re.escape(_nt(os.path.join(h, ".claude", "settings").casefold())) + r"[^/\s]*\.json(?![\w.-])", t):
            return "sempre"  # settings*.json (a `settings.json.bak` copy is not)
    protegidas = {_nt(os.path.normpath(r).casefold()) for r in raizes_protegidas(homes, cwd)}
    protegidas |= {"perfis_confiaveis", ".tune-up/config.json"}
    return "turno" if cita(t, protegidas) else None


def cita(texto, caminhos):
    """Some path appears whole in the text (`/x/tune-up` does not match `/x/tune-up-extra`)."""
    return any(re.search(re.escape(c) + r"(?![\w.-])", texto) for c in caminhos)


def _no_projeto(diretorio):
    from .conversa import topo_do_arquivo
    return bool(topo_do_arquivo(os.path.join(diretorio, "x"), diretorio) or achar_perfil(diretorio))


def nega_em_conversa(seg, toks, diretorio):
    """Talk mode: commands that change code without a readable target, run inside a project."""
    exe = os.path.basename(toks[0])
    a = toks[1:]
    nega, local = False, diretorio  # local: the folder that must be inside a project
    if exe == "git":
        gdir, sub, args = analisar_git(toks, diretorio)
        nega = sub in ("apply", "am") and not set(args) & {"--check", "--stat", "--numstat", "--summary"}
        so_indice = set(args) & {"--staged", "-S"} and not set(args) & {"--worktree", "-W"}
        nega = nega or (sub == "checkout" and "--" in args) or (sub == "restore" and not so_indice)
        arvore = sub in ("pull", "merge", "switch", "cherry-pick", "revert", "mv", "rm", "reset") or \
            (sub == "stash" and args[:1] in (["pop"], ["apply"])) or \
            (sub == "checkout" and bool(posicionais(args, "bB")))  # git that rewrites the working tree
        nega, local = nega or arvore, gdir
    elif exe == "patch":
        nega = "--dry-run" not in a
    elif exe == "perl":
        nega = any(re.fullmatch(r"-[a-zA-Z]*[ice]", x) or re.match(r"-[a-zA-Z]*i", x) for x in a)
    elif re.match(r"(python[\d.]*|node|nodejs|ruby)$", exe):
        nega = any(x in ("-", "--eval", "-p", "--print") or x.startswith("--eval=") or
                   re.fullmatch(r"-[A-Za-z]*[ce]", x) for x in a)
    elif exe in ("tar", "bsdtar", "gtar") and tar_extrai(a):
        nega, local = True, junta_dir(diretorio, valor_de(a, "-C", "--directory") or ".")
    elif exe == "unzip" and not set(a) & {"-l", "-t", "-v", "-p", "-Z"}:  # those only list or print
        nega, local = True, junta_dir(diretorio, valor_de(a, "-d", "--exdir") or ".")
    elif exe in ("install", "touch", "rsync"):
        nega = True
    elif exe == "dd":
        nega = any(x.startswith("of=") for x in a)
    nega = nega or any(t in ("--write", "--fix") or t.startswith("--fix=") for t in seg)  # formatters
    for j, t in enumerate(seg):  # raw tokens: comando_simples drops `yarn` as a runner
        if os.path.basename(t) in ("npm", "pnpm", "yarn"):
            nega = nega or seg[j + 1:j + 2] in (["install"], ["i"], ["ci"], ["add"], ["init"]) or \
                (t == "yarn" and len(seg) == j + 1)
            break
    return nega and _no_projeto(local)


def chamada_info(cmd):
    """The command is exactly what the skills inject: `sh <this plugin>/scripts/py
    scripts/guarda.py info` (the launcher; guarda.py relative to the plugin or its exact path),
    or the older `python3 <this plugin>/scripts/guarda.py info`. No other argument, operator,
    redirection or expansion; no copy or symlink. Windows: the `C:/x` spelling (a backslash is
    refused, like any `\\`), without letter case."""
    import shlex
    if re.search(r"[;&|<>$`()\n\\]", cmd):
        return False
    try:
        toks = shlex.split(cmd)
    except ValueError:
        return False
    return _resto_da_guarda(toks) == ["info"]


def _resto_da_guarda(toks):
    """The words after this plugin's guarda.py (`sh <py> scripts/guarda.py|<g>` or
    `python3|python <g>`), or None when the command does not start that way."""
    g = os.path.join(RAIZ_PLUGIN, "scripts", "guarda.py")
    if len(toks) >= 3 and toks[0] == "sh":
        if not _exato(toks[1], os.path.join(RAIZ_PLUGIN, "scripts", "py")):
            return None
        return toks[3:] if toks[2] == "scripts/guarda.py" or _exato(toks[2], g) else None
    if len(toks) >= 2 and toks[0] in ("python3", "python") and _exato(toks[1], g):
        return toks[2:]
    return None


def _palavras_da_guarda(cmd):
    """The words after this plugin's guarda.py in a single plain command; [] for anything else."""
    import shlex
    if RE_META.search(cmd):
        return []
    try:
        return _resto_da_guarda(shlex.split(cmd)) or []
    except ValueError:
        return []


def _cita_confiar(palavras):
    return any(p.casefold() in ("trust", "confiar") for p in palavras)


def chamada_revisao(cmd, cwd):
    """`<launcher as in chamada_info> review-save|review-pending|room|weight` with only their own options, each
    once and with a value: the first only creates a new `review-part-*.json` in `--dir` (a
    protected folder is not exempt), the others only read. Same refusals as chamada_rota."""
    resto = _palavras_da_guarda(cmd)
    nomes = {"review-save": ("--dir", "--lens", "--chunk", "--round", "--answer-file"),
             "review-pending": ("--file", "--part"), "room": ("--running",),
             "weight": ("--days",)}.get(resto[0] if resto else "")
    a = resto[1:]
    if not nomes or len(a) % 2 or _cita_confiar(resto):
        return False
    opcoes = dict(zip(a[::2], a[1::2]))
    if len(opcoes) * 2 != len(a) or not set(opcoes) <= set(nomes) or \
            any(not v or v.startswith("-") for v in opcoes.values()):
        return False
    return not protecao_da_guarda(junta_dir(cwd, opcoes.get("--dir", "/")), cwd)


def chamada_rota(cmd):
    """`<launcher as in chamada_info> rota` with only `--part`, `--files <paths>`, `--diff-file <path>`,
    `--failed sonnet|opus` and one `--text-file <path>` whose base name ends `.rota.txt` (no
    `..`, dotfile or dot-folder): rota only reads and prints JSON, and only that file can reach
    the router's scorer. Same refusals as chamada_contas (operators, redirection, expansion,
    backslash, braces, globs, `~`)."""
    resto = _palavras_da_guarda(cmd)
    if resto[:1] != ["rota"] or "--part" in resto and _cita_confiar(resto):
        return False
    i, args, texto = 1, resto, 0
    while i < len(args):
        if args[i] == "--files":
            i += 1
            while i < len(args) and not args[i].startswith("-"):
                i += 1
        elif args[i] == "--diff-file" and i + 1 < len(args) and not args[i + 1].startswith("-"):
            i += 2
        elif args[i] == "--part":
            i += 1
        elif args[i] == "--failed" and args[i + 1:i + 2] in (["sonnet"], ["opus"]):
            i += 2
        elif (args[i] == "--text-file" and not texto and i + 1 < len(args)
              and not args[i + 1].startswith("-") and _nome_rota(args[i + 1])):
            texto, i = 1, i + 2
        else:
            return False
    return True


def _nome_rota(p):
    """Base name ends `.rota.txt`; no path part is `..` or starts with `.` (`/` or `\\`)."""
    partes = re.split(r"[/\\]", p)
    return partes[-1].endswith(".rota.txt") and not any(x.startswith(".") for x in partes)


def chamada_contas(cmd):
    """`sh <this plugin>/scripts/py tune-up-mkt/scripts/contas.py status|falta|marcar|config ...`
    as the marketing skills pre-approve. Same refusals as chamada_rota; `--raiz` (it picks the
    folder whose `.tune-up/mkt/` is written) is not exempt and goes through the normal rules.
    Braces, globs and `~` are refused too: the shell could rebuild them into `--raiz <dir>`."""
    import shlex
    if RE_META.search(cmd):
        return False
    try:
        toks = shlex.split(cmd)
    except ValueError:
        return False
    if len(toks) < 4 or toks[0] != "sh" or not _exato(toks[1], os.path.join(RAIZ_PLUGIN, "scripts", "py")):
        return False
    return toks[2] == "tune-up-mkt/scripts/contas.py" and toks[3] in ("status", "falta", "marcar", "config") \
        and not any(t == "--raiz" or t.startswith("--raiz=") for t in toks[4:])


def chamada_design(cmd, cwd):
    """`sh <this plugin>/scripts/py skills/design/scripts/<one of DESIGN> ...` as the design skill
    writes it: one operand, only the options of DESIGN (full name, once, value apart), `--out` in
    no protected place, and capturar's target an existing file or a loopback URL. Same refusals as
    chamada_revisao; any doubt or error is False (the guard asks)."""
    import shlex
    if RE_META.search(cmd) or not cmd.isprintable():  # `\r`: shlex splits on it, the shell does not
        return False
    try:
        toks = shlex.split(cmd)
        script = os.path.basename(toks[2]) if len(toks) > 3 and toks[0] == "sh" else ""
        rel = "skills/design/scripts/" + script
        if script not in DESIGN or not _do_plugin(toks[1], "scripts/py") or \
                not _do_plugin(os.path.join(RAIZ_PLUGIN, rel) if toks[2] == rel else toks[2], rel):
            return False
        com_valor, flags = DESIGN[script]
        soltos, opcoes, resto = [], {}, iter(toks[3:])
        for t in resto:
            if t in opcoes:
                return False
            if t in flags:
                opcoes[t] = True
                continue
            v = next(resto, "") if t in com_valor else t
            if not v or v[0] in "-=":  # `=x`: zsh expands it to the path of the command x
                return False
            if t in com_valor:
                opcoes[t] = v
            else:
                soltos.append(v)
        if len(soltos) != 1 or "--out" in opcoes and not _saida_livre(opcoes["--out"], cwd):
            return False
        return script != "capturar.py" or "--out" in opcoes and bool(
            RE_URL_LOCAL.fullmatch(soltos[0]) or os.path.isfile(junta_dir(cwd or os.getcwd(), soltos[0])))
    except Exception:  # an error here would crash the hook, and a crashed hook lets the command run
        return False


def _do_plugin(tok, rel):
    """`tok` is exactly this plugin's file `rel`, and no link inside the plugin leads elsewhere."""
    alvo = os.path.join(RAIZ_PLUGIN, *rel.split("/"))
    return _exato(tok, alvo) and os.path.normcase(os.path.realpath(alvo)) == \
        os.path.normcase(os.path.join(os.path.realpath(RAIZ_PLUGIN), *rel.split("/")))


def _saida_livre(saida, cwd):
    """The output is no link, not in a protected place and not a folder that holds one."""
    if ".." in re.split(r"[/\\]", saida) or not (cwd or os.path.isabs(saida)):
        return False
    c = junta_dir(cwd or os.sep, saida)
    return not os.path.islink(c) and not any(contem_protegida(x, cwd) for x in (c, os.path.realpath(c)))


def _exato(tok, alvo):
    """`tok` spells `alvo` (or its realpath) itself, and resolves to it."""
    partes = re.split(r"[/\\]", tok)
    if ".." in partes or "." in partes:  # `~/dev/L/../tune-up/...`: the kernel resolves L first
        return False
    if NT:
        def norm(x):
            return os.path.normcase(os.path.normpath(x))
        return norm(tok) in {norm(alvo), norm(os.path.realpath(alvo))} and \
            norm(os.path.realpath(tok)) == norm(os.path.realpath(alvo))
    return tok in {alvo, os.path.realpath(alvo)} and os.path.realpath(tok) == os.path.realpath(alvo)
