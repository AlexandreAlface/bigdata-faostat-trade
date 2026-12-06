"""Revisão da T3.5, ponto 6: margem dos campos inteiros do B2 até ao limite do int32 (2.147.483.647).

Parte A (DuckDB, sobre o Parquet): para cada campo inteiro da D11 — `value_1000usd` (1000 USD), `quantity.head`
  (An, ou 1000 An x 1000) e `quantity.number` (No) — o maior valor de uma entrada de ano (o que fica guardado num
  campo), o fluxo onde está, a percentagem do limite, o maior valor de cada ano e a série do fluxo com o máximo.
Parte B (MongoDB local, base temporária `t35_teste_somas`, apagada no fim): o que o $sum devolve quando a soma de
  valores int32 passa o limite do int32 (o tipo guardado limita cada valor, não as somas das consultas).

Memória do DuckDB: variável DUCKDB_MEMORY_LIMIT (por omissão 12GB).
Uso: .venv/bin/python analises/19_margem_inteiros.py
Saída: resultados/19_margem_inteiros.txt
"""
import os

import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "19_margem_inteiros.txt")
INT32_MAX = 2**31 - 1

out = []


def p(s=""):
    out.append(s)
    print(s, flush=True)


con = duckdb.connect()
con.execute(f"SET memory_limit='{os.environ.get('DUCKDB_MEMORY_LIMIT', '12GB')}'")
con.execute(f"""CREATE TABLE e AS
  SELECT reporter_code AS r, reporter AS rn, partner_code AS p, partner AS pn, item_code AS i, item AS iname,
         split_part(element, ' ', 1) AS s, year AS y,
         max(value) FILTER (WHERE unit = '1000 USD') AS value_1000usd,
         coalesce(max(value) FILTER (WHERE unit = 'An'), 1000 * max(value) FILTER (WHERE unit = '1000 An')) AS head,
         max(value) FILTER (WHERE unit = 'No') AS number
  FROM read_parquet('{PQ}') GROUP BY ALL""")

p(f"Limite do int32: {INT32_MAX:,}")
p("\n######## A. Maior valor guardado em cada campo inteiro (uma entrada de ano do B2)")
for campo in ("value_1000usd", "head", "number"):
    r, rn, pc, pn, i, iname, s, y, v = con.execute(f"""
        SELECT r, rn, p, pn, i, iname, s, y, {campo} FROM e WHERE {campo} IS NOT NULL
        ORDER BY {campo} DESC LIMIT 1""").fetchone()
    p(f"\n== {campo}: máximo {v:,.0f} = {100 * v / INT32_MAX:.1f}% do limite "
      f"(teria de crescer {INT32_MAX / v:.2f}x para o passar)")
    p(f"   fluxo: {rn} ({r}) <- {s} -> {pn} ({pc}), produto {iname} ({i}), ano {y}")
    serie = con.execute(f"""SELECT y, {campo} FROM e WHERE r = {r} AND p = {pc} AND i = {i} AND s = '{s}'
                            AND {campo} IS NOT NULL ORDER BY y""").fetchall()
    p("   série desse fluxo: " + "; ".join(f"{a}: {x:,.0f}" for a, x in serie))
    por_ano = con.execute(f"""SELECT y, max({campo}) FROM e WHERE {campo} IS NOT NULL GROUP BY y ORDER BY y""").fetchall()
    p("   maior valor de cada ano: " + "; ".join(f"{a}: {x:,.0f}" for a, x in por_ano))
    n_acima = con.execute(f"SELECT count(*) FROM e WHERE {campo} > {INT32_MAX}").fetchone()[0]
    p(f"   entradas acima do limite: {n_acima:,}")

# ---------------- B. $sum acima do int32 ----------------
p("\n######## B. $sum de valores int32 cuja soma passa o limite (MongoDB, base temporária)")
try:
    from pymongo import MongoClient

    cli = MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=3000)
    BD = "t35_teste_somas"
    assert BD not in cli.list_database_names(), "a base de teste já existe; não se mexe nela"
    try:
        c = cli[BD]["s"]
        c.insert_many([{"v": 2_000_000_000}, {"v": 2_000_000_000}])
        tipos = [d["k"] for d in c.aggregate([{"$project": {"_id": 0, "k": {"$type": "$v"}}}])]
        r = next(c.aggregate([{"$group": {"_id": None, "soma": {"$sum": "$v"}}},
                              {"$project": {"_id": 0, "soma": 1, "tipo": {"$type": "$soma"}}}]))
        p(f"MongoDB {cli.server_info()['version']}: valores guardados como {tipos}; "
          f"$sum = {r['soma']:,} ({r['tipo']})")
    finally:
        cli.drop_database(BD)
except Exception as erro:  # sem MongoDB: a parte A não depende disto
    p(f"Parte B saltada: {type(erro).__name__}: {str(erro)[:150]}")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
