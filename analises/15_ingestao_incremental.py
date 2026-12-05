"""Carga incremental no modelo B2: quantos documentos cada ano novo cria e quantos altera (T3.3, D2).

Simula a chegada dos anos por ano de referência (com dados reais do único release): para cada ano Y, os documentos
B2 (declarante, parceiro, produto, sentido) com dados em Y dividem-se em
- "altera": o documento já existia (tem dados num ano anterior a Y) -> acrescenta-se o ano Y à lista `anos`;
- "cria":   o primeiro ano com dados é Y -> documento novo.
Mostra também quantos documentos já existentes ficam sem dados em Y (não são tocados).
Limite: é a história reconstruída a partir do release de 23/12/2025, não a sequência real de releases da FAO.

Uso: .venv/bin/python analises/15_ingestao_incremental.py
Saída: resultados/15_ingestao_incremental.txt
"""
import os
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "15_ingestao_incremental.txt")

con = duckdb.connect()
con.execute("SET memory_limit='12GB'")
# um registo por (documento B2, ano) com dados
con.execute(f"""CREATE TABLE doc_ano AS
  SELECT DISTINCT reporter_code, partner_code, item_code, split_part(element, ' ', 1) AS sentido, year
  FROM read_parquet('{PQ}')""")
con.execute("""CREATE TABLE doc AS
  SELECT reporter_code, partner_code, item_code, sentido, min(year) AS ano_min
  FROM doc_ano GROUP BY 1, 2, 3, 4""")

total = con.execute("SELECT count(*) FROM doc").fetchone()[0]
entradas = con.execute("SELECT count(*) FROM doc_ano").fetchone()[0]  # entradas da lista `anos`, somadas
linhas = con.execute("""
  SELECT a.year,
         count(*) AS tocados,
         sum((d.ano_min = a.year)::INT) AS cria,
         sum((d.ano_min < a.year)::INT) AS altera
  FROM doc_ano a JOIN doc d USING (reporter_code, partner_code, item_code, sentido)
  GROUP BY a.year ORDER BY a.year""").fetchall()
existentes = dict(con.execute("""
  SELECT y.year, count(*) FROM (SELECT DISTINCT year FROM doc_ano) y
  JOIN doc d ON d.ano_min < y.year GROUP BY y.year""").fetchall())

out = [f"== Documentos B2 no fim (release de 23/12/2025): {total:,}",
       f"Entradas de ano (soma do tamanho das listas `anos`): {entradas:,} "
       f"({entradas / total:.2f} por documento)", "",
       "Carga por ano de referência: ano Y chega em cima de todos os anos anteriores.",
       "existentes = documentos já criados antes de Y; sem dados em Y = existentes que Y não toca.", "",
       f"{'ano':>4} {'tocados':>10} {'cria':>10} {'altera':>10} {'% altera':>9} "
       f"{'existentes':>11} {'sem dados em Y':>15}"]
for ano, toc, cria, altera in linhas:
    ex = existentes.get(ano, 0)
    out.append(f"{ano:>4} {toc:>10,} {cria:>10,} {altera:>10,} {100 * altera / toc:>8.1f}% "
               f"{ex:>11,} {ex - altera:>15,}")

# Coleção derivada C (exportador, importador, produto, ano), mesma definição do script 12:
# o ano faz parte da chave -> um ano novo só cria/regenera os documentos C desse ano.
c_ano = con.execute("""
  WITH f AS (
    SELECT DISTINCT
           CASE WHEN sentido = 'Export' THEN reporter_code ELSE partner_code END AS exportador,
           CASE WHEN sentido = 'Export' THEN partner_code ELSE reporter_code END AS importador,
           item_code, year
    FROM doc_ano WHERE reporter_code <> partner_code)
  SELECT year, count(*) FROM f GROUP BY year ORDER BY year""").fetchall()
total_c = sum(n for _, n in c_ano)
out += ["", f"== Coleção C: documentos por ano (total {total_c:,}; script 12: 18.740.781)",
        "O ano faz parte da chave de C: um ano novo só toca os documentos C desse ano.", "",
        f"{'ano':>4} {'docs C':>10} {'% do total C':>13}"]
for ano, n in c_ano:
    out.append(f"{ano:>4} {n:>10,} {100 * n / total_c:>12.1f}%")

texto = "\n".join(out) + "\n"
with open(OUT, "w") as f:
    f.write(texto)
print(texto)
