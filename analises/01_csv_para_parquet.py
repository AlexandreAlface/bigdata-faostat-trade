"""Passagem única pelo CSV longo (8 GB): converte para Parquet tipado e regista
contagens de integridade da conversão.

- Lê tudo como texto (all_varchar) para não perder nada na inferência de tipos.
- Converte códigos e ano para inteiro e Value para DOUBLE com TRY_CAST; conta
  as falhas de conversão (se > 0, há valores não numéricos que não podem ser ignorados).
- Mantém M49 e CPC como texto original (com apóstrofo) e acrescenta versões sem apóstrofo.
- DuckDB processa em streaming com limite de memória; o CSV nunca é carregado inteiro.

Uso: .venv/bin/python analises/01_csv_para_parquet.py
Saídas: dados/processados/tm_long.parquet ; resultados/01_csv_para_parquet.txt
"""
import os
import time
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(BASE, "dados", "brutos", "Trade_DetailedTradeMatrix_E_All_Data_(Normalized)",
                   "Trade_DetailedTradeMatrix_E_All_Data_(Normalized).csv")
OUT_DIR = os.path.join(BASE, "dados", "processados")
PARQUET = os.path.join(OUT_DIR, "tm_long.parquet")
REPORT = os.path.join(BASE, "resultados", "01_csv_para_parquet.txt")
os.makedirs(OUT_DIR, exist_ok=True)

con = duckdb.connect()
con.execute("SET memory_limit='12GB'; SET threads=16; SET preserve_insertion_order=false;")

t0 = time.time()
con.execute(f"""
COPY (
  SELECT
    TRY_CAST("Reporter Country Code" AS INTEGER)            AS reporter_code,
    "Reporter Country Code (M49)"                            AS reporter_m49_raw,
    "Reporter Countries"                                     AS reporter,
    TRY_CAST("Partner Country Code" AS INTEGER)             AS partner_code,
    "Partner Country Code (M49)"                             AS partner_m49_raw,
    "Partner Countries"                                      AS partner,
    TRY_CAST("Item Code" AS INTEGER)                        AS item_code,
    "Item Code (CPC)"                                        AS item_cpc_raw,
    "Item"                                                   AS item,
    TRY_CAST("Element Code" AS INTEGER)                     AS element_code,
    "Element"                                                AS element,
    TRY_CAST("Year Code" AS INTEGER)                        AS year_code,
    TRY_CAST("Year" AS INTEGER)                             AS year,
    "Unit"                                                   AS unit,
    "Value"                                                  AS value_raw,
    TRY_CAST("Value" AS DOUBLE)                             AS value,
    "Flag"                                                   AS flag,
    -- marcadores de falha de conversão (texto presente mas não numérico)
    ("Reporter Country Code" IS NOT NULL AND TRY_CAST("Reporter Country Code" AS INTEGER) IS NULL
     OR "Partner Country Code" IS NOT NULL AND TRY_CAST("Partner Country Code" AS INTEGER) IS NULL
     OR "Item Code" IS NOT NULL AND TRY_CAST("Item Code" AS INTEGER) IS NULL
     OR "Element Code" IS NOT NULL AND TRY_CAST("Element Code" AS INTEGER) IS NULL
     OR "Year" IS NOT NULL AND TRY_CAST("Year" AS INTEGER) IS NULL)  AS cast_fail_codes,
    ("Value" IS NOT NULL AND TRY_CAST("Value" AS DOUBLE) IS NULL)    AS cast_fail_value
  FROM read_csv('{CSV}', header=true, all_varchar=true, quote='"', delim=',')
) TO '{PARQUET}' (FORMAT parquet, COMPRESSION zstd, ROW_GROUP_SIZE 1000000)
""")
t_conv = time.time() - t0

r = con.execute(f"""
SELECT count(*) AS linhas,
       sum(cast_fail_codes::INT) AS falhas_codigos,
       sum(cast_fail_value::INT) AS falhas_value,
       sum((value_raw IS NULL)::INT) AS value_vazio,
       sum((flag IS NULL)::INT) AS flag_vazia,
       sum((reporter_code IS NULL OR partner_code IS NULL OR item_code IS NULL
            OR element_code IS NULL OR year IS NULL)::INT) AS chave_incompleta
FROM read_parquet('{PARQUET}')
""").fetchone()

csv_b = os.path.getsize(CSV)
pq_b = os.path.getsize(PARQUET)
lines = [
    "== Conversão CSV longo -> Parquet (DuckDB %s)" % duckdb.__version__,
    f"CSV: {csv_b:,} bytes",
    f"Parquet (zstd): {pq_b:,} bytes  (rácio CSV/Parquet = {csv_b/pq_b:.1f}x)",
    f"Tempo de conversão: {t_conv:.1f} s",
    f"Linhas de dados: {r[0]:,}",
    f"Falhas de conversão em códigos/ano: {r[1]:,}",
    f"Falhas de conversão em Value (texto não numérico): {r[2]:,}",
    f"Value vazio (NULL): {r[3]:,}",
    f"Flag vazia (NULL): {r[4]:,}",
    f"Linhas com algum campo da chave natural vazio: {r[5]:,}",
]
open(REPORT, "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
