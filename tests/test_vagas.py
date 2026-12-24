"""Tests for `guarda.py room` (Parts side by side by free memory). Run: python3 -m unittest tests.test_vagas"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from tuneup import vagas  # noqa: E402

GB = 1024 ** 3


class Vagas(unittest.TestCase):
    def pedir(self, livre, *argv, pressao=False, cpus=10):
        falso = livre if isinstance(livre, dict) else {"return_value": (16 * GB, int(livre * GB), pressao)}
        with mock.patch.object(vagas, "memoria", **falso), mock.patch.object(vagas.os, "cpu_count", return_value=cpus), \
                mock.patch.object(vagas, "log_erro"), redirect_stdout(io.StringIO()) as s:
            vagas.roda_vagas(list(argv))
        return json.loads(s.getvalue())

    def test_free_memory_decides(self):
        for livre, rodando, abre in ((0.5, 0, 1), (6.9, 0, 1), (7, 0, 2), (9.3, 1, 1), (9.3, 2, 0), (9.3, 5, 0), (13, 0, 4), (1, 1, 0)):
            self.assertEqual(self.pedir(livre, "--running", str(rodando))["open"], abre, (livre, rodando))

    def test_cores_pressure_and_no_argument(self):
        self.assertEqual(self.pedir(60, cpus=4)["open"], 2)
        self.assertEqual(self.pedir(60, cpus=1)["open"], 1)
        self.assertEqual(self.pedir(60, "--running", "0", pressao=True)["open"], 1)
        self.assertEqual(self.pedir(60, "--running", "2", pressao=True)["open"], 0)

    def test_error_means_one_at_a_time(self):
        quebra = {"side_effect": OSError("x")}
        self.assertEqual(self.pedir(quebra)["open"], 1)
        self.assertEqual(self.pedir(quebra, "--running", "1")["open"], 0)
        for argv in (("--running",), ("--running", "x"), ("--running", "-1"), ("--max", "3")):
            r = self.pedir(60, *argv)
            self.assertIn("error", r, argv)
            self.assertEqual(r["open"], 0, argv)

    def test_mac_counts_free_and_file_cache_only(self):
        saida = "%d\n16384\n8414\n197033\n1\n" % (16 * GB)
        with mock.patch.object(vagas.subprocess, "run", return_value=mock.Mock(stdout=saida)):
            self.assertEqual(vagas._mac(), (16 * GB, (8414 + 197033) * 16384, False))

    def test_container_limit_beats_the_host(self):
        with tempfile.TemporaryDirectory() as p:
            for nome, valor in (("memory.max", 4 * GB), ("memory.current", GB)):
                with open(os.path.join(p, nome), "w") as f:
                    f.write("%d\n" % valor)
            host = "MemTotal: %d kB\nMemAvailable: %d kB\n" % (64 * GB // 1024, 50 * GB // 1024)
            abrir = open
            falso = lambda c, *a, **k: io.StringIO(host) if c == "/proc/meminfo" else abrir(c, *a, **k)
            with mock.patch.object(vagas, "CGROUPS", ((p, "memory.max", "memory.current"),)), mock.patch("builtins.open", falso):
                self.assertEqual(vagas._linux(), (4 * GB, 3 * GB, False))
                with abrir(os.path.join(p, "memory.max"), "w") as f:
                    f.write("max\n")
                self.assertEqual(vagas._linux(), (64 * GB, 50 * GB, False))

    def test_broken_package_still_answers(self):
        with tempfile.TemporaryDirectory() as p:
            shutil.copy(os.path.join(os.path.dirname(vagas.__file__), "..", "guarda.py"), p)  # no tuneup/ beside it
            for argv, abre in (([], 1), (["--running", "0"], 1), (["--running", "1"], 0)):
                r = subprocess.run([sys.executable, "-B", os.path.join(p, "guarda.py"), "room"] + argv, capture_output=True,
                                   text=True, env=dict(os.environ, CLAUDE_PLUGIN_DATA=p))
                self.assertEqual(json.loads(r.stdout)["open"], abre, argv)

    def test_reads_this_machine(self):
        total, livre, pressao = vagas.memoria()
        self.assertTrue(0 < livre <= total)
        self.assertIsInstance(pressao, bool)


if __name__ == "__main__":
    unittest.main()
