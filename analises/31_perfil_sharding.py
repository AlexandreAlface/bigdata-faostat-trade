"""Perfil de candidatas a shard key em trade_flows (B2) e mirror_flows (C) — T4.3 (#28).

Mede diretamente a partir de `dados/processados/tm_long.parquet` (só leitura, sem tocar no MongoDB)
a cardinalidade, o enviesamento (mín., mediana, p95, máx., quota top-1 e top-5) e a dispersão na
carga anual de 2024 para cada candidata a shard key.

Uso:  bigdata-faostat-trade/.venv/Scripts/python.exe analises/31_perfil_sharding.py
      (respeita DUCKDB_MEMORY_LIMIT; omissão: 4GB)
Saída: resultados/31_perfil_sharding.txt
"""
import os
import sys
import time
import duckdb

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "31_perfil_sharding.txt")
MEM = os.environ.get("DUCKDB_MEMORY_LIMIT", "4GB")

t0 = time.perf_counter()
con = duckdb.connect()
con.execute(f"SET memory_limit='{MEM}'")
con.execute("SET preserve_insertion_order=false")

# Construir tabela B2 em memória/disco temporário do DuckDB
con.execute(f"""
CREATE TABLE b2 AS
SELECT reporter_code,
       partner_code,
       item_code,
       split_part(element, ' ', 1) AS flow,
       count(DISTINCT year) AS n_anos,
       bool_or(year = 2024) AS tem_2024
FROM read_parquet('{PQ}')
GROUP BY 1, 2, 3, 4
""")

total_docs, total_anos, docs_2024 = con.execute(
    "SELECT count(*), sum(n_anos), sum(tem_2024::INT) FROM b2"
).fetchone()

out = [
    "==================================================================================================",
    f"T4.3 — Perfil de candidatas a shard key (DuckDB, memory_limit={MEM}, fonte: tm_long.parquet)",
    "==================================================================================================",
    "",
    "== Conferência do universo B2 (trade_flows)",
    f"  documentos B2:   {total_docs:>10,}  (esperado scripts 12/13/23: 3,319,673 -> {'ok' if total_docs == 3319673 else 'FALHA'})",
    f"  entradas de ano: {total_anos:>10,}  (esperado script 15/23:    26,313,458 -> {'ok' if total_anos == 26313458 else 'FALHA'})",
    f"  docs com 2024:   {docs_2024:>10,}  (esperado script 15/23:       996,310 -> {'ok' if docs_2024 == 996310 else 'FALHA'})",
    "",
]

assert total_docs == 3319673, f"Total B2 inesperado: {total_docs}"
assert total_anos == 26313458, f"Total anos inesperado: {total_anos}"
assert docs_2024 == 996310, f"Docs 2024 inesperado: {docs_2024}"

# Tabelas de nomes para legibilidade dos exemplos de topo
con.execute(f"""
CREATE TABLE nomes_paises AS
SELECT DISTINCT reporter_code AS code, reporter AS name FROM read_parquet('{PQ}')
UNION
SELECT DISTINCT partner_code AS code, partner AS name FROM read_parquet('{PQ}')
""")
con.execute(f"""
CREATE TABLE nomes_items AS
SELECT DISTINCT item_code AS code, item AS name FROM read_parquet('{PQ}')
""")

out.append("== A. Candidatas a shard key em trade_flows (B2 — 3,319,673 docs; 26,313,458 entradas de ano)")
out.append(
    f"{'candidata':<42} {'card.':>9} {'mín':>7} {'med.':>8} {'p95':>8} {'máx docs':>10} "
    f"{'top1%':>6} {'top5%':>6} {'máx anos':>10} {'card.2024':>10}"
)

candidatas_b2 = [
    ("{flow}", "flow"),
    ("{reporter_code}", "reporter_code"),
    ("{partner_code}", "partner_code"),
    ("{item_code}", "item_code"),
    ("{reporter_code, flow}", "reporter_code, flow"),
    ("{partner_code, flow}", "partner_code, flow"),
    ("{flow, item_code}", "flow, item_code"),
    ("{partner_code, flow, reporter_code}", "partner_code, flow, reporter_code"),
    ("{partner_code, flow, reporter_code, item_code}", "partner_code, flow, reporter_code, item_code"),
]

for nome, cols in candidatas_b2:
    card, mn, med, p95, mx, mx_anos = con.execute(f"""
        WITH g AS (
            SELECT {cols}, count(*) AS docs, sum(n_anos) AS anos
            FROM b2 GROUP BY {cols}
        )
        SELECT count(*), min(docs),
               CAST(round(quantile_cont(docs, 0.5)) AS BIGINT),
               CAST(round(quantile_cont(docs, 0.95)) AS BIGINT),
               max(docs), max(anos)
        FROM g
    """).fetchone()

    top1_docs, top5_docs = con.execute(f"""
        WITH g AS (
            SELECT {cols}, count(*) AS docs
            FROM b2 GROUP BY {cols}
        ),
        r AS (SELECT docs, row_number() OVER (ORDER BY docs DESC) AS rn FROM g)
        SELECT sum(CASE WHEN rn = 1 THEN docs ELSE 0 END),
               sum(CASE WHEN rn <= 5 THEN docs ELSE 0 END)
        FROM r
    """).fetchone()

    card_2024 = con.execute(f"""
        SELECT count(*) FROM (
            SELECT {cols} FROM b2 WHERE tem_2024 GROUP BY {cols}
        )
    """).fetchone()[0]

    out.append(
        f"{nome:<42} {card:>9,} {mn:>7,} {med:>8,} {p95:>8,} {mx:>10,} "
        f"{100*top1_docs/total_docs:5.2f}% {100*top5_docs/total_docs:5.2f}% "
        f"{mx_anos:>10,} {card_2024:>10,}"
    )

# Detalhes de topo (top 5) para reporter_code, partner_code, item_code e (partner_code, flow)
out.append("")
out.append("== B. Valores mais pesados em B2 (para avaliar risco de jumbo chunks / hotspots)")

def top5_single(titulo, col, tab_nomes):
    out.append(f"-- Top 5 por {titulo}:")
    rows = con.execute(f"""
        WITH g AS (SELECT {col} AS k, count(*) AS docs, sum(n_anos) AS anos FROM b2 GROUP BY 1)
        SELECT g.k, min(n.name), g.docs, g.anos
        FROM g LEFT JOIN {tab_nomes} n ON g.k = n.code
        GROUP BY g.k, g.docs, g.anos
        ORDER BY g.docs DESC LIMIT 5
    """).fetchall()
    for k, nm, docs, anos in rows:
        out.append(
            f"  {k:>5} ({str(nm)[:36]:<36}): {docs:>8,} docs ({100*docs/total_docs:5.2f}%), "
            f"{anos:>9,} anos ({100*anos/total_anos:5.2f}%)"
        )

top5_single("reporter_code", "reporter_code", "nomes_paises")
top5_single("partner_code", "partner_code", "nomes_paises")
top5_single("item_code", "item_code", "nomes_items")

out.append("-- Top 5 por (partner_code, flow):")
for p, fl, nm, docs, anos in con.execute("""
    WITH g AS (SELECT partner_code, flow, count(*) AS docs, sum(n_anos) AS anos FROM b2 GROUP BY 1, 2)
    SELECT g.partner_code, g.flow, min(n.name), g.docs, g.anos
    FROM g LEFT JOIN nomes_paises n ON g.partner_code = n.code
    GROUP BY 1, 2, 4, 5
    ORDER BY g.docs DESC LIMIT 5
""").fetchall():
    out.append(
        f"  ({p:>3}, {fl:<6}) {str(nm)[:30]:<30}: {docs:>8,} docs ({100*docs/total_docs:5.2f}%), "
        f"{anos:>9,} anos ({100*anos/total_anos:5.2f}%)"
    )

out.append("-- Top 5 por (partner_code, flow, reporter_code):")
for p, fl, r, docs, anos in con.execute("""
    SELECT partner_code, flow, reporter_code, count(*) AS docs, sum(n_anos) AS anos
    FROM b2 GROUP BY 1, 2, 3 ORDER BY docs DESC LIMIT 5
""").fetchall():
    out.append(
        f"  ({p:>3}, {fl:<6}, {r:>3}): {docs:>6,} docs ({100*docs/total_docs:6.4f}%), "
        f"{anos:>7,} anos ({100*anos/total_anos:6.4f}%)"
    )

# Pontos de referência conhecidos do projeto (Portugal 174 e Rússia 185)
pt_docs = con.execute("SELECT count(*) FROM b2 WHERE reporter_code = 174").fetchone()[0]
ru_par = con.execute("SELECT count(*) FROM b2 WHERE partner_code = 185").fetchone()[0]
ru_p3 = con.execute("SELECT count(*) FROM b2 WHERE partner_code = 185 AND flow = 'Import'").fetchone()[0]
out.append("")
out.append("== C. Conferências de pontos conhecidos do projeto")
out.append(f"  Portugal (reporter_code=174):              {pt_docs:>8,} docs (esperado scripts 18/22/26: 33,860 -> {'ok' if pt_docs == 33860 else 'FALHA'})")
out.append(f"  Rússia (partner_code=185, 2 sentidos):     {ru_par:>8,} docs (esperado scripts 26/28:    33,938 -> {'ok' if ru_par == 33938 else 'FALHA'})")
out.append(f"  P3 (partner_code=185, flow='Import'):      {ru_p3:>8,} docs (esperado scripts 13/26/28: 15,628 -> {'ok' if ru_p3 == 15628 else 'FALHA'})")

assert pt_docs == 33860
assert ru_par == 33938
assert ru_p3 == 15628

# Modelo C (mirror_flows, Fase 2)
con.execute(f"""
CREATE TABLE c_docs AS
SELECT DISTINCT
       CASE WHEN split_part(element, ' ', 1) = 'Export' THEN reporter_code ELSE partner_code END AS exporter_code,
       CASE WHEN split_part(element, ' ', 1) = 'Export' THEN partner_code ELSE reporter_code END AS importer_code,
       item_code,
       year
FROM read_parquet('{PQ}')
WHERE reporter_code <> partner_code
""")

c_total = con.execute("SELECT count(*) FROM c_docs").fetchone()[0]
c_2024 = con.execute("SELECT count(*) FROM c_docs WHERE year = 2024").fetchone()[0]

out.append("")
out.append("== D. Candidatas a shard key em mirror_flows (modelo C, Fase 2 — sem declarante = parceiro)")
out.append(f"  documentos C:  {c_total:>10,}  (esperado scripts 12/15: 18,740,781 -> {'ok' if c_total == 18740781 else 'FALHA'})")
out.append(f"  docs C em 2024:{c_2024:>10,}  (esperado script 15:        718,345 -> {'ok' if c_2024 == 718345 else 'FALHA'})")
assert c_total == 18740781
assert c_2024 == 718345

out.append(
    f"{'candidata (C)':<42} {'card.':>9} {'mín':>7} {'med.':>8} {'p95':>9} {'máx docs':>10} "
    f"{'top1%':>6} {'top5%':>6} {'card.2024':>10}"
)
candidatas_c = [
    ("{year}", "year"),
    ("{exporter_code}", "exporter_code"),
    ("{importer_code}", "importer_code"),
    ("{item_code}", "item_code"),
    ("{exporter_code, importer_code}", "exporter_code, importer_code"),
    ("{exporter_code, item_code}", "exporter_code, item_code"),
    ("{exporter_code, importer_code, item_code}", "exporter_code, importer_code, item_code"),
]
for nome, cols in candidatas_c:
    card, mn, med, p95, mx = con.execute(f"""
        WITH g AS (SELECT {cols}, count(*) AS docs FROM c_docs GROUP BY {cols})
        SELECT count(*), min(docs),
               CAST(round(quantile_cont(docs, 0.5)) AS BIGINT),
               CAST(round(quantile_cont(docs, 0.95)) AS BIGINT),
               max(docs)
        FROM g
    """).fetchone()
    top1_docs, top5_docs = con.execute(f"""
        WITH g AS (SELECT {cols}, count(*) AS docs FROM c_docs GROUP BY {cols}),
             r AS (SELECT docs, row_number() OVER (ORDER BY docs DESC) AS rn FROM g)
        SELECT sum(CASE WHEN rn = 1 THEN docs ELSE 0 END),
               sum(CASE WHEN rn <= 5 THEN docs ELSE 0 END)
        FROM r
    """).fetchone()
    card_2024 = con.execute(f"""
        SELECT count(*) FROM (
            SELECT {cols} FROM c_docs WHERE year = 2024 GROUP BY {cols}
        )
    """).fetchone()[0]
    out.append(
        f"{nome:<42} {card:>9,} {mn:>7,} {med:>8,} {p95:>9,} {mx:>10,} "
        f"{100*top1_docs/c_total:5.2f}% {100*top5_docs/c_total:5.2f}% {card_2024:>10,}"
    )

dt = time.perf_counter() - t0
out.append("")
out.append(f"Conferências: todas ok | Tempo total: {dt:.1f} s")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
print("\n".join(out))
