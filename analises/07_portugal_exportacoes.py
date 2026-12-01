"""Exportações agrícolas de Portugal: que produtos pesam mais e em que nichos Portugal tem quota mundial alta.

1. A cortiça existe nos dados? (pesquisa por nome)
2. Top produtos exportados por Portugal (Export value declarado por Portugal), média 2019–2023.
3. "Nichos": produtos com maior quota de Portugal nas exportações mundiais (média 2019–2023),
   com exportações mundiais do produto >= 50 milhões USD/ano para excluir produtos residuais.
   Mundo = soma das exportações declaradas por todos os declarantes (lado exportador, FOB).
   Limitação: países que não declaram (ex.: Rússia 2022–2023) não entram no total mundial.
2024 excluído por estar incompleto (ver resultados/02_por_ano.csv).

Uso: .venv/bin/python analises/07_portugal_exportacoes.py
Saída: resultados/07_portugal_exportacoes.txt
"""
import os
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "07_portugal_exportacoes.txt")
PT = 174
A0, A1 = 2019, 2023
N = A1 - A0 + 1

con = duckdb.connect()
con.execute(f"""CREATE VIEW x AS SELECT * FROM read_parquet('{PQ}')
               WHERE element = 'Export value' AND year BETWEEN {A0} AND {A1} AND reporter_code <> partner_code""")
out = []


def q(titulo, sql):
    out.append(f"\n== {titulo}\n" + con.execute(sql).df().to_string(index=False))


q("1. Produtos com 'cork' no nome (em toda a tabela de dados)", f"""
  SELECT DISTINCT item_code, item FROM read_parquet('{PQ}') WHERE lower(item) LIKE '%cork%'""")

q(f"2. Top 20 produtos exportados por Portugal (média anual {A0}–{A1}, milhares de USD)", f"""
  SELECT item_code, any_value(item) AS item, round(sum(value)/{N}) AS media_anual_1000usd,
         round(100.0*sum(value)/sum(sum(value)) OVER (), 1) AS pct_exportacoes_pt
  FROM x WHERE reporter_code = {PT} GROUP BY 1 ORDER BY 3 DESC LIMIT 20""")

q(f"3. Nichos: maior quota de Portugal nas exportações mundiais (média {A0}–{A1}; mundo >= 50 M USD/ano)", f"""
  WITH m AS (SELECT item_code, any_value(item) AS item, sum(value)/{N} AS mundo,
                    sum(CASE WHEN reporter_code = {PT} THEN value ELSE 0 END)/{N} AS pt
             FROM x GROUP BY 1),
  r AS (SELECT item_code, reporter_code, sum(value) AS v,
               rank() OVER (PARTITION BY item_code ORDER BY sum(value) DESC) AS posicao
        FROM x GROUP BY 1, 2)
  SELECT m.item_code, item, round(pt) AS pt_1000usd, round(mundo) AS mundo_1000usd,
         round(100*pt/mundo, 1) AS quota_pt_pct, r.posicao AS posicao_pt_no_mundo
  FROM m JOIN r ON r.item_code = m.item_code AND r.reporter_code = {PT}
  WHERE mundo >= 50000 ORDER BY quota_pt_pct DESC LIMIT 20""")

open(OUT, "w").write("\n".join(out).lstrip() + "\n")
print("\n".join(out))
