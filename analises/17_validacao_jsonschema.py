"""Testa a proposta de validadores $jsonSchema da T3.5 com dados reais, num MongoDB local.

Lê os validadores de modelacao/T3.5_propostas/AlexandreAlface_validadores.json e, numa base temporária
(`t35_teste_validacao`, apagada no fim):
  1. cria as 5 coleções com validationLevel "strict" e validationAction "error" (B2: {$and: [b2, b2_expr]}, o
     $jsonSchema mais o ano máximo = ano atual com $$NOW; revisão de 2026-12-05);
  2. insere documentos reais: countries e items (dos dados e das tabelas de códigos da FAO), flags (tabela da FAO),
     uma carga de teste, e uma amostra do B2 construída a partir do Parquet com o esquema decidido
     (cerca de 1% dos documentos, por hash da chave, mais todos os documentos do produto Bees);
  3. tenta inserir cópias de um documento real com um erro de cada vez (e algumas variações válidas);
  4. procura documentos que não cumprem o validador com {$nor: [validador]};
  5. mede o tempo de inserção da amostra com e sem validador (indicativo: uma amostra pequena, 3 repetições).

Memória do DuckDB: variável DUCKDB_MEMORY_LIMIT (por omissão 12GB).
Uso: .venv/bin/python analises/17_validacao_jsonschema.py   (precisa do MongoDB em 127.0.0.1:27017)
Saída: resultados/17_validacao_jsonschema.txt
"""
import copy
import datetime
import json
import os
import time

import duckdb
from pymongo import MongoClient
from pymongo.errors import BulkWriteError, WriteError

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
COD = os.path.join(BASE, "dados", "brutos", "Trade_DetailedTradeMatrix_E_All_Data_(Normalized)")
VAL = os.path.join(BASE, "modelacao", "T3.5_propostas", "AlexandreAlface_validadores.json")
SHA = os.path.join(BASE, "docs", "fontes", "sha256_zips_faostat.txt")
OUT = os.path.join(BASE, "resultados", "17_validacao_jsonschema.txt")
BD_TESTE = "t35_teste_validacao"
UTC = datetime.timezone.utc

out = []


def p(s=""):
    out.append(s)
    print(s, flush=True)


with open(VAL, encoding="utf-8") as f:
    validadores = json.load(f)
COLECOES = ["b2", "countries", "items", "loads", "flags"]


def validador(nome):
    if nome == "b2":
        return {"$and": [{"$jsonSchema": validadores["b2"]["$jsonSchema"]}, validadores["b2_expr"]]}
    return {"$jsonSchema": validadores[nome]["$jsonSchema"]}


ANO_ATUAL = datetime.date.today().year
con = duckdb.connect()
con.execute(f"SET memory_limit='{os.environ.get('DUCKDB_MEMORY_LIMIT', '12GB')}'")


def csv(nome):
    return f"read_csv('{os.path.join(COD, nome)}', all_varchar=true, header=true)"


# ---------------- documentos reais ----------------
# países: códigos, nomes e M49 como vêm nos dados (os 221 com dados; sem agregados)
paises = [{"_id": c, "name": n, "m49": m.lstrip("'")} for c, n, m in con.execute(f"""
    SELECT DISTINCT c, nome, m49 FROM (
      SELECT reporter_code AS c, reporter AS nome, reporter_m49_raw AS m49 FROM read_parquet('{PQ}')
      UNION ALL SELECT partner_code, partner, partner_m49_raw FROM read_parquet('{PQ}')) ORDER BY c""").fetchall()]

# produtos: os 572 da lista; nome dos dados quando existe; unidades de quantidade usadas nos dados
UNID = {"t": "t", "An": "head", "1000 An": "head", "No": "number"}
nomes_dados = dict(con.execute(f"SELECT DISTINCT item_code, item FROM read_parquet('{PQ}')").fetchall())
unid_dados = {}
for c, u in con.execute(f"""SELECT DISTINCT item_code, unit FROM read_parquet('{PQ}')
                            WHERE unit <> '1000 USD'""").fetchall():
    unid_dados.setdefault(c, set()).add(UNID[u])
produtos = []
for c, cpc, nome in con.execute(f"""SELECT CAST("Item Code" AS INT), "CPC Code", "Item"
                                    FROM {csv('Trade_DetailedTradeMatrix_E_ItemCodes.csv')} ORDER BY 1""").fetchall():
    produtos.append({"_id": c, "name": nomes_dados.get(c, nome), "cpc": cpc.lstrip("'"),
                     "quantity_units": sorted(unid_dados.get(c, set()))})

flags = [{"_id": f, "description": d} for f, d in
         con.execute(f"SELECT * FROM {csv('Trade_DetailedTradeMatrix_E_Flags.csv')}").fetchall()]

fontes = [{"file": linha.split(None, 1)[1].strip(), "sha256": linha.split()[0]}
          for linha in open(SHA, encoding="utf-8") if linha.strip()]
carga_teste = {"_id": 1, "release": datetime.datetime(2025, 12, 23, tzinfo=UTC), "release_type": "full",
               "years_loaded": list(range(1986, 2024)), "started_at": datetime.datetime.now(UTC),
               "source_files": fontes}

# amostra do B2 com o esquema decidido (mesma construção que a variante VF do script 16)
con.execute(f"""CREATE TABLE e AS
  SELECT reporter_code AS r, partner_code AS p, item_code AS i, split_part(element, ' ', 1) AS s, year AS y,
         max(value) FILTER (WHERE unit = '1000 USD') AS v,  max(flag) FILTER (WHERE unit = '1000 USD') AS fv,
         max(value) FILTER (WHERE unit = 't') AS t,         max(flag) FILTER (WHERE unit = 't') AS ft,
         max(CASE unit WHEN 'An' THEN value WHEN '1000 An' THEN value * 1000 END) AS cab,
         max(flag) FILTER (WHERE unit IN ('An', '1000 An')) AS fcab,
         max(value) FILTER (WHERE unit = 'No') AS no,       max(flag) FILTER (WHERE unit = 'No') AS fno
  FROM read_parquet('{PQ}')
  WHERE hash(reporter_code, partner_code, item_code, split_part(element, ' ', 1)) % 100 = 0 OR item_code = 1181
  GROUP BY ALL""")
b2 = []
atual, chave_atual = None, None
for r, pc, ic, s, y, v, fv, t, ft, cab, fcab, no, fno in con.execute(
        "SELECT * FROM e ORDER BY r, p, i, s, y").fetchall():
    if (r, pc, ic, s) != chave_atual:
        chave_atual = (r, pc, ic, s)
        atual = {"reporter_code": r, "partner_code": pc, "item_code": ic, "flow": s, "years": []}
        b2.append(atual)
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
    atual["years"].append(ent)

n_ent = sum(len(d["years"]) for d in b2)
casos = {
    "anos sem quantidade (quantity = {})": sum(1 for d in b2 for a in d["years"] if not a["quantity"]),
    "anos com cabeças": sum(1 for d in b2 for a in d["years"] if "head" in a["quantity"]),
    "anos com number (Bees)": sum(1 for d in b2 for a in d["years"] if "number" in a["quantity"]),
    "anos com alguma flag não A": sum(1 for d in b2 for a in d["years"] if any(k.startswith("flag_") for k in a)),
    "anos com valor zero": sum(1 for d in b2 for a in d["years"] if a["value_1000usd"] == 0),
}
p(f"Validadores: {os.path.relpath(VAL, BASE)}")
p(f"\n== Documentos reais preparados")
p(f"countries: {len(paises)} · items: {len(produtos)} · flags: {len(flags)} · loads: 1 (carga de teste) · "
  f"B2 (amostra): {len(b2):,} documentos, {n_ent:,} anos")
for k, n in casos.items():
    p(f"  {k}: {n:,}")
p("\n== Formas do CPC na lista de produtos (9 = algarismo)")
p(con.execute(f"""SELECT regexp_replace(ltrim("CPC Code", ''''), '[0-9]', '9', 'g') AS forma, count(*) AS n,
                         min(ltrim("CPC Code", '''')) AS exemplo
                  FROM {csv('Trade_DetailedTradeMatrix_E_ItemCodes.csv')} GROUP BY 1 ORDER BY 2 DESC""").df()
  .to_string(index=False))

# ---------------- MongoDB ----------------
cli = MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=3000)
p(f"\nMongoDB {cli.server_info()['version']}")
assert BD_TESTE not in cli.list_database_names(), "a base de teste já existe; não se mexe nela"
bd = cli[BD_TESTE]
try:
    for nome in COLECOES:
        bd.create_collection(nome, validator=validador(nome),
                             validationLevel="strict", validationAction="error")

    p("\n== 1. Inserção dos documentos reais (validationLevel strict, validationAction error)")
    for nome, docs in [("countries", paises), ("items", produtos), ("flags", flags), ("loads", [carga_teste]),
                       ("b2", b2)]:
        docs = copy.deepcopy(docs)
        try:
            res = bd[nome].insert_many(docs, ordered=False)
            p(f"{nome:<9} {len(res.inserted_ids):>7,} inseridos, 0 rejeitados")
        except BulkWriteError as erro:
            det = erro.details
            p(f"{nome:<9} {det['nInserted']:>7,} inseridos, {len(det['writeErrors']):,} REJEITADOS; "
              f"1.º erro: {det['writeErrors'][0]['errInfo']}")

    p("\n== 2. Documentos que não cumprem o validador ({$nor: [validador]})")
    for nome in COLECOES:
        n = bd[nome].count_documents({"$nor": [validador(nome)]})
        p(f"{nome:<9} {n}")

    # um documento real com cabeças e toneladas no mesmo ano, para os testes de erro
    base = next(d for d in b2 if any("head" in a["quantity"] and "t" in a["quantity"] for a in d["years"]))
    j = next(k for k, a in enumerate(base["years"]) if "head" in a["quantity"] and "t" in a["quantity"])
    p(f"\n== 3. Uma alteração de cada vez num documento real (reporter {base['reporter_code']}, partner "
      f"{base['partner_code']}, item {base['item_code']}, {base['flow']}; ano alterado: {base['years'][j]['year']})")

    def mudar(f):
        d = copy.deepcopy(base)
        d.pop("_id", None)
        f(d, d["years"][j])
        return d

    testes = [
        ("valor como double (85.0)", False, lambda d, a: a.update(value_1000usd=float(a["value_1000usd"]))),
        ("sem value_1000usd", False, lambda d, a: a.pop("value_1000usd")),
        ("sem quantity", False, lambda d, a: a.pop("quantity")),
        ("quantity.t = 0 (zero explícito)", True, lambda d, a: a["quantity"].update(t=0.0)),
        ("quantity.t = NaN (falta vinda do pandas)", False, lambda d, a: a["quantity"].update(t=float("nan"))),
        ("quantity.t negativo", False, lambda d, a: a["quantity"].update(t=-1.0)),
        ("quantity.head como double", False, lambda d, a: a["quantity"].update(head=float(a["quantity"]["head"]))),
        ("quantity.head acima do int32 (long)", True, lambda d, a: a["quantity"].update(head=3_000_000_000)),
        ("quantity com campo desconhecido (kg)", False, lambda d, a: a["quantity"].update(kg=1.0)),
        ("flow em minúsculas ('import')", False, lambda d, a: d.update(flow=d["flow"].lower())),
        ("flag_t = 'A' (A não se guarda)", False, lambda d, a: a.update(flag_t="A")),
        ("flag_t = 'T' (código antigo da FAO)", False, lambda d, a: a.update(flag_t="T")),
        ("flag_t = 'E'", True, lambda d, a: a.update(flag_t="E")),
        ("ano 1985", False, lambda d, a: a.update(year=1985)),
        ("ano 2025 (ano novo, D2)", True, lambda d, a: a.update(year=2025)),
        (f"ano {ANO_ATUAL} (ano atual)", True, lambda d, a: a.update(year=ANO_ATUAL)),
        (f"ano {ANO_ATUAL + 1} (depois do ano atual)", False, lambda d, a: a.update(year=ANO_ATUAL + 1)),
        ("ano 20250 (gralha)", False, lambda d, a: a.update(year=20250)),
        ("ano como texto ('2017')", False, lambda d, a: a.update(year=str(a["year"]))),
        ("sem load_id", False, lambda d, a: a.pop("load_id")),
        ("removed_in_load_id = 2 (soft delete na carga 2)", True, lambda d, a: a.update(removed_in_load_id=2)),
        ("removed_in_load_id como Date", False,
         lambda d, a: a.update(removed_in_load_id=datetime.datetime(2026, 12, 23, tzinfo=UTC))),
        ("removed_in (nome antigo, Date)", False,
         lambda d, a: a.update(removed_in=datetime.datetime(2026, 12, 23, tzinfo=UTC))),
        ("years vazio", False, lambda d, a: d.update(years=[])),
        ("nome do país embebido (reporter_name, contra a D8)", False, lambda d, a: d.update(reporter_name="X")),
        ("reporter_code de um agregado (5000)", False, lambda d, a: d.update(reporter_code=5000)),
        ("reporter_code como texto", False, lambda d, a: d.update(reporter_code=str(d["reporter_code"]))),
    ]
    certos = 0
    for desc, deve_entrar, f in testes:
        try:
            bd["b2"].insert_one(mudar(f))
            entrou = True
        except WriteError:
            entrou = False
        ok = entrou == deve_entrar
        certos += ok
        p(f"{'aceite   ' if entrou else 'REJEITADO'}  {'(esperado)' if ok else '(NÃO esperado!)'}  {desc}")
    p(f"{certos} de {len(testes)} como esperado")

    p("\n== 4. Tempo de inserção da amostra do B2 com e sem validador (indicativo: 3 repetições, a menor)")
    bd.create_collection("b2_sem_validador")
    for nome in ["b2_sem_validador", "b2"]:
        tempos = []
        for _ in range(3):
            bd[nome].delete_many({})
            docs = copy.deepcopy(b2)
            t0 = time.perf_counter()
            bd[nome].insert_many(docs, ordered=False)
            tempos.append(time.perf_counter() - t0)
        p(f"{nome:<17} {len(b2):,} documentos: {min(tempos):.2f} s  (repetições: "
          f"{', '.join(f'{x:.2f}' for x in tempos)})")
finally:
    cli.drop_database(BD_TESTE)
    p(f"\n(base {BD_TESTE} apagada)")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
