"""Testes do aviso de conversa cheia (scripts/tuneup/medidor.py). Rode: python3 -m unittest discover -s tests -p test_medidor.py"""
import json
import os
import subprocess
import sys
import time
import unittest

from base import SCRIPT, PromptBase
from textos_orca import CORREIO, REPLY, SPEC

sys.path.insert(0, os.path.dirname(SCRIPT))
from tuneup import medidor  # noqa: E402

BOUNDARY = {"type": "system", "subtype": "compact_boundary"}
PR = {"tool_name": "Bash", "tool_input": {"command": "gh pr create --title x"},
      "tool_response": {"stdout": "https://github.com/a/b/pull/12"}}


def fala(total, **campos):
    """Assistant record whose three counters add up to `total`."""
    r = {"type": "assistant", "isSidechain": False, "message": {"model": "claude-opus-5-6", "usage": {
        "input_tokens": min(total, 2), "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": max(total - 2, 0), "output_tokens": 99999}}}
    r.update(campos)
    return r


class MedidorBase(PromptBase):
    def gravar(self, *registros, prefixo=b""):
        p = os.path.join(self.tmp, "t.jsonl")
        with open(p, "wb") as f:
            f.write(prefixo)
            for r in registros:
                f.write((r if isinstance(r, str) else json.dumps(r)).encode("utf-8") + b"\n")
        return p

    def chamar(self, *registros, evento="prompt", **campos):
        d = {"prompt": "oi", "transcript_path": self.gravar(*registros)}
        d.update(campos)
        return self.rodar(evento, d)

    def marcas(self):
        try:
            return sorted(n for n in os.listdir(os.path.join(self.dados, "sessoes")) if ".ctx" in n)
        except OSError:
            return []

    def erros(self):
        try:
            with open(os.path.join(self.dados, "erros.log"), encoding="utf-8") as f:
                return f.read()
        except OSError:
            return ""


class TestAviso(MedidorBase):
    def test_faixas(self):
        self.assertIsNone(self.chamar(fala(149000)))
        s = self.chamar(fala(151000))
        self.assertEqual(list(s), ["systemMessage"])
        self.assertIn("150 mil", s["systemMessage"])
        self.assertIsNone(self.chamar(fala(151000)))
        self.assertIsNone(self.chamar(fala(199999), evento="pos_bash"))
        s = self.chamar(fala(201000))
        self.assertIn("200 mil", s["systemMessage"])
        self.assertEqual(s["hookSpecificOutput"]["hookEventName"], "UserPromptSubmit")
        self.assertIn("/tune-up:handoff", self.ctx(s))
        self.assertIsNone(self.chamar(fala(201000)))
        self.assertEqual(self.marcas(), ["s1.ctx150000", "s1.ctx200000"])

    def test_salto_avisa_so_a_maior(self):
        self.assertIsNone(self.chamar(fala(140000)))
        self.assertIn("250 mil", self.chamar(fala(260000))["systemMessage"])
        for n in (260000, 210000, 155000):
            with self.subTest(n=n):
                self.assertIsNone(self.chamar(fala(n)))

    def test_ingles(self):
        self.user_json({"language": "en", "owner": "Ann"})
        s = self.chamar(fala(201000))
        self.assertIn("200 thousand", s["systemMessage"])
        self.assertIn("Ann", self.ctx(s))

    def test_subagente_e_parte_calados(self):
        self.assertIsNone(self.chamar(fala(300000), agent_id="a1"))
        self.assertIsNone(self.chamar(fala(300000), evento="pos_bash", agent_id="a1"))
        self.sessao(parte_worker=True)
        self.assertIsNone(self.chamar(fala(300000)))
        self.assertIsNone(self.chamar(fala(300000), evento="pos_bash"))
        self.assertEqual(self.marcas(), [])

    def test_compactar_e_limpar_voltam_a_avisar(self):
        outra = os.path.join(self.dados, "sessoes", "s10.ctx150000")
        for fonte in ("compact", "clear"):
            with self.subTest(fonte=fonte):
                self.assertTrue(self.chamar(fala(201000)))
                open(outra, "w").close()
                self.rodar("inicio", {"source": fonte})
                self.assertEqual(self.marcas(), ["s10.ctx150000"])
                self.assertIsNone(self.chamar(fala(201000), BOUNDARY, fala(0)))
                self.assertTrue(self.chamar(fala(201000), BOUNDARY, fala(0), fala(151000)))
                self.rodar("inicio", {"source": "resume"})
                self.assertIn("s1.ctx150000", self.marcas())
                self.rodar("inicio", {"source": fonte})

    def test_sid_com_barra_fica_na_pasta(self):
        self.assertTrue(self.chamar(fala(151000), session_id="../x/y"))
        self.assertEqual(self.marcas(), [".._x_y.ctx150000"])

    def test_junta_com_a_resposta_do_pos_bash(self):
        t = self.gravar(fala(201000))
        antes = self.ctx(self.rodar("pos_bash", PR))
        s = self.rodar("pos_bash", dict(PR, transcript_path=t))
        self.assertTrue(self.ctx(s).startswith(antes + "\n"))
        self.assertIn("/tune-up:handoff", self.ctx(s))
        self.assertEqual(s["hookSpecificOutput"]["hookEventName"], "PostToolUse")
        self.assertIn("200 mil", s["systemMessage"])

    def test_junta_com_a_resposta_do_prompt(self):
        texto = "pode aplicar a migration em prod"
        antes = self.ctx(self.prompt(texto))
        s = self.chamar(fala(151000), prompt=texto)
        self.assertEqual(self.ctx(s), antes)
        self.assertIn("150 mil", s["systemMessage"])
        self.assertEqual(self.ler_sessao()["auth_prompt_id"], "p1")

    def test_mantem_system_message_existente(self):
        de_antes = medidor.aviso
        medidor.aviso = lambda d: ("novo", "novo ctx")
        self.addCleanup(setattr, medidor, "aviso", de_antes)
        s = medidor.com_aviso("PostToolUse", {}, {"systemMessage": "velho", "hookSpecificOutput": {
            "hookEventName": "PostToolUse", "additionalContext": "velho ctx", "x": 1}})
        self.assertEqual(s, {"systemMessage": "velho\nnovo", "hookSpecificOutput": {
            "hookEventName": "PostToolUse", "additionalContext": "velho ctx\nnovo ctx", "x": 1}})

    def test_erro_nao_muda_a_resposta(self):
        ruim = fala(1)
        ruim["message"]["usage"]["input_tokens"] = {"a": 1}
        s = self.rodar("pos_bash", PR)
        self.assertEqual(self.chamar(ruim, evento="pos_bash", **PR), s)
        self.assertIn("medidor", self.erros())
        for caminho in (None, 7, self.tmp, os.path.join(self.tmp, "nada")):
            with self.subTest(caminho=caminho):
                self.assertEqual(self.rodar("pos_bash", dict(PR, transcript_path=caminho)), s)

    def test_sem_poder_gravar_nao_avisa(self):
        with open(os.path.join(self.tmp, "arquivo"), "w"):
            pass
        env = {"CLAUDE_PLUGIN_DATA": os.path.join(self.tmp, "arquivo")}
        self.assertIsNone(self.rodar("prompt", {"prompt": "oi", "transcript_path": self.gravar(fala(151000))}, env))

    def test_corrida_um_aviso(self):
        entrada = json.dumps({"session_id": "s1", "cwd": self.cwd, "tool_input": {"command": "ls"},
                              "transcript_path": self.gravar(fala(151000))})
        ps = [subprocess.Popen([sys.executable, SCRIPT, "pos_bash"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               text=True, encoding="utf-8", env=self.env) for _ in range(6)]
        for p in ps:  # all blocked on stdin: release them together
            p.stdin.write(entrada)
        for p in ps:
            p.stdin.close()
        saidas = [p.stdout.read() for p in ps]
        for p in ps:
            p.stdout.close()
            self.assertEqual(p.wait(20), 0)
        self.assertEqual(sum("systemMessage" in s for s in saidas), 1)
        self.assertEqual(self.erros(), "")

    def test_corrida_na_criacao_da_marca(self):
        """Both hooks saw no marker; only O_EXCL decides."""
        os.environ["CLAUDE_PLUGIN_DATA"] = self.dados
        self.addCleanup(os.environ.pop, "CLAUDE_PLUGIN_DATA", None)
        de_antes = medidor.marcas_da_sessao
        medidor.marcas_da_sessao = lambda sid: {}
        self.addCleanup(setattr, medidor, "marcas_da_sessao", de_antes)
        d = {"session_id": "s1", "transcript_path": self.gravar(fala(151000))}
        self.assertTrue(medidor.aviso(d))
        self.assertIsNone(medidor.aviso(d))
        self.assertEqual(self.erros(), "")


class TestTokens(MedidorBase):
    def tokens(self, *registros, **k):
        return medidor.tokens_da_sessao(self.gravar(*registros, **k))

    def test_soma_os_tres_campos(self):
        r = fala(0)
        r["message"]["usage"] = {"input_tokens": 1, "cache_creation_input_tokens": 20,
                                 "cache_read_input_tokens": 300, "output_tokens": 4000}
        self.assertEqual(self.tokens(fala(9), r, {"type": "user"}), 321)
        del r["message"]["usage"]["cache_creation_input_tokens"]
        self.assertEqual(self.tokens(r), 301)

    def test_pula_zero_synthetic_e_sidechain(self):
        sint = fala(500)
        sint["message"]["model"] = "<synthetic>"
        self.assertEqual(self.tokens(fala(70), fala(0), sint, fala(900, isSidechain=True)), 70)

    def test_compact_boundary(self):
        self.assertIsNone(self.tokens(fala(70), BOUNDARY, fala(0)))
        self.assertEqual(self.tokens(fala(70), BOUNDARY, fala(8)), 8)
        citado = {"type": "user", "message": {"content": json.dumps(BOUNDARY) + ' "compact_boundary"'}}
        self.assertEqual(self.tokens(fala(70), citado), 70)

    def test_corrompido(self):
        self.assertEqual(self.tokens(fala(70), '{"type":"assistant","mess', '["assistant"]'), 70)
        self.assertIsNone(self.tokens('{"type":"assistant"', "\x00\x01"))
        self.assertIsNone(self.tokens())

    def test_20_mb(self):
        linha = json.dumps({"type": "user", "message": {"content": "x" * 4000}}).encode() + b"\n"
        cheio = linha * (20 * 1024 * 1024 // len(linha) + 1)
        p = self.gravar(fala(149000), prefixo=cheio)
        self.assertGreater(os.path.getsize(p), 20 * 1024 * 1024)
        self.assertEqual(medidor.tokens_da_sessao(p), 149000)
        t = {None: [], p: []}
        for _ in range(5):
            for caminho in t:
                ini = time.perf_counter()
                self.rodar("pos_bash", {"tool_input": {"command": "ls"}, "transcript_path": caminho})
                t[caminho].append(time.perf_counter() - ini)
        extra = min(t[p]) - min(t[None])
        if os.environ.get("MEDIDOR_TEMPO"):
            print("20 MB: %.1f ms extra" % (extra * 1000))
        self.assertLessEqual(extra, 0.1)


class TestMarcaDeParte(PromptBase):
    def marcada(self, texto):
        self.sessao()
        self.prompt(texto)
        return self.ler_sessao().get("parte_worker") is True

    def test_nome_da_fase(self):
        for fase in ("201 B", "tune-up-startup B", "12.1 A"):
            marca = "tune-up-part-worker: " + fase
            with self.subTest(fase=fase):
                self.assertTrue(self.marcada(SPEC % marca))
                for t in [marca, SPEC % ("see " + marca), REPLY % (SPEC % marca)] + [c % marca for c in CORREIO.values()]:
                    self.assertFalse(self.marcada(t), t)


if __name__ == "__main__":
    unittest.main()
