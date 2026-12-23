"""Tests for `guarda.py room` (Parts side by side by free memory). Run: python3 -m unittest tests.test_vagas"""
import io
import json
import os
import sys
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
        for livre, rodando, abre in ((1, 0, 1), (4.9, 0, 1), (8, 0, 2), (9.3, 1, 1), (9.3, 2, 0), (9.3, 5, 0), (14, 0, 4), (1, 1, 0)):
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

    def test_reads_this_machine(self):
        total, livre, pressao = vagas.memoria()
        self.assertTrue(0 < livre <= total)
        self.assertIsInstance(pressao, bool)


if __name__ == "__main__":
    unittest.main()
