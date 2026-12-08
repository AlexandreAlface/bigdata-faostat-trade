"""Exemplo real para a apresentação (T6.4): as linhas da FAO de um fluxo e o documento B2 que delas resulta.

Não mede nada de novo sobre a base. Tira do Parquet as linhas de um fluxo concreto, com as 16 colunas do CSV, para os
slides "Os dados: o que diz cada linha" e "Das linhas aos documentos" mostrarem números reais e não um exemplo
inventado. O fluxo é o do relatório (Listagem do documento da `trade_flows` e caso R1 do CRUD, script 27):
Portugal (174) exporta azeite (261) para Espanha (203).

Partes:
  A  As linhas de 2023 e 2024 desse fluxo, com as 16 colunas (nomes do CSV) e o texto original do valor.
  B  Quantas linhas da FAO esse fluxo tem, em quantos anos e com que elementos/unidades/flags: é o que vira 1 documento.
  C  Conferência com o script 27 (R1: 39 anos; 2024 = 819.843 mil USD) e com o documento do relatório (2023 e 2024).
  D  Linhas por unidade e por flag em todo o conjunto (slide "Unidades e flags"), conferidas com os scripts 02 e 10.

Uso:    .venv/bin/python analises/33_exemplo_apresentacao.py
Saída:  resultados/33_exemplo_apresentacao.txt (código 1 se uma conferência falhar)
Ambiente: DUCKDB_MEMORY_LIMIT (omissão 4GB — regra da máquina mais fraca, D12).
"""
import os
import sys
from pathlib import Path

import duckdb

BASE = Path(__file__).resolve().parent.parent
PQ = BASE / "dados" / "processados" / "tm_long.parquet"
OUT = BASE / "resultados" / "33_exemplo_apresentacao.txt"
MEM = os.environ.get("DUCKDB_MEMORY_LIMIT", "4GB")
REPORTER, PARTNER, ITEM, SENTIDO = 174, 203, 261, "Export"

# Colunas do CSV da FAO (resultados/10_dicionario_dados.md) -> colunas do Parquet (script 01)
COLUNAS = [
    ("Reporter Country Code", "reporter_code"), ("Reporter Country Code (M49)", "reporter_m49_raw"),
    ("Reporter Countries", "reporter"), ("Partner Country Code", "partner_code"),
    ("Partner Country Code (M49)", "partner_m49_raw"), ("Partner Countries", "partner"),
    ("Item Code", "item_code"), ("Item Code (CPC)", "item_cpc_raw"), ("Item", "item"),
    ("Element Code", "element_code"), ("Element", "element"), ("Year Code", "year_code"), ("Year", "year"),
    ("Unit", "unit"), ("Value", "value_raw"), ("Flag", "flag"),
]

out, falhas = [], []


def p(s=""):
    out.append(s)


def confere(nome, obtido, esperado):
    ok = obtido == esperado
    p(f"  [{'ok' if ok else 'FALHA'}] {nome}: {obtido!r} (esperado {esperado!r})")
    if not ok:
        falhas.append(nome)


if not PQ.exists():
    sys.exit(f"Parquet em falta: {PQ}")

con = duckdb.connect()
con.execute(f"SET memory_limit='{MEM}'")
filtro = (f"reporter_code = {REPORTER} AND partner_code = {PARTNER} AND item_code = {ITEM} "
          f"AND element LIKE '{SENTIDO}%'")

p("# 33 — Exemplo real para a apresentação (T6.4)")
p(f"Parquet: {PQ.relative_to(BASE)} · DuckDB memory_limit={MEM}")
p(f"Fluxo: declarante {REPORTER}, parceiro {PARTNER}, produto {ITEM}, sentido {SENTIDO}")
p()

# ---------- A: as linhas de 2023 e 2024 ----------
p("== A. Linhas da FAO de 2023 e 2024 (16 colunas do CSV; Value = texto original)")
cols = ", ".join(c for _, c in COLUNAS)
linhas = con.execute(f"SELECT {cols} FROM read_parquet('{PQ}') WHERE {filtro} AND year IN (2023, 2024) "
                     f"ORDER BY year, element_code").fetchall()
for i, lin in enumerate(linhas, 1):
    p(f"-- linha {i}")
    for (csv_nome, _), v in zip(COLUNAS, lin):
        p(f"  {csv_nome:<28} {v}")
p()

# ---------- B: o fluxo inteiro ----------
p("== B. O fluxo inteiro: quantas linhas da FAO viram 1 documento")
n_linhas, n_anos, ano_min, ano_max = con.execute(
    f"SELECT count(*), count(DISTINCT year), min(year), max(year) FROM read_parquet('{PQ}') WHERE {filtro}").fetchone()
p(f"  linhas: {n_linhas} · anos distintos: {n_anos} ({ano_min}–{ano_max})")
for el, un, n in con.execute(f"SELECT element, unit, count(*) FROM read_parquet('{PQ}') WHERE {filtro} "
                             f"GROUP BY ALL ORDER BY ALL").fetchall():
    p(f"  {el:<16} {un:<9} {n} linhas")
for fl, n in con.execute(f"SELECT flag, count(*) FROM read_parquet('{PQ}') WHERE {filtro} "
                         f"GROUP BY ALL ORDER BY ALL").fetchall():
    p(f"  flag {fl}: {n} linhas")
p()

# ---------- C: conferências ----------
p("== C. Conferências (script 27, caso R1, e documento do relatório)")
confere("anos do fluxo (R1 do script 27)", n_anos, 39)
v = {(r[12], r[10]): r[14] for r in linhas}  # (ano, elemento) -> texto original do valor
confere("2024 Export value (mil USD)", float(v.get((2024, "Export value"), "nan")), 819843.0)
confere("2024 Export quantity (t)", float(v.get((2024, "Export quantity"), "nan")), 128105.7)
confere("2023 Export value (mil USD)", float(v.get((2023, "Export value"), "nan")), 570335.0)
confere("2023 Export quantity (t)", float(v.get((2023, "Export quantity"), "nan")), 94853.63)
p()

# ---------- D: unidades e flags no conjunto inteiro (slide "Unidades e flags") ----------
p("== D. Unidades e flags em todas as linhas (conferido com resultados/02_perfil.txt e 10_dicionario_dados.md)")
total = con.execute(f"SELECT count(*) FROM read_parquet('{PQ}')").fetchone()[0]
p(f"  linhas: {total}")
unidades = dict(con.execute(f"SELECT unit, count(*) FROM read_parquet('{PQ}') GROUP BY ALL").fetchall())
for un, n in sorted(unidades.items(), key=lambda x: -x[1]):
    p(f"  unidade {un:<9} {n:>11} linhas  {100 * n / total:6.2f}%")
flags = dict(con.execute(f"SELECT flag, count(*) FROM read_parquet('{PQ}') GROUP BY ALL").fetchall())
for fl, n in sorted(flags.items()):
    p(f"  flag {fl}  {n:>11} linhas  {100 * n / total:6.2f}%")
confere("linhas do Parquet (script 01)", total, 52410630)
confere("soma das unidades = linhas", sum(unidades.values()), total)
# 02_perfil.txt (secção "Flags") e 10_dicionario_dados.md (combinações elemento x unidade)
confere("flag A (02_perfil)", flags.get("A"), 51748350)
confere("flag E (02_perfil)", flags.get("E"), 336136)
confere("flag I (02_perfil)", flags.get("I"), 185994)
confere("flag X (02_perfil)", flags.get("X"), 140150)
confere("1000 USD (10: 13.255.349 + 13.058.109)", unidades.get("1000 USD"), 13255349 + 13058109)
confere("t (10: 12.992.700 + 12.799.882)", unidades.get("t"), 12992700 + 12799882)
confere("An (10: 96.543 + 104.047)", unidades.get("An"), 96543 + 104047)
confere("1000 An (10: 43.776 + 53.858)", unidades.get("1000 An"), 43776 + 53858)
confere("No (10: 3.357 + 3.009)", unidades.get("No"), 3357 + 3009)
p()
p("Resultado: " + ("todas as conferências ok" if not falhas else f"{len(falhas)} FALHA(s): {', '.join(falhas)}"))

OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
print(f"\nescrito: {OUT.relative_to(BASE)}")
sys.exit(1 if falhas else 0)
