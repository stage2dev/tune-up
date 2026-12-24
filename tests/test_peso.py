"""Tests for `guarda.py weight` (what weighs in the project). Run: python3 -m unittest tests.test_peso"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unittest

from base import SCRIPT, mkdtemp

SEGREDO = "senha-do-cofre-7731"


def anexo(tipo, **campos):
    return {"type": "attachment", "attachment": dict(campos, type=tipo)}


def assistente(nome, entrada):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": SEGREDO},
                                                         {"type": "tool_use", "name": nome, "input": entrada}]}}


CARGA = [
    anexo("skill_listing", isInitial=True, names=["solta", "kit:faz", "parada"],
          content="- solta: faz algo\n- kit:faz: outra\nsegunda linha\n- parada: nunca roda"),
    anexo("agent_listing_delta", isInitial=True, addedTypes=["revisor", "nativo"], builtInTypes=["nativo"],
          addedLines=["- revisor: olha", "- nativo: olha"]),
    anexo("deferred_tools_delta", addedNames=["mcp__claude_ai_Parado__a", "mcp__usado__b", "Read"],
          addedLines=["mcp__claude_ai_Parado__a", "mcp__usado__b", "Read"]),
    anexo("mcp_instructions_delta", addedNames=["claude.ai Parado"], addedBlocks=["x" * 4600]),
    anexo("instructions", files=[{"path": "/h/CLAUDE.md", "content": SEGREDO * 10}]),
]


class Peso(unittest.TestCase):
    def setUp(self):
        self.tmp = mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.proj = os.path.join(self.tmp, "meu projeto")
        self.claude = os.path.join(self.tmp, "claude")
        self.pasta = os.path.join(self.claude, "projects", re.sub(r"[^A-Za-z0-9]", "-", self.proj))
        os.makedirs(self.proj)

    def grava(self, nome, registros, cru="", idade=0):
        os.makedirs(self.pasta, exist_ok=True)
        caminho = os.path.join(self.pasta, nome)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(r, separators=(",", ":")) + "\n" for r in registros) + cru)
        os.utime(caminho, (time.time() - idade * 86400,) * 2)

    def roda(self, *argv, script=SCRIPT):
        env = dict(os.environ, CLAUDE_CONFIG_DIR=self.claude, CLAUDE_PLUGIN_DATA=os.path.join(self.tmp, "dados"),
                   HOME=self.tmp, USERPROFILE=self.tmp)
        r = subprocess.run([sys.executable, "-B", script, "weight"] + list(argv), cwd=self.proj, env=env,
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertNotIn(SEGREDO, r.stdout + r.stderr)
        return json.loads(r.stdout)

    def arvore(self):
        return sorted((raiz, n, os.path.getmtime(os.path.join(raiz, n)))
                      for raiz, _, nomes in os.walk(self.tmp) for n in nomes)

    def test_unused_used_memory_and_nothing_written(self):
        usa = [{"type": "user", "message": {"content": SEGREDO + " <command-name>/parada</command-name>"}},
               assistente("mcp__usado__b", {"q": SEGREDO}),
               assistente("Agent", {"subagent_type": "revisor", "prompt": SEGREDO}),
               {"type": "user", "message": {"content": "<command-message>kit:faz</command-message>\n"
                                                       "<command-name>/kit:faz</command-name>\n" + SEGREDO}},
               assistente("Skill", {"skill": "solta", "args": SEGREDO})]
        self.grava("a.jsonl", CARGA + usa, cru='{"tool_use": quebrado}\n{"cortada')
        antes = self.arvore()
        r = self.roda()
        self.assertEqual(self.arvore(), antes)
        o = {(i["origin"], i["name"]): i for i in r["origins"]}
        parado = o["connector", "claude_ai_Parado"]
        self.assertIn("0 uso", parado.get("suggestion", "").replace("0 uses", "0 uso"))
        self.assertIn(" 30 ", parado["suggestion"])
        self.assertEqual(r["origins"][0], parado)  # heaviest unused first
        self.assertEqual([o[k]["uses"] for k in (("connector", "usado"), ("agent", "revisor"), ("plugin", "kit"),
                                                 ("skill", "solta"), ("skill", "parada"))], [1, 1, 1, 1, 0])
        self.assertNotIn(("agent", "nativo"), o)
        self.assertEqual(o["memory", "CLAUDE.md"]["chars"], len(SEGREDO) * 10)
        self.assertNotIn("uses", o["memory", "CLAUDE.md"])
        self.assertEqual(r["skipped"], {"files": 0, "lines": 2})
        self.assertIn("/context", r["notes"][0])

    def test_size_from_newest_session_and_old_files_ignored(self):
        self.grava("velha.jsonl", CARGA + [assistente("Skill", {"skill": "parada"})], idade=40)
        self.grava("antes.jsonl", CARGA, idade=2)
        tardio = anexo("skill_listing", isInitial=False, names=["solta"], content="- solta: delta")
        self.grava("nova.jsonl", [tardio] + CARGA[:1] + [assistente("Read", {}), anexo(
            "skill_listing", isInitial=True, names=["depois"], content="- depois: tarde")])
        r = self.roda("--days", "30")
        o = {i["name"]: i for i in r["origins"]}
        self.assertEqual(r["sessions"], 2)
        self.assertEqual(o["parada"]["uses"], 0)
        self.assertEqual(o["parada"]["chars"], len("- parada: nunca roda") + 1)
        self.assertNotIn("depois", o)

    def test_short_list_counts_the_rest(self):
        nomes = ["s%02d" % i for i in range(40)]
        linhas = ["- %s: %s" % (n, "x" * (400 - 10 * i)) for i, n in enumerate(nomes)]  # heaviest first
        lista = anexo("skill_listing", isInitial=True, names=nomes, content="\n".join(linhas))
        self.grava("a.jsonl", [lista] + [assistente("Skill", {"skill": n}) for n in nomes[:10]])
        r = self.roda()
        self.assertEqual([i["name"] for i in r["origins"]], nomes[10:30] + nomes[:5])
        pesos = [round((len(linha) + 1) / 2.3) for linha in linhas]
        self.assertEqual(r["omitted"], {"count": 15, "tokens": sum(pesos[5:10] + pesos[30:])})
        self.assertEqual(r["total_tokens"], sum(pesos))

    def test_no_transcripts_bad_days_and_broken_package(self):
        r = self.roda()
        self.assertEqual((r["sessions"], r["origins"]), (0, []))
        self.assertIn("message", r)
        for argv in (("--days",), ("--days", "x"), ("--days", "0"), ("--dias", "3")):
            self.assertIn("error", self.roda(*argv), argv)
        copia = shutil.copy(SCRIPT, self.tmp)  # no tuneup/ beside it
        self.assertEqual(self.roda(script=copia), {"error": "import failed"})

    def test_status_command_passes_without_asking(self):
        sys.path.insert(0, os.path.dirname(SCRIPT))
        from tuneup.bash_guarda import chamada_revisao
        cmd = 'sh "%s/py" scripts/guarda.py weight' % os.path.dirname(SCRIPT).replace("\\", "/")
        self.assertTrue(chamada_revisao(cmd, self.proj))
        self.assertTrue(chamada_revisao(cmd + " --days 7", self.proj))
        self.assertFalse(chamada_revisao(cmd + " --out x", self.proj))
        self.assertFalse(chamada_revisao(cmd + " > x", self.proj))


if __name__ == "__main__":
    unittest.main()
