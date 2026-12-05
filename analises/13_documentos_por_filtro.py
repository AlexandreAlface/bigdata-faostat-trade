"""Quantos documentos B2 cada pergunta seleciona pelos filtros ao nível do documento (T3.1, Parte 6).

Substitui as deduções "muitos / poucos" da ficha por números medidos:
- P1: sentido = Import (o subconjunto de produtos ainda não está definido -> mede-se o máximo, todos os produtos);
  janela 2016–2023 (D1 v8); a de 2017–2023 fica também, por ser a citada antes da D1 v8;
- P2: sentido = Export;
- P3: sentido = Import e parceiro = Rússia (partner_code 185, `resultados/05_cobertura_brics.txt`).
B2 = um documento por (declarante, parceiro, produto, sentido), como no script 12.
Também: quantos documentos têm pelo menos um ano no intervalo de cada pergunta (o ano está dentro do documento:
um filtro sobre os anos da lista exclui os documentos sem nenhum ano no intervalo).

Uso: .venv/bin/python analises/13_documentos_por_filtro.py
Saída: resultados/13_documentos_por_filtro.txt
"""
import os
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "13_documentos_por_filtro.txt")
RUSSIA = 185

con = duckdb.connect()
con.execute("SET memory_limit='12GB'")
con.execute(f"""CREATE TABLE b2 AS
  SELECT reporter_code, partner_code, item_code, split_part(element, ' ', 1) AS sentido,
         min(year) AS ano_min, max(year) AS ano_max,
         bool_or(year BETWEEN 2016 AND 2023) AS tem_16_23,
         bool_or(year BETWEEN 2017 AND 2023) AS tem_17_23,
         bool_or(year BETWEEN 2000 AND 2023) AS tem_00_23
  FROM read_parquet('{PQ}') GROUP BY 1, 2, 3, 4""")

total = con.execute("SELECT count(*) FROM b2").fetchone()[0]
out = [f"== Documentos B2: {total:,}", ""]


def linha(nome, filtro, col_anos, anos):
    n, n_anos = con.execute(f"SELECT count(*), sum({col_anos}::INT) FROM b2 WHERE {filtro}").fetchone()
    out.append(f"{nome:<52} {n:>10,} ({100 * n / total:5.1f}% do total) | "
               f"com algum ano em {anos}: {n_anos:,}")


out.append("== Documentos selecionados pelos filtros ao nível do documento")
linha("P1: sentido = Import (todos os produtos, máximo)", "sentido = 'Import'", "tem_16_23", "2016-2023")
linha("P1 (janela antiga, antes da D1 v8)", "sentido = 'Import'", "tem_17_23", "2017-2023")
linha("P2: sentido = Export", "sentido = 'Export'", "tem_00_23", "2000-2023")
linha(f"P3: sentido = Import e partner_code = {RUSSIA}", f"sentido = 'Import' AND partner_code = {RUSSIA}",
      "tem_17_23", "2017-2023")
out.append(f"(confirmação: nome do parceiro {RUSSIA} = "
           + repr(con.execute(f"SELECT DISTINCT partner FROM read_parquet('{PQ}') "
                              f"WHERE partner_code = {RUSSIA}").fetchall()) + ")")

open(OUT, "w").write("\n".join(out) + "\n")
print("\n".join(out))
