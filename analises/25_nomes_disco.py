"""T3.9 — Efeito dos nomes dos campos e do compressor no disco (D11, ponto 3: "medir na T3.9"; respostas 14 e 15 de
`modelacao/T3.9_propostas/AlexandreAlface.md`).

O B2 de uma pasta do script 22 (omissão: `todos`, 1986–2024, comparável com os scripts 16 e 18) é carregado 4 vezes
numa base temporária `t39_teste_nomes` (apagada no fim), uma coleção de cada vez:
  VF     nomes da D11 (os da `faostat_trade`)                 compressor snappy (o de omissão — G9, G36)
  VF-z   nomes da D11                                        compressor zstd (G36)
  V1L    nomes de 1 letra (como a V8 do script 16)            snappy
  V1L-z  nomes de 1 letra                                    zstd
Documentos convertidos como no script 23 (nulos tirados, `load_id` 1), `insert_many` em blocos de 5.000, **sem
validador** (o da D11 tem os nomes longos), com os mesmos 3 índices (`_id`, chave única, declarante + flow).
Depois de cada carga: `fsync` (G37; sem ele o disco sai baixo) e `$collStats`: dados (BSON sem compressão), disco,
índices. Tempo de inserir indicativo (uma corrida).

Nomes de 1 letra: reporter_code r, partner_code p, item_code i, flow s, years a, year y, quantity q {t t, head c,
number n}, value_1000usd v, load_id l, flag_value f, flag_t g, flag_head h, flag_number k.

Variáveis de ambiente: MONGO_URI (omissão mongodb://127.0.0.1:27017). Não usa o DuckDB.
Uso: .venv/bin/python analises/25_nomes_disco.py [--pasta dados/processados/preparado/todos]
Saída: resultados/25_nomes_disco_<etiqueta da pasta>.txt
"""
import argparse
import datetime
import json
import os
import time

import pyarrow.parquet as pq
from pymongo import MongoClient

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREP = os.path.join(BASE, "dados", "processados", "preparado")
BD_TESTE = "t39_teste_nomes"
LOTE = 5_000
MiB = 1024 * 1024
CAMPOS_CHAVE = ("reporter_code", "partner_code", "item_code", "flow")
CURTOS = {"reporter_code": "r", "partner_code": "p", "item_code": "i", "flow": "s", "years": "a", "year": "y",
          "quantity": "q", "t": "t", "head": "c", "number": "n", "value_1000usd": "v", "load_id": "l",
          "flag_value": "f", "flag_t": "g", "flag_head": "h", "flag_number": "k"}

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--pasta", default=os.path.join(PREP, "todos"))
args = ap.parse_args()
PASTA = os.path.abspath(args.pasta)
OUT = os.path.join(BASE, "resultados", f"25_nomes_disco_{os.path.basename(PASTA)}.txt")
with open(os.path.join(PASTA, "manifesto.json"), encoding="utf-8") as fh:
    MAN = json.load(fh)

out = []


def p(s=""):
    out.append(s)
    print(s, flush=True)


def limpar(x):  # como no script 23
    return {k: limpar(y) if isinstance(y, dict) else y for k, y in x.items() if y is not None}


def documento(d):  # como no script 23, com load_id 1
    doc = {k: d[k] for k in CAMPOS_CHAVE}
    doc["years"] = [dict(limpar(a), quantity=limpar(a["quantity"]), load_id=1) for a in d["years"]]
    return doc


def encurtar(x):
    if isinstance(x, dict):
        return {CURTOS[k]: encurtar(v) for k, v in x.items()}
    if isinstance(x, list):
        return [encurtar(v) for v in x]
    return x


def nome(campo, curtos):
    return ".".join(CURTOS[c] for c in campo.split(".")) if curtos else campo


VARIANTES = [("VF", False, "snappy"), ("VF-z", False, "zstd"), ("V1L", True, "snappy"), ("V1L-z", True, "zstd")]

cli = MongoClient(os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017"), serverSelectionTimeoutMS=5000)
assert BD_TESTE not in cli.list_database_names(), "a base de teste já existe; não se mexe nela"
db = cli[BD_TESTE]
t_inicio = time.time()
p(f"Corrido em {datetime.date.today().isoformat()}; MongoDB {cli.server_info()['version']}; pasta "
  f"{os.path.relpath(PASTA, BASE)} (anos {MAN['years'][0]}–{MAN['years'][-1]}); esperado "
  f"{MAN['expected']['documentos']:,} documentos; sem validador; índices _id + chave única + declarante_flow; "
  f"fsync antes de cada medição; MiB = 2^20 bytes")
p("")
p(f"{'variante':<7} {'nomes':<8} {'compr.':<7} {'docs':>10} {'dados MiB':>10} {'B/doc':>6} {'disco MiB':>10} "
  f"{'índices MiB':>12} {'disco+índ.':>11} {'inserir s':>10}")
linhas = {}
try:
    for var, curtos, compr in VARIANTES:
        db.drop_collection("b2")
        c = db.create_collection("b2", storageEngine={"wiredTiger": {"configString": f"block_compressor={compr}"}})
        c.create_index([(nome(k, curtos), 1) for k in ("partner_code", "flow", "reporter_code", "item_code")],
                       unique=True, name="chave_unica")
        c.create_index([(nome("reporter_code", curtos), 1), (nome("flow", curtos), 1)], name="declarante_flow")
        t = time.time()
        n = 0
        for b in pq.ParquetFile(os.path.join(PASTA, "trade_flows.parquet")).iter_batches(batch_size=LOTE):
            docs = [documento(d) for d in b.to_pylist()]
            if curtos:
                docs = [encurtar(d) for d in docs]
            n += len(c.insert_many(docs, ordered=False).inserted_ids)
        t_ins = time.time() - t
        cli.admin.command("fsync")
        s = next(c.aggregate([{"$collStats": {"storageStats": {}}}]))["storageStats"]
        conf = s.get("wiredTiger", {}).get("creationString", "")
        assert f"block_compressor={compr}" in conf, f"{var}: compressor não aplicado"
        linhas[var] = s
        p(f"{var:<7} {'1 letra' if curtos else 'D11':<8} {compr:<7} {s['count']:>10,} {s['size'] / MiB:>10,.1f} "
          f"{s['avgObjSize']:>6,} {s['storageSize'] / MiB:>10,.1f} {s['totalIndexSize'] / MiB:>12,.1f} "
          f"{(s['storageSize'] + s['totalIndexSize']) / MiB:>11,.1f} {t_ins:>10.1f}")
        if n != MAN["expected"]["documentos"]:
            p(f"  ATENÇÃO: inseridos {n:,} ≠ esperado {MAN['expected']['documentos']:,}")
        db.drop_collection("b2")

    p("\nDiferenças face à VF (a da faostat_trade):")
    vf = linhas["VF"]
    for var in ("VF-z", "V1L", "V1L-z"):
        s = linhas[var]
        p(f"  {var:<6} dados {(s['size'] - vf['size']) / MiB:+9,.1f} MiB ({s['size'] / vf['size'] - 1:+.1%}); "
          f"disco {(s['storageSize'] - vf['storageSize']) / MiB:+8,.1f} MiB ({s['storageSize'] / vf['storageSize'] - 1:+.1%}); "
          f"índices {(s['totalIndexSize'] - vf['totalIndexSize']) / MiB:+6,.1f} MiB")
    p(f"\nRazão dados/disco (compressão): " + "; ".join(
        f"{v} {linhas[v]['size'] / linhas[v]['storageSize']:.2f}×" for v, _, _ in VARIANTES))
finally:
    cli.drop_database(BD_TESTE)
    p(f"\nBase temporária {BD_TESTE} apagada. Tempo total: {time.time() - t_inicio:.0f} s")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
