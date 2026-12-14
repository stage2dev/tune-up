"""Tests (B1): force/delete push asks, deletes and moves outside the safe folders ask.
Run: python3 -B -m unittest tests.test_bash_apagar"""
import os
import shutil
import subprocess
import tempfile
import unittest

from base import IS_WIN, Base, symlink

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]


class TestB1Push(Base):
    def test_force_fora_da_principal_pergunta(self):
        for cmd in ["git push --force origin feat/x", "git push -f origin feat/x", "git push origin --force",
                    "git push origin +feat/x", "git push --force-with-lease origin feat/x",
                    "git push --force-with-lease=feat/x:abc origin feat/x", "git push -uf origin feat/x",
                    "git push --force-if-includes origin feat/x", "git -C %s push --force" % self.cwd,
                    "git push --mirror origin", "git push --prune origin"]:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), "perguntar")

    def test_apagar_remoto(self):
        for cmd in ["git push --delete origin feat/y", "git push -d origin feat/y", "git push origin :feat",
                    "git -C %s push origin :feat" % self.cwd]:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), "perguntar")
        for cmd in ["git push --delete origin main", "git push origin :main", "git push origin :feat main",
                    "git push --force origin main", "git -C %s push --force origin main" % self.cwd]:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), "bloquear")

    def test_push_comum_sem_decisao(self):
        self.assertIsNone(self.bash("git push origin feat/x"))
        self.assertIsNone(self.bash("git push -u origin feat/x"))

    def test_existentes_continuam(self):
        for cmd in ["git reset --hard", "git clean -f", "git branch -D x"]:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), "perguntar")
        self.assertEqual(self.bash("gh pr merge 1"), "bloquear")


class TestB1Apagar(Base):
    def apagar(self, cmd, cwd=None, scratch=None):
        entrada = {"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": cwd or self.cwd}
        if scratch:
            entrada["scratchpad_dir"] = scratch
        return self.decisao(self.rodar("bash", entrada))

    def test_fora_pergunta(self):
        for cmd in ["rm -rf build", "rm -fr build", "rm -r -f build", "rm -Rf build", "rm --recursive build",
                    "/bin/rm -rf build", "/usr/bin/rm -rf build", "find build -delete", "find -delete",
                    "find build -name x -exec rm {} +", "find build -execdir rm -f {} +",
                    "ls | xargs rm", "ls | xargs -0 rm -rf", "mv a.txt b.txt", "rm -rf /tmp/../etc/x",
                    "rm -rf /tmp", "rm -rf $X", "rm -rf /tmp/$X", "rm -rf /tmp/a*", "rm -rf /tmp/{a,b}",
                    "rm -rf ~root/x", "rm -rf `pwd`/x", "rm -rf /tmp/ok build", "sudo rm -rf build",
                    "bash -c 'rm -rf build'"]:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.apagar(cmd), "perguntar")

    def test_rm_simples_sem_decisao(self):
        self.assertIsNone(self.apagar("rm a.txt"))
        self.assertIsNone(self.apagar("find build -name x"))

    def test_scratchpad_passa(self):
        s = os.path.join(self.tmp, "scratch")
        os.makedirs(s)
        for cmd in ["rm -rf %s/x" % s, "find %s/x -delete" % s, "mv %s/a %s/b" % (s, s)]:
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.apagar(cmd, scratch=s))
        self.assertEqual(self.apagar("rm -rf %s/x" % s), "perguntar")  # no scratchpad_dir: not safe

    @unittest.skipIf(IS_WIN, "/tmp is POSIX")
    def test_tmp_passa_e_link_para_fora_pergunta(self):
        t = tempfile.mkdtemp(dir="/tmp")
        self.addCleanup(shutil.rmtree, t, True)
        self.assertIsNone(self.apagar("rm -rf %s/x" % t))
        self.assertIsNone(self.apagar("cd %s && rm -rf x" % t))
        symlink(self.cwd, os.path.join(t, "fora"), dir_=True)
        self.assertEqual(self.apagar("rm -rf %s/fora/x" % t), "perguntar")

    def test_worktree_ligado_passa_checkout_principal_pergunta(self):
        subprocess.run(GIT + ["init", "-q", self.cwd], check=True)
        subprocess.run(GIT + ["-C", self.cwd, "commit", "-q", "--allow-empty", "-m", "x"], check=True)
        wt = os.path.join(self.tmp, "wt")
        subprocess.run(GIT + ["-C", self.cwd, "worktree", "add", "-q", "-b", "b1", wt], check=True,
                       capture_output=True)
        self.assertIsNone(self.apagar("rm -rf build", cwd=wt))
        self.assertIsNone(self.apagar("mv a.txt b.txt", cwd=wt))
        self.assertEqual(self.apagar("rm -rf build", cwd=self.cwd), "perguntar")
        self.assertEqual(self.apagar("rm -rf %s" % wt, cwd=wt), "perguntar")  # the worktree itself
        self.assertEqual(self.apagar("rm -rf ../proj/build", cwd=wt), "perguntar")
        sub = os.path.join(self.cwd, "sub")
        os.makedirs(sub)
        os.makedirs(os.path.join(wt, "sub"))
        self.assertEqual(self.apagar("rm -rf x", cwd=sub), "perguntar")  # main checkout subfolder
        self.assertIsNone(self.apagar("rm -rf x", cwd=os.path.join(wt, "sub")))


@unittest.skipIf(IS_WIN, "/tmp is POSIX")
class TestB1Fix1(Base):
    """Review B1-1: untracked cd, symlink made in the same command, find -exec, push option prefixes."""
    apagar = TestB1Apagar.apagar

    def setUp(self):
        super().setUp()
        self.t = tempfile.mkdtemp(dir="/tmp")
        self.addCleanup(shutil.rmtree, self.t, True)

    def test_cd_nao_rastreado_pergunta(self):
        fora, t = self.cwd, self.t
        for cmd in ["pushd %s && rm -rf x" % fora, "cd $HOME && rm -rf x", 'cd "$HOME" && rm -rf x',
                    "cd -P %s && rm -rf x" % fora, "cd -- %s && rm -rf x" % fora, "cd - && rm -rf x",
                    "popd; rm -rf x", "cd ~ && rm -rf x"]:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.apagar(cmd, cwd=t), "perguntar")
        for cmd in ["(cd %s) && rm -rf x" % t, "cd %s; rm -rf x" % t, "cd %s || rm -rf x" % t,
                    "cd %s/nao && rm -rf x" % t, "cd %s | rm -rf x" % t]:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.apagar(cmd, cwd=fora), "perguntar")
        self.assertEqual(self.apagar("pushd %s && rm -rf %s/x" % (fora, t), cwd=fora), None)  # absolute
        self.assertIsNone(self.apagar("cd %s && cd . && rm -rf x" % t, cwd=fora))

    def test_symlink_no_mesmo_comando_pergunta(self):
        fora, t = self.cwd, self.t
        for cmd in ["ln -s %s %s/l && rm -rf %s/l/" % (fora, t, t), "ln -sfn %s %s/l && rm -rf %s/l/x" % (fora, t, t),
                    "mv %s/a %s/l && rm -rf %s/l/x" % (t, t, t), "rm -rf %s/nao/" % t]:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.apagar(cmd, cwd=t), "perguntar")
        self.assertIsNone(self.apagar("rm -rf %s/nao" % t, cwd=t))

    def test_find_exec(self):
        fora = self.cwd
        for cmd in ["find . -maxdepth 0 -exec rm -rf %s/x \\;" % fora, "find . -exec mv {} %s \\;" % fora,
                    "find . -exec sh -c 'rm -rf x' \\;", "find . -exec env sh -c x \\;", "find . -okdir bash {} +"]:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.apagar(cmd, cwd=self.t), "perguntar")
        for cmd in ["find . -exec rm -rf {} +", "find . -print", "find . -exec grep x {} \\;"]:
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.apagar(cmd, cwd=self.t))

    def test_mv_target_directory(self):
        for cmd in ["mv a --target-directory=%s" % self.cwd, "mv -t%s a" % self.cwd]:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.apagar(cmd, cwd=self.t), "perguntar")

    def test_push_prefixos_e_config(self):
        for cmd in ["git push --dele origin feat", "git push --del origin feat", "git push --force-w origin feat",
                    "git push --for origin feat", "git push --mirr origin", "git push --prun origin",
                    "git -c remote.origin.mirror=true push origin", "git -c alias.x=push x --force",
                    "git -c remote.origin.push=+refs/heads/*:refs/heads/* push origin"]:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), "perguntar")
        self.assertEqual(self.bash("git push --force-w origin main"), "bloquear")
        for cmd in ["git push --dry-run origin feat/x", "git push --repo origin feat/x"]:
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))


if __name__ == "__main__":
    unittest.main()
