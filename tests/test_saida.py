"""Testes do corte da saída longa (scripts/tuneup/saida.py). Rode: python3 -m unittest discover -s tests -p test_saida.py"""
import json
import os
import sys
import time
import unittest

from base import IS_WIN, SCRIPT, Base

sys.path.insert(0, os.path.dirname(SCRIPT))
from tuneup import saida  # noqa: E402

ID = "toolu_01AbC"


def texto(n, meio=""):
    """`n` characters: a start mark, `meio` in the middle and a known last line."""
    linha = "linha comum de log sem nada demais\n"
    metade = n // 2
    s = ("INICIO\n" + linha * n)[:metade].rstrip("\n")
    s += "." * (metade - len(s) - 1) + "\n" + meio
    fim = "\nULTIMA LINHA"
    return s + (linha * n)[:n - len(s) - len(fim)] + fim


class SaidaBase(Base):
    USER_JSON = dict(Base.USER_JSON, trim_output=True)

    def setUp(self):
        super().setUp()
        self.transcript = os.path.join(self.tmp, "conversa.jsonl")
        with open(self.transcript, "w", encoding="utf-8"):
            pass
        self.arquivo = os.path.join(self.tmp, "conversa", "tool-results", ID + ".txt")
        self.reserva = os.path.join(self.dados, "saidas", ID + ".txt")

    def entrada(self, stdout, cmd="make", resp=None, **campos):
        r = {"stdout": stdout, "stderr": "aviso", "interrupted": False, "isImage": False, "noOutputExpected": False}
        r.update(resp or {})
        d = {"tool_name": "Bash", "tool_input": {"command": cmd}, "tool_response": r,
             "tool_use_id": ID, "transcript_path": self.transcript}
        d.update(campos)
        return d

    def pos(self, stdout, *a, **k):
        return self.rodar("pos_bash", self.entrada(stdout, *a, **k))

    def novo(self, s):
        return s["hookSpecificOutput"]["updatedToolOutput"]["stdout"]

    def ler(self, p):
        with open(p, encoding="utf-8", newline="") as f:
            return f.read()

    def inteiro(self, s):
        """The hook changed nothing and saved nothing."""
        self.assertIsNone(s)
        self.assertFalse(os.path.exists(self.arquivo) or os.path.exists(self.reserva))


class TestCorte(SaidaBase):
    def test_corta_e_guarda(self):
        t = texto(20000, "E1 ERROR no meio\nW1 warning no meio\n")
        s = self.pos(t)
        h = s["hookSpecificOutput"]
        self.assertEqual(h["hookEventName"], "PostToolUse")
        self.assertEqual(h["updatedToolOutput"],
                         dict(self.entrada(t)["tool_response"], stdout=self.novo(s)))
        n = self.novo(s)
        self.assertLessEqual(len(n), 9000)
        self.assertTrue(n.startswith(t[:4000] + "\n[...]\nE1 ERROR no meio\nW1 warning no meio\n[...]\n" + t[-4000:]))
        faltam = 20000 - 8000 - len("E1 ERROR no meio" + "W1 warning no meio")
        self.assertEqual(n.split("\n")[-2:], ["ULTIMA LINHA", "tune-up: faltam %d caracteres (0 linhas de erro fora); "
                                              "inteiro em %s, abra com Read" % (faltam, self.arquivo)])
        self.assertEqual(self.ler(self.arquivo), t)
        if not IS_WIN:
            self.assertEqual(os.stat(self.arquivo).st_mode & 0o777, 0o600)

    def test_limites(self):
        for n, corta in ((10000, False), (10001, True), (30000, True), (30001, False)):
            t = texto(n)
            self.assertEqual(len(t), n)
            self.assertEqual(self.pos(t) is not None, corta, n)

    def test_teto_com_muitos_erros(self):
        for linha, fora in (("erro %03d\n", None), ("erro %03d " + "x" * 500 + "\n", 18)):
            meio = "".join(linha % i for i in range(20 if fora else 300))
            n = self.novo(self.pos(texto(30000, meio)))
            self.assertLessEqual(len(n), 9000)
            miolo = n[4000:-4000].split("[...]\n")[1].splitlines()
            self.assertLessEqual(len(miolo), 20)
            self.assertLessEqual(max(map(len, miolo)), 200)
            self.assertIn("(%d linhas de erro fora)" % (fora or 280), n)

    def test_escolha_das_linhas(self):
        fica, fora = saida.linhas_do_meio("warning a\n" + "x" * 5000 + " Traceback " + "y" * 5000 + "\nok\nfalha b\n3 falharam")
        self.assertIn("Traceback", fica[0])
        self.assertEqual(len(fica[0]), 200)
        self.assertEqual((fica[1:], fora), (["falha b", "3 falharam", "warning a"], 0))
        fica, fora = saida.linhas_do_meio("warning a\n" + "erro\n" * 21)
        self.assertEqual((fica, fora), (["erro"] * 20, 1))

    def test_erro_que_cruza_o_corte(self):
        linha = "ERROR: boom"
        for onde in (range(3985, 4004), range(15985, 16004)):  # both cuts of a 20,000 text
            for i in onde:
                t = "a" * (i - 1) + "\n" + linha + "\n" + "b" * (20000 - i - len(linha) - 1)
                n = self.novo(self.pos(t))
                self.assertLessEqual(len(n), 9000)
                self.assertEqual(n.count(linha), 1, i)  # visible at an end or brought back, never both
                self.assertIn("(0 linhas de erro fora)", n)
        meio = "".join("erro %03d\n" % i for i in range(30))  # a full middle: the line at the tail cut is counted
        t = "a" * 5000 + "\n" + meio
        t += "b" * (15994 - len(t)) + "\n" + linha + "\n"
        self.assertIn("(11 linhas de erro fora)", self.novo(self.pos(t + "c" * (20000 - len(t)))))

    def test_linha_unica_mostra_o_erro_escondido(self):
        t = "erro visivel" + "a" * 9988 + "Traceback" + "b" * 9991
        self.assertIn("Traceback", self.novo(self.pos(t)))

    def test_multibyte_e_crlf(self):
        t = texto(20000).replace("comum de", "ação 🙂é").replace("nada\n", "nada\r\n")
        n = self.novo(self.pos(t))
        self.assertLessEqual(len(n), 9000)
        self.assertIn(t[-4000:], n)
        self.assertEqual(self.ler(self.arquivo), t)

    def test_ingles(self):
        self.user_json({"language": "en", "trim_output": True})
        self.assertIn("characters missing (0 error lines left out); full text in", self.novo(self.pos(texto(20000))))

    def test_reserva_sem_transcript(self):
        n = self.novo(self.pos(texto(20000), transcript_path=os.path.join(self.tmp, "nao-existe.jsonl")))
        self.assertIn(self.reserva, n)
        self.assertEqual(self.ler(self.reserva), texto(20000))

    def test_reserva_quando_a_primeira_pasta_falha(self):
        with open(os.path.join(self.tmp, "conversa"), "w", encoding="utf-8"):
            pass  # a file where the folder should be
        self.assertIn(self.reserva, self.novo(self.pos(texto(20000))))

    def test_junto_com_pr_e_conversa_cheia(self):
        with open(self.transcript, "w", encoding="utf-8") as f:
            f.write(json.dumps({"type": "assistant", "message": {
                "model": "claude-opus-5-6", "usage": {"input_tokens": 201000}}}) + "\n")
        s = self.pos(texto(20000, "https://github.com/a/b/pull/12\n"), "gh pr create --title x")
        self.assertIn("200 mil", s["systemMessage"])
        ctx = s["hookSpecificOutput"]["additionalContext"]
        self.assertIn("PR aberta", ctx)
        self.assertIn("/tune-up:handoff", ctx)
        self.assertIn("faltam", self.novo(s))


class TestInteiro(SaidaBase):
    def test_desligado_por_padrao(self):
        for v in ({}, {"trim_output": False}, {"trim_output": "true"}, {"trim_output": 1}):
            self.user_json(dict(Base.USER_JSON, **v))
            self.inteiro(self.pos(texto(20000)))

    def test_json(self):
        self.inteiro(self.pos(json.dumps(["erro"] * 2500, indent=1)))

    def test_comandos(self):
        for cmd in ("sh scripts/py scripts/guarda.py info", "make  # tune-up: inteiro",
                    "cat '%s'" % self.arquivo, "cat '%s'" % self.reserva):
            self.inteiro(self.pos(texto(20000), cmd))

    def test_resposta(self):
        for r in ({"hiddenRunFailure": "tests"}, {"isImage": True}, {"interrupted": True},
                  {"persistedOutputPath": "/x/y.txt"}, {"exit_code": 1}):
            self.inteiro(self.pos(texto(20000), resp=r))
        self.assertIsNotNone(self.pos(texto(20000), resp={"persistedOutputPath": ""}))

    def test_quem_chama(self):
        for c in ({"agent_id": "a1"}, {"tool_name": "PowerShell"}, {"tool_response": texto(20000)}):
            self.inteiro(self.pos(texto(20000), **c))

    def test_id_invalido(self):
        for i in ("../../fora", "a/b", "", None, "toolu_1\n", "x" * 129):
            self.inteiro(self.pos(texto(20000), tool_use_id=i))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "fora.txt")))

    def test_falha_ao_gravar(self):
        with open(os.path.join(self.tmp, "conversa"), "w", encoding="utf-8"):
            pass
        os.makedirs(self.dados)
        with open(os.path.join(self.dados, "saidas"), "w", encoding="utf-8"):
            pass
        self.assertIsNone(self.pos(texto(20000)))
        with open(os.path.join(self.dados, "erros.log"), encoding="utf-8") as f:
            self.assertEqual(f.read().count("could not save the full output"), 2)

    def test_texto_que_nao_grava_inteiro(self):
        self.assertIsNone(self.pos(texto(20000, "\udc80\n")))  # lone surrogate: UTF-8 cannot hold it

    def test_erro_interno_mantem_a_mensagem(self):
        antes = {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "x"}}
        velho, saida.cortavel = saida.cortavel, lambda d: 1 / 0
        env = dict(os.environ)
        os.environ["CLAUDE_PLUGIN_DATA"] = self.dados
        try:
            self.assertEqual(saida.com_corte({}, dict(antes)), antes)
        finally:
            saida.cortavel = velho
            os.environ.clear()
            os.environ.update(env)

    def test_limpa_depois_de_3_dias(self):
        self.pos(texto(20000), transcript_path=None)
        novo = self.reserva + ".novo"
        with open(novo, "w", encoding="utf-8"):
            pass
        velho = time.time() - 4 * 86400
        os.utime(self.reserva, (velho, velho))
        self.rodar("inicio", {"source": "startup"})
        self.assertEqual(os.listdir(os.path.dirname(novo)), [os.path.basename(novo)])


if __name__ == "__main__":
    unittest.main()
