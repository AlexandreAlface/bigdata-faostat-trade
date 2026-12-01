"""Viabilidade: azeitona/azeite de Portugal — há quantidade E valor para calcular um valor unitário (USD/t)?

Para os produtos de azeitona/azeite e para Portugal como exportador, conta por ano:
- se existe Export quantity (t) e Export value (1000 USD) na mesma observação (parceiro).
Não calcula valores unitários nem correlações: só verifica se os dados o permitem.
Nota: o dataset é de COMÉRCIO; não contém produção.

Uso: .venv/bin/python analises/08_viabilidade_azeite.py
Saída: resultados/08_viabilidade_azeite.txt
"""
import os
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "08_viabilidade_azeite.txt")
PT = 174

con = duckdb.connect()
con.execute(f"CREATE VIEW t AS SELECT * FROM read_parquet('{PQ}')")
out = []


def q(titulo, sql):
    out.append(f"\n== {titulo}\n" + con.execute(sql).df().to_string(index=False))


q("1. Produtos de azeitona/azeite nos dados", """
  SELECT item_code, any_value(item_cpc_raw) AS cpc, any_value(item) AS item, count(*) AS registos
  FROM t WHERE regexp_matches(lower(item), 'olive') GROUP BY 1 ORDER BY 1""")

q("2. Portugal exportador: por produto, anos com quantidade e valor emparelhados, e unidades", f"""
  WITH v AS (SELECT item_code, partner_code, year FROM t
             WHERE reporter_code = {PT} AND element = 'Export value'),
       qt AS (SELECT item_code, partner_code, year, unit FROM t
              WHERE reporter_code = {PT} AND element = 'Export quantity')
  SELECT v.item_code, (SELECT any_value(item) FROM t WHERE t.item_code = v.item_code) AS item,
         count(DISTINCT v.year) AS anos_com_valor,
         count(DISTINCT CASE WHEN qt.year IS NOT NULL THEN v.year END) AS anos_com_qtd_e_valor,
         min(v.year) AS ano_min, max(v.year) AS ano_max, string_agg(DISTINCT qt.unit, ',') AS unidades_qtd
  FROM v LEFT JOIN qt USING (item_code, partner_code, year)
  WHERE v.item_code IN (SELECT DISTINCT item_code FROM t WHERE regexp_matches(lower(item), 'olive'))
  GROUP BY 1 ORDER BY 1""")

open(OUT, "w").write("\n".join(out).lstrip() + "\n")
print("\n".join(out))
