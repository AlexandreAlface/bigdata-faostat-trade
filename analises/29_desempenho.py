"""T5.3 — Desempenho: a mesma consulta com e sem índice (`explain("executionStats")`) (Issue #37; nota
`modelacao/T5.3_propostas/AlexandreAlface.md`).

SÓ LEITURA: a base MONGO_DB (omissão faostat_trade) não é alterada e não se cria nenhuma base temporária.
O exemplo principal (P1a, cereais, com/sem {flow, item_code}) e os contra-exemplos já estão medidos no script 26
(`resultados/26_indices_faostat_trade.txt`, T3.11) e não se repetem. Aqui mede-se só o que a T3.13 deixou sem par
(comentário da T3.13 na Issue #37; D12, revisão T3.13, ponto 4), com as consultas exatamente como o script 28 as corre:
  C1  distinct("reporter_code", {flow: "Import", years: {$elemMatch: {year: 2019, <em vigor>}}})
      plano escolhido (flow_item, só pelo prefixo `flow`) vs COLLSCAN forçado (hint {$natural: 1})
  C4  distinct("reporter_code", {flow: "Export", item_code: 261, years: {$elemMatch: {year: 2018–2023, <em vigor>}}})
      plano escolhido (flow_item) vs COLLSCAN forçado
  C9  distinct("reporter_code", {years: {$elemMatch: {year: 2024, <em vigor>}}})
      só o COLLSCAN (não há índice nos anos: {years.year} rejeitado na T3.11) — referência do custo de ler tudo
Para cada variante: `explain` "executionStats" (plano, planos rejeitados, chaves e documentos examinados, devolvidos, tempo do explain) e o
tempo do comando real (mediana de --rep, depois de uma corrida de aquecimento; variantes alternadas). Conferência: as
duas variantes devolvem os mesmos declarantes, e o número é o do script 28.

Variáveis de ambiente: MONGO_URI (omissão mongodb://127.0.0.1:27017), MONGO_DB (omissão faostat_trade).
Uso: .venv/bin/python analises/29_desempenho.py [--rep 5] [--sufixo _mppc-dev]
Saída: resultados/29_desempenho_<MONGO_DB><sufixo>.txt — só se escreve depois das proteções. Código de saída 1 se
alguma conferência falhar.
"""
import argparse
import datetime
import os
import platform
import statistics
import sys
import time

from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b2_operacoes import EM_VIGOR  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # ←/≠ não existem em cp1252 (Windows; revisão do PR #54)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDICES = {"_id_", "chave_unica", "declarante_flow", "flow_item"}  # D10/D11, revisão T3.11
AZEITE = 261

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--rep", type=int, default=5, help="repetições de cada variante (mediana), depois do aquecimento")
ap.add_argument("--sufixo", default="", help="acrescentado ao nome da saída, ex.: _mppc-dev")
args = ap.parse_args()

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB = os.environ.get("MONGO_DB", "faostat_trade")
OUT = os.path.join(BASE, "resultados", f"29_desempenho_{MONGO_DB}{args.sufixo}.txt")
out, gravar, conferencias = [], False, []


def p(s=""):
    print(s, flush=True)
    out.append(s)
    if gravar:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(out) + "\n")


def n(x):
    return f"{x:,}".replace(",", ".") if isinstance(x, int) else str(x)


# ---------------- proteções (antes de escrever a saída) ----------------
t0 = time.time()
cli = MongoClient(MONGO_URI, serverSelectionTimeoutMS=10000)
db = cli[MONGO_DB]
tf = db.trade_flows
falta = INDICES - set(tf.index_information())
if falta:
    raise SystemExit(f"RECUSADO: a {MONGO_DB}.trade_flows não tem os índices {sorted(falta)} (T3.11).")
cargas = list(db.loads.find({}, sort=[("_id", 1)]))
if not cargas or any("finished_at" not in c for c in cargas) or any(c.get("reporter_code") is not None for c in cargas):
    raise SystemExit(f"RECUSADO: a {MONGO_DB} não tem só cargas terminadas e de todos os declarantes "
                     f"(usar a faostat_trade da T3.9; o protótipo dá outros números).")
gravar = True

hi = cli.admin.command("hostInfo")
ss = cli.admin.command("serverStatus")
cache = ss["wiredTiger"]["cache"]["maximum bytes configured"] / 2**20
p("=" * 110)
p(f"T5.3 — a mesma consulta com e sem índice · {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}"
  f" · MongoDB {cli.server_info()['version']} · base {MONGO_DB} (só lida) · cliente {platform.system()} "
  f"{platform.release()}, Python {platform.python_version()} · servidor {n(hi['system']['memSizeMB'])} MB RAM, "
  f"{hi['system']['numCores']} CPUs, cache do WiredTiger {n(round(cache))} MiB")
p(f"(saída: {os.path.relpath(OUT, BASE).replace(os.sep, '/')}; --rep {args.rep}; tempos indicativos, cache quente: "
  f"uma corrida de aquecimento de cada variante antes de medir, variantes alternadas)")
p(f"  trade_flows: {n(tf.count_documents({}))} documentos; índices {sorted(tf.index_information())}")


# ---------------- utilitários ----------------
def desc(s):
    nome = s["stage"] + (f"({s['indexName']}{', multikey' if s.get('isMultiKey') else ''})" if "indexName" in s else "")
    filhos = [s["inputStage"]] if "inputStage" in s else s.get("inputStages", [])
    return nome + ("" if not filhos else " <- " + " + ".join(desc(f) for f in filhos))


def cmd_distinct(filtro, hint=None):
    c = {"distinct": "trade_flows", "key": "reporter_code", "query": filtro}
    if hint is not None:
        c["hint"] = hint
    return c


def explicar(cmd):
    e = db.command("explain", cmd, verbosity="executionStats")
    wp = e["queryPlanner"]["winningPlan"]
    es = e["executionStats"]
    return {"plano": desc(wp.get("queryPlan", wp)), "rejeitados": [desc(r.get("queryPlan", r))
                                                                  for r in e["queryPlanner"]["rejectedPlans"]],
            "chaves": es["totalKeysExamined"],
            "docs": es["totalDocsExamined"], "devolvidos": es["nReturned"], "ms_explain": es["executionTimeMillis"]}


def correr(cmd):
    t = time.perf_counter()
    r = db.command(cmd)["values"]
    return (time.perf_counter() - t) * 1000, set(r)


def conferir(o_que, valor, esperado, fonte):
    ok = valor == esperado
    conferencias.append((o_que, ok))
    p(f"    {'ok   ' if ok else 'FALHA'} {o_que}: {n(valor)} {'=' if ok else '≠'} {n(esperado)} ({fonte})")


def medir(cid, titulo, filtro, variantes, esperado):
    """variantes: [(nome, hint ou None)]. Mede explain + tempo do comando real; confere os resultados."""
    p(f"\n== {cid} · {titulo}")
    p(f"  filtro: {filtro}")
    cmds = {nome: cmd_distinct(filtro, hint) for nome, hint in variantes}
    tempos = {nome: [] for nome in cmds}
    valores = {}
    for nome, c in cmds.items():  # aquecimento
        _, valores[nome] = correr(c)
    for _ in range(args.rep):  # variantes alternadas
        for nome, c in cmds.items():
            ms, _ = correr(c)
            tempos[nome].append(ms)
    linhas = []
    for nome, c in cmds.items():
        e = explicar(c)
        med = statistics.median(tempos[nome])
        linhas.append((nome, e, med, min(tempos[nome]), max(tempos[nome])))
    p(f"  {'variante':<28} {'plano':<36} {'chaves':>11} {'docs exam.':>11} {'devolv.':>9} {'explain ms':>10}"
      f"   comando ms (med. [mín–máx])")
    for nome, e, med, mn, mx in linhas:
        p(f"  {nome:<28} {e['plano']:<36} {n(e['chaves']):>11} {n(e['docs']):>11} {n(e['devolvidos']):>9} "
          f"{e['ms_explain']:>10}   {med:,.0f} [{mn:,.0f}–{mx:,.0f}]".replace(",", "."))
    for nome, e, *_ in linhas:
        if not nome.startswith("COLLSCAN"):  # com hint não há escolha
            p(f"  planos rejeitados pelo planeador ({nome}): {len(e['rejeitados'])} {e['rejeitados']}")
    if len(linhas) == 2:
        (_, _, a, _, _), (_, _, b, _, _) = linhas
        p(f"  razão (COLLSCAN / plano escolhido): {b / a:.2f}× — "
          f"{'o índice ganha' if b > a else 'o COLLSCAN ganha'} ({abs(b - a):,.0f} ms por execução)".replace(",", "."))
    nomes = list(valores)
    for nome in nomes:
        conferir(f"declarantes devolvidos ({nome})", len(valores[nome]), esperado, "script 28")
    if len(nomes) == 2:
        conferir("os mesmos códigos nas duas variantes", len(valores[nomes[0]] ^ valores[nomes[1]]), 0,
                 "diferença simétrica")
    return linhas


def em_vigor(cond):
    return {"$elemMatch": {**cond, **EM_VIGOR}}


NATURAL = {"$natural": 1}

# ---------------- medições ----------------
medir("C1", "P1 — declarantes de Import em 2019 (um dos 8 distinct do painel)",
      {"flow": "Import", "years": em_vigor({"year": 2019})},
      [("plano escolhido", None), ("COLLSCAN ({$natural: 1})", NATURAL)], 160)

medir("C4", "P2 — exportadores de azeite no bloco 2018–2023",
      {"flow": "Export", "item_code": AZEITE, "years": em_vigor({"year": {"$gte": 2018, "$lte": 2023}})},
      [("plano escolhido", None), ("COLLSCAN ({$natural: 1})", NATURAL)], 147)

medir("C9", "Regra — declarantes com algum fluxo em 2024 (sem índice possível: só o custo do COLLSCAN)",
      {"years": em_vigor({"year": 2024})},
      [("plano escolhido", None)], 117)

nf = sum(1 for _, ok in conferencias if not ok)
p(f"\n== Conferências: {len(conferencias)} feitas, {len(conferencias) - nf} iguais, {nf} FALHA")
p(f"Tempo total: {time.time() - t0:.0f} s")
sys.exit(1 if nf else 0)
