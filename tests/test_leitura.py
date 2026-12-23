"""Part worker session: the coordinator does not print code in Bash (tuneup/leitura.py)."""
import json
import os
import subprocess
import unittest

from base import Base, sh_path


class Leitura(Base):
    def setUp(self):
        super().setUp()
        self.repo(self.cwd, "app/x.py", "app/b c.py", "a.md", "docs/n.md", ".tune-up/project.md",
                  ".tune-up/x.json", ".planning/run.json")
        self.sessao(parte_worker=True)

    def repo(self, raiz, *arquivos):
        for a in arquivos:
            p = os.path.join(raiz, *a.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write("x = 1\n")
        subprocess.run(["git", "init", "-q", raiz], check=True)

    def evento(self, cmd, **extra):
        return self.rodar("bash", dict({"tool_name": "Bash", "tool_input": {"command": cmd}}, **extra))

    def nega(self, *cmds):
        for c in cmds:
            with self.subTest(cmd=c):
                s = self.evento(c)
                self.assertEqual(self.decisao(s), "bloquear")
                self.assertIn("tune-up:mapper", json.dumps(s))

    def passa(self, *cmds):
        for c in cmds:
            with self.subTest(cmd=c):
                self.assertIsNone(self.evento(c))

    def test_c6(self):
        self.nega("cat app/x.py")
        self.assertIsNone(self.evento("cat app/x.py", agent_id="a1"))
        self.assertEqual(self.decisao(self.evento("cat app/x.py", agent_id="")), "bloquear")
        for campos in ({}, {"parte_worker": False}):
            self.sessao(**campos)
            self.passa("cat app/x.py", "git diff", "rg foo app")

    def test_leitores(self):
        self.nega("sed -n 1,5p app/x.py", "sed -ne 1,5p app/x.py", "sed 's/a/b/' app/x.py", "head -20 app/x.py",
                  "head -n 20 app/x.py", "tail -n +5 app/x.py", "rg -n foo app/x.py", "rg foo .", "rg -e foo app",
                  "rg -L foo app", "grep -rn foo app", "grep -A 3 foo app/x.py", "awk '{print $1}' app/x.py",
                  "awk -F: -v n=1 '{print n}' app/x.py", "cat a.md app/x.py", "cat 'app/b c.py'",
                  "cat app/b\\ c.py", 'cat "%s/app/x.py"' % sh_path(self.cwd), "cat < app/x.py",
                  "bash -c 'cat app/x.py'", "echo ok; cat app/x.py", "rg -g '*.py' foo app")

    def test_leitores_livres(self):
        self.passa("cat a.md", "cat a.md docs/n.md", "rg foo docs/n.md", "rg -g '*.md' foo .",
                   "grep -rn --include='*.md' foo .", "cat .tune-up/x.json", "cat .planning/run.json",
                   "rg foo .planning", "git log --oneline | head -20", "git status | grep -v app/x.py",
                   "rg -l foo app", "rg -c foo app", "grep -rq foo app", "grep -rL foo app", "rg --files app",
                   "ls app", "cat \"$F\"", "sed -i.bak 's/a/b/' .planning/run.json", "grep app/x.py",
                   "git commit -m 'cat app/x.py'", "cat")

    def test_saida(self):
        self.nega("cat app/x.py | head", "cat app/x.py |\nhead", "cat app/x.py 2>/dev/null", "cat app/x.py 2>&1",
                  "cat app/x.py 2>&1 | tail -5", "cat app/x.py >&2", "cat app/x.py > /dev/stdout",
                  "git diff 2> e.txt", "cat a.md > o; cat app/x.py", "echo a > o | cat app/x.py")
        self.passa("cat app/x.py > .planning/o", "cat app/x.py >.planning/o 2>&1", "cat app/x.py 1> .planning/o",
                   "cat app/x.py &> .planning/o", "cat app/x.py | grep x > .planning/o",
                   "{ git diff; cat app/x.py; } > .planning/o", "(git diff; git show) >> .planning/o",
                   "cat > .planning/o <<E\ncat app/x.py\nE", "cat > .planning/o <<'E'\n$(cat app/x.py)\nE")

    def test_grupo_gravado_so_livra_o_grupo(self):
        self.nega("cat app/x.py; (echo a) > o", "(echo a) > o; cat app/x.py", "cat app/x.py; { echo a; } > o",
                  "for f in a; do echo $f; done > o; cat app/x.py", "{ cat app/x.py; (echo a) > o; }",
                  "git diff && if true; then echo; fi > o", "{ echo a; } > o | cat app/x.py",
                  "(cat app/x.py) 2> o", "(cat app/x.py)\n> o", "{ cat app/x.py; case a in a) echo b;; esac > o; }",
                  "(cat app/x.py; case a in a) echo b > o;; esac)")
        self.passa("(cat app/x.py; git diff) > o; echo a", "(cat app/x.py) 2>&1 > o", "( (cat app/x.py); echo a) > o",
                   "for f in a b; do cat app/x.py; done > o", "if cat app/x.py; then { git show; }; fi > o",
                   "while true; do for f in a; do cat app/x.py; done; done > o", "f() { cat app/x.py; } > o",
                   "(cat app/x.py; git diff) | grep y > o", "{ cat app/x.py; } | grep y > o",
                   "cat app/x.py | while read l; do echo $l; done > o",
                   "diff <(git show HEAD:app/x.py) <(cat app/x.py) > o", "case a in a) cat app/x.py;; esac > o")

    def test_busca_sem_caminho(self):
        self.nega("rg foo", "rg -n -e foo", "rg foo | head -5", "grep -rn foo", "grep -R foo", "grep --recursive -e foo",
                  "cd app && rg foo", "bash -c 'rg foo'", "cat a.md; rg foo", "rg foo 2>/dev/null")
        self.passa("git log --oneline | rg foo", "git log --oneline |\nrg foo", "git status | { rg foo; }",
                   "git log --oneline | while read l; do rg foo; done", "bash -c 'git status | rg foo'",
                   "rg foo < a.md", "rg foo <<< 'a foo'", "rg foo <<E\nfoo\nE", "git ls-files | xargs rg foo",
                   "git status | grep -r foo", "grep foo", "rg -l foo", "rg -c foo", "rg -q foo", "rg --files",
                   "rg --version", "rg -g '*.md' foo", "rg foo > o", "cd .planning && rg foo",
                   "rg foo # tune-up: tiebreak HIGH 1")

    def test_git_log_e_grep(self):
        self.nega("git log -p", "git log --patch -3", "git log -u -n 2 -- app/x.py", "git log -p --stat", "git grep foo",
                  "git grep -n foo HEAD", "git grep foo -- app", "git grep -e foo app/x.py", "git -C app grep foo",
                  "git grep foo -- ':!a.md'", "git status | git grep foo")
        self.passa("git log", "git log --stat", "git log -3 -- app/x.py", "git log -p -- a.md", "git log -p > o",
                   "git grep -l foo", "git grep -c foo", "git grep -q foo", "git grep -L foo", "git grep --name-only foo",
                   "git grep foo -- a.md '*.md'", "git grep foo HEAD -- a.md", "git grep foo > o",
                   "git -C .planning grep foo", "git grep foo # tune-up: desempate achado 1")

    def test_phase_defines_orca_as_the_plain_command(self):
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(raiz, "skills", "phase", "SKILL.md"), encoding="utf-8") as f:
            t = f.read()
        self.assertIn("`<orca>` = plain `orca` when `command -v orca` prints", t)
        self.assertIn("Bash(command -v orca)", t.splitlines()[4])
        self.passa("command -v orca")

    def test_git(self):
        self.nega("git diff", "git diff a..b", "git show HEAD", "git diff HEAD -- app/x.py", "git diff -- a.md app/x.py",
                  "git diff app/x.py", "git show HEAD:app/x.py", "git show HEAD:a.md HEAD", "git diff --stat -p",
                  "git diff -- ':!a.md'", "git diff a..b | head -40", "git -c a.b=c --no-pager diff")
        self.passa("git diff --stat", "git diff --stat=200 a..b", "git diff --name-only a..b", "git diff --name-status",
                   "git diff --numstat", "git diff --shortstat", "git diff --quiet", "git show -s HEAD",
                   "git show --no-patch --format=%H HEAD", "git show HEAD:a.md", "git show HEAD:.planning/run.json",
                   "git diff a..b -- a.md docs/n.md", "git diff HEAD a.md", "git diff a..b > .planning/p.patch",
                   "git diff --output=.planning/p.patch", "git log --oneline -5", "git status")

    def test_pasta(self):
        outro, fora = os.path.join(self.tmp, "outro repo"), os.path.join(self.tmp, "fora")
        self.repo(outro, "y.py")
        self.repo(os.path.join(outro, ".planning"), "z.json")
        os.makedirs(fora)
        o, f = sh_path(outro), sh_path(fora)
        self.nega('cat "%s/y.py"' % o, 'cd "%s" && cat y.py' % o, 'git -C "%s" diff' % o, 'cd "%s" && git diff' % o,
                  'cd %s && cat "%s/y.py"' % (f, o), "bash -c 'cd %s'; cat app/x.py" % f, "cd app && cat x.py")
        self.passa("cat %s/y.py" % f, "cd %s && cat y.py" % f, "git -C %s diff" % f,
                   'git -C "%s/.planning" diff' % o, 'cd "%s/.planning" && cat z.json' % o)

    def test_plans_dir_plugin_e_scratchpad(self):
        plugin = sh_path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.passa('cat "%s/scripts/guarda.py"' % plugin)
        self.assertIsNone(self.evento("cat app/x.py", scratchpad_dir=os.path.join(self.cwd, "app")))
        with open(os.path.join(self.cwd, ".tune-up", "config.json"), "w", encoding="utf-8") as f:
            json.dump({"plans_dir": "my plans"}, f)
        self.confiar(os.path.join(self.cwd, ".tune-up", "config.json"))
        self.passa("cat 'my plans/x.json'")
        self.nega("cat .planning/run.json")

    @unittest.skipIf(os.name == "nt", "POSIX /tmp")
    def test_tmp_livre(self):
        import tempfile
        with tempfile.TemporaryDirectory(dir="/tmp") as t:
            self.repo(t, "p.py")
            self.passa("cat %s/p.py" % t, "git -C %s diff" % t)

    def test_desempate(self):
        self.passa("cat app/x.py # tune-up: tiebreak HIGH 3 of the review", "# tune-up: desempate achado 2\ngit diff")
        self.nega("cat app/x.py # tune-up: tiebreak", "cat app/x.py # tune-up: desempate \n", "cat app/x.py # tiebreak x")

    def test_nao_enfraquece(self):
        for c in ["git add -A", "cat a.md; git stash -u", "git stash -u # tune-up: tiebreak x"]:
            s = self.evento(c)
            self.assertEqual(self.decisao(s), "bloquear", c)
            self.assertNotIn("tune-up:mapper", json.dumps(s))
        self.nega("git reset --hard; cat app/x.py")

    def test_erro_interno_passa(self):
        self.assertIsNone(self.evento("cat app/x.py", scratchpad_dir=5))
        with open(os.path.join(self.dados, "erros.log"), encoding="utf-8") as f:
            self.assertIn("leitura", f.read())


if __name__ == "__main__":
    unittest.main()
