"""Factos para o esquema final (T3.5): o que existe em cada entrada de ano do B2, flags, tipos, tabelas de códigos
e tamanho BSON do B2 em variantes que diferem num só ponto de cada decisão.

Parte A-F (DuckDB, sobre o Parquet):
  A. Medidas presentes em cada entrada de ano (documento B2 + ano): valor, t, An, 1000 An, No.
  B. Flags: distribuição por medida; flags diferentes dentro da mesma entrada e do mesmo documento.
  C. Tipos e limites: inteiros vs não inteiros, máximos face ao int32, casas decimais, double vs texto original.
  D. Limites das chaves (anos, códigos, sentido, anos por documento).
  E. Abelhas (unidade No) e unidades de quantidade por produto.
  F. Tabelas de códigos da FAO (países, produtos, flags): formatos de M49/CPC, nomes lista vs dados.
Parte H (MongoDB local, base temporária `t35_teste_esquema`, apagada no fim): comportamento do MongoDB em casos
  que decidem o esquema — $sum com campo ausente, {} e NaN; filtro null vs $exists; ordem dos campos num _id
  composto e num filtro de upsert; $jsonSchema com int vs double. Sem dados da FAO: documentos mínimos de teste.
  Se o MongoDB não estiver a correr, a parte H é saltada (o resto não depende dela).
Parte G (pymongo/bson): tamanho BSON (sem compressão) do B2 inteiro em 12 variantes e no esquema decidido (VF). Não é o tamanho em disco
  (o WiredTiger comprime); esse mede-se na carga (T3.9).

Uso: .venv/bin/python analises/16_esquema_campos.py
Saída: resultados/16_esquema_campos.txt
"""
import datetime
import os
import time

import bson
import duckdb
from bson import ObjectId

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
COD = os.path.join(BASE, "dados", "brutos", "Trade_DetailedTradeMatrix_E_All_Data_(Normalized)")
OUT = os.path.join(BASE, "resultados", "16_esquema_campos.txt")
INT32_MAX = 2**31 - 1
LIMITE_DOC = 16 * 1024 * 1024  # 16 MiB, limite de um documento BSON

con = duckdb.connect()
con.execute("SET memory_limit='12GB'")
out = []


def p(s=""):
    out.append(s)
    print(s, flush=True)


def q(sql, titulo):
    p(f"\n== {titulo}")
    p(con.execute(sql).df().to_string(index=False))


def csv(nome):
    return f"read_csv('{os.path.join(COD, nome)}', all_varchar=true, header=true)"


t0 = time.time()
# Uma linha por entrada de ano do B2: (declarante, parceiro, produto, sentido, ano), com cada medida e a sua flag.
con.execute(f"""CREATE TABLE e AS
  SELECT reporter_code AS r, partner_code AS p, item_code AS i, split_part(element, ' ', 1) AS s, year AS y,
         max(value) FILTER (WHERE unit = '1000 USD') AS v,  max(flag) FILTER (WHERE unit = '1000 USD') AS fv,
         max(value) FILTER (WHERE unit = 't')        AS t,  max(flag) FILTER (WHERE unit = 't')        AS ft,
         max(value) FILTER (WHERE unit = 'An')       AS an, max(flag) FILTER (WHERE unit = 'An')       AS fan,
         max(value) FILTER (WHERE unit = '1000 An')  AS kan, max(flag) FILTER (WHERE unit = '1000 An') AS fkan,
         max(value) FILTER (WHERE unit = 'No')       AS no, max(flag) FILTER (WHERE unit = 'No')       AS fno,
         count(*) AS linhas
  FROM read_parquet('{PQ}') GROUP BY ALL""")

p("######## Controlo")
q("""SELECT count(*) AS entradas_de_ano, sum(linhas) AS linhas_parquet, max(linhas) AS max_linhas_por_entrada,
            count(DISTINCT (r, p, i, s)) AS documentos_b2 FROM e""",
  "Entradas de ano do B2 (script 15: 26.313.458) e documentos (script 12: 3.319.673)")

# ---------------- A. Medidas presentes ----------------
p("\n######## A. Medidas presentes em cada entrada de ano")
q("""SELECT concat_ws(' + ', CASE WHEN v IS NOT NULL THEN 'valor' END, CASE WHEN t IS NOT NULL THEN 't' END,
                      CASE WHEN an IS NOT NULL THEN 'An' END, CASE WHEN kan IS NOT NULL THEN '1000 An' END,
                      CASE WHEN no IS NOT NULL THEN 'No' END) AS medidas_na_entrada,
            count(*) AS entradas, round(100.0 * count(*) / sum(count(*)) OVER (), 3) AS pct
     FROM e GROUP BY 1 ORDER BY 2 DESC""",
  "Combinações de medidas na mesma entrada (documento B2 + ano)")
q("""SELECT sum((v IS NULL)::INT) AS entradas_sem_valor,
            sum((v IS NOT NULL AND t IS NULL AND an IS NULL AND kan IS NULL AND no IS NULL)::INT) AS so_valor,
            sum((an IS NOT NULL AND kan IS NOT NULL)::INT) AS an_e_1000an_juntos,
            sum((an IS NOT NULL AND kan IS NOT NULL AND an = kan * 1000)::INT) AS dos_quais_an_igual_1000an_x1000
     FROM e""",
  "Entradas sem valor; só com valor; An e 1000 An na mesma entrada (colisão ao converter para cabeças)")
q("""SELECT r, p, i, s, y, an, kan, kan * 1000 AS kan_x1000 FROM e
     WHERE an IS NOT NULL AND kan IS NOT NULL ORDER BY r, p, i, s, y LIMIT 8""",
  "Exemplos de An e 1000 An na mesma entrada (se houver)")

# ---------------- B. Flags ----------------
p("\n######## B. Flags")
q("""SELECT medida, flag, count(*) AS n, round(100.0 * count(*) / sum(count(*)) OVER (PARTITION BY medida), 3) AS pct
     FROM (SELECT 'valor' AS medida, fv AS flag FROM e WHERE v IS NOT NULL
           UNION ALL SELECT 't', ft FROM e WHERE t IS NOT NULL
           UNION ALL SELECT 'cabeças (An ou 1000 An)', coalesce(fan, fkan) FROM e WHERE an IS NOT NULL OR kan IS NOT NULL
           UNION ALL SELECT 'No', fno FROM e WHERE no IS NOT NULL)
     GROUP BY medida, flag ORDER BY medida, flag""",
  "Flag por medida")
q("""WITH x AS (SELECT list_filter([fv, ft, fan, fkan, fno], lambda f: f IS NOT NULL) AS fl FROM e)
     SELECT len(fl) AS medidas_na_entrada, len(list_distinct(fl)) AS flags_distintas, count(*) AS entradas
     FROM x GROUP BY ALL ORDER BY 1, 2""",
  "Flags distintas dentro da mesma entrada de ano")
q("""SELECT fv AS flag_valor, ft AS flag_t, count(*) AS entradas FROM e
     WHERE v IS NOT NULL AND t IS NOT NULL AND fv <> ft GROUP BY ALL ORDER BY 3 DESC""",
  "Entradas com flag do valor diferente da flag das toneladas")
q("""SELECT fv AS flag_valor, coalesce(fan, fkan) AS flag_cabecas, count(*) AS entradas FROM e
     WHERE v IS NOT NULL AND (an IS NOT NULL OR kan IS NOT NULL) AND fv <> coalesce(fan, fkan)
     GROUP BY ALL ORDER BY 3 DESC""",
  "Entradas com flag do valor diferente da flag das cabeças")
q("""SELECT ft AS flag_t, coalesce(fan, fkan) AS flag_cabecas, count(*) AS entradas FROM e
     WHERE t IS NOT NULL AND (an IS NOT NULL OR kan IS NOT NULL) AND ft <> coalesce(fan, fkan)
     GROUP BY ALL ORDER BY 3 DESC""",
  "Entradas com flag das toneladas diferente da flag das cabeças")
q("""WITH d AS (SELECT r, p, i, s, count(DISTINCT f) AS nf
               FROM (SELECT r, p, i, s, unnest(list_filter([fv, ft, fan, fkan, fno], lambda f: f IS NOT NULL)) AS f FROM e)
               GROUP BY ALL)
     SELECT nf AS flags_distintas_no_documento, count(*) AS documentos,
            round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS pct
     FROM d GROUP BY 1 ORDER BY 1""",
  "Flags distintas dentro do mesmo documento B2 (todos os anos e medidas)")

# ---------------- C. Tipos e limites ----------------
p("\n######## C. Tipos e limites dos valores (int32 vai até 2.147.483.647)")
q(f"""SELECT medida, count(x) AS n, sum((x = 0)::INT) AS zeros, sum((x <> round(x))::INT) AS nao_inteiros,
             min(x) AS minimo, max(x) AS maximo, sum((x > {INT32_MAX})::INT) AS acima_de_int32
      FROM (SELECT 'valor (1000 USD)' AS medida, v AS x FROM e
            UNION ALL SELECT 't', t FROM e
            UNION ALL SELECT 'cabeças vindas de An', an FROM e
            UNION ALL SELECT 'cabeças vindas de 1000 An (x1000)', kan * 1000 FROM e
            UNION ALL SELECT 'No (abelhas)', no FROM e)
      WHERE x IS NOT NULL GROUP BY 1 ORDER BY 1""",
  "Por medida: zeros, não inteiros, mínimo, máximo, acima do int32")
q(f"""SELECT unit, length(rtrim(split_part(value_raw, '.', 2), '0')) AS casas_decimais_significativas,
             count(*) AS linhas
      FROM read_parquet('{PQ}') GROUP BY ALL ORDER BY 1, 2""",
  "Casas decimais significativas no texto original (value_raw tem sempre 6)")
q(f"""SELECT count(*) AS linhas, sum((printf('%.6f', value) <> value_raw)::INT) AS double_difere_do_texto
      FROM read_parquet('{PQ}')""",
  "O double do Parquet reproduz o texto original com 6 casas?")

# ---------------- D. Chaves ----------------
p("\n######## D. Limites das chaves")
q("""SELECT min(y) AS ano_min, max(y) AS ano_max, max(r) AS max_reporter, max(p) AS max_partner,
            max(i) AS max_item, string_agg(DISTINCT s, ', ') AS valores_sentido FROM e""",
  "Anos, códigos e sentido")
q("""SELECT max(n) AS max_anos_por_documento, round(avg(n), 2) AS media_anos_por_documento
     FROM (SELECT count(*) AS n FROM e GROUP BY r, p, i, s)""",
  "Anos por documento B2")

# ---------------- E. Abelhas e unidades por produto ----------------
p("\n######## E. Abelhas (No) e unidades de quantidade por produto")
q(f"""SELECT item_code, item, unit, count(*) AS linhas FROM read_parquet('{PQ}')
      WHERE item_code IN (SELECT DISTINCT item_code FROM read_parquet('{PQ}') WHERE unit = 'No')
      GROUP BY ALL ORDER BY 1, 3""",
  "Produtos com a unidade No e todas as suas unidades")
con.execute(f"""CREATE TABLE unid AS
  SELECT item_code, any_value(item) AS item,
         coalesce(string_agg(DISTINCT unit, ' + ' ORDER BY unit) FILTER (WHERE unit <> '1000 USD'), '(sem quantidade)') AS u
  FROM read_parquet('{PQ}') GROUP BY 1""")
q("""SELECT u AS unidades_de_quantidade, count(*) AS produtos, array_to_string(list(item ORDER BY item)[1:6], ' | ') AS exemplos_ate_6
     FROM unid GROUP BY 1 ORDER BY 2 DESC""",
  "Produtos por conjunto de unidades de quantidade (até 6 exemplos)")

# ---------------- F. Tabelas de códigos ----------------
p("\n######## F. Tabelas de códigos da FAO (ficheiros *_ReporterCountries/PartnerCountries/ItemCodes/Flags.csv)")
con.execute(f"""CREATE TABLE lr AS SELECT CAST("Reporter Country Code" AS INT) AS c, "M49 Code" AS m49, "Reporter Countries" AS nome
                FROM {csv('Trade_DetailedTradeMatrix_E_ReporterCountries.csv')}""")
con.execute(f"""CREATE TABLE lp AS SELECT CAST("Partner Country Code" AS INT) AS c, "M49 Code" AS m49, "Partner Countries" AS nome
                FROM {csv('Trade_DetailedTradeMatrix_E_PartnerCountries.csv')}""")
con.execute(f"""CREATE TABLE li AS SELECT CAST("Item Code" AS INT) AS c, "CPC Code" AS cpc, "Item" AS nome
                FROM {csv('Trade_DetailedTradeMatrix_E_ItemCodes.csv')}""")
con.execute(f"""CREATE TABLE dp AS
  SELECT DISTINCT c, m49, nome FROM (
    SELECT reporter_code AS c, reporter_m49_raw AS m49, reporter AS nome FROM read_parquet('{PQ}')
    UNION ALL SELECT partner_code, partner_m49_raw, partner FROM read_parquet('{PQ}'))""")
con.execute(f"""CREATE TABLE di AS SELECT DISTINCT item_code AS c, item_cpc_raw AS cpc, item AS nome FROM read_parquet('{PQ}')""")
q("""SELECT 'lista declarantes' AS lista, count(*) AS linhas, sum((c >= 5000)::INT) AS agregados_ge_5000 FROM lr
     UNION ALL SELECT 'lista parceiros', count(*), sum((c >= 5000)::INT) FROM lp
     UNION ALL SELECT 'lista produtos', count(*), NULL FROM li""",
  "Linhas das listas")
q("""SELECT (SELECT count(*) FROM (SELECT c FROM lr WHERE c < 5000 UNION SELECT c FROM lp WHERE c < 5000)) AS paises_nas_listas,
            (SELECT count(DISTINCT c) FROM dp) AS paises_nos_dados,
            (SELECT count(*) FROM (SELECT c FROM dp GROUP BY c HAVING count(*) > 1)) AS codigos_com_2_nomes_ou_m49_nos_dados""",
  "Países (sem agregados) nas listas vs nos dados (declarante ou parceiro)")
q("""SELECT c, nome FROM (SELECT c, nome FROM lr WHERE c < 5000 UNION SELECT c, nome FROM lp WHERE c < 5000)
     WHERE c NOT IN (SELECT c FROM dp) ORDER BY c""",
  "Países nas listas sem nenhuma linha nos dados")
q("""SELECT count(*) AS codigos_nas_duas_listas, sum((lr.m49 = lp.m49)::INT) AS mesmo_m49,
            sum((lr.nome = lp.nome)::INT) AS mesmo_nome
     FROM lr JOIN lp USING (c) WHERE c < 5000""",
  "Mesmo código nas listas de declarantes e de parceiros: M49 e nome iguais?")
q("""WITH l AS (SELECT c, m49 FROM lr WHERE c < 5000 UNION SELECT c, m49 FROM lp WHERE c < 5000)
     SELECT length(ltrim(m49, '''')) AS digitos, regexp_full_match(ltrim(m49, ''''), '[0-9]+') AS so_digitos,
            count(*) AS paises, sum((ltrim(m49, '''')[1] = '0')::INT) AS comecam_por_zero,
            min(m49) AS exemplo_min, max(m49) AS exemplo_max
     FROM l GROUP BY ALL ORDER BY 1""",
  "Formato do M49 (sem o apóstrofo)")
q("""WITH l AS (SELECT c, m49, nome FROM lr WHERE c < 5000 UNION SELECT c, m49, nome FROM lp WHERE c < 5000)
     SELECT count(*) AS paises_com_dados, sum((l.nome = dp.nome)::INT) AS nome_igual,
            sum((l.nome <> dp.nome AND replace(l.nome, ';', ',') = dp.nome)::INT) AS so_difere_em_ponto_e_virgula,
            sum((l.nome <> dp.nome AND replace(l.nome, ';', ',') <> dp.nome)::INT) AS outras_diferencas,
            sum((l.m49 <> dp.m49)::INT) AS m49_diferente
     FROM dp JOIN l USING (c)""",
  "Nomes e M49 dos países: lista vs dados")
q("""WITH l AS (SELECT c, nome FROM lr WHERE c < 5000 UNION SELECT c, nome FROM lp WHERE c < 5000)
     SELECT c, l.nome AS nome_lista, dp.nome AS nome_dados FROM dp JOIN l USING (c)
     WHERE l.nome <> dp.nome ORDER BY c LIMIT 6""",
  "Exemplos de nomes de países diferentes")
q("""SELECT count(*) AS produtos_lista, (SELECT count(*) FROM di) AS produtos_dados,
            sum((ltrim(cpc, '''')[1] = 'F')::INT) AS cpc_comeca_por_F,
            sum((ltrim(cpc, '''')[1] = '0')::INT) AS cpc_comeca_por_zero,
            sum((contains(cpc, '.'))::INT) AS cpc_com_ponto,
            min(length(ltrim(cpc, ''''))) AS cpc_min_caracteres, max(length(ltrim(cpc, ''''))) AS cpc_max_caracteres
     FROM li""",
  "Formato do CPC (sem o apóstrofo)")
q("""SELECT count(*) AS produtos_com_dados, sum((li.cpc = di.cpc)::INT) AS cpc_igual,
            sum((li.nome = di.nome)::INT) AS nome_igual,
            sum((li.nome <> di.nome AND replace(li.nome, ';', ',') = di.nome)::INT) AS so_difere_em_ponto_e_virgula,
            sum((li.nome <> di.nome AND replace(li.nome, ';', ',') <> di.nome)::INT) AS outras_diferencas
     FROM di JOIN li USING (c)""",
  "Produtos: lista vs dados")
q("""SELECT c, li.nome AS nome_lista, di.nome AS nome_dados FROM di JOIN li USING (c)
     WHERE li.nome <> di.nome ORDER BY c LIMIT 6""",
  "Exemplos de nomes de produtos diferentes")
q("""SELECT c, li.nome AS nome_lista, di.nome AS nome_dados FROM di JOIN li USING (c)
     WHERE li.nome <> di.nome AND replace(li.nome, ';', ',') <> di.nome ORDER BY c""",
  "Produtos cujos nomes diferem em mais do que ';' -> ','")
q("""SELECT c, cpc, nome FROM li WHERE c NOT IN (SELECT c FROM di) ORDER BY c""",
  "Produtos da lista sem dados")
q("""SELECT 'países' AS tabela, sum((NOT regexp_full_match(nome, '[\\x00-\\x7F]*'))::INT) AS nomes_nao_ascii,
            max(strlen(nome)) AS max_bytes_nome FROM dp
     UNION ALL SELECT 'produtos', sum((NOT regexp_full_match(nome, '[\\x00-\\x7F]*'))::INT), max(strlen(nome)) FROM di""",
  "Nomes com caracteres não ASCII e tamanho máximo (bytes UTF-8), nos dados")
q(f"""SELECT * FROM {csv('Trade_DetailedTradeMatrix_E_Flags.csv')}""", "Tabela de flags da FAO")
p(f"\n(partes A-F: {time.time() - t0:.0f} s)")

# ---------------- H. Comportamento do MongoDB (base temporária) ----------------
p("\n######## H. Comportamento do MongoDB em casos que decidem o esquema (base temporária, apagada no fim)")
try:
    from pymongo import MongoClient
    from pymongo.errors import DuplicateKeyError, WriteError

    cli = MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=3000)
    p(f"MongoDB {cli.server_info()['version']}")
    BD_TESTE = "t35_teste_esquema"
    assert BD_TESTE not in cli.list_database_names(), "a base de teste já existe; não se mexe nela"
    tb = cli[BD_TESTE]

    # 1. Quantidade ausente, {} , zero e NaN: o que conta o $sum e o que apanha cada filtro
    c = tb["ausencia"]
    c.insert_many([{"caso": "t = 10", "quantity": {"t": 10.0}},
                   {"caso": "t = 0", "quantity": {"t": 0.0}},
                   {"caso": "quantity = {}", "quantity": {}},
                   {"caso": "sem quantity", "x": 1},
                   {"caso": "quantity = null", "quantity": None},
                   {"caso": "t = NaN (pandas)", "quantity": {"t": float("nan")}}])

    def soma(filtro):
        r = list(c.aggregate([{"$match": filtro}, {"$group": {"_id": None, "s": {"$sum": "$quantity.t"},
                                                               "n": {"$sum": 1}}}]))
        return (r[0]["s"], r[0]["n"]) if r else (None, 0)

    p("\n== $sum de quantity.t (6 documentos de teste: t=10, t=0, quantity={}, sem quantity, quantity=null, t=NaN)")
    s_tudo, n_tudo = soma({})
    s_sem_nan, n_sem_nan = soma({"caso": {"$ne": "t = NaN (pandas)"}})
    p(f"todos os 6: soma = {s_tudo} ({n_tudo} documentos)")
    p(f"sem o NaN: soma = {s_sem_nan} ({n_sem_nan} documentos)")
    p("\n== Que documentos apanha cada filtro")
    for nome, filtro in [("{'quantity.t': null}", {"quantity.t": None}),
                         ("{'quantity.t': {'$exists': false}}", {"quantity.t": {"$exists": False}}),
                         ("{'quantity': {'$exists': false}}", {"quantity": {"$exists": False}}),
                         ("{'quantity': null}", {"quantity": None}),
                         ("{'quantity.t': 0}", {"quantity.t": 0})]:
        p(f"{nome:<38} -> {sorted(d['caso'] for d in c.find(filtro))}")

    # 2. Ordem dos campos: _id composto vs campos de topo num upsert
    c = tb["ordem"]
    c.insert_one({"_id": {"reporter_code": 2, "partner_code": 9}, "n": 1})
    p("\n== _id composto: a ordem dos campos conta?")
    p(f"find(_id = {{reporter_code: 2, partner_code: 9}}) -> {c.count_documents({'_id': {'reporter_code': 2, 'partner_code': 9}})} documento(s)")
    p(f"find(_id = {{partner_code: 9, reporter_code: 2}}) -> {c.count_documents({'_id': {'partner_code': 9, 'reporter_code': 2}})} documento(s)")
    c.update_one({"_id": {"partner_code": 9, "reporter_code": 2}}, {"$set": {"n": 2}}, upsert=True)
    p(f"upsert com o _id na outra ordem -> a coleção fica com {c.count_documents({})} documento(s)")
    c = tb["topo"]
    c.create_index([("reporter_code", 1), ("partner_code", 1)], unique=True)
    c.update_one({"reporter_code": 2, "partner_code": 9}, {"$set": {"n": 1}}, upsert=True)
    c.update_one({"partner_code": 9, "reporter_code": 2}, {"$set": {"n": 2}}, upsert=True)
    p(f"campos de topo + índice único: 2 upserts com os campos em ordens diferentes -> {c.count_documents({})} documento(s)")

    # 3. $jsonSchema: bsonType int vs double vs number
    p("\n== $jsonSchema: o valor 85 enviado como int (85) ou como double (85.0)")
    for tipo in ["int", "double", ["int", "long"], "number"]:
        nome = "v_" + ("_".join(tipo) if isinstance(tipo, list) else tipo)
        tb.create_collection(nome, validator={"$jsonSchema": {"bsonType": "object", "required": ["v"],
                                                              "properties": {"v": {"bsonType": tipo}}}})
        res = []
        for val in (85, 85.0):
            try:
                tb[nome].insert_one({"v": val})
                res.append(f"{val!r}: aceite")
            except WriteError:
                res.append(f"{val!r}: REJEITADO")
        p(f"bsonType {tipo!r:<18} -> {'; '.join(res)}")
    # 4. Índice único com partner_code e sentido à frente: unicidade e regra do prefixo (P3)
    def estagios(no, acc=None):
        acc = [] if acc is None else acc
        if isinstance(no, dict):
            if "stage" in no:
                acc.append(no["stage"] + (f"({no['indexName']})" if "indexName" in no else ""))
            for v in no.values():
                estagios(v, acc)
        elif isinstance(no, list):
            for v in no:
                estagios(v, acc)
        return acc

    c = tb["indice"]
    c.create_index([("partner_code", 1), ("sentido", 1), ("reporter_code", 1), ("item_code", 1)],
                   unique=True, name="unico_partner_sentido_reporter_item")
    c.insert_one({"reporter_code": 2, "partner_code": 185, "item_code": 15, "sentido": "Import"})
    p("\n== Índice único {partner_code, sentido, reporter_code, item_code}")
    try:
        c.insert_one({"item_code": 15, "sentido": "Import", "reporter_code": 2, "partner_code": 185})
        p("a mesma chave outra vez (campos escritos noutra ordem) -> aceite")
    except DuplicateKeyError:
        p("a mesma chave outra vez (campos escritos noutra ordem) -> REJEITADA (DuplicateKeyError)")
    c.insert_many([{"reporter_code": r, "partner_code": 9, "item_code": 15, "sentido": "Import"}
                   for r in range(3, 50)])
    for filtro in [{"partner_code": 185, "sentido": "Import"}, {"partner_code": 185}, {"sentido": "Import"}]:
        plano = c.find(filtro).explain()["queryPlanner"]["winningPlan"]
        p(f"find({filtro}) -> plano: {' <- '.join(estagios(plano))}")

    cli.drop_database(BD_TESTE)
    p(f"\n(base {BD_TESTE} apagada)")
except Exception as erro:  # MongoDB parado ou sem pymongo: as outras partes não dependem desta
    p(f"Parte H não corrida: {erro!r}")

# ---------------- G. Tamanho BSON do B2 ----------------
p("\n######## G. Tamanho BSON do B2 inteiro, por variante (codificador bson do pymongo; sem compressão)")
p("Cada variante difere da V1 num só ponto. O tamanho não depende do valor do ObjectId nem das datas (fixos aqui).")
p("Cabeças = An, ou 1000 An x 1000 (D7). Quantidades e valor como double (como vêm do Parquet), salvo na V3.")
OID = ObjectId()
DATA_CARGA = datetime.datetime(2026, 12, 5, tzinfo=datetime.timezone.utc)
RELEASE_DT = datetime.datetime(2025, 12, 23, tzinfo=datetime.timezone.utc)
LONGOS = dict(r="reporter_code", p="partner_code", i="item_code", s="sentido", a="anos", y="year",
              q="quantidade", t="t", c="cabecas", n="n", v="valor_1000usd")
CURTOS = dict(r="r", p="p", i="i", s="s", a="a", y="y", q="q", t="t", c="c", n="n", v="v")
VARIANTES = [
    ("V1", "base: _id ObjectId + 4 campos de topo; nomes da D7/D10; sem flag, sem campos da D2", {}),
    ("V2", "V1 com _id = {reporter_code, partner_code, item_code, sentido} (sem os 4 campos de topo)",
     dict(id_comp=True)),
    ("V3", "V1 com valor_1000usd inteiro (int32) quando o valor é inteiro", dict(valor_int=True)),
    ("V4", "V1 + 1 flag por ano (campo `flag`)", dict(flag="ano")),
    ("V5", "V1 + 1 flag por medida (`flag_valor`, `flag_t`, `flag_cabecas`, `flag_n`)", dict(flag="medida")),
    ("V6", "V1 + `release` texto \"2025-12-23\" + `data_carga` Date, em cada ano", dict(d2="texto")),
    ("V7", "V1 + `release` Date + `data_carga` Date, em cada ano", dict(d2="data")),
    ("V8", "V1 com nomes de 1 letra (r, p, i, s, a, y, q{t, c, n}, v)", dict(N=CURTOS)),
    ("V9", "V5 mas só quando a flag não é A (ausente = A)", dict(flag="medida_nao_A")),
    ("V10", "V1 + 1 flag por documento (campo `flag` no topo)", dict(flag="documento")),
    ("V11", "V1 + `load_id` int32 em cada ano (número da carga; release e data ficam na coleção cargas)",
     dict(d2="carga_int")),
    ("V12", "V1 + `load_id` ObjectId em cada ano (_id do documento da carga)", dict(d2="carga_oid")),
    ("VF", "esquema decidido por AlexandreAlface na T3.5 (nomes em inglês, inteiros, quantity {} quando falta, "
           "flags só quando não são A, load_id int)", dict(final=True)),
]


def documento_final(chave, ents):
    anos = []
    for (y, v, fv, t, ft, cab, fcab, no, fno) in ents:
        qd = {}
        if t is not None:
            qd["t"] = t
        if cab is not None:
            qd["head"] = int(cab)
        if no is not None:
            qd["number"] = int(no)
        ent = {"year": y, "quantity": qd, "value_1000usd": int(v)}
        for campo, x, fx in (("flag_value", v, fv), ("flag_t", t, ft), ("flag_head", cab, fcab),
                             ("flag_number", no, fno)):
            if x is not None and fx != "A":
                ent[campo] = fx
        ent["load_id"] = 1
        anos.append(ent)
    r, pc, ic, s = chave
    return {"_id": OID, "reporter_code": r, "partner_code": pc, "item_code": ic, "flow": s, "years": anos}


def documento(chave, ents, N=LONGOS, id_comp=False, valor_int=False, flag=None, d2=None):
    lista = []
    for (y, v, fv, t, ft, cab, fcab, no, fno) in ents:
        ent = {N["y"]: y}
        qd = {}
        if t is not None:
            qd[N["t"]] = t
        if cab is not None:
            qd[N["c"]] = cab
        if no is not None:
            qd[N["n"]] = no
        if qd:
            ent[N["q"]] = qd
        if v is not None:
            ent[N["v"]] = int(v) if (valor_int and v == int(v)) else v
        if flag == "ano":
            ent["flag"] = fv or ft or fcab or fno
        elif flag in ("medida", "medida_nao_A"):
            so_nao_a = flag == "medida_nao_A"
            for campo, x, fx in (("flag_valor", v, fv), ("flag_t", t, ft), ("flag_cabecas", cab, fcab),
                                 ("flag_n", no, fno)):
                if x is not None and not (so_nao_a and fx == "A"):
                    ent[campo] = fx
        if d2 == "texto":
            ent["release"] = "2025-12-23"
            ent["data_carga"] = DATA_CARGA
        elif d2 == "data":
            ent["release"] = RELEASE_DT
            ent["data_carga"] = DATA_CARGA
        elif d2 == "carga_int":
            ent["load_id"] = 1
        elif d2 == "carga_oid":
            ent["load_id"] = OID
        lista.append(ent)
    r, pc, ic, s = chave
    if id_comp:
        return {"_id": {N["r"]: r, N["p"]: pc, N["i"]: ic, N["s"]: s}, N["a"]: lista}
    d = {"_id": OID, N["r"]: r, N["p"]: pc, N["i"]: ic, N["s"]: s, N["a"]: lista}
    if flag == "documento":
        d["flag"] = "A"  # o tamanho é o mesmo para qualquer código de 1 letra
    return d


tot = {k: 0 for k, _, _ in VARIANTES}
mx = {k: 0 for k, _, _ in VARIANTES}
ndocs = 0
valor_nao_inteiro = 0


def fechar(chave, ents):
    global ndocs
    ndocs += 1
    for k, _, kw in VARIANTES:
        doc = documento_final(chave, ents) if kw.get("final") else documento(chave, ents, **kw)
        n = len(bson.encode(doc))
        tot[k] += n
        if n > mx[k]:
            mx[k] = n


t1 = time.time()
leitor = con.sql("""SELECT r, p, i, s, y, v, fv, t, ft,
                               coalesce(an, kan * 1000) AS cab, coalesce(fan, fkan) AS fcab, no, fno
                        FROM e ORDER BY r, p, i, s, y""").to_arrow_reader(1_000_000)
chave_atual, ents = None, []
for lote in leitor:
    d = lote.to_pydict()
    for j in range(lote.num_rows):
        chave = (d["r"][j], d["p"][j], d["i"][j], d["s"][j])
        if chave != chave_atual:
            if chave_atual is not None:
                fechar(chave_atual, ents)
            chave_atual, ents = chave, []
        v = d["v"][j]
        if v is not None and v != int(v):
            valor_nao_inteiro += 1
        ents.append((d["y"][j], v, d["fv"][j], d["t"][j], d["ft"][j], d["cab"][j], d["fcab"][j],
                     d["no"][j], d["fno"][j]))
if chave_atual is not None:
    fechar(chave_atual, ents)

MB = 1024 * 1024
base = tot["V1"]
p(f"\nDocumentos codificados: {ndocs:,}; valores não inteiros (ficam double na V3): {valor_nao_inteiro:,}")
p(f"\n{'var':<4} {'total (MiB)':>12} {'vs V1 (MiB)':>12} {'vs V1':>8} {'bytes/doc':>10} {'maior doc (bytes)':>18}  descrição")
for k, desc, _ in VARIANTES:
    p(f"{k:<4} {tot[k] / MB:>12,.1f} {(tot[k] - base) / MB:>+12,.1f} {100 * (tot[k] - base) / base:>+7.1f}% "
      f"{tot[k] / ndocs:>10,.1f} {mx[k]:>18,}  {desc}")
p(f"\nLimite de um documento BSON: {LIMITE_DOC:,} bytes (16 MiB).")
p(f"(parte G: {time.time() - t1:.0f} s)")

with open(OUT, "w") as f:
    f.write("\n".join(out) + "\n")
