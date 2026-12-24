"""tune-up: `guarda.py room` - how many Parts fit side by side on this machine right now.

Reads the free memory from the system (macOS, Linux, Windows; stdlib only). Any doubt = one Part at a time.
"""
import json
import os
import subprocess
import sys

from .sessao import log_erro

GB = 1024.0 ** 3
RESERVA_GB = 1.0  # room for the open apps to grow (what they use now is already out of the free memory)
# shortcut: one number for every project (measured: a vitest suite peaks near 2.8 GB, a session 0.25 GB);
# move it to the profile when a project needs another one
PARTE_GB = 3.0
CGROUPS = (("/sys/fs/cgroup", "memory.max", "memory.current"),
           ("/sys/fs/cgroup/memory", "memory.limit_in_bytes", "memory.usage_in_bytes"))


def _mac():
    # free + file cache, like Linux MemAvailable; kern.memorystatus_level also counts the memory of open apps
    r = subprocess.run(["/usr/sbin/sysctl", "-n", "hw.memsize", "hw.pagesize", "vm.page_free_count",
                        "vm.page_pageable_external_count", "kern.memorystatus_vm_pressure_level"],
                       capture_output=True, text=True, timeout=5)
    total, pagina, livres, arquivo, pressao = (int(x) for x in r.stdout.split())
    return total, (livres + arquivo) * pagina, pressao > 1


def _numero(caminho):
    try:
        with open(caminho, encoding="ascii") as f:
            return int(f.read())
    except (OSError, ValueError):  # no such cgroup file, or "max" = no limit
        return None


def _linux():
    with open("/proc/meminfo", encoding="ascii") as f:
        m = {l.split(":")[0]: int(l.split()[1]) * 1024 for l in f if l.split()[1:2]}
    total, livre = m["MemTotal"], m["MemAvailable"]
    for pasta, teto, uso in CGROUPS:  # a container sees the memory of the host in /proc/meminfo
        limite, usado = _numero(os.path.join(pasta, teto)), _numero(os.path.join(pasta, uso))
        if limite is not None and usado is not None and limite < total:
            total, livre = limite, min(livre, max(0, limite - usado))
    return total, livre, False


def _windows():
    import ctypes

    class Mem(ctypes.Structure):
        _fields_ = [("tam", ctypes.c_ulong), ("carga", ctypes.c_ulong)] + [
            (n, ctypes.c_ulonglong) for n in ("total", "livre", "a", "b", "c", "d", "e")]
    m = Mem()
    m.tam = ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        raise OSError("GlobalMemoryStatusEx failed")
    return m.total, m.livre, False


def memoria():
    """(total bytes, available bytes, under pressure)."""
    if sys.platform == "darwin":
        return _mac()
    return _windows() if os.name == "nt" else _linux()


def calcular(livre, pressao, cpus, rodando):
    """Parts that may run in total. A running Part still counts in full: its test suite is the peak and it
    may not have started. Never below 1: the phase always goes on, in sequence."""
    if pressao:
        return max(1, rodando)
    return max(1, min(int((livre / GB - RESERVA_GB) // PARTE_GB), max(1, cpus // 2)))


def roda_vagas(argv):
    """Always prints one JSON line. `open` = how many more Parts may start now."""
    rodando = 0
    try:
        if argv:
            if len(argv) != 2 or argv[0] != "--running":
                raise ValueError("usage: room [--running N]")
            rodando = int(argv[1])
            if rodando < 0:
                raise ValueError("--running must be 0 or more")
        total, livre, pressao = memoria()
        cpus = os.cpu_count() or 1
        cabem = calcular(livre, pressao, cpus, rodando)
        saida = {"open": max(0, cabem - rodando), "fits": cabem, "free_gb": round(livre / GB, 1),
                 "ram_gb": round(total / GB, 1), "cpus": cpus, "pressure": pressao}
    except Exception as e:
        log_erro("room", "%s: %s" % (type(e).__name__, e))
        # one Part may start only when it is certain that none is running
        saida = {"open": int(argv in ([], ["--running", "0"])), "fits": 1, "error": str(e)[:200]}
    print(json.dumps(saida))
