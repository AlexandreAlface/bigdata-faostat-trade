"""Perfil do dataset a partir do Parquet gerado por 01_csv_para_parquet.py.

Secção A: refaz as medições da tabela "O que já medimos" do prompt (que não tinham script).
Secção B: controlos de qualidade (chave natural, zeros/negativos, unidades, nomes, códigos).
Secção C: distribuições (por ano, por declarante, flags por ano) -> Volume/Velocidade/Veracidade.

Uso: .venv/bin/python analises/02_perfil.py
Saídas: resultados/02_perfil.txt e resultados/02_*.csv
"""
import os
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
COD = os.path.join(BASE, "dados", "brutos", "Trade_DetailedTradeMatrix_E_All_Data_(Normalized)")
RES = os.path.join(BASE, "resultados")

con = duckdb.connect()
con.execute("SET memory_limit='12GB'; SET threads=16;")
con.execute(f"CREATE VIEW t AS SELECT * FROM read_parquet('{PQ}')")
for nome in ["ItemCodes", "ReporterCountries", "PartnerCountries", "Elements", "Flags"]:
    con.execute(f"""CREATE TABLE c_{nome} AS SELECT * FROM read_csv(
        '{COD}/Trade_DetailedTradeMatrix_E_{nome}.csv', header=true, all_varchar=true)""")

out = []


def sec(titulo):
    out.append(f"\n== {titulo}")


def q(sql, titulo=None, csv=None, max_linhas=60):
    rel = con.sql(sql)
    df = rel.df()
    if titulo:
        sec(titulo)
    if csv:
        df.to_csv(os.path.join(RES, csv), index=False)
        out.append(f"(tabela completa em resultados/{csv}; {len(df)} linhas)")
    if max_linhas > 0:
        out.append(df.head(max_linhas).to_string(index=False))
    return df


# ---------------- A. Reprodução das medições anteriores ----------------
out.append("######## A. Reprodução das medições anteriores")
q("SELECT count(*) AS registos FROM t", "Registos no formato longo")
q("""SELECT count(*) AS series,
          round((SELECT count(*) FROM t)*1.0/count(*),2) AS anos_com_valor_por_serie,
          round(100.0*(SELECT count(*) FROM t)/(count(*)*(SELECT count(DISTINCT year) FROM t)),1)
            AS pct_preenchimento_1986_2024
     FROM (SELECT DISTINCT reporter_code, partner_code, item_code, element_code FROM t)""",
  "Séries (declarante, parceiro, produto, elemento) — preenchimento sobre 39 anos (1986–2024)")
q("""SELECT element_code, element, unit, count(*) AS n FROM t
     GROUP BY ALL ORDER BY element_code, unit""", "Elementos e unidades presentes nos dados",
  csv="02_elementos_unidades.csv")
q("""SELECT t.flag, f.Description AS descricao, count(*) AS n,
          round(100.0*count(*)/sum(count(*)) OVER (),2) AS pct
     FROM t LEFT JOIN c_Flags f ON f.Flag = t.flag GROUP BY ALL ORDER BY n DESC""", "Flags")
q("""SELECT min(year) AS ano_min, max(year) AS ano_max, count(DISTINCT year) AS anos,
          sum((year <> year_code)::INT) AS linhas_year_diferente_year_code FROM t""", "Anos")
q("SELECT count(*) AS linhas_declarante_igual_parceiro FROM t WHERE reporter_code = partner_code",
  "Declarante = parceiro")
q("""SELECT sum((reporter_code >= 5000)::INT) AS linhas_declarante_agregado,
          sum((partner_code >= 5000)::INT) AS linhas_parceiro_agregado FROM t""",
  "Agregados (código >= 5000) nas linhas de dados")
q("""SELECT (SELECT count(*) FROM c_ReporterCountries WHERE "Reporter Country Code"::INT >= 5000) AS agreg_lista_declarantes,
          (SELECT count(*) FROM c_PartnerCountries WHERE "Partner Country Code"::INT >= 5000) AS agreg_lista_parceiros""",
  "Agregados (código >= 5000) nas listas de códigos")
q("""SELECT count(DISTINCT reporter_code) AS declarantes, count(DISTINCT partner_code) AS parceiros,
          count(DISTINCT item_code) AS produtos FROM t""", "Cardinalidades")
q("""WITH r AS (SELECT DISTINCT reporter_code AS c FROM t),
          p AS (SELECT partner_code AS c, any_value(partner) AS nome, count(*) AS linhas,
                       min(year) AS ano_min, max(year) AS ano_max
                FROM t GROUP BY 1)
     SELECT p.* FROM p ANTI JOIN r USING (c) ORDER BY linhas DESC""",
  "Países/territórios que só aparecem como parceiro", csv="02_so_parceiros.csv")
q("""SELECT (SELECT count(*) FROM c_ReporterCountries WHERE "Reporter Country Code"::INT < 5000) AS declarantes_na_lista,
          (SELECT count(*) FROM c_PartnerCountries WHERE "Partner Country Code"::INT < 5000) AS parceiros_na_lista,
          (SELECT count(DISTINCT reporter_code) FROM t) AS declarantes_com_dados,
          (SELECT count(DISTINCT partner_code) FROM t) AS parceiros_com_dados""",
  "Listas de códigos (sem agregados) vs códigos com dados")
q("""SELECT "Reporter Country Code"::INT AS codigo, "Reporter Countries" AS nome
     FROM c_ReporterCountries WHERE "Reporter Country Code"::INT < 5000
       AND "Reporter Country Code"::INT NOT IN (SELECT DISTINCT reporter_code FROM t)""",
  "Declarantes na lista sem nenhuma linha como declarante")
q("""SELECT "Partner Country Code"::INT AS codigo, "Partner Countries" AS nome
     FROM c_PartnerCountries WHERE "Partner Country Code"::INT < 5000
       AND "Partner Country Code"::INT NOT IN (SELECT DISTINCT partner_code FROM t)""",
  "Parceiros na lista sem nenhuma linha como parceiro")
q("""WITH r AS (SELECT DISTINCT reporter_code AS c FROM t),
          p AS (SELECT DISTINCT partner_code AS c FROM t)
     SELECT r.c AS reporter_code, (SELECT any_value(reporter) FROM t WHERE reporter_code=r.c) AS nome
     FROM r ANTI JOIN p USING (c)""", "Declarantes que nunca aparecem como parceiro")
q("""SELECT sum((regexp_matches(reporter || partner || item, '[^\\x00-\\x7F]'))::INT) AS linhas_com_nao_ascii
     FROM t""", "Codificação: linhas com caracteres não-ASCII em nomes")

# ---------------- B. Qualidade ----------------
out.append("\n######## B. Controlos de qualidade")
q("""SELECT count(*) AS chaves_duplicadas, coalesce(sum(n),0) AS linhas_envolvidas FROM (
       SELECT reporter_code, partner_code, item_code, element_code, year, count(*) n
       FROM t GROUP BY ALL HAVING count(*) > 1)""",
  "Duplicados na chave natural (declarante, parceiro, produto, elemento, ano)")
q("""SELECT element, sum((value = 0)::INT) AS zeros, sum((value < 0)::INT) AS negativos,
          round(100.0*sum((value = 0)::INT)/count(*),2) AS pct_zeros,
          min(value) AS minimo, max(value) AS maximo FROM t GROUP BY 1 ORDER BY 1""",
  "Zeros e negativos por elemento")
q("""SELECT count(*) AS pares_qtd_valor,
          sum((q.value > 0 AND v.value = 0)::INT) AS qtd_pos_valor_zero,
          sum((q.value = 0 AND v.value > 0)::INT) AS qtd_zero_valor_pos
     FROM t q JOIN t v ON q.reporter_code=v.reporter_code AND q.partner_code=v.partner_code
       AND q.item_code=v.item_code AND q.year=v.year
       AND ((q.element='Import quantity' AND v.element='Import value')
         OR (q.element='Export quantity' AND v.element='Export value'))""",
  "Coerência quantidade vs valor na mesma observação")
q("""SELECT element, count(*) AS n, sum((value <> round(value))::INT) AS nao_inteiros,
          round(100.0*sum((value <> round(value))::INT)/count(*),2) AS pct_nao_inteiros,
          sum((value > 0 AND value < 1)::INT) AS entre_0_e_1
     FROM t GROUP BY 1 ORDER BY 1""", "Valores não inteiros por elemento (PDF diz quantidades arredondadas à tonelada)")
q("""SELECT DISTINCT length(split_part(value_raw,'.',2)) AS casas_decimais_texto FROM t""",
  "Casas decimais no texto de Value")
q("""SELECT item_code, count(DISTINCT item_cpc_raw) AS n_cpc, count(DISTINCT item) AS n_nomes
     FROM t GROUP BY 1 HAVING count(DISTINCT item_cpc_raw) > 1 OR count(DISTINCT item) > 1""",
  "Produtos com mais de um CPC ou nome nos dados")
q("""SELECT item_cpc_raw, count(DISTINCT item_code) AS n_item_code FROM t GROUP BY 1
     HAVING count(DISTINCT item_code) > 1""", "CPC partilhado por mais de um Item Code")
q("""SELECT sum((left(item_cpc_raw,1) = '''')::INT) AS cpc_com_apostrofo,
          sum((left(item_cpc_raw,2) = '''F')::INT) AS cpc_F,
          count(DISTINCT CASE WHEN left(item_cpc_raw,2)='''F' THEN item_code END) AS produtos_cpc_F,
          sum((left(reporter_m49_raw,1) = '''')::INT) AS m49_rep_com_apostrofo
     FROM t""", "Formato dos códigos CPC e M49")
q("""WITH d AS (SELECT DISTINCT item_code, item FROM t)
     SELECT count(*) AS produtos_nos_dados,
            sum((c.Item IS NULL)::INT) AS sem_codigo_na_tabela,
            sum((c.Item IS NOT NULL AND c.Item <> d.item)::INT) AS nome_diferente_da_tabela,
            sum((c.Item IS NOT NULL AND c.Item <> d.item
                 AND replace(c.Item,';',',') = d.item)::INT) AS diferenca_so_ponto_e_virgula
     FROM d LEFT JOIN c_ItemCodes c ON c."Item Code"::INT = d.item_code""",
  "Nomes de produtos: dados vs tabela ItemCodes")
q("""SELECT (SELECT count(*) FROM c_ItemCodes) AS produtos_na_tabela,
          (SELECT count(DISTINCT item_code) FROM t) AS produtos_nos_dados""",
  "Produtos na tabela de códigos vs com dados")
q("""WITH d AS (SELECT DISTINCT reporter_code AS c, reporter AS n FROM t
               UNION SELECT DISTINCT partner_code, partner FROM t)
     SELECT count(*) AS pares_codigo_nome, count(DISTINCT c) AS codigos,
            sum((p."Partner Countries" IS NOT NULL AND p."Partner Countries" <> d.n)::INT) AS nome_diferente_tabela_parceiros
     FROM d LEFT JOIN c_PartnerCountries p ON p."Partner Country Code"::INT = d.c""",
  "Nomes de países: consistência código-nome")
q("""WITH d AS (SELECT DISTINCT partner_code AS c, partner AS n FROM t)
     SELECT d.c, d.n AS nome_nos_dados, p."Partner Countries" AS nome_na_tabela
     FROM d JOIN c_PartnerCountries p ON p."Partner Country Code"::INT = d.c
     WHERE p."Partner Countries" <> d.n ORDER BY d.c""", "Países com nome diferente da tabela")
q("""SELECT d.item_code, d.item AS nome_nos_dados, c.Item AS nome_na_tabela
     FROM (SELECT DISTINCT item_code, item FROM t) d JOIN c_ItemCodes c ON c."Item Code"::INT = d.item_code
     WHERE c.Item <> d.item AND replace(c.Item,';',',') <> d.item ORDER BY d.item_code""",
  "Produtos com nome diferente da tabela (além de ';' vs ',')")
q("""SELECT "Item Code" AS item_code, "CPC Code" AS cpc, Item FROM c_ItemCodes
     WHERE "Item Code"::INT NOT IN (SELECT DISTINCT item_code FROM t)""",
  "Produtos na tabela sem dados")
q("""SELECT DISTINCT item_code, item_cpc_raw, item FROM t WHERE left(item_cpc_raw,2)='''F'
     ORDER BY item_code""", "Produtos com CPC 'F' (códigos FAO, não CPC oficial)", max_linhas=30)

# ---------------- C. Distribuições ----------------
out.append("\n######## C. Distribuições")
q("""SELECT year, count(*) AS registos, count(DISTINCT reporter_code) AS declarantes,
          count(DISTINCT partner_code) AS parceiros, count(DISTINCT item_code) AS produtos,
          round(count(*)*1.0/count(DISTINCT reporter_code)) AS registos_por_declarante
     FROM t GROUP BY 1 ORDER BY 1""", "Registos por ano", csv="02_por_ano.csv", max_linhas=40)
df = q("""SELECT reporter_code, any_value(reporter) AS declarante, count(*) AS registos,
          count(DISTINCT year) AS anos, min(year) AS ano_min, max(year) AS ano_max
     FROM t GROUP BY 1 ORDER BY registos DESC""", "Registos por declarante (top 15)",
       csv="02_por_declarante.csv", max_linhas=15)
tot = df.registos.sum()
s = df.registos.sort_values(ascending=False).reset_index(drop=True)
out.append(f"Quota top-1: {100*s[:1].sum()/tot:.2f}% | top-10: {100*s[:10].sum()/tot:.2f}% | "
           f"top-20: {100*s[:20].sum()/tot:.2f}% | mediana: {int(s.median()):,} | "
           f"mínimo: {int(s.min()):,} | máximo: {int(s.max()):,} (n={len(s)})")
q("""SELECT year, flag, count(*) AS n FROM t GROUP BY ALL ORDER BY year, flag""",
  "Flags por ano", csv="02_flags_por_ano.csv", max_linhas=0)
q("""PIVOT (SELECT printf('%d-%d', greatest((year//5)*5, 1986), least((year//5)*5+4, 2024)) AS quinquenio, flag FROM t) ON flag USING count(*) ORDER BY quinquenio""",
  "Flags por quinquénio")
q("""SELECT reporter_code, any_value(reporter) AS declarante, count(*) AS registos,
          round(100.0*sum((flag<>'A')::INT)/count(*),1) AS pct_nao_oficial
     FROM t GROUP BY 1 HAVING sum((flag<>'A')::INT) > 0 ORDER BY pct_nao_oficial DESC""",
  "Declarantes com dados não oficiais (top 15)", csv="02_flags_por_declarante.csv", max_linhas=15)

open(os.path.join(RES, "02_perfil.txt"), "w").write("\n".join(out) + "\n")
print("\n".join(out))
