"""Cobertura de declaração dos países BRICS (e EUA) ao longo do tempo.

Pergunta: uma análise "BRICS vs EUA" tem dados dos próprios países, ou depende das
declarações dos parceiros (dados espelhados)?
Para cada país e ano: o país declarou algum registo? quantos parceiros declararam comércio com ele?
A lista de países é uma escolha do grupo e a data de adesão de cada um tem de ser confirmada numa
fonte oficial; aqui só se procuram os nomes nos dados.

Uso: .venv/bin/python analises/05_cobertura_brics.py
Saída: resultados/05_cobertura_brics.txt
"""
import os
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "05_cobertura_brics.txt")

NOMES = ["Brazil", "Russian Federation", "India", "China, mainland", "South Africa", "Egypt",
         "Ethiopia", "Iran (Islamic Republic of)", "United Arab Emirates", "Saudi Arabia",
         "Indonesia", "United States of America"]
A0, A1 = 2000, 2024

con = duckdb.connect()
con.execute(f"CREATE VIEW t AS SELECT * FROM read_parquet('{PQ}') WHERE element LIKE '%value'")
out = []

encontrados = con.execute(f"""SELECT DISTINCT partner_code, partner FROM t
  WHERE partner IN ({",".join("'" + n.replace("'", "''") + "'" for n in NOMES)}) ORDER BY 2""").fetchall()
faltam = set(NOMES) - {n for _, n in encontrados}
out.append("== Países encontrados nos dados: " + ", ".join(f"{n} ({c})" for c, n in encontrados))
out.append("== Nomes não encontrados: " + (", ".join(sorted(faltam)) or "nenhum"))

codigos = ",".join(str(c) for c, _ in encontrados)
df = con.execute(f"""
  WITH anos AS (SELECT range AS year FROM range({A0}, {A1} + 1)),
  p AS (SELECT DISTINCT partner_code AS c, partner AS pais FROM t WHERE partner_code IN ({codigos})),
  dec AS (SELECT reporter_code AS c, year, true AS declarou FROM t
          WHERE reporter_code IN ({codigos}) GROUP BY ALL),
  esp AS (SELECT partner_code AS c, year, count(DISTINCT reporter_code) AS parceiros_declaram
          FROM t WHERE partner_code IN ({codigos}) GROUP BY ALL)
  SELECT p.pais, anos.year, coalesce(declarou, false) AS declarou, coalesce(parceiros_declaram, 0) AS pd
  FROM p CROSS JOIN anos LEFT JOIN dec ON dec.c = p.c AND dec.year = anos.year
  LEFT JOIN esp ON esp.c = p.c AND esp.year = anos.year ORDER BY 1, 2""").df()

out.append(f"\n== Anos {A0}–{A1} em que o próprio país NÃO declarou")
for pais, g in df.groupby("pais"):
    em_falta = g.loc[~g.declarou, "year"].tolist()
    out.append(f"{pais:28s} {len(em_falta):2d} anos em falta: {em_falta if em_falta else '-'}")

out.append("\n== Nº de parceiros que declaram comércio com cada país (dados espelhados), anos selecionados")
sel = df[df.year.isin([2000, 2010, 2015, 2020, 2021, 2022, 2023, 2024])]
out.append(sel.pivot(index="pais", columns="year", values="pd").to_string())

open(OUT, "w").write("\n".join(out) + "\n")
print("\n".join(out))
