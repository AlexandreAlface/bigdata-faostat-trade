"""T3.7 — Script de preparação: Parquet da FAO -> ficheiros intermédios prontos a carregar no MongoDB (D12).

O que faz (D7, D8, D11, D12):
  1. Verifica à partida o que o validador do MongoDB não vê e PÁRA se encontrar (D12, ponto 5): unidade ou sentido
     desconhecido, valor nulo, linha repetida, `An` e `1000 An` no mesmo ano, valor inteiro com casas decimais
     (`1000 USD`, `An`, `1000 An` x 1000, `No`), ano sem valor. As flags novas ficam para o validador.
  2. No DuckDB (o trabalho pesado; D12, ponto 4): tira os apóstrofos (M49, CPC), põe as unidades lado a lado,
     `1000 An` x 1000 -> `head`, converte os tipos (códigos e ano int; valor, cabeças e `No` inteiros; `t` double),
     flag A -> nula, e agrupa num documento por declarante + parceiro + produto + sentido (B2, coleção `trade_flows`).
     Os anos ficam por ordem qualquer dentro do documento: ordenar dentro da lista esgota a memória com 4 GB
     (script 21; a D11 não obriga a ordem).
  3. Escreve os ficheiros intermédios em Parquet, já com os nomes dos campos da D11: `trade_flows.parquet`,
     `countries.parquet` (221), `items.parquet` (572), `flags.parquet` (4). O carregador (T3.8/T3.9) só tem de
     omitir os campos nulos e acrescentar `load_id`.
  4. Confere os ficheiros contra o Parquet de origem (D12, ponto 10): nº de documentos e de anos, nº de cada medida
     e de flags não A por medida, nº de países, produtos e flags. Se algo não bate, PÁRA sem escrever o manifesto.
  5. Escreve `manifesto.json` (anos, subconjunto, contagens esperadas, sha256 dos ficheiros escritos e dos zips da
     FAO — para a coleção `loads` e para o carregador saber se o release já foi carregado; D12, ponto 9).
     Sem manifesto = preparação que não terminou.

Opções:
  --anos 1986-2023 | 2024 | 1986-2024   anos a preparar (por omissão, todos)
  --declarante 174                        só um declarante (protótipo da T3.8)
Variáveis de ambiente: DUCKDB_MEMORY_LIMIT (por omissão 4GB: a máquina mais fraca do grupo tem 8 GB — D12).

Uso: .venv/bin/python analises/22_preparar_b2.py --anos 1986-2023
Saída: dados/processados/preparado/<anos>[_r<declarante>]/ (fora do Git) e resultados/22_preparar_b2_<etiqueta>.txt
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time

import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
COD = os.path.join(BASE, "dados", "brutos", "Trade_DetailedTradeMatrix_E_All_Data_(Normalized)")
SHA = os.path.join(BASE, "docs", "fontes", "sha256_zips_faostat.txt")
UNIDADES = ("1000 USD", "t", "An", "1000 An", "No")

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--anos", default=None, help="ex.: 1986-2023, 2024")
ap.add_argument("--declarante", type=int, default=None, help="código FAO do declarante (subconjunto da T3.8)")
args = ap.parse_args()

if args.anos:
    a, _, b = args.anos.partition("-")
    ano_ini, ano_fim = int(a), int(b or a)
else:
    ano_ini, ano_fim = None, None
etiqueta = (args.anos or "todos") + (f"_r{args.declarante}" if args.declarante else "")
DEST = os.path.join(BASE, "dados", "processados", "preparado", etiqueta)
OUT = os.path.join(BASE, "resultados", f"22_preparar_b2_{etiqueta}.txt")

out = []


def p(s=""):
    out.append(s)
    print(s, flush=True)


def fim(codigo):
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    sys.exit(codigo)


def caminho(x):
    return x.replace("\\", "/")


def sha256(ficheiro):
    h = hashlib.sha256()
    with open(ficheiro, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


t_inicio = time.time()
limite = os.environ.get("DUCKDB_MEMORY_LIMIT", "4GB")
tmp = tempfile.mkdtemp(prefix="t37_prep_")
con = duckdb.connect()
con.execute(f"SET memory_limit='{limite}'")
con.execute(f"SET temp_directory='{caminho(tmp)}'")
con.execute("SET preserve_insertion_order=false")
p(f"Preparação {etiqueta}: corrida em {datetime.datetime.now().isoformat(timespec='seconds')}; "
  f"DuckDB {duckdb.__version__}; memory_limit={limite}")

filtro = []
if ano_ini is not None:
    filtro.append(f"year BETWEEN {ano_ini} AND {ano_fim}")
if args.declarante is not None:
    filtro.append(f"reporter_code = {args.declarante}")
ONDE = ("WHERE " + " AND ".join(filtro)) if filtro else ""
con.execute(f"CREATE VIEW fonte AS SELECT * FROM read_parquet('{caminho(PQ)}') {ONDE}")


def um(sql):
    return con.execute(sql).fetchall()[0]


try:
    # ---------------- 1. Verificações à partida ----------------
    p("\n== 1. Verificações à partida (o que o validador não vê; se falhar, pára)")
    lista_u = ", ".join(f"'{u}'" for u in UNIDADES)
    verif = [
        ("linhas", f"SELECT count(*) FROM fonte", None),
        ("unidade desconhecida", f"SELECT count(*) FROM fonte WHERE unit NOT IN ({lista_u}) OR unit IS NULL", 0),
        ("sentido desconhecido (Element)",
         "SELECT count(*) FROM fonte WHERE split_part(element, ' ', 1) NOT IN ('Import', 'Export') "
         "OR element IS NULL", 0),
        ("código ou ano nulo", "SELECT count(*) FROM fonte WHERE reporter_code IS NULL OR partner_code IS NULL "
                               "OR item_code IS NULL OR year IS NULL", 0),
        ("valor nulo", "SELECT count(*) FROM fonte WHERE value IS NULL", 0),
        ("valor negativo", "SELECT count(*) FROM fonte WHERE value < 0", 0),
        ("linha repetida (declarante, parceiro, produto, elemento, ano, unidade)",
         "SELECT count(*) - count(DISTINCT (reporter_code, partner_code, item_code, element, year, unit)) FROM fonte",
         0),
        ("inteiro com casas decimais (1000 USD, An, No; 1000 An x 1000)",
         "SELECT count(*) FROM fonte WHERE (unit IN ('1000 USD', 'An', 'No') AND value <> round(value)) "
         "OR (unit = '1000 An' AND 1000 * value <> round(1000 * value))", 0),
        ("An e 1000 An no mesmo documento + ano",
         "SELECT count(*) FROM (SELECT 1 FROM fonte WHERE unit IN ('An', '1000 An') "
         "GROUP BY reporter_code, partner_code, item_code, split_part(element, ' ', 1), year "
         "HAVING count(DISTINCT unit) > 1)", 0),
        ("documento + ano sem valor (1000 USD)",
         "SELECT count(*) FROM (SELECT 1 FROM fonte "
         "GROUP BY reporter_code, partner_code, item_code, split_part(element, ' ', 1), year "
         "HAVING count(*) FILTER (WHERE unit = '1000 USD') = 0)", 0),
    ]
    falhas = 0
    for nome, sql, esperado in verif:
        n = um(sql)[0]
        estado = "" if esperado is None else ("ok" if n == esperado else "FALHA")
        falhas += estado == "FALHA"
        p(f"  {nome:<72} {n:>12,}  {estado}")
    if um("SELECT count(*) FROM fonte")[0] == 0:
        p("  FALHA: nenhuma linha para estes anos/declarante")
        falhas += 1
    if falhas:
        p(f"\nPÁRA: {falhas} verificação(ões) falharam; nada foi escrito.")
        fim(1)

    # ---------------- 2. e 3. Transformar, agrupar e escrever ----------------
    p("\n== 2-3. Transformar e agrupar no DuckDB; escrever os ficheiros intermédios")
    if os.path.exists(DEST):
        shutil.rmtree(DEST)  # uma preparação anterior destes anos (com ou sem manifesto) é substituída
    os.makedirs(DEST)
    con.execute("""CREATE VIEW anos AS
      SELECT reporter_code::INTEGER AS reporter_code, partner_code::INTEGER AS partner_code,
             item_code::INTEGER AS item_code, split_part(element, ' ', 1) AS flow, year::INTEGER AS year,
             max(value) FILTER (WHERE unit = 't')::DOUBLE AS t,
             coalesce(max(value) FILTER (WHERE unit = 'An'),
                      1000 * max(value) FILTER (WHERE unit = '1000 An'))::BIGINT AS head,
             max(value) FILTER (WHERE unit = 'No')::BIGINT AS number,
             max(value) FILTER (WHERE unit = '1000 USD')::BIGINT AS value_1000usd,
             nullif(max(flag) FILTER (WHERE unit = '1000 USD'), 'A') AS flag_value,
             nullif(max(flag) FILTER (WHERE unit = 't'), 'A') AS flag_t,
             nullif(coalesce(max(flag) FILTER (WHERE unit = 'An'),
                             max(flag) FILTER (WHERE unit = '1000 An')), 'A') AS flag_head,
             nullif(max(flag) FILTER (WHERE unit = 'No'), 'A') AS flag_number
      FROM fonte GROUP BY ALL""")
    ficheiros = {}
    t = time.time()
    ficheiros["trade_flows"] = os.path.join(DEST, "trade_flows.parquet")
    con.execute(f"""COPY (
      SELECT reporter_code, partner_code, item_code, flow,
             list(struct_pack(year, quantity := struct_pack(t, head, number), value_1000usd,
                              flag_value, flag_t, flag_head, flag_number)) AS years
      FROM anos GROUP BY reporter_code, partner_code, item_code, flow
    ) TO '{caminho(ficheiros['trade_flows'])}' (FORMAT parquet)""")
    p(f"  trade_flows.parquet: {time.time() - t:.1f} s")

    # coleções de referência (D8, D11): sempre completas, não dependem dos anos nem do declarante
    tudo = f"read_parquet('{caminho(PQ)}')"
    ficheiros["countries"] = os.path.join(DEST, "countries.parquet")
    con.execute(f"""COPY (
      SELECT DISTINCT c::INTEGER AS _id, nome AS name, ltrim(m49, '''') AS m49 FROM (
        SELECT reporter_code AS c, reporter AS nome, reporter_m49_raw AS m49 FROM {tudo}
        UNION ALL SELECT partner_code, partner, partner_m49_raw FROM {tudo}) ORDER BY _id
    ) TO '{caminho(ficheiros['countries'])}' (FORMAT parquet)""")
    csv_itens = caminho(os.path.join(COD, "Trade_DetailedTradeMatrix_E_ItemCodes.csv"))
    ficheiros["items"] = os.path.join(DEST, "items.parquet")
    con.execute(f"""COPY (
      WITH lista AS (SELECT CAST("Item Code" AS INTEGER) AS c, ltrim("CPC Code", '''') AS cpc, "Item" AS nome
                     FROM read_csv('{csv_itens}', all_varchar = true, header = true)),
           dados AS (SELECT item_code AS c, any_value(item) AS nome,
                            list(DISTINCT CASE unit WHEN 't' THEN 't' WHEN 'An' THEN 'head' WHEN '1000 An' THEN 'head'
                                                    WHEN 'No' THEN 'number' END)
                              FILTER (WHERE unit <> '1000 USD') AS u
                     FROM {tudo} GROUP BY item_code)
      SELECT lista.c AS _id, coalesce(dados.nome, lista.nome) AS name, lista.cpc AS cpc,
             list_sort(coalesce(dados.u, []::VARCHAR[])) AS quantity_units
      FROM lista LEFT JOIN dados USING (c) ORDER BY _id
    ) TO '{caminho(ficheiros['items'])}' (FORMAT parquet)""")
    csv_flags = caminho(os.path.join(COD, "Trade_DetailedTradeMatrix_E_Flags.csv"))
    ficheiros["flags"] = os.path.join(DEST, "flags.parquet")
    con.execute(f"""COPY (
      SELECT trim(column0) AS _id, trim(column1) AS description
      FROM read_csv('{csv_flags}', all_varchar = true, header = false, skip = 1) ORDER BY _id
    ) TO '{caminho(ficheiros['flags'])}' (FORMAT parquet)""")
    for k, f in ficheiros.items():
        p(f"  {os.path.basename(f):<22} {os.path.getsize(f) / 2**20:>8.1f} MiB")

    # ---------------- 4. Conferir contra o Parquet de origem ----------------
    p("\n== 4. Conferir os ficheiros contra o Parquet de origem (se falhar, pára sem manifesto)")
    tf = f"read_parquet('{caminho(ficheiros['trade_flows'])}')"
    ent = f"(SELECT unnest(years) AS a FROM {tf})"
    chave = "reporter_code, partner_code, item_code, split_part(element, ' ', 1)"
    conf = [
        ("documentos", f"SELECT count(DISTINCT ({chave})) FROM fonte", f"SELECT count(*) FROM {tf}"),
        ("anos (documento + ano)", f"SELECT count(DISTINCT ({chave}, year)) FROM fonte",
         f"SELECT count(*) FROM {ent}"),
        ("value_1000usd", "SELECT count(*) FROM fonte WHERE unit = '1000 USD'",
         f"SELECT count(a.value_1000usd) FROM {ent}"),
        ("quantity.t", "SELECT count(*) FROM fonte WHERE unit = 't'", f"SELECT count(a.quantity.t) FROM {ent}"),
        ("quantity.head", "SELECT count(*) FROM fonte WHERE unit IN ('An', '1000 An')",
         f"SELECT count(a.quantity.head) FROM {ent}"),
        ("quantity.number", "SELECT count(*) FROM fonte WHERE unit = 'No'",
         f"SELECT count(a.quantity.number) FROM {ent}"),
        ("anos sem quantidade (quantity = {})",
         f"SELECT count(*) FROM (SELECT 1 FROM fonte GROUP BY {chave}, year "
         f"HAVING count(*) FILTER (WHERE unit <> '1000 USD') = 0)",
         f"SELECT count(*) FROM {ent} WHERE a.quantity.t IS NULL AND a.quantity.head IS NULL "
         f"AND a.quantity.number IS NULL"),
        ("flag não A no valor", "SELECT count(*) FROM fonte WHERE unit = '1000 USD' AND flag <> 'A'",
         f"SELECT count(a.flag_value) FROM {ent}"),
        ("flag não A em t", "SELECT count(*) FROM fonte WHERE unit = 't' AND flag <> 'A'",
         f"SELECT count(a.flag_t) FROM {ent}"),
        ("flag não A nas cabeças", "SELECT count(*) FROM fonte WHERE unit IN ('An', '1000 An') AND flag <> 'A'",
         f"SELECT count(a.flag_head) FROM {ent}"),
        ("flag não A em No", "SELECT count(*) FROM fonte WHERE unit = 'No' AND flag <> 'A'",
         f"SELECT count(a.flag_number) FROM {ent}"),
        ("soma de value_1000usd", "SELECT sum(value)::HUGEINT FROM fonte WHERE unit = '1000 USD'",
         f"SELECT sum(a.value_1000usd)::HUGEINT FROM {ent}"),
        ("anos repetidos dentro de um documento", "SELECT 0",
         f"SELECT count(*) FROM {tf} WHERE len(years) <> len(list_distinct([x.year FOR x IN years]))"),
        ("países (countries)", f"SELECT count(DISTINCT c) FROM (SELECT reporter_code AS c FROM {tudo} "
                               f"UNION ALL SELECT partner_code FROM {tudo})",
         f"SELECT count(*) FROM read_parquet('{caminho(ficheiros['countries'])}')"),
        ("M49 com 3 dígitos (countries)", f"SELECT count(*) FROM read_parquet('{caminho(ficheiros['countries'])}')",
         f"SELECT count(*) FROM read_parquet('{caminho(ficheiros['countries'])}') WHERE regexp_full_match(m49, '[0-9]{{3}}')"),
        ("produtos (items, da lista da FAO)", f"SELECT count(*) FROM read_csv('{csv_itens}', all_varchar = true)",
         f"SELECT count(*) FROM read_parquet('{caminho(ficheiros['items'])}')"),
        ("CPC sem apóstrofo (items)", f"SELECT count(*) FROM read_parquet('{caminho(ficheiros['items'])}')",
         f"SELECT count(*) FROM read_parquet('{caminho(ficheiros['items'])}') WHERE NOT contains(cpc, '''')"),
        ("flags", f"SELECT count(*) FROM read_csv('{csv_flags}', all_varchar = true)",
         f"SELECT count(*) FROM read_parquet('{caminho(ficheiros['flags'])}')"),
    ]
    contagens, falhas = {}, 0
    p(f"  {'verificação':<40} {'origem':>16} {'ficheiro':>16}")
    for nome, sql_o, sql_f in conf:
        o, f_ = um(sql_o)[0], um(sql_f)[0]
        ok = o == f_
        falhas += not ok
        contagens[nome] = int(f_)
        p(f"  {nome:<40} {o:>16,} {f_:>16,}  {'ok' if ok else 'FALHA'}")
    tipos = dict(con.execute(f"SELECT column_name, column_type FROM (DESCRIBE SELECT * FROM {tf})").fetchall())
    p(f"  tipo de years: {tipos['years']}")
    if falhas:
        p(f"\nPÁRA: {falhas} conferência(s) falharam; sem manifesto (o carregador não usa esta preparação).")
        fim(1)

    # ---------------- 5. Manifesto ----------------
    anos_pq = [r[0] for r in con.execute("SELECT DISTINCT year FROM fonte ORDER BY 1").fetchall()]
    manifesto = {
        "prepared_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "years": anos_pq,
        "reporter_code": args.declarante,
        "source_parquet": {"file": os.path.relpath(PQ, BASE).replace("\\", "/"), "sha256": sha256(PQ)},
        "source_files": [{"file": l.split(None, 1)[1].strip(), "sha256": l.split()[0]}
                         for l in open(SHA, encoding="utf-8") if l.strip()],
        "files": {k: {"file": os.path.basename(f), "sha256": sha256(f)} for k, f in ficheiros.items()},
        "expected": contagens,
    }
    with open(os.path.join(DEST, "manifesto.json"), "w", encoding="utf-8") as f:
        json.dump(manifesto, f, ensure_ascii=False, indent=2)
    p(f"\n== 5. Manifesto escrito: {os.path.relpath(os.path.join(DEST, 'manifesto.json'), BASE)} "
      f"(anos {anos_pq[0]}–{anos_pq[-1]}, {len(anos_pq)} anos)")
    p(f"Tempo total: {time.time() - t_inicio:.1f} s")
finally:
    con.close()
    shutil.rmtree(tmp, ignore_errors=True)
fim(0)
