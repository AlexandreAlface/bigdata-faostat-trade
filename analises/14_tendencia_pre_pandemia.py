"""Até onde recuar a base da P1 (pandemia): tendência de importações e exportações antes de 2020 (T3.1).

Duas medições, para o grupo escolher o início da base:
1. Tamanho do painel constante consoante o ano de início (fim sempre em 2023): nº de declarantes com linhas
   de Import value (5622) / Export value (5922) em TODOS os anos do intervalo. Quanto mais cedo começa, mais
   países caem do painel.
2. Totais mundiais por ano (2000–2023), em valor (1000 USD -> mil milhões USD) e em quantidade (só toneladas,
   elementos 5610/5910; cabeças não se somam), com variação anual em %. Calculado para o painel constante de
   2010–2023 de cada sentido (o ano de 2010 é só um ponto de partida para ver a série; não é uma decisão).
3. Origem dos saltos anómalos das séries em toneladas (Export 2004, Import 2014): as 3 combinações
   declarante x produto com maior quantidade à volta desses anos.
Todos os produtos (o subconjunto CPC da P1 ainda não está definido). 2024 fica de fora (incompleto).

Uso: .venv/bin/python analises/14_tendencia_pre_pandemia.py
Saída: resultados/14_tendencia_pre_pandemia.txt
"""
import os
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "14_tendencia_pre_pandemia.txt")
FIM = 2023
INICIOS = [2000, 2005, 2008, 2010, 2012, 2014, 2015, 2016, 2017, 2018]
PAINEL_SERIE = 2010
SENTIDOS = {"Import": (5622, 5610), "Export": (5922, 5910)}

con = duckdb.connect()
con.execute("SET memory_limit='12GB'")
con.execute(f"""CREATE TABLE d AS
  SELECT reporter_code, year, element_code, sum(value) AS v
  FROM read_parquet('{PQ}')
  WHERE year BETWEEN 2000 AND {FIM} AND element_code IN (5622, 5610, 5922, 5910)
  GROUP BY 1, 2, 3""")
out = []


def painel(el_valor, inicio):
    return con.execute(f"""SELECT reporter_code FROM d
        WHERE element_code = {el_valor} AND year BETWEEN {inicio} AND {FIM}
        GROUP BY 1 HAVING count(DISTINCT year) = {FIM - inicio + 1}""").fetchall()


out.append(f"== 1. Painel constante (declarantes presentes em todos os anos do início até {FIM})")
out.append(f"{'início':>6} | {'Import (5622)':>13} | {'Export (5922)':>13}")
for ini in INICIOS:
    out.append(f"{ini:>6} | {len(painel(5622, ini)):>13} | {len(painel(5922, ini)):>13}")
tot = con.execute(f"SELECT count(DISTINCT reporter_code) FROM d WHERE year = 2019 AND element_code = 5622").fetchone()[0]
out.append(f"(referência: declarantes de Import value em 2019 = {tot})")

for sentido, (el_v, el_q) in SENTIDOS.items():
    membros = [r[0] for r in painel(el_v, PAINEL_SERIE)]
    lista = ",".join(str(m) for m in membros)
    rows = con.execute(f"""SELECT year,
          sum(CASE WHEN element_code = {el_v} THEN v END) / 1e6 AS bn_usd,
          sum(CASE WHEN element_code = {el_q} THEN v END) / 1e6 AS mt
        FROM d WHERE reporter_code IN ({lista}) GROUP BY 1 ORDER BY 1""").fetchall()
    out += ["", f"== 2. {sentido}: totais do painel constante {PAINEL_SERIE}–{FIM} ({len(membros)} declarantes)",
            f"{'ano':>4} | {'mil M USD':>10} | {'var %':>6} | {'Mt':>8} | {'var %':>6}"]
    prev = None
    for ano, bn, mt in rows:
        if prev:
            dv, dq = 100 * (bn / prev[0] - 1), 100 * (mt / prev[1] - 1)
            out.append(f"{ano:>4} | {bn:>10.1f} | {dv:>+6.1f} | {mt:>8.1f} | {dq:>+6.1f}")
        else:
            out.append(f"{ano:>4} | {bn:>10.1f} | {'':>6} | {mt:>8.1f} | {'':>6}")
        prev = (bn, mt)

out += ["", "== 3. Origem dos saltos em toneladas (3 maiores declarante x produto à volta do salto)"]
for el, a, b in [(5910, 2003, 2005), (5610, 2012, 2015)]:
    out.append(f"-- elemento {el}, {a}-{b} (Mt)")
    rows = con.execute(f"""
      WITH x AS (SELECT reporter, item, year, sum(value) / 1e6 AS mt FROM read_parquet('{PQ}')
                 WHERE element_code = {el} AND year BETWEEN {a} AND {b} GROUP BY ALL)
      SELECT * FROM x WHERE (reporter, item) IN (SELECT reporter, item FROM x ORDER BY mt DESC LIMIT 3)
      ORDER BY reporter, item, year""").fetchall()
    out += [f"   {r} | {i} | {y} | {m:,.3f}" for r, i, y, m in rows]

open(OUT, "w").write("\n".join(out) + "\n")
print("\n".join(out))
