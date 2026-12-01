"""Nº de documentos dos modelos B2 e C (antes "por medir" na ficha de padrões de acesso).

B2 = um documento por (declarante, parceiro, produto, sentido Import/Export), com quantidade e valor por ano.
C  = um documento por fluxo (exportador, importador, produto, ano), com a declaração de cada lado:
     linhas Export -> exportador = declarante, importador = parceiro;
     linhas Import -> exportador = parceiro,  importador = declarante.
Também: quantos fluxos C têm os dois lados declarados vs só um (Veracidade), e anos por documento B2.
Exclui-se o comércio do país consigo próprio (declarante = parceiro) da contagem C, por não ter dois lados distintos.

Uso: .venv/bin/python analises/12_tamanho_modelos.py
Saída: resultados/12_tamanho_modelos.txt
"""
import os
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "12_tamanho_modelos.txt")

con = duckdb.connect()
con.execute("SET memory_limit='12GB'")
con.execute(f"""CREATE VIEW t AS SELECT *, split_part(element, ' ', 1) AS sentido
               FROM read_parquet('{PQ}')""")
out = []

n_b2, anos_med, anos_max = con.execute("""
  SELECT count(*), round(avg(anos), 2), max(anos) FROM (
    SELECT reporter_code, partner_code, item_code, sentido, count(DISTINCT year) AS anos
    FROM t GROUP BY ALL)""").fetchone()
out += ["== Modelo B2 (declarante, parceiro, produto, sentido)",
        f"Documentos: {n_b2:,} | anos por documento: média {anos_med}, máximo {anos_max}"]

lados = con.execute("""
  WITH f AS (
    SELECT CASE WHEN sentido = 'Export' THEN reporter_code ELSE partner_code END AS exportador,
           CASE WHEN sentido = 'Export' THEN partner_code ELSE reporter_code END AS importador,
           item_code, year, sentido
    FROM t WHERE reporter_code <> partner_code),
  d AS (SELECT exportador, importador, item_code, year,
               bool_or(sentido = 'Export') AS tem_exp, bool_or(sentido = 'Import') AS tem_imp
        FROM f GROUP BY ALL)
  SELECT count(*), sum((tem_exp AND tem_imp)::INT), sum((tem_exp AND NOT tem_imp)::INT),
         sum((tem_imp AND NOT tem_exp)::INT) FROM d""").fetchone()
tot = lados[0]
out += ["", "== Modelo C (exportador, importador, produto, ano), sem declarante = parceiro",
        f"Documentos: {tot:,}",
        f"  com os dois lados declarados: {lados[1]:,} ({100 * lados[1] / tot:.1f}%)",
        f"  só o exportador declarou:     {lados[2]:,} ({100 * lados[2] / tot:.1f}%)",
        f"  só o importador declarou:     {lados[3]:,} ({100 * lados[3] / tot:.1f}%)"]

open(OUT, "w").write("\n".join(out) + "\n")
print("\n".join(out))
