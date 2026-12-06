"""Factos para as perguntas da T3.7 (script de preparação): não é o script de preparação, só mede o que as
perguntas de modelacao/T3.7_preparacao.md precisam.

  A. O que há para limpar no Parquet: apóstrofos (M49, CPC), unidades (1000 An), flags, falhas de conversão do
     script 01, valores nulos.
  B. Tempo de cada passo da preparação do B2 inteiro, sem MongoDB (indicativo, uma corrida):
       B1. DuckDB: uma linha por documento + ano (as 5 unidades lado a lado, 1000 An x 1000);
       B2. Python: agrupar essas linhas em documentos (como os scripts 17 e 18);
       B3. alternativa: o DuckDB agrupa (lista de structs por documento) e o Python só tira os nulos e converte tipos;
       B4. tamanho de um ficheiro intermédio (para separar preparação e carga): as linhas de B1 e os documentos de
           B3 escritos em Parquet;
       B5. que tipos o Python recebe ao ler esse ficheiro (com e sem conversão no DuckDB) e num JSON do Python.
  C. Num MongoDB local (base temporária `t37_teste_preparacao`, apagada no fim), com uma amostra do B2 (~1% por hash
     da chave), o validador da D11 e o índice único:
       C1. correr duas vezes a mesma carga inicial com insert_many (ordered=False);
       C2. fazer chegar 2024 (load_id 2) depois de 1986–2023 (load_id 1), com três formas de escrever a atualização,
           cada uma corrida duas vezes, e comparar o resultado com o esperado a partir do Parquet:
             F0 $push com upsert (rejeitada na D2: só como referência);
             F1 uma atualização com pipeline: years = $concatArrays($filter(years sem 2024), [entrada 2024]), upsert;
             F2 duas operações: $pull do ano 2024 e depois $push com upsert;
       C3. quantas entradas uma marcação de soft delete apanharia se "não tocada pela última carga" não se
           limitasse aos anos que essa carga traz;
       C4. o que o validador faz com um campo a null (o que um struct do DuckDB dá quando falta uma medida);
       C5. carga inicial numa coleção vazia: insert_many vs a forma F1 (tempo, 3 repetições alternadas).
  D. Bases que já existem no MongoDB local (para escolher um nome).

Memória do DuckDB: variável DUCKDB_MEMORY_LIMIT (por omissão 12GB; numa máquina com 8 GB, ex.: 4GB).
Uso: .venv/bin/python analises/20_factos_preparacao.py   (precisa do MongoDB em 127.0.0.1:27017)
Saída: resultados/20_factos_preparacao.txt
"""
import copy
import datetime
import json
import os
import shutil
import tempfile
import time

import duckdb
from pymongo import MongoClient, UpdateOne
from pymongo.errors import BulkWriteError, WriteError

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
VAL = os.path.join(BASE, "modelacao", "T3.5_propostas", "AlexandreAlface_validadores.json")
OUT = os.path.join(BASE, "resultados", "20_factos_preparacao.txt")
BD_TESTE = "t37_teste_preparacao"
CHAVE = [("partner_code", 1), ("flow", 1), ("reporter_code", 1), ("item_code", 1)]
LOTE = 5_000
MiB = 1024 * 1024

out = []


def p(s=""):
    out.append(s)
    print(s, flush=True)


with open(VAL, encoding="utf-8") as f:
    v = json.load(f)
VALIDADOR_B2 = {"$and": [{"$jsonSchema": v["b2"]["$jsonSchema"]}, v["b2_expr"]]}

con = duckdb.connect()
con.execute(f"SET memory_limit='{os.environ.get('DUCKDB_MEMORY_LIMIT', '12GB')}'")
tmp = tempfile.mkdtemp(prefix="t37_")
t_inicio = time.time()
p(f"Corrido em {datetime.date.today().isoformat()}; DuckDB {duckdb.__version__}")

COLS = "r, p, i, s, y, v, fv, t, ft, cab, fcab, no, fno"
SQL_E = f"""
  SELECT reporter_code AS r, partner_code AS p, item_code AS i, split_part(element, ' ', 1) AS s, year AS y,
         max(value) FILTER (WHERE unit = '1000 USD') AS v,  max(flag) FILTER (WHERE unit = '1000 USD') AS fv,
         max(value) FILTER (WHERE unit = 't')        AS t,  max(flag) FILTER (WHERE unit = 't')        AS ft,
         coalesce(max(value) FILTER (WHERE unit = 'An'), 1000 * max(value) FILTER (WHERE unit = '1000 An')) AS cab,
         coalesce(max(flag) FILTER (WHERE unit = 'An'), max(flag) FILTER (WHERE unit = '1000 An')) AS fcab,
         max(value) FILTER (WHERE unit = 'No')       AS no, max(flag) FILTER (WHERE unit = 'No')       AS fno
  FROM read_parquet('{PQ}') {{onde}} GROUP BY ALL"""


def entrada(y, v, fv, t, ft, cab, fcab, no, fno, load_id):
    qd = {}
    if t is not None:
        qd["t"] = float(t)
    if cab is not None:
        qd["head"] = int(cab)
    if no is not None:
        qd["number"] = int(no)
    ent = {"year": int(y), "quantity": qd, "value_1000usd": int(v)}
    for campo, x, fx in (("flag_value", v, fv), ("flag_t", t, ft), ("flag_head", cab, fcab), ("flag_number", no, fno)):
        if x is not None and fx != "A":
            ent[campo] = fx
    ent["load_id"] = load_id
    return ent


def agrupar(linhas, load_id):
    """linhas ordenadas por (r, p, i, s, y) -> documentos B2"""
    docs, atual, chave_atual = [], None, None
    for (r, pc, ic, s, y, *resto) in linhas:
        if (r, pc, ic, s) != chave_atual:
            chave_atual = (r, pc, ic, s)
            atual = {"reporter_code": int(r), "partner_code": int(pc), "item_code": int(ic), "flow": s, "years": []}
            docs.append(atual)
        atual["years"].append(entrada(y, *resto, load_id))
    return docs


try:
    # ---------------- A. O que há para limpar ----------------
    p("\n######## A. O que há para limpar no Parquet (52.410.630 linhas)")
    q = con.execute(f"""SELECT count(*),
        count(*) FILTER (WHERE reporter_m49_raw LIKE '''%'), count(*) FILTER (WHERE partner_m49_raw LIKE '''%'),
        count(*) FILTER (WHERE item_cpc_raw LIKE '''%'),
        count(DISTINCT reporter_m49_raw), count(DISTINCT item_cpc_raw),
        count(*) FILTER (WHERE value IS NULL), count(*) FILTER (WHERE flag IS NULL),
        count(*) FILTER (WHERE cast_fail_codes OR cast_fail_value),
        count(*) FILTER (WHERE value <> round(value) AND unit <> 't')
      FROM read_parquet('{PQ}')""").fetchall()[0]
    p(f"linhas: {q[0]:,}; M49 do declarante com apóstrofo: {q[1]:,}; M49 do parceiro: {q[2]:,}; CPC: {q[3]:,}")
    p(f"valores distintos: M49 do declarante {q[4]:,}; CPC {q[5]:,}")
    p(f"value nulo: {q[6]:,}; flag nula: {q[7]:,}; linhas com falha de conversão no script 01: {q[8]:,}")
    p(f"valores não inteiros fora das toneladas (1000 USD, An, 1000 An, No): {q[9]:,}")
    ex = con.execute(f"""SELECT DISTINCT reporter_m49_raw, item_cpc_raw FROM read_parquet('{PQ}')
                         WHERE reporter_code = 174 AND item_code = 15 LIMIT 1""").fetchall()[0]
    p(f"exemplo (Portugal, Wheat): M49 {ex[0]!r}, CPC {ex[1]!r}")
    p("\nlinhas por unidade e flag:")
    p(f"{'unidade':<10} {'linhas':>12} {'A':>12} {'E':>9} {'I':>9} {'X':>9} {'1000 An não inteiro':>20}")
    for u, n, a, e, i, x, ni in con.execute(f"""SELECT unit, count(*),
            count(*) FILTER (WHERE flag = 'A'), count(*) FILTER (WHERE flag = 'E'),
            count(*) FILTER (WHERE flag = 'I'), count(*) FILTER (WHERE flag = 'X'),
            count(*) FILTER (WHERE unit = '1000 An' AND value <> round(value))
          FROM read_parquet('{PQ}') GROUP BY unit ORDER BY 2 DESC""").fetchall():
        p(f"{u:<10} {n:>12,} {a:>12,} {e:>9,} {i:>9,} {x:>9,} {ni:>20,}")
    q = con.execute(f"""SELECT count(*), count(*) FILTER (WHERE (1000 * value) <> round(1000 * value))
                        FROM read_parquet('{PQ}') WHERE unit = '1000 An'""").fetchall()[0]
    p(f"1000 An x 1000 não inteiro: {q[1]:,} de {q[0]:,}")

    # ---------------- B. Tempo de cada passo (B2 inteiro, sem MongoDB) ----------------
    p("\n######## B. Passos da preparação do B2 inteiro, sem MongoDB (tempos indicativos, uma corrida)")
    t = time.time()
    con.execute("CREATE TABLE e AS " + SQL_E.format(onde=""))
    t_b1 = time.time() - t
    n_e = con.execute("SELECT count(*) FROM e").fetchall()[0][0]
    p(f"B1 DuckDB, linhas -> uma linha por documento + ano: {n_e:,} linhas em {t_b1:.1f} s")

    t = time.time()
    n_docs, n_ent = 0, 0
    leitor = con.sql(f"SELECT {COLS} FROM e ORDER BY r, p, i, s, y").to_arrow_reader(1_000_000)
    resto_doc = []
    for bloco in leitor:
        d = bloco.to_pydict()
        linhas = resto_doc + list(zip(*(d[c] for c in COLS.split(", "))))
        # o último documento do bloco pode continuar no bloco seguinte
        ultima = linhas[-1][:4]
        k = len(linhas)
        while k > 0 and linhas[k - 1][:4] == ultima:
            k -= 1
        docs = agrupar(linhas[:k], 1)
        resto_doc = linhas[k:]
        n_docs += len(docs)
        n_ent += sum(len(x["years"]) for x in docs)
    docs = agrupar(resto_doc, 1)
    n_docs += len(docs)
    n_ent += sum(len(x["years"]) for x in docs)
    t_b2 = time.time() - t
    p(f"B2 Python agrupa (ORDER BY no DuckDB + ciclo em Python): {n_docs:,} documentos, {n_ent:,} anos, {t_b2:.1f} s")

    t = time.time()
    f_docs = os.path.join(tmp, "b2_documentos.parquet")
    con.execute(f"""COPY (SELECT r, p, i, s,
                       list(struct_pack(y, v, fv, t, ft, cab, fcab, no, fno) ORDER BY y) AS anos
                     FROM e GROUP BY r, p, i, s) TO '{f_docs}' (FORMAT parquet)""")
    t_b3a = time.time() - t
    t = time.time()
    n3, n3e = 0, 0
    lr = duckdb.connect()
    lr.execute(f"SET memory_limit='{os.environ.get('DUCKDB_MEMORY_LIMIT', '12GB')}'")
    for bloco in lr.sql(f"SELECT * FROM '{f_docs}'").to_arrow_reader(200_000):
        for row in bloco.to_pylist():
            doc = {"reporter_code": int(row["r"]), "partner_code": int(row["p"]), "item_code": int(row["i"]),
                   "flow": row["s"],
                   "years": [entrada(a["y"], a["v"], a["fv"], a["t"], a["ft"], a["cab"], a["fcab"], a["no"], a["fno"], 1)
                             for a in row["anos"]]}
            n3 += 1
            n3e += len(doc["years"])
    lr.close()
    t_b3b = time.time() - t
    p(f"B3 alternativa: DuckDB agrupa em listas e escreve Parquet {t_b3a:.1f} s; Python lê e tira nulos/converte "
      f"{t_b3b:.1f} s ({n3:,} documentos, {n3e:,} anos)")

    t = time.time()
    f_e = os.path.join(tmp, "b2_linhas.parquet")
    con.execute(f"COPY e TO '{f_e}' (FORMAT parquet)")
    t_b4 = time.time() - t
    p(f"B4 ficheiro intermédio em Parquet: linhas de B1 {os.path.getsize(f_e) / MiB:,.1f} MiB ({t_b4:.1f} s); "
      f"documentos de B3 {os.path.getsize(f_docs) / MiB:,.1f} MiB (Parquet de origem: {os.path.getsize(PQ) / MiB:,.1f} MiB)")

    # B5: os tipos sobrevivem ao ficheiro intermédio?
    p("\nB5 tipos num ficheiro intermédio Parquet (o que o Python recebe ao ler)")
    tipos_b3 = duckdb.sql(f"SELECT anos[1] AS a FROM '{f_docs}' LIMIT 1").fetchall()[0][0]
    p(f"  B3 sem conversão (valores double, como no Parquet de origem): "
      + ", ".join(f"{k}={type(x).__name__}" for k, x in tipos_b3.items() if k in ("y", "v", "t", "cab")))
    f_tip = os.path.join(tmp, "b2_tipado.parquet")
    con.execute(f"""COPY (SELECT r, p, i, s, list(struct_pack(y := y::INTEGER, v := v::BIGINT, t := t::DOUBLE,
                       cab := cab::BIGINT, no := no::BIGINT) ORDER BY y) AS anos
                     FROM e WHERE r = 174 AND i = 15 GROUP BY r, p, i, s) TO '{f_tip}' (FORMAT parquet)""")
    tip = duckdb.sql(f"SELECT a FROM (SELECT unnest(anos) AS a FROM '{f_tip}') WHERE a.t = round(a.t) LIMIT 1").fetchall()[0][0]
    p(f"  com conversão no DuckDB antes de escrever (Portugal, Wheat; um ano com t inteiro = {tip['t']!r}): "
      + ", ".join(f"{k}={type(x).__name__}" for k, x in tip.items() if k in ("y", "v", "t")))
    p(f"  JSON do Python: json.dumps({{'t': 100.0, 'v': 85}}) = {json.dumps({'t': 100.0, 'v': 85})}; "
      f"lido de volta: {json.loads(json.dumps({'t': 100.0, 'v': 85}))!r}")

    # ---------------- C. Carga inicial e carga anual (amostra) ----------------
    p("\n######## C. Carga inicial e chegada de 2024 numa amostra do B2 (MongoDB local, validador e índice único da D11)")
    cli = MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=3000)
    p(f"MongoDB {cli.server_info()['version']}")
    assert BD_TESTE not in cli.list_database_names(), "a base de teste já existe; não se mexe nela"
    db = cli[BD_TESTE]
    amostra = "WHERE hash(r, p, i, s) % 100 = 0"
    inicial = agrupar(con.execute(f"SELECT {COLS} FROM e {amostra} AND y <= 2023 ORDER BY r, p, i, s, y").fetchall(), 1)
    ano_novo = agrupar(con.execute(f"SELECT {COLS} FROM e {amostra} AND y = 2024 ORDER BY r, p, i, s, y").fetchall(), 2)
    esperado = {(d["reporter_code"], d["partner_code"], d["item_code"], d["flow"]): d["years"]
                for d in agrupar(con.execute(f"SELECT {COLS} FROM e {amostra} ORDER BY r, p, i, s, y").fetchall(), 0)}
    chaves_ini = {(d["reporter_code"], d["partner_code"], d["item_code"], d["flow"]) for d in inicial}
    n_criar = sum(1 for d in ano_novo if (d["reporter_code"], d["partner_code"], d["item_code"], d["flow"]) not in chaves_ini)
    p(f"amostra: 1986–2023 = {len(inicial):,} documentos, {sum(len(d['years']) for d in inicial):,} anos; "
      f"2024 = {len(ano_novo):,} documentos ({len(ano_novo) - n_criar:,} já existem, {n_criar:,} novos); "
      f"esperado no fim: {len(esperado):,} documentos, {sum(len(x) for x in esperado.values()):,} anos")

    def criar(nome):
        db.drop_collection(nome)
        col = db.create_collection(nome, validator=VALIDADOR_B2, validationLevel="strict", validationAction="error")
        col.create_index(CHAVE, unique=True, name="chave_unica")
        return col

    def inserir(col, docs):
        ok, erros, codigos = 0, 0, {}
        for k in range(0, len(docs), LOTE):
            try:
                ok += len(col.insert_many(copy.deepcopy(docs[k:k + LOTE]), ordered=False).inserted_ids)
            except BulkWriteError as e:
                ok += e.details["nInserted"]
                erros += len(e.details["writeErrors"])
                for w in e.details["writeErrors"]:
                    codigos[w["code"]] = codigos.get(w["code"], 0) + 1
        return ok, erros, codigos

    def estado(col):
        r = next(col.aggregate([{"$facet": {
            "docs": [{"$count": "n"}],
            "anos": [{"$unwind": "$years"}, {"$count": "n"}],
            "a2024": [{"$unwind": "$years"}, {"$match": {"years.year": 2024}}, {"$count": "n"}],
            "rep": [{"$project": {"d": {"$subtract": [{"$size": "$years"}, {"$size": {"$setUnion": ["$years.year"]}}]}}},
                    {"$match": {"d": {"$gt": 0}}}, {"$count": "n"}]}}]))
        n = {k: (r[k][0]["n"] if r[k] else 0) for k in r}
        difere = 0
        for d in col.find({}, {"_id": 0}):
            k = (d["reporter_code"], d["partner_code"], d["item_code"], d["flow"])
            obtido = sorted(({x: y for x, y in a.items() if x != "load_id"} for a in d["years"]), key=lambda a: a["year"])
            exp = [{x: y for x, y in a.items() if x != "load_id"} for a in esperado.get(k, [])]
            difere += obtido != exp
        return (f"{n['docs']:,} documentos, {n['anos']:,} anos ({n['a2024']:,} de 2024), "
                f"{n['rep']:,} documentos com um ano repetido, {difere:,} diferentes do esperado")

    # C1
    p("\n-- C1. A mesma carga inicial (1986–2023, insert_many ordered=False) corrida duas vezes")
    col = criar("c1")
    for vez in (1, 2):
        t = time.time()
        ok, erros, cod = inserir(col, inicial)
        p(f"corrida {vez}: inseridos {ok:,}; recusados {erros:,} (códigos de erro: {cod or '-'}); "
          f"{time.time() - t:.2f} s; na coleção: {col.count_documents({}):,}")

    # C2
    p("\n-- C2. Chegada de 2024 (load_id 2) depois de 1986–2023 (load_id 1); cada forma corrida duas vezes")

    def filtro(d):
        return {k: d[k] for k, _ in CHAVE}

    def ops_f0(d):
        return [UpdateOne(filtro(d), {"$push": {"years": {"$each": d["years"]}}}, upsert=True)]

    def ops_f1(d):
        anos_novos = [a["year"] for a in d["years"]]
        return [UpdateOne(filtro(d), [{"$set": {"years": {"$concatArrays": [
            {"$filter": {"input": {"$ifNull": ["$years", []]}, "as": "a",
                         "cond": {"$not": [{"$in": ["$$a.year", anos_novos]}]}}},
            {"$literal": d["years"]}]}}}], upsert=True)]

    def ops_f2(d):
        anos_novos = [a["year"] for a in d["years"]]
        return [UpdateOne(filtro(d), {"$pull": {"years": {"year": {"$in": anos_novos}}}}),
                UpdateOne(filtro(d), {"$push": {"years": {"$each": d["years"]}}}, upsert=True)]

    FORMAS = [("F0 $push com upsert (rejeitada na D2)", ops_f0),
              ("F1 pipeline: $filter + $concatArrays, upsert", ops_f1),
              ("F2 $pull e depois $push com upsert (2 operações)", ops_f2)]
    for nome, fazer in FORMAS:
        col = criar("c2")
        inserir(col, inicial)
        p(f"\n{nome}")
        for vez in (1, 2):
            ops = [o for d in ano_novo for o in fazer(copy.deepcopy(d))]
            t = time.time()
            criados = modificados = recusados = 0
            pos, exemplo = 0, None
            while pos < len(ops):  # ordered=True: pára no 1.º erro; regista-o e continua na operação seguinte
                try:
                    r = col.bulk_write(ops[pos:pos + LOTE], ordered=True)
                    criados += r.upserted_count
                    modificados += r.modified_count
                    pos += LOTE
                except BulkWriteError as e:
                    w = e.details["writeErrors"][0]
                    criados += e.details["nUpserted"]
                    modificados += e.details["nModified"]
                    recusados += 1
                    if exemplo is None:
                        f = w["op"]["q"]
                        atual = col.find_one(f, {"_id": 0, "years.year": 1})
                        exemplo = (f"  1.º erro: {w['errmsg'][:60]}; operação {list(w['op']['u'])[0]} em {f}; "
                                   f"anos do documento antes dela: {[a['year'] for a in atual['years']]}")
                    pos += w["index"] + 1
            if exemplo:
                p(exemplo)
            p(f"  corrida {vez}: {time.time() - t:.2f} s; criados {criados:,}, modificados {modificados:,}, "
              f"recusados {recusados:,} -> {estado(col)}")

    # C5
    p("\n-- C5. Carga inicial (1986–2023) numa coleção vazia: insert_many vs a forma F1 (upsert com pipeline); "
      "3 repetições alternadas")
    tempos = {"insert_many": [], "F1": []}
    for rep in range(3):
        for forma in (("insert_many", "F1") if rep % 2 == 0 else ("F1", "insert_many")):
            col = criar("c5")
            t = time.time()
            if forma == "insert_many":
                inserir(col, inicial)
            else:
                ops = [o for d in inicial for o in ops_f1(copy.deepcopy(d))]
                for k in range(0, len(ops), LOTE):
                    col.bulk_write(ops[k:k + LOTE], ordered=False)
            tempos[forma].append(time.time() - t)
            if rep == 0:
                p(f"  {forma}: {col.count_documents({}):,} documentos")
    for forma, ts in tempos.items():
        p(f"  {forma}: mediana {sorted(ts)[1]:.2f} s {[round(x, 2) for x in ts]}")

    # C3
    p("\n-- C3. Soft delete depois da chegada de 2024 (estado da F1)")
    col = criar("c3")
    inserir(col, inicial)
    col.bulk_write([o for d in ano_novo for o in ops_f1(copy.deepcopy(d))], ordered=True)
    r = next(col.aggregate([{"$unwind": "$years"}, {"$group": {
        "_id": None, "total": {"$sum": 1},
        "nao_2": {"$sum": {"$cond": [{"$ne": ["$years.load_id", 2]}, 1, 0]}},
        "nao_2_2024": {"$sum": {"$cond": [{"$and": [{"$ne": ["$years.load_id", 2]}, {"$eq": ["$years.year", 2024]}]}, 1, 0]}}}}]))
    p(f"entradas: {r['total']:,}; com load_id ≠ 2 (não tocadas pela carga 2): {r['nao_2']:,}; "
      f"dessas, do ano que a carga 2 trouxe (2024): {r['nao_2_2024']:,}")

    # C4
    p("\n-- C4. Validador com um campo a null (struct do DuckDB sem a medida)")
    col = criar("c4")
    base_doc = copy.deepcopy(inicial[0])
    for rot, mexe in (("quantity.t = null", lambda a: a["quantity"].update(t=None)),
                      ("flag_value = null", lambda a: a.update(flag_value=None)),
                      ("quantity.head = null", lambda a: a["quantity"].update(head=None))):
        d = copy.deepcopy(base_doc)
        mexe(d["years"][0])
        try:
            col.insert_one(d)
            res = "aceite"
            col.delete_many({})
        except WriteError:
            res = "rejeitado"
        p(f"{rot}: {res}")

    # D
    p("\n######## D. Bases no MongoDB local (antes de criar a de teste)")
    p(", ".join(x for x in cli.list_database_names() if x != BD_TESTE))
finally:
    try:
        cli.drop_database(BD_TESTE)
        p(f"\nBase temporária {BD_TESTE} apagada.")
    except NameError:
        pass
    con.close()
    shutil.rmtree(tmp, ignore_errors=True)
    p(f"Tempo total: {time.time() - t_inicio:.0f} s")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
