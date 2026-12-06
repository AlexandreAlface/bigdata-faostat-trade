"""T3.8 — Medições das variantes que NÃO entram no carregador (respostas 5, 6, 7 e 3 da T3.8;
`modelacao/T3.8_propostas/AlexandreAlface.md`). Base temporária `t38_teste_variantes`, apagada no fim.

Usa os documentos de uma pasta do script 22 (por omissão Portugal 1986–2023), convertidos como no script 23
(nulos tirados, `load_id` 1), inseridos com `insert_many` em blocos de 5.000 (ordered=False).
  A. Validador antes (coleção criada com o validador da D11, strict/error) vs depois (inserir sem validador,
     `collMod` com o validador e `find({$nor: [validador]})` para conferir o que já lá está). Índice único nas duas.
  B. Índices (validador antes em todas): (A) chave única + {reporter_code, flow} antes; (B) os dois depois;
     (C) único antes, {reporter_code, flow} depois. Tempo de inserir, de criar os índices e total.
  C. Variante B com uma carga interrompida: sem índice único, inserir 3 blocos, "retomar" com insert_many de tudo
     (como a D12, ponto 9, antes da revisão) -> duplicados? criar o índice único depois -> o que acontece?
     E a F1 sem índice único: tempo de 1.000 atualizações com e sem o índice.
  D. Encontrar campos a null: `{campo: {$type: "null"}}` vs `{campo: null}` (coleção sem validador).
  E. Custo de conferir o sha256 (resposta 3): tempo de ler o `trade_flows.parquet` do B2 inteiro, se existir.
Repetições: 3, alternando a ordem das variantes; mostra-se a mediana e o intervalo mín.–máx. Tempos indicativos.

T3.9 (respostas 7 e 8, `modelacao/T3.9_propostas/AlexandreAlface.md`): o Parquet lê-se **em blocos** de 5.000 documentos
em cada inserção (antes ia todo para a memória: com o B2 inteiro seriam ~3,3 M dicionários); `--partes` escolhe as
partes e `--indices` as variantes da parte B. Com o B2 inteiro corre-se só o que falta decidir:
  .venv/bin/python analises/24_variantes_carga.py --pasta dados/processados/preparado/1986-2023 --partes A,B --indices A,C
Critério fixado ANTES de medir (resposta 6): muda-se o carregador só se a variante "depois" for >= 20% mais rápida no
total E ficar abaixo do mínimo das 3 repetições da variante "antes" (o script escreve o veredicto).

Variáveis de ambiente: MONGO_URI (omissão mongodb://127.0.0.1:27017). Não usa o DuckDB.
Uso: .venv/bin/python analises/24_variantes_carga.py [--pasta …] [--partes A,B,C,D,E] [--indices A,B,C]
Saída: resultados/24_variantes_carga_<etiqueta da pasta>.txt
"""
import argparse
import datetime
import hashlib
import json
import os
import statistics
import time

import pyarrow.parquet as pq
from pymongo import MongoClient, UpdateOne
from pymongo.errors import BulkWriteError, OperationFailure

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAL = os.path.join(BASE, "modelacao", "T3.5_propostas", "AlexandreAlface_validadores.json")
PREP = os.path.join(BASE, "dados", "processados", "preparado")
BD_TESTE = "t38_teste_variantes"
LOTE = 5_000
REP = 3
CHAVE = [("partner_code", 1), ("flow", 1), ("reporter_code", 1), ("item_code", 1)]
IDX_DECLARANTE = [("reporter_code", 1), ("flow", 1)]
CAMPOS_CHAVE = ("reporter_code", "partner_code", "item_code", "flow")

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--pasta", default=os.path.join(PREP, "1986-2023_r174"))
ap.add_argument("--partes", default="A,B,C,D,E", help="partes a correr (omissão: todas)")
ap.add_argument("--indices", default="A,B,C", help="variantes de índices da parte B (omissão: as três)")
args = ap.parse_args()
PARTES = set(args.partes.upper().split(","))
INDICES = args.indices.upper().split(",")
PASTA = os.path.abspath(args.pasta)
OUT = os.path.join(BASE, "resultados", f"24_variantes_carga_{os.path.basename(PASTA)}.txt")

out = []


def p(s=""):
    out.append(s)
    print(s, flush=True)


with open(VAL, encoding="utf-8") as f:
    v = json.load(f)
VALIDADOR = {"$and": [{"$jsonSchema": v["b2"]["$jsonSchema"]}, v["b2_expr"]]}


def limpar(x):  # como no script 23
    return {k: limpar(y) if isinstance(y, dict) else y for k, y in x.items() if y is not None}


def documento(d):
    doc = {k: d[k] for k in CAMPOS_CHAVE}
    doc["years"] = [dict(limpar(a), quantity=limpar(a["quantity"]), load_id=1) for a in d["years"]]
    return doc


t_inicio = time.time()
PARQUET = os.path.join(PASTA, "trade_flows.parquet")


def blocos(limite=None):
    """Documentos convertidos, LOTE a LOTE, lidos do Parquet de cada vez (não ficam todos na memória)."""
    n = 0
    for b in pq.ParquetFile(PARQUET).iter_batches(batch_size=LOTE):
        docs = [documento(d) for d in b.to_pylist()]
        if limite is not None:
            docs = docs[:limite - n]
        n += len(docs)
        yield docs
        if limite is not None and n >= limite:
            return


N_DOCS = pq.ParquetFile(PARQUET).metadata.num_rows
N_ANOS = sum(len(y) for y in pq.read_table(PARQUET, columns=["years"]).column("years").to_pylist())
cli = MongoClient(os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017"), serverSelectionTimeoutMS=5000)
assert BD_TESTE not in cli.list_database_names(), "a base de teste já existe; não se mexe nela"
db = cli[BD_TESTE]
p(f"Corrido em {datetime.date.today().isoformat()}; MongoDB {cli.server_info()['version']}; pasta "
  f"{os.path.relpath(PASTA, BASE)}; {N_DOCS:,} documentos, {N_ANOS:,} anos; "
  f"{REP} repetições alternadas, mediana [mín.–máx.] (indicativo); partes {','.join(sorted(PARTES))}; "
  f"índices {','.join(INDICES)}; leitura do Parquet em blocos de {LOTE:,}")


def criar(validador=True, unico=True, declarante=True):
    db.drop_collection("c")
    c = (db.create_collection("c", validator=VALIDADOR, validationLevel="strict", validationAction="error")
         if validador else db.create_collection("c"))
    if unico:
        c.create_index(CHAVE, unique=True, name="chave_unica")
    if declarante:
        c.create_index(IDX_DECLARANTE, name="declarante_flow")
    return c


def inserir(c, limite=None):
    """Insere os documentos do Parquet (ou os primeiros `limite`) em blocos de LOTE; devolve os inseridos."""
    ok = 0
    for docs in blocos(limite):
        try:
            ok += len(c.insert_many(docs, ordered=False).inserted_ids)
        except BulkWriteError as e:
            ok += e.details["nInserted"]
    return ok


def alternar(variantes):
    """Corre cada variante REP vezes, alternando a ordem; devolve {nome: {medida: [tempos]}}."""
    res = {n: {} for n, _ in variantes}
    for r in range(REP):
        for nome, f in (variantes if r % 2 == 0 else variantes[::-1]):
            for k, x in f().items():
                res[nome].setdefault(k, []).append(x)
    return res


def mostrar(res):
    for nome, medidas in res.items():
        p(f"  {nome:<58} " + "; ".join(
            f"{k} {statistics.median(x):.2f} s [{min(x):.2f}–{max(x):.2f}]" if isinstance(x[0], float)
            else f"{k} {x[0]:,}" for k, x in medidas.items()))


def veredicto(res, antes, depois):
    """Critério da resposta 6 da T3.9, fixado antes de medir."""
    a, d = res[antes]["total"], res[depois]["total"]
    ganho = 1 - statistics.median(d) / statistics.median(a)
    muda = ganho >= 0.20 and statistics.median(d) < min(a)
    p(f"  -> critério (>= 20% mais rápida e abaixo do mínimo de '{antes}'): '{depois}' é {ganho:+.1%} mais rápida "
      f"na mediana; {'MUDA o carregador' if muda else 'o carregador fica como está'}")


try:
    # ---------------- A. Validador antes vs depois ----------------
    if "A" in PARTES:
      p("\n######## A. Validador antes vs depois (índice único nas duas, sem o 2.º índice)")

      def val_antes():
          c = criar(validador=True, declarante=False)
          t = time.time()
          n = inserir(c)
          return {"inserir": time.time() - t, "total": time.time() - t, "inseridos": n}

      def val_depois():
          c = criar(validador=False, declarante=False)
          t = time.time()
          n = inserir(c)
          t_ins = time.time() - t
          t2 = time.time()
          db.command("collMod", "c", validator=VALIDADOR, validationLevel="strict", validationAction="error")
          invalidos = c.count_documents({"$nor": [VALIDADOR]})
          t_conf = time.time() - t2
          return {"inserir": t_ins, "collMod + $nor": t_conf, "total": t_ins + t_conf, "inseridos": n,
                  "inválidos encontrados": invalidos}

      res = alternar([("validador antes (strict/error na criação)", val_antes),
                      ("validador depois (collMod + find $nor)", val_depois)])
      mostrar(res)
      veredicto(res, "validador antes (strict/error na criação)", "validador depois (collMod + find $nor)")

    # ---------------- B. Índices antes / depois ----------------
    if "B" in PARTES:
      p("\n######## B. Índices (validador antes em todas)")

      def idx(unico_antes, decl_antes):
          def f():
              c = criar(validador=True, unico=unico_antes, declarante=decl_antes)
              t = time.time()
              n = inserir(c)
              t_ins = time.time() - t
              t2 = time.time()
              if not unico_antes:
                  c.create_index(CHAVE, unique=True, name="chave_unica")
              if not decl_antes:
                  c.create_index(IDX_DECLARANTE, name="declarante_flow")
              t_idx = time.time() - t2
              return {"inserir": t_ins, "índices depois": t_idx, "total": t_ins + t_idx, "inseridos": n}
          return f

      VAR_IDX = {"A": ("(A) único + declarante_flow antes", idx(True, True)),
                 "B": ("(B) os dois depois", idx(False, False)),
                 "C": ("(C) único antes, declarante_flow depois", idx(True, False))}
      res = alternar([VAR_IDX[k] for k in INDICES])
      mostrar(res)
      if "A" in INDICES and "C" in INDICES:
          veredicto(res, VAR_IDX["A"][0], VAR_IDX["C"][0])

    # ---------------- C. Variante B com uma carga interrompida ----------------
    if "C" in PARTES:
      p("\n######## C. Variante B (sem índice único durante a carga) com uma carga interrompida")
      c = criar(validador=True, unico=False, declarante=False)
      n1 = inserir(c, 3 * LOTE)
      n2 = inserir(c)
      dup = list(c.aggregate([{"$group": {"_id": {k: f"${k}" for k in CAMPOS_CHAVE}, "n": {"$sum": 1}}},
                              {"$match": {"n": {"$gt": 1}}}, {"$count": "n"}]))
      p(f"  1.ª corrida interrompida: {n1:,} inseridos; retoma com insert_many de tudo: {n2:,} inseridos; "
        f"documentos na coleção: {c.count_documents({}):,} (esperado {N_DOCS:,}); "
        f"chaves duplicadas: {dup[0]['n'] if dup else 0:,}")
      try:
          c.create_index(CHAVE, unique=True, name="chave_unica")
          p("  criar o índice único depois: criado")
      except OperationFailure as e:
          p(f"  criar o índice único depois: FALHOU (código {e.code}: {str(e)[:120]})")

      def f1(d):
          novos = [a["year"] for a in d["years"]]
          return UpdateOne({k: d[k] for k in CAMPOS_CHAVE}, [{"$set": {"years": {"$concatArrays": [
              {"$filter": {"input": {"$ifNull": ["$years", []]}, "as": "a",
                           "cond": {"$not": [{"$in": ["$$a.year", novos]}]}}},
              {"$literal": d["years"]}]}}}], upsert=True)

      for unico in (True, False):
          c = criar(validador=True, unico=unico, declarante=False)
          inserir(c)
          ops = [f1(d) for d in next(blocos(1000))]
          t = time.time()
          r = c.bulk_write(ops, ordered=False)
          p(f"  F1 em 1.000 documentos existentes {'com' if unico else 'sem'} o índice único: {time.time() - t:.2f} s "
            f"(criados {r.upserted_count}, modificados {r.modified_count})")

    # ---------------- D. $type null ----------------
    if "D" in PARTES:
      p("\n######## D. Encontrar campos a null (coleção sem validador)")
      c = criar(validador=False, unico=False, declarante=False)
      c.insert_many([{"years": [{"year": 2000, "quantity": {"t": None}}]},
                     {"years": [{"year": 2000, "quantity": {}}]},
                     {"years": [{"year": 2000, "quantity": {"t": 1.0}}]}])
      p("  3 documentos: um com quantity.t = null, um sem quantity.t, um com quantity.t = 1.0")
      p(f"  {{'years.quantity.t': {{'$type': 'null'}}}} -> {c.count_documents({'years.quantity.t': {'$type': 'null'}})}")
      p(f"  {{'years.quantity.t': None}}               -> {c.count_documents({'years.quantity.t': None})}")

    # ---------------- E. sha256 ----------------
    if "E" in PARTES:
      p("\n######## E. Custo de conferir o sha256 (resposta 3)")
      for et in ("1986-2023", os.path.basename(PASTA)):
          f = os.path.join(PREP, et, "trade_flows.parquet")
          if os.path.exists(f):
              t = time.time()
              h = hashlib.sha256()
              with open(f, "rb") as fh:
                  for bloco in iter(lambda: fh.read(1 << 20), b""):
                      h.update(bloco)
              p(f"  {et}/trade_flows.parquet ({os.path.getsize(f) / 2**20:,.1f} MiB): {time.time() - t:.2f} s")
          else:
              p(f"  {et}/trade_flows.parquet: não existe nesta máquina (correr o script 22)")
finally:
    cli.drop_database(BD_TESTE)
    p(f"\nBase temporária {BD_TESTE} apagada. Tempo total: {time.time() - t_inicio:.0f} s")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
