"""T6.1 — Ficha da máquina onde se mediu: processador, CPUs, RAM, tipo de máquina e MongoDB (Issue #31).

Para o apêndice "Máquinas usadas nas medições" do relatório (pedido de AlexandreAlface, 2026-12-08: "introduzir as
máquinas, RAM e CPU, o hardware principal que faz diferença, em apêndice"). Os tempos dos scripts 22, 23, 26, 28 e 29
dependem sobretudo da RAM (cache do WiredTiger, limite do DuckDB) e do processador; este script grava os dois.

SÓ LEITURA: lê o sistema operativo e, se o servidor responder, o `hostInfo` e o `serverStatus` do MongoDB (os mesmos
campos que os scripts 23, 28 e 29 já escrevem no cabeçalho). Não lê nem altera nenhuma base.
Funciona em Linux e em Windows (o nome do processador vem de /proc/cpuinfo ou do registo do Windows).

Variáveis de ambiente: MONGO_URI (omissão mongodb://127.0.0.1:27017).
Uso: .venv/bin/python analises/34_maquinas.py [--sufixo _mppc-dev]
Saída: resultados/34_maquinas<sufixo>.txt
"""
import argparse
import datetime
import os
import platform
import sys

import psutil

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--sufixo", default="", help="acrescentado ao nome da saída, ex.: _mppc-dev")
args = ap.parse_args()
OUT = os.path.join(BASE, "resultados", f"34_maquinas{args.sufixo}.txt")
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")

# Tipos de chassis do SMBIOS (DMTF DSP0134, tabela "System Enclosure or Chassis Types") que são portáteis.
PORTATEIS = {8: "Portable", 9: "Laptop", 10: "Notebook", 14: "Sub Notebook", 30: "Tablet", 31: "Convertible",
             32: "Detachable"}

out = []


def p(s=""):
    print(s, flush=True)
    out.append(s)


def n(x):
    return f"{x:,}".replace(",", ".")


def nome_processador():
    if sys.platform.startswith("linux"):
        with open("/proc/cpuinfo", encoding="utf-8") as fh:
            for linha in fh:
                if linha.startswith("model name"):
                    return linha.split(":", 1)[1].strip()
    if sys.platform == "win32":
        import winreg
        chave = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
        return winreg.QueryValueEx(chave, "ProcessorNameString")[0].strip()
    return platform.processor() or "não medido"


def chassis():
    caminho = "/sys/class/dmi/id/chassis_type"
    if os.path.exists(caminho):
        with open(caminho, encoding="utf-8") as fh:
            tipo = int(fh.read().strip())
        return f"{tipo} ({PORTATEIS.get(tipo, 'não portátil')}) -> {'portátil' if tipo in PORTATEIS else 'não portátil'}"
    if sys.platform == "win32":
        bateria = psutil.sensors_battery()
        return "com bateria -> portátil" if bateria is not None else "sem bateria (não se conclui o tipo)"
    return "não medido"


ram = psutil.virtual_memory().total
p(f"T6.1 — ficha da máquina · {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}")
p()
p("Máquina (sistema operativo)")
p(f"  Processador:           {nome_processador()}")
p(f"  Núcleos físicos:       {psutil.cpu_count(logical=False)}")
p(f"  CPUs lógicos (threads): {psutil.cpu_count(logical=True)}")
p(f"  RAM total:             {n(ram)} bytes = {n(round(ram / 2**20))} MiB = {f'{ram / 2**30:.2f}'.replace('.', ',')} GiB")
p(f"  Tipo (chassis SMBIOS): {chassis()}")
p(f"  Sistema operativo:     {platform.system()} {platform.release()} ({platform.platform()})")
p(f"  Python:                {platform.python_version()}")

p()
p("Servidor MongoDB (hostInfo e serverStatus)")
try:
    from pymongo import MongoClient
    cli = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    hi = cli.admin.command("hostInfo")
    ss = cli.admin.command("serverStatus")
    cache = ss["wiredTiger"]["cache"]["maximum bytes configured"] / 2**20
    p(f"  Versão:                {cli.server_info()['version']}")
    p(f"  SO do servidor:        {hi['os'].get('name', '?')} {hi['os'].get('version', '')}".rstrip())
    p(f"  RAM vista pelo servidor: {n(hi['system']['memSizeMB'])} MiB")
    p(f"  CPUs vistos pelo servidor: {hi['system']['numCores']}")
    p(f"  Cache do WiredTiger:   {n(round(cache))} MiB")
except Exception as erro:  # o servidor pode estar desligado: a ficha da máquina continua válida
    p(f"  não medido: servidor sem resposta ({type(erro).__name__})")

with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("\n".join(out) + "\n")
print(f"\nGravado: {os.path.relpath(OUT, BASE)}")
