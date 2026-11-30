"""Validação independente dos scripts 01 e 02 (verificações por outro caminho).

1. Linhas do CSV contadas sem DuckDB (contagem de quebras de linha) vs linhas no Parquet.
2. Value convertido para DOUBLE vs texto original (value_raw) com 6 casas decimais.
3. Nomes dos declarantes nos dados vs tabela ReporterCountries (o 02 só comparava com a de parceiros).
4. Flags por declarante: há declarantes 100% oficiais (flag A)?
5. Emparelhamento quantidade/valor: fluxos com valor e sem quantidade; fluxos com 2 quantidades
   (unidades diferentes) — explica porque o nº de pares no 02 não é a diferença simples de contagens.

Uso: .venv/bin/python analises/03_validacao_01_02.py
Saída: resultados/03_validacao_01_02.txt
"""
import os
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRUTOS = os.path.join(BASE, "dados", "brutos", "Trade_DetailedTradeMatrix_E_All_Data_(Normalized)")
CSV = os.path.join(BRUTOS, "Trade_DetailedTradeMatrix_E_All_Data_(Normalized).csv")
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "03_validacao_01_02.txt")

out = []
def log(s=""):
    out.append(s); print(s)

# 1. contagem de linhas em streaming, sem parser CSV
n = 0
with open(CSV, "rb") as f:
    for bloco in iter(lambda: f.read(1 << 24), b""):
        n += bloco.count(b"\n")

con = duckdb.connect()
con.execute(f"CREATE VIEW t AS SELECT * FROM read_parquet('{PQ}')")
one = lambda s: con.execute(s).fetchone()

n_pq = one("SELECT count(*) FROM t")[0]
log("== 1. Contagem de linhas")
log(f"Quebras de linha no CSV: {n:,} (cabeçalho + {n-1:,} registos)")
log(f"Linhas no Parquet: {n_pq:,} -> {'IGUAL' if n-1 == n_pq else 'DIFERENTE'}")

log("\n== 2. Value (DOUBLE) vs texto original")
log(f"Linhas com diferença a 6 casas decimais: {one('SELECT count(*) FROM t WHERE value_raw::DECIMAL(24,6) <> value::DECIMAL(24,6)')[0]:,}")

log("\n== 3. Nomes de declarantes vs tabela ReporterCountries")
r = one(f"""WITH d AS (SELECT DISTINCT reporter_code, reporter FROM t)
  SELECT count(*), sum((r."Reporter Countries" <> d.reporter)::INT),
         sum((replace(r."Reporter Countries",';',',') <> d.reporter)::INT)
  FROM d JOIN read_csv('{BRUTOS}/Trade_DetailedTradeMatrix_E_ReporterCountries.csv', all_varchar=true) r
    ON r."Reporter Country Code"::INT = d.reporter_code""")
log(f"Declarantes comparados: {r[0]} | nome diferente: {r[1]} | diferente além de ';' vs ',': {r[2]}")

log("\n== 4. Declarantes só com flag A (100% oficiais)")
so_a = one("SELECT count(*) FROM (SELECT reporter_code FROM t GROUP BY 1 HAVING bool_and(flag='A'))")[0]
log(f"{so_a}")

log("\n== 5. Emparelhamento quantidade / valor (mesmo declarante, parceiro, produto, ano e sentido)")
q = "(SELECT * FROM t WHERE element LIKE '%quantity')"
v = "(SELECT * FROM t WHERE element LIKE '%value')"
on = """q.reporter_code=v.reporter_code AND q.partner_code=v.partner_code AND q.item_code=v.item_code
        AND q.year=v.year AND left(q.element,6)=left(v.element,6)"""
log(f"Linhas de quantidade: {one(f'SELECT count(*) FROM {q}')[0]:,}")
log(f"Linhas de valor: {one(f'SELECT count(*) FROM {v}')[0]:,}")
log(f"Valor sem quantidade: {one(f'SELECT count(*) FROM {v} v ANTI JOIN {q} q ON {on}')[0]:,}")
log(f"Quantidade sem valor: {one(f'SELECT count(*) FROM {q} q ANTI JOIN {v} v ON {on}')[0]:,}")
r = one(f"""SELECT count(*), sum(n) FROM (SELECT count(*) n FROM {q} q
            GROUP BY reporter_code, partner_code, item_code, year, element HAVING count(*) > 1)""")
log(f"Fluxos com 2+ linhas de quantidade: {r[0]:,} ({r[1]:,} linhas)")
for u, k in con.execute(f"""SELECT list_sort(u), count(*) FROM (SELECT list(unit) u FROM {q} q
            GROUP BY reporter_code, partner_code, item_code, year, element HAVING count(*) > 1)
            GROUP BY 1 ORDER BY 2 DESC""").fetchall():
    log(f"  unidades {u}: {k:,} fluxos")

open(OUT, "w").write("\n".join(out) + "\n")
