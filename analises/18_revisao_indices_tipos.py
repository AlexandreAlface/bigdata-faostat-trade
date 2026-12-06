"""Revisão da T3.5 depois da revisão de mppc-dev (pontos 3 e 6), num MongoDB local com o B2 inteiro.

Base temporária `t35_teste_indices`, apagada no fim (não toca noutras bases).
  A. Carga do B2 inteiro (3.319.673 documentos) no esquema da D11, com o validador da D11 (strict/error) e os
     2 índices da D11 (`_id` + único {partner_code, flow, reporter_code, item_code}) criados antes da carga.
     Mede: documentos rejeitados, tempo da carga (indicativo), tamanho dos dados, no disco e dos índices.
  B. Ponto 3 — consultas só por declarante, nas duas opções:
       opção 1: só os índices da D11;  opção 2: + índice {reporter_code: 1, flow: 1}.
     Para cada consulta: plano escolhido, chaves e documentos examinados, documentos devolvidos e tempo no servidor
     (mediana de 5 execuções de explain "executionStats", cache quente).
  C. Ponto 3 — custo do 3.º índice nas escritas: os mesmos N documentos (amostra aleatória do B2) inseridos numa
     coleção vazia com 2 e com 3 índices, e depois atualizados como numa carga anual (D2: $push de um ano novo,
     filtro pela chave única); validador igual nas duas; 3 repetições alternadas.
  D. Ponto 6 — ano máximo no validador: estático (`maximum` no $jsonSchema) vs dinâmico ($expr com $$NOW).
  E. Ponto 6 — tipos numéricos: o que o pymongo e o mongosh gravam para 100, 100.0, 100.5, ... e o que os
     tipos da D11 (`quantity.t` double; `value_1000usd` int/long) aceitam. O mongosh corre como subprocesso:
     variável MONGOSH (ex.: MONGOSH="docker exec -i mongodb mongosh"); sem ela tenta `mongosh`,
     `podman exec -i mongodb mongosh` e `docker exec -i mongodb mongosh`. Sem mongosh, essa parte é saltada.

Memória do DuckDB: variável DUCKDB_MEMORY_LIMIT (por omissão 12GB; numa máquina com 8 GB, ex.: 4GB).
Uso: .venv/bin/python analises/18_revisao_indices_tipos.py   (precisa do MongoDB em 127.0.0.1:27017; ~10 GB livres)
Saída: resultados/18_revisao_indices_tipos.txt
"""
import copy
import datetime
import json
import os
import shlex
import statistics
import subprocess
import time

import duckdb
from bson.codec_options import CodecOptions
from bson.raw_bson import RawBSONDocument
from pymongo import MongoClient, UpdateOne
from pymongo.errors import BulkWriteError, OperationFailure, WriteError

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
VAL = os.path.join(BASE, "modelacao", "T3.5_propostas", "AlexandreAlface_validadores.json")
OUT = os.path.join(BASE, "resultados", "18_revisao_indices_tipos.txt")
BD_TESTE = "t35_teste_indices"
LOTE = 5_000
N_ESCRITA = 300_000
REPETICOES = 3
MiB = 1024 * 1024

out = []


def p(s=""):
    out.append(s)
    print(s, flush=True)


with open(VAL, encoding="utf-8") as f:
    VALIDADOR_B2 = json.load(f)["b2"]
CHAVE = [("partner_code", 1), ("flow", 1), ("reporter_code", 1), ("item_code", 1)]
IDX_DECLARANTE = [("reporter_code", 1), ("flow", 1)]

cli = MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=3000)
assert BD_TESTE not in cli.list_database_names(), "a base de teste já existe; não se mexe nela"
db = cli[BD_TESTE]
t_inicio = time.time()
p(f"Corrido em {datetime.date.today().isoformat()}; MongoDB {cli.server_info()['version']}; "
  f"cache WiredTiger {db.command('serverStatus')['wiredTiger']['cache']['maximum bytes configured'] / 2**30:.1f} GiB")


def criar(nome, indices, validador=VALIDADOR_B2):
    db.drop_collection(nome)
    col = db.create_collection(nome, validator=validador, validationLevel="strict", validationAction="error")
    if indices >= 2:
        col.create_index(CHAVE, unique=True, name="chave_unica")
    if indices == 3:
        col.create_index(IDX_DECLARANTE, name="declarante_flow")
    return col


try:
    # ---------------- A. Carga do B2 inteiro ----------------
    p("\n######## A. Carga do B2 inteiro no esquema da D11 (validador strict/error; _id + índice único antes da carga)")
    con = duckdb.connect()
    con.execute(f"SET memory_limit='{os.environ.get('DUCKDB_MEMORY_LIMIT', '12GB')}'")
    con.execute(f"""CREATE TABLE e AS
      SELECT reporter_code AS r, partner_code AS p, item_code AS i, split_part(element, ' ', 1) AS s, year AS y,
             max(value) FILTER (WHERE unit = '1000 USD') AS v,  max(flag) FILTER (WHERE unit = '1000 USD') AS fv,
             max(value) FILTER (WHERE unit = 't')        AS t,  max(flag) FILTER (WHERE unit = 't')        AS ft,
             coalesce(max(value) FILTER (WHERE unit = 'An'), 1000 * max(value) FILTER (WHERE unit = '1000 An')) AS cab,
             coalesce(max(flag) FILTER (WHERE unit = 'An'), max(flag) FILTER (WHERE unit = '1000 An')) AS fcab,
             max(value) FILTER (WHERE unit = 'No')       AS no, max(flag) FILTER (WHERE unit = 'No')       AS fno
      FROM read_parquet('{PQ}') GROUP BY ALL""")

    def documento(chave, ents):
        anos = []
        for (y, v, fv, t, ft, cab, fcab, no, fno) in ents:
            qd = {}
            if t is not None:
                qd["t"] = float(t)
            if cab is not None:
                qd["head"] = int(cab)
            if no is not None:
                qd["number"] = int(no)
            ent = {"year": int(y), "quantity": qd, "value_1000usd": int(v)}
            for campo, x, fx in (("flag_value", v, fv), ("flag_t", t, ft), ("flag_head", cab, fcab),
                                 ("flag_number", no, fno)):
                if x is not None and fx != "A":
                    ent[campo] = fx
            ent["load_id"] = 1
            anos.append(ent)
        r, pc, ic, s = chave
        return {"reporter_code": int(r), "partner_code": int(pc), "item_code": int(ic), "flow": s, "years": anos}

    b2 = criar("b2", 2)
    rejeitados, exemplo_erro, t_insert, n_docs = 0, None, 0.0, 0
    lote = []

    def enviar():
        global rejeitados, exemplo_erro, t_insert, n_docs
        t = time.time()
        try:
            b2.insert_many(lote, ordered=False)
        except BulkWriteError as erro:
            rejeitados += len(erro.details["writeErrors"])
            exemplo_erro = exemplo_erro or erro.details["writeErrors"][0]["errmsg"][:300]
        t_insert += time.time() - t
        n_docs += len(lote)
        lote.clear()

    t_carga = time.time()
    leitor = con.sql("SELECT r, p, i, s, y, v, fv, t, ft, cab, fcab, no, fno FROM e ORDER BY r, p, i, s, y"
                     ).to_arrow_reader(1_000_000)
    chave_atual, ents = None, []
    for bloco in leitor:
        d = bloco.to_pydict()
        for j in range(bloco.num_rows):
            chave = (d["r"][j], d["p"][j], d["i"][j], d["s"][j])
            if chave != chave_atual:
                if chave_atual is not None:
                    lote.append(documento(chave_atual, ents))
                    if len(lote) == LOTE:
                        enviar()
                chave_atual, ents = chave, []
            ents.append((d["y"][j], d["v"][j], d["fv"][j], d["t"][j], d["ft"][j], d["cab"][j], d["fcab"][j],
                         d["no"][j], d["fno"][j]))
    lote.append(documento(chave_atual, ents))
    enviar()
    con.close()
    cli.admin.command("fsync")
    p(f"Documentos enviados: {n_docs:,}; rejeitados pelo validador ou pelo índice único: {rejeitados:,}")
    if exemplo_erro:
        p(f"  exemplo de erro: {exemplo_erro}")
    p(f"Documentos na coleção: {b2.count_documents({}):,}")
    p(f"Tempo da carga (indicativo): {time.time() - t_carga:.0f} s no total, {t_insert:.0f} s dentro de insert_many "
      f"(lotes de {LOTE:,}, ordered=False)")

    def tamanhos(col):
        s = next(col.aggregate([{"$collStats": {"storageStats": {}}}]))["storageStats"]
        return s

    s = tamanhos(b2)
    p(f"Dados (BSON sem compressão, `size`): {s['size'] / MiB:,.1f} MiB; no disco (`storageSize`, snappy): "
      f"{s['storageSize'] / MiB:,.1f} MiB; índices: " +
      "; ".join(f"{k} {v / MiB:,.1f} MiB" for k, v in s["indexSizes"].items()))

    # ---------------- B. Consultas: opção 1 vs opção 2 ----------------
    p("\n######## B. Ponto 3 — consultas por declarante: opção 1 (índices da D11) vs opção 2 (+ {reporter_code, flow})")
    CONSULTAS = [
        ("P3: Rússia como parceiro, Import", {"partner_code": 185, "flow": "Import"}),
        ("Portugal declarante (174), os dois sentidos", {"reporter_code": 174}),
        ("Portugal declarante, Export", {"reporter_code": 174, "flow": "Export"}),
        ("P2: todos os Export (referência)", {"flow": "Export"}),
    ]

    def plano(r):
        wp = r["queryPlanner"]["winningPlan"]
        wp = wp.get("queryPlan", wp)
        etapas = []
        while wp:
            etapas.append(wp["stage"] + (f"({wp['indexName']})" if "indexName" in wp else ""))
            wp = wp.get("inputStage")
        return " <- ".join(etapas)

    def medir(rotulo):
        p(f"\n-- {rotulo}")
        p(f"{'consulta':<46} {'plano':<38} {'chaves':>10} {'docs exam.':>11} {'devolvidos':>11} {'ms (med. 5)':>12}")
        for nome, filtro in CONSULTAS:
            tempos = []
            for _ in range(5):
                r = db.command("explain", {"find": "b2", "filter": filtro}, verbosity="executionStats")
                tempos.append(r["executionStats"]["executionTimeMillis"])
            es = r["executionStats"]
            p(f"{nome:<46} {plano(r):<38} {es['totalKeysExamined']:>10,} {es['totalDocsExamined']:>11,} "
              f"{es['nReturned']:>11,} {statistics.median(tempos):>12,.0f}")

    medir("Opção 1: _id + chave_unica {partner_code, flow, reporter_code, item_code}")
    t = time.time()
    b2.create_index(IDX_DECLARANTE, name="declarante_flow")
    t_idx = time.time() - t
    medir("Opção 2: opção 1 + declarante_flow {reporter_code, flow}")
    cli.admin.command("fsync")
    s = tamanhos(b2)
    p(f"\nÍndice declarante_flow: criado em {t_idx:.1f} s; tamanho {s['indexSizes']['declarante_flow'] / MiB:,.1f} MiB "
      f"(índices no total: {s['totalIndexSize'] / MiB:,.1f} MiB)")

    # ---------------- C. Custo nas escritas ----------------
    p(f"\n######## C. Ponto 3 — custo do 3.º índice nas escritas ({N_ESCRITA:,} documentos, amostra aleatória do B2)")
    raw = b2.with_options(codec_options=CodecOptions(document_class=RawBSONDocument))
    amostra = list(raw.aggregate([{"$sample": {"size": N_ESCRITA}}], allowDiskUse=True))
    filtros = [{k: d[k] for k, _ in CHAVE} for d in amostra]
    ANO_NOVO = {"year": 2025, "quantity": {"t": 1.0}, "value_1000usd": 1, "load_id": 2}
    res = {2: {"insert": [], "update": []}, 3: {"insert": [], "update": []}}
    for rep in range(REPETICOES):
        for n_idx in ((2, 3) if rep % 2 == 0 else (3, 2)):
            col = criar("escrita", n_idx)
            t = time.time()
            for k in range(0, N_ESCRITA, LOTE):
                col.insert_many(amostra[k:k + LOTE], ordered=False)
            res[n_idx]["insert"].append(time.time() - t)
            t = time.time()
            for k in range(0, N_ESCRITA, LOTE):
                r = col.bulk_write([UpdateOne(f, {"$push": {"years": ANO_NOVO}}) for f in filtros[k:k + LOTE]],
                                   ordered=False)
                assert r.modified_count == len(filtros[k:k + LOTE])
            res[n_idx]["update"].append(time.time() - t)
    db.drop_collection("escrita")
    p("Inserir = documentos novos (como a carga inicial ou os documentos criados por um ano novo).")
    p("Atualizar = $push de um ano a documentos existentes, filtro pela chave única (como a carga anual, D2).")
    p(f"{'operação':<10} {'2 índices (s)':>28} {'3 índices (s)':>28} {'3 vs 2 (medianas)':>18}")
    for op in ("insert", "update"):
        a, b = res[2][op], res[3][op]
        p(f"{op:<10} {statistics.median(a):>8.1f} {str([round(x, 1) for x in a]):>19} "
          f"{statistics.median(b):>8.1f} {str([round(x, 1) for x in b]):>19} "
          f"{100 * (statistics.median(b) / statistics.median(a) - 1):>+17.1f}%")

    # ---------------- D. Ano máximo no validador ----------------
    ano_atual = datetime.date.today().year
    p(f"\n######## D. Ponto 6 — ano máximo no validador (ano atual nesta corrida: {ano_atual})")
    base_doc = {k: v for k, v in b2.find_one({"reporter_code": 174}).items() if k != "_id"}
    estatico = copy.deepcopy(VALIDADOR_B2)
    estatico["$jsonSchema"]["properties"]["years"]["items"]["properties"]["year"]["maximum"] = ano_atual
    dinamico = {"$and": [VALIDADOR_B2, {"$expr": {"$allElementsTrue": [{"$map": {
        "input": "$years", "as": "e", "in": {"$lte": ["$$e.year", {"$year": "$$NOW"}]}}}]}}]}
    for nome, val in ((f"estático: maximum {ano_atual} no $jsonSchema", estatico),
                      ("dinâmico: $jsonSchema + $expr com {$year: $$NOW}", dinamico)):
        try:
            col = criar("ano_max", 0, validador=val)  # sem índice único: o mesmo documento entra 4 vezes
        except OperationFailure as erro:
            p(f"{nome}: o MongoDB recusou o validador — {str(erro)[:200]}")
            continue
        linha = []
        for ano in (2024, ano_atual, ano_atual + 1, 20250):
            doc = copy.deepcopy(base_doc)
            doc["years"][0]["year"] = ano
            try:
                col.insert_one(doc)
                linha.append(f"{ano} aceite")
            except WriteError:
                linha.append(f"{ano} rejeitado")
        p(f"{nome}: " + "; ".join(linha))
        n_inv = col.count_documents({"$nor": [val]})
        p(f"  documentos inválidos encontrados com $nor (devem ser 0): {n_inv}")
    db.drop_collection("ano_max")

    # ---------------- E. Tipos numéricos: pymongo vs mongosh ----------------
    p("\n######## E. Ponto 6 — tipos numéricos gravados e aceites pelos tipos da D11")
    props = VALIDADOR_B2["$jsonSchema"]["properties"]["years"]["items"]["properties"]
    for nome, sub in (("val_t", props["quantity"]["properties"]["t"]), ("val_v", props["value_1000usd"])):
        db.drop_collection(nome)
        db.create_collection(nome, validator={"$jsonSchema": {"properties": {"x": sub}}},
                             validationLevel="strict", validationAction="error")
    p(f"Tipos da D11: quantity.t {props['quantity']['properties']['t']['bsonType']}; "
      f"value_1000usd {props['value_1000usd']['bsonType']}")
    p(f"\n{'pymongo: valor Python':<28} {'tipo gravado':<14} {'como t':<11} {'como value_1000usd':<18}")

    def tipo_de(x):
        c = db["tipos"]
        c.delete_many({})
        c.insert_one({"x": x})
        return next(c.aggregate([{"$project": {"_id": 0, "k": {"$type": "$x"}}}]))["k"]

    for rot, x in (("100", 100), ("100.0", 100.0), ("100.5", 100.5), ("85", 85), ("85.0", 85.0),
                   ("2579549000", 2579549000), ("float('nan')", float("nan"))):
        r = []
        for nome in ("val_t", "val_v"):
            try:
                db[nome].insert_one({"x": x})
                r.append("aceite")
            except WriteError:
                r.append("rejeitado")
        p(f"{rot:<28} {tipo_de(x):<14} {r[0]:<11} {r[1]:<18}")

    JS = f"""
const d = db.getSiblingDB("{BD_TESTE}");
const casos = [["100", 100], ["100.0", 100.0], ["100.5", 100.5], ["Double(100)", Double(100)],
               ["85", 85], ["85.0", 85.0], ["Int32(85)", Int32(85)], ["2579549000", 2579549000],
               ["Long(\\"2579549000\\")", Long("2579549000")]];
for (const [nome, x] of casos) {{
  d.tipos.deleteMany({{}});
  d.tipos.insertOne({{x: x}});
  const tipo = d.tipos.aggregate([{{$project: {{_id: 0, k: {{$type: "$x"}}}}}}]).toArray()[0].k;
  const r = [];
  for (const c of ["val_t", "val_v"]) {{
    try {{ d.getCollection(c).insertOne({{x: x}}); r.push("aceite"); }} catch (e) {{ r.push("rejeitado"); }}
  }}
  print([nome, tipo, r[0], r[1]].join("|"));
}}
print("versao_mongosh|" + version());
"""
    candidatos = ([shlex.split(os.environ["MONGOSH"])] if os.environ.get("MONGOSH") else
                  [["mongosh"], ["podman", "exec", "-i", "mongodb", "mongosh"],
                   ["docker", "exec", "-i", "mongodb", "mongosh"]])
    saida = None
    for cmd in candidatos:
        try:
            r = subprocess.run(cmd + ["--quiet", "--eval", JS], capture_output=True, text=True, timeout=120)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
        if r.returncode == 0 and "versao_mongosh|" in r.stdout:
            saida = r.stdout
            break
    if saida is None:
        p("\nmongosh não encontrado: parte E (mongosh) saltada.")
    else:
        linhas = [l.split("|") for l in saida.strip().splitlines() if "|" in l]
        p(f"\n{'mongosh ' + linhas[-1][1] + ': literal':<28} {'tipo gravado':<14} {'como t':<11} {'como value_1000usd':<18}")
        for nome, tipo, rt, rv in linhas[:-1]:
            p(f"{nome:<28} {tipo:<14} {rt:<11} {rv:<18}")
finally:
    cli.drop_database(BD_TESTE)
    p(f"\nBase temporária {BD_TESTE} apagada. Tempo total: {time.time() - t_inicio:.0f} s")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
