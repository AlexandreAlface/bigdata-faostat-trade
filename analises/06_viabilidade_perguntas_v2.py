"""Viabilidade das perguntas v2 (pandemia, dependência de fornecedor único, guerra na Ucrânia).

1. Produtos disponíveis para trigo, milho, arroz e girassol (pesquisa por nome).
2. Anos em que Ucrânia e Rússia declararam (2018–2024) e nº de parceiros que declaram comércio com elas.
3. Nº de países que declaram importações de trigo / milho / arroz por ano (base da pergunta de dependência).
Só contagens; não se calculam valores nem quotas.

Uso: .venv/bin/python analises/06_viabilidade_perguntas_v2.py
Saída: resultados/06_viabilidade_perguntas_v2.txt
"""
import os
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "06_viabilidade_perguntas_v2.txt")

con = duckdb.connect()
con.execute(f"CREATE VIEW t AS SELECT * FROM read_parquet('{PQ}') WHERE element LIKE '%value'")
out = []


def q(titulo, sql):
    out.append(f"\n== {titulo}\n" + con.execute(sql).df().to_string(index=False))


q("1. Produtos de trigo, milho, arroz e girassol", """
  SELECT item_code, any_value(item) AS item, count(*) AS registos_valor FROM t
  WHERE regexp_matches(lower(item), 'wheat|maize|rice|sunflower') GROUP BY 1 ORDER BY 2""")

q("2. Ucrânia e Rússia: declararam? quantos parceiros declaram comércio com elas?", """
  WITH paises AS (SELECT DISTINCT partner_code AS c, partner AS pais FROM t
                  WHERE partner IN ('Ukraine', 'Russian Federation')),
  anos AS (SELECT range AS year FROM range(2018, 2025))
  SELECT pais, anos.year AS ano,
    (SELECT count(*) > 0 FROM t WHERE reporter_code = c AND t.year = anos.year) AS declarou,
    (SELECT count(DISTINCT reporter_code) FROM t WHERE partner_code = c AND t.year = anos.year) AS parceiros_declaram
  FROM paises CROSS JOIN anos ORDER BY 1, 2""")

q("3. Nº de países que declaram importar cada cereal (Import value), por ano", """
  PIVOT (SELECT year, CASE WHEN lower(item) LIKE '%wheat%' THEN 'trigo'
                           WHEN lower(item) LIKE '%maize%' THEN 'milho'
                           ELSE 'arroz' END AS cereal, reporter_code
         FROM t WHERE element = 'Import value' AND year BETWEEN 2015 AND 2024
           AND item_code IN (15, 56, 27, 28, 29, 30, 31, 32))
  ON cereal USING count(DISTINCT reporter_code) ORDER BY year""")

open(OUT, "w").write("\n".join(out).lstrip() + "\n")
print("\n".join(out))
