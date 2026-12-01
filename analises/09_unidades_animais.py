"""Produtos medidos em cabeças (animais vivos): que unidades usam os países e quanto pesam para Portugal.

Objetivo: decidir se os animais vivos podem entrar no ranking top 5 (feito "na unidade do produto")
ou se têm de ser excluídos da P2.
1. Para cada produto com quantidade em cabeças (An / 1000 An / No): unidades usadas nas exportações
   (2000–2023) e nº de declarantes por unidade.
2. Peso desses produtos nas exportações de Portugal (valor, média 2000–2023).

Uso: .venv/bin/python analises/09_unidades_animais.py
Saída: resultados/09_unidades_animais.txt
"""
import os
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "09_unidades_animais.txt")
PT = 174

con = duckdb.connect()
con.execute(f"""CREATE VIEW t AS SELECT * FROM read_parquet('{PQ}')
               WHERE year BETWEEN 2000 AND 2023 AND reporter_code <> partner_code""")
con.execute("""CREATE TEMP TABLE cab AS SELECT DISTINCT item_code FROM t
               WHERE element = 'Export quantity' AND unit IN ('An', '1000 An', 'No')""")
out = []


def q(titulo, sql):
    out.append(f"\n== {titulo}\n" + con.execute(sql).df().to_string(index=False))


q("1. Produtos com quantidade em cabeças: unidades usadas nas exportações e nº de declarantes", """
  SELECT item_code, any_value(item) AS item, unit, count(DISTINCT reporter_code) AS declarantes, count(*) AS registos
  FROM t WHERE element = 'Export quantity' AND item_code IN (SELECT item_code FROM cab)
  GROUP BY item_code, unit ORDER BY item, unit""")

q("2. Peso destes produtos nas exportações de Portugal (Export value, 2000–2023)", f"""
  SELECT round(sum(CASE WHEN item_code IN (SELECT item_code FROM cab) THEN value ELSE 0 END)) AS animais_1000usd,
         round(sum(value)) AS total_1000usd,
         round(100.0 * sum(CASE WHEN item_code IN (SELECT item_code FROM cab) THEN value ELSE 0 END) / sum(value), 2) AS pct
  FROM t WHERE reporter_code = {PT} AND element = 'Export value'""")

open(OUT, "w").write("\n".join(out).lstrip() + "\n")
print("\n".join(out))
