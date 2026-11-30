"""Viabilidade dos casos de estudo propostos: os dados cobrem os países, produtos e anos?

Para cada caso e ano conta-se (só registos de VALOR, para não contar a dobrar com a quantidade):
- imp_regs / imp_parceiros: registos declarados pelo IMPORTADOR (Import value) para os produtos e
  exportadores do caso, e nº de exportadores distintos com registo;
- exp_regs / exp_declarantes: registos declarados pelos EXPORTADORES (Export value) com destino ao
  importador, e nº de exportadores que declararam;
- importador_declarou: o importador tem algum registo como declarante nesse ano (qualquer produto).
Caso 5 (caso_exportador): exp_regs/exp_destinos = o que a Índia declara exportar e para quantos destinos;
imp_regs/imp_declarantes = registos e nº de países que declaram importar da Índia.
Não se calculam valores nem quotas: é só verificar se os dados existem.

Uso: .venv/bin/python analises/04_viabilidade_casos.py
Saída: resultados/04_viabilidade_casos.txt
"""
import os
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "04_viabilidade_casos.txt")

# Códigos confirmados nos dados (ver pesquisa por nome no relatório do script)
CHINA, EUA, BRASIL, AUSTRALIA, RUSSIA, INDIA, PORTUGAL, ESPANHA = 41, 231, 21, 10, 185, 100, 174, 203
SOJA, MILHO, VINHO, CEVADA, PERAS = [236], [56], [564], [44], [521]
ARROZ = [27, 28, 29, 30, 31, 32]          # todas as formas de arroz presentes nos dados
PORCO = [1035, 1038]                      # carne de porco "fresh or chilled" (com/sem osso)

con = duckdb.connect()
con.execute(f"CREATE VIEW t AS SELECT * FROM read_parquet('{PQ}') WHERE element LIKE '%value'")
out = []


def lista(x):
    return ",".join(map(str, x))


def caso(titulo, importador, exportadores, itens, anos):
    """exportadores=None -> qualquer exportador."""
    filtro_exp_imp = "" if exportadores is None else f"AND partner_code IN ({lista(exportadores)})"
    filtro_exp_exp = "" if exportadores is None else f"AND reporter_code IN ({lista(exportadores)})"
    a0, a1 = anos
    df = con.execute(f"""
      WITH anos AS (SELECT range AS year FROM range({a0}, {a1} + 1)),
      imp AS (SELECT year, count(*) AS imp_regs, count(DISTINCT partner_code) AS imp_parceiros
              FROM t WHERE reporter_code = {importador} AND element = 'Import value'
                AND item_code IN ({lista(itens)}) {filtro_exp_imp} GROUP BY 1),
      exp AS (SELECT year, count(*) AS exp_regs, count(DISTINCT reporter_code) AS exp_declarantes
              FROM t WHERE partner_code = {importador} AND element = 'Export value'
                AND item_code IN ({lista(itens)}) {filtro_exp_exp} GROUP BY 1),
      dec AS (SELECT DISTINCT year, true AS importador_declarou FROM t WHERE reporter_code = {importador})
      SELECT anos.year AS ano, coalesce(imp_regs, 0) AS imp_regs, coalesce(imp_parceiros, 0) AS imp_parceiros,
             coalesce(exp_regs, 0) AS exp_regs, coalesce(exp_declarantes, 0) AS exp_declarantes,
             coalesce(importador_declarou, false) AS importador_declarou
      FROM anos LEFT JOIN imp USING (year) LEFT JOIN exp USING (year) LEFT JOIN dec USING (year)
      ORDER BY 1""").df()
    out.append(f"\n== {titulo}\n" + df.to_string(index=False))


def caso_exportador(titulo, exportador, itens, anos):
    """Lado do exportador: o que ele declara exportar; lado dos importadores: quem declara importar dele."""
    a0, a1 = anos
    df = con.execute(f"""
      WITH anos AS (SELECT range AS year FROM range({a0}, {a1} + 1)),
      exp AS (SELECT year, count(*) AS exp_regs, count(DISTINCT partner_code) AS exp_destinos
              FROM t WHERE reporter_code = {exportador} AND element = 'Export value'
                AND item_code IN ({lista(itens)}) GROUP BY 1),
      imp AS (SELECT year, count(*) AS imp_regs, count(DISTINCT reporter_code) AS imp_declarantes
              FROM t WHERE partner_code = {exportador} AND element = 'Import value'
                AND item_code IN ({lista(itens)}) GROUP BY 1)
      SELECT anos.year AS ano, coalesce(exp_regs, 0) AS exp_regs, coalesce(exp_destinos, 0) AS exp_destinos,
             coalesce(imp_regs, 0) AS imp_regs, coalesce(imp_declarantes, 0) AS imp_declarantes
      FROM anos LEFT JOIN exp USING (year) LEFT JOIN imp USING (year) ORDER BY 1""").df()
    out.append(f"\n== {titulo}\n" + df.to_string(index=False))


def declarou(titulo, paises, anos):
    a0, a1 = anos
    df = con.execute(f"""
      SELECT reporter_code, any_value(reporter) AS pais,
             {", ".join(f"sum((year={y})::INT) > 0 AS y{y}" for y in range(a0, a1 + 1))}
      FROM t WHERE reporter_code IN ({lista(paises)}) GROUP BY 1 ORDER BY 2""").df()
    out.append(f"\n== {titulo}\n" + df.to_string(index=False))


declarou("Países-chave: declararam alguma coisa em cada ano?",
         [CHINA, EUA, BRASIL, AUSTRALIA, RUSSIA, INDIA, PORTUGAL, ESPANHA], (2012, 2024))
caso("1. Soja: China importa de EUA e Brasil", CHINA, [EUA, BRASIL], SOJA, (2015, 2024))
caso("2. Milho: China importa do Brasil", CHINA, [BRASIL], MILHO, (2018, 2024))
caso("3a. Embargo russo: Rússia importa (todos os produtos, todos os exportadores)",
     RUSSIA, None, [r[0] for r in con.execute("SELECT DISTINCT item_code FROM t").fetchall()], (2012, 2017))
caso("3b. Embargo russo: Rússia importa peras de Portugal", RUSSIA, [PORTUGAL], PERAS, (2010, 2017))
caso("4a. China importa vinho da Austrália", CHINA, [AUSTRALIA], VINHO, (2017, 2024))
caso("4b. China importa cevada da Austrália", CHINA, [AUSTRALIA], CEVADA, (2017, 2024))
caso_exportador("5. Arroz: a Índia como exportadora (para qualquer destino)", INDIA, ARROZ, (2020, 2024))
caso("6. Porco (fresco/refrigerado): China importa de Espanha e Portugal", CHINA, [ESPANHA, PORTUGAL],
     PORCO, (2016, 2022))

out.append("\n== Itens de carne de porco presentes nos dados (há forma 'frozen'?)")
out.append(con.execute("""SELECT DISTINCT item_code, item FROM t
  WHERE regexp_matches(lower(item), 'pig|swine') ORDER BY 1""").df().to_string(index=False))

open(OUT, "w").write("\n".join(out).lstrip() + "\n")
print("\n".join(out))
