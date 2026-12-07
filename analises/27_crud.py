"""T3.12 — CRUD na `trade_flows` com casos do domínio (Issue #24; ficha `modelacao/T3.12_propostas/AlexandreAlface.md`).

Parte A — factos para a ficha (só leitura nas bases do projeto; escritas só na base temporária `t312_teste`):
  A1. Estado das bases: `faostat_trade_proto` (MONGO_DB) e `faostat_trade` (MONGO_DB_COMPLETA, só lida): documentos,
      entradas, `loads`, entradas já marcadas (`years.removed_in_load_id`).
  A2. A regra do soft delete (D12, ponto 8) aplicada às cargas REAIS: quantas entradas marcaria cada uma, e quanto
      custa procurá-las na base inteira (tempo indicativo).
  A3. Documentos de Portugal por história e os dois escolhidos por regra fixa (a dos exemplos do script 23: o de maior
      valor em 2024): X = criado pela carga 2 (só 2024); Y = alterado pela carga 2.
  A4. `explain` das leituras por chave (chave natural -> `chave_unica`; país -> `declarante_flow`) nas duas bases.
  A5. Base temporária `t312_teste` (validador e índice único da D11; cópia de X e Y): o validador aceita a marca? que
      filtros a excluem (por documento vs por entrada)? a F1 apaga a marca quando o ano volta? `$pull` do único ano;
      chave repetida; valor double. Os valores copiados são reais; só a marca é escrita à mão, e a base é apagada.

Parte B — os casos CRUD no protótipo (proposta A da ficha; escreve SÓ na MONGO_DB, nunca na faostat_trade):
  R1 ler um fluxo pela chave, com nomes e o release de cada valor · R2 fluxos de um país com um ano em vigor ·
  R3 (P1) cereais que Portugal importou em 2016–2023 · R4 (P3) o que Portugal importa da Rússia, com a flag — leituras
  de fluxos: contagem com o filtro da pergunta + explain; os 3 maiores com um aggregate só de $unwind/$sort/$limit/
  $lookup (como o R1, que usa $lookup para os nomes). Sem $group nem somas: não são as respostas a P1/P3 (agregações
  analíticas — T3.13 e Fase 2). Também na faostat_trade (só leitura), com os filtros de P1/P3 sem o declarante.
  (A única soma — um $group no D2 — está lá só para mostrar o efeito do filtro das entradas marcadas.) ·
  D1 Delete físico (anular a carga de 2024 em X e Y) · C1 Create (X volta, do ficheiro real do release) ·
  U1 Update (o 2024 de Y volta, idem) · U2 a mesma F1 outra vez · C2 Create recusado (chave repetida) ·
  U3 Update recusado (double) · D2 Soft delete com uma carga 3 SIMULADA (★2 = A): o ficheiro real de 2024 de Portugal
  sem X e Y; marca as entradas 2024 de X e Y; leituras com o filtro certo e com o da D11 (errado); desfaz-se.
  Antes e no fim: impressão digital do protótipo (5 coleções; `trade_flows` sem o `_id`, anos ordenados) — tem de
  ser igual. Se algo falhar a meio, repõe os documentos guardados e apaga a `loads` 3.
  O código de cada operação está numa função curta (o que se mostra no relatório); a F1 e o soft delete vêm de
  `b2_operacoes.py`, o mesmo código do carregador (★1 = A).

Variáveis de ambiente: MONGO_URI (omissão mongodb://127.0.0.1:27017), MONGO_DB (omissão faostat_trade_proto),
MONGO_DB_COMPLETA (omissão faostat_trade; só lida).
Uso: .venv/bin/python analises/27_crud.py --parte A      -> resultados/27_crud_factos.txt
     .venv/bin/python analises/27_crud.py [--parte B]    -> resultados/27_crud_<MONGO_DB>.txt
     .venv/bin/python analises/27_crud.py --falhar-em D1|C1|D2   teste da reposição (erro simulado depois das
                                                          escritas desse caso; código de saída 3) -> …_falha_<caso>.txt
     --sufixo _mppc-dev   acrescentado ao nome da saída (correr noutra máquina sem apagar os resultados daqui)
A saída só se escreve depois das proteções: uma recusa não apaga o resultado anterior.
Recuperar o protótipo, se o 27 parar sem repor (ex.: SIGKILL): o 23 com 1986-2023_r174 --recomecar e depois 2024_r174.
"""
import argparse
import atexit
import datetime
import hashlib
import json
import os
import sys

import bson
import pyarrow.parquet as pq
from pymongo import DeleteOne, InsertOne, MongoClient
from pymongo.errors import DuplicateKeyError, WriteError

from b2_operacoes import (CAMPOS_CHAVE, EM_VIGOR, chave, contar_marcadas, documento, filtro_soft_delete,
                          marcar_removidos, op_f1)

# Revisão do PR #54 (mppc-dev): ★/← não existem em cp1252 — com a saída redirecionada no Windows, o print rebentava.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAL = os.path.join(BASE, "modelacao", "T3.5_propostas", "AlexandreAlface_validadores.json")
PREP_2024 = os.path.join(BASE, "dados", "processados", "preparado", "2024_r174")
CHAVE_IDX = [("partner_code", 1), ("flow", 1), ("reporter_code", 1), ("item_code", 1)]
BD_TESTE = "t312_teste"
PORTUGAL = 174

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--parte", choices=["A", "B"], default="B")
ap.add_argument("--falhar-em", choices=["D1", "C1", "D2"], default=None,
                help="teste da reposição: pára com um erro logo depois das escritas desse caso")
ap.add_argument("--sufixo", default="", help="acrescentado ao nome da saída, ex.: _mppc-dev (revisão do PR #52)")
args = ap.parse_args()

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB = os.environ.get("MONGO_DB", "faostat_trade_proto")
MONGO_DB_COMPLETA = os.environ.get("MONGO_DB_COMPLETA", "faostat_trade")
OUT = os.path.join(BASE, "resultados", f"27_crud_factos{args.sufixo}.txt" if args.parte == "A" else
                   f"27_crud_{MONGO_DB}{'_falha_' + args.falhar_em if args.falhar_em else ''}{args.sufixo}.txt")
out = []
gravar = False  # revisão do PR #52: só se escreve o ficheiro depois das proteções (uma recusa não apaga a saída anterior)


def p(s=""):
    print(s, flush=True)
    out.append(s)
    if gravar:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(out) + "\n")


def comecar_a_gravar():
    global gravar
    gravar = True
    p(f"(saída: {os.path.relpath(OUT, BASE).replace(os.sep, '/')})")


cli = MongoClient(MONGO_URI, serverSelectionTimeoutMS=10000)
proto, completa = cli[MONGO_DB], cli[MONGO_DB_COMPLETA]
tf = proto.trade_flows
p("=" * 100)
p(f"T3.12 parte {args.parte} — {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')} · "
  f"MongoDB {cli.server_info()['version']} · protótipo {MONGO_DB} · base completa {MONGO_DB_COMPLETA} (só lida)")


def nome(db, col, c):
    return (db[col].find_one({"_id": c}) or {}).get("name", "?")


def resumo(db, d):
    ys = sorted(d["years"], key=lambda a: a["year"])
    return (f"{nome(db, 'countries', d['reporter_code'])} ({d['reporter_code']}) -> "
            f"{nome(db, 'countries', d['partner_code'])} ({d['partner_code']}), {nome(db, 'items', d['item_code'])} "
            f"({d['item_code']}), {d['flow']}: {len(ys)} anos ({ys[0]['year']}–{ys[-1]['year']})")


def escolher_x_y():
    """Regra fixa (a dos exemplos do 23): o de maior valor em 2024 entre os criados (só 2024) e os alterados."""
    base = [{"$match": {"years.load_id": 2}},
            {"$addFields": {"_n": {"$size": "$years"},
                            "_v": {"$max": {"$map": {"input": {"$filter": {"input": "$years",
                                                                          "cond": {"$eq": ["$$this.year", 2024]}}},
                                                     "in": "$$this.value_1000usd"}}}}}]
    fim = [{"$sort": {"_v": -1}}, {"$limit": 1}, {"$unset": ["_n", "_v"]}]
    x = next(tf.aggregate(base + [{"$match": {"_n": 1}}] + fim))
    y = next(tf.aggregate(base + [{"$match": {"_n": {"$gt": 1}}}] + fim))
    return x, y


def ano(d, a):
    return next((e for e in d["years"] if e["year"] == a), None)


def ano_em_vigor(d, a):
    """A entrada do ano `a` só se estiver em vigor (sem marca) — a regra da proposta D aplicada no cliente."""
    return next((e for e in d["years"] if e["year"] == a and "removed_in_load_id" not in e), None)


def plano(db, filtro):
    e = db.trade_flows.find(filtro).explain()
    s = e["executionStats"]
    pl = e["queryPlanner"]["winningPlan"]
    est = []
    while pl:
        est.append(pl["stage"] + (f"({pl['indexName']})" if "indexName" in pl else ""))
        pl = pl.get("inputStage")
    return (f"{' <- '.join(est)}; chaves {s['totalKeysExamined']:,}, documentos examinados "
            f"{s['totalDocsExamined']:,}, devolvidos {s['nReturned']:,}, {s['executionTimeMillis']} ms")


# =====================================================================================================================
# PARTE A — factos
# =====================================================================================================================
def parte_a():
    if BD_TESTE in cli.list_database_names():
        raise SystemExit(f"RECUSADO: a base {BD_TESTE} já existe (de uma corrida interrompida?); apagá-la à mão.")
    comecar_a_gravar()

    @atexit.register
    def _apagar_teste():  # corre também depois de uma exceção ou de Ctrl+C
        if BD_TESTE in cli.list_database_names():
            cli.drop_database(BD_TESTE)
            print(f"Base temporária {BD_TESTE} apagada.")

    p("\n== A1. Estado das bases")
    for db in (proto, completa):
        ent = next(db.trade_flows.aggregate([{"$group": {"_id": None, "n": {"$sum": {"$size": "$years"}}}}]))["n"]
        p(f"  {db.name}: {db.trade_flows.count_documents({}):,} documentos, {ent:,} entradas (documento + ano); marcadas "
          f"(years.removed_in_load_id): {db.trade_flows.count_documents({'years.removed_in_load_id': {'$exists': True}}):,}")
        for c in db.loads.find({}, sort=[("_id", 1)]):
            y = c["years_loaded"]
            p(f"    load {c['_id']}: release {c['release']:%Y-%m-%d} ({c['release_type']}), anos {y[0]}–{y[-1]}, "
              f"declarante {c.get('reporter_code', 'todos')}, criados {c.get('docs_created'):,}, alterados "
              f"{c.get('docs_updated'):,}, terminada {'sim' if 'finished_at' in c else 'NÃO'}, entries_removed "
              f"{c.get('entries_removed', '(ausente)')}")

    p("\n== A2. A regra do soft delete aplicada às cargas reais (só contar; nada é marcado)")
    p("  regra: release full; ano em years_loaded; load_id ≠ esta carga; ainda sem marca; no subconjunto da carga")
    for db in (proto, completa):
        for c in db.loads.find({}, sort=[("_id", 1)]):
            if c["release_type"] != "full":
                p(f"  {db.name} load {c['_id']}: release {c['release_type']} -> a regra não se aplica")
                continue
            f, cond = filtro_soft_delete(c)
            t = datetime.datetime.now()
            docs = db.trade_flows.count_documents(f)
            t_docs = (datetime.datetime.now() - t).total_seconds()
            ents = next(db.trade_flows.aggregate([{"$match": f}, {"$unwind": "$years"}, {"$match": {
                f"years.{k}": v for k, v in cond.items()}}, {"$count": "n"}]), {"n": 0})["n"]
            pl = db.trade_flows.find(f).explain()["queryPlanner"]["winningPlan"]
            while "inputStage" in pl:
                pl = pl["inputStage"]
            p(f"  {db.name} load {c['_id']} (anos {c['years_loaded'][0]}–{c['years_loaded'][-1]}): {docs:,} "
              f"documentos, {ents:,} entradas a marcar; procurar = {pl['stage']}"
              f"{'(' + pl['indexName'] + ')' if 'indexName' in pl else ''}, {t_docs:.2f} s (indicativo)")

    p(f"\n== A3. Documentos de Portugal ({PORTUGAL}) no protótipo, pela história")
    hist = {r["_id"]: r["n"] for r in tf.aggregate([
        {"$project": {"tem2024": {"$in": [2024, "$years.year"]}, "n": {"$size": "$years"}}},
        {"$group": {"_id": {"$cond": [{"$not": "$tem2024"}, "sem 2024",
                                      {"$cond": [{"$eq": ["$n", 1]}, "só 2024", "2024 + anos anteriores"]}]},
                    "n": {"$sum": 1}}}])}
    for k in ("só 2024", "2024 + anos anteriores", "sem 2024"):
        p(f"  {k:<24} {hist.get(k, 0):>7,}")
    p(f"  documentos com 1 só ano (qualquer) {tf.count_documents({'years': {'$size': 1}}):,}; com 39 anos "
      f"{tf.count_documents({'years': {'$size': 39}}):,}")
    p(f"  por sentido: { {r['_id']: r['n'] for r in tf.aggregate([{'$group': {'_id': '$flow', 'n': {'$sum': 1}}}])} }")
    x, y = escolher_x_y()
    p("  regra fixa (como os exemplos do 23): o de maior valor em 2024")
    p(f"  X (criado pela carga 2, só 2024): {resumo(proto, x)}; 2024 = {ano(x, 2024)}")
    p(f"  Y (alterado pela carga 2):        {resumo(proto, y)}; 2024 = {ano(y, 2024)}")

    p("\n== A4. explain das leituras por chave (executionStats)")
    for db in (proto, completa):
        p(f"  {db.name}")
        p(f"    R chave natural de Y {chave(y)}: {plano(db, chave(y))}")
        p(f"    R Portugal Export: {plano(db, {'reporter_code': PORTUGAL, 'flow': 'Export'})}")
        p("    R Portugal Export com 2024 em vigor ($elemMatch): " + plano(db, {
            "reporter_code": PORTUGAL, "flow": "Export", "years": {"$elemMatch": {"year": 2024, **EM_VIGOR}}}))

    p(f"\n== A5. Base temporária {BD_TESTE}: validador e índice único da D11; cópia de X e Y (dados reais)")
    with open(VAL, encoding="utf-8") as fh:
        v = json.load(fh)
    t = cli[BD_TESTE]
    t.create_collection("trade_flows", validator={"$and": [{"$jsonSchema": v["b2"]["$jsonSchema"]}, v["b2_expr"]]},
                        validationLevel="strict", validationAction="error")
    tt = t.trade_flows
    tt.create_index(CHAVE_IDX, unique=True, name="chave_unica")
    tt.insert_many([dict(x), dict(y)])

    def contar(rot, filtro):
        p(f"    {rot:<78} {tt.count_documents(filtro)} documentos")

    def entradas_em_vigor():
        return next(tt.aggregate([{"$unwind": "$years"}, {"$match": {"years.removed_in_load_id": {"$exists": False}}},
                                  {"$count": "n"}]), {"n": 0})["n"]

    p(f"  antes: {tt.count_documents({})} documentos, {entradas_em_vigor()} entradas em vigor")
    r = tt.update_many({"years": {"$elemMatch": {"year": 2024, **EM_VIGOR}}},
                       {"$set": {"years.$[e].removed_in_load_id": 3}},
                       array_filters=[{"e.year": 2024, "e.removed_in_load_id": {"$exists": False}}])
    p(f"  marcar a entrada 2024 de X e de Y com removed_in_load_id = 3 (int, update_many + arrayFilters): "
      f"encontrados {r.matched_count}, modificados {r.modified_count} (validador strict aceitou)")
    p(f"  depois: {entradas_em_vigor()} entradas em vigor (Y tem {len(y['years'])} anos; X 1)")
    p("  Que documentos cada filtro devolve (X = só 2024, marcado; Y = 39 anos, 2024 marcado):")
    contar('{"years.removed_in_load_id": {$exists: false}}  (filtro por documento, D11 p. 8)',
           {"years.removed_in_load_id": {"$exists": False}})
    contar('{years: {$elemMatch: {removed_in_load_id: {$exists: false}}}}  (algum ano em vigor)',
           {"years": {"$elemMatch": EM_VIGOR}})
    contar('{years: {$elemMatch: {year: 2023, removed_in_load_id: {$exists: false}}}}',
           {"years": {"$elemMatch": {"year": 2023, **EM_VIGOR}}})
    contar('{years: {$elemMatch: {year: 2024, removed_in_load_id: {$exists: false}}}}',
           {"years": {"$elemMatch": {"year": 2024, **EM_VIGOR}}})
    contar('{"years.year": 2024}  (sem olhar para a marca)', {"years.year": 2024})
    for rot, upd in (("removed_in_load_id = 3.0 (double)", {"$set": {"years.$[e].removed_in_load_id": 3.0}}),
                     ("removed_in_load_id = '3' (string)", {"$set": {"years.$[e].removed_in_load_id": "3"}})):
        try:
            tt.update_one({"_id": y["_id"]}, upd, array_filters=[{"e.year": 2024}])
            p(f"  {rot}: ACEITE")
        except WriteError as e:
            p(f"  {rot}: recusado (código {e.code})")
    y24 = ano(y, 2024)
    r = tt.bulk_write([op_f1(chave(y) | {"years": [y24]})])
    d = tt.find_one({"_id": y["_id"]})
    e24 = [a for a in d["years"] if a["year"] == 2024]
    p(f"  F1 de Y com a entrada 2024 real (load_id 2): modificados {r.modified_count}; entradas 2024 em Y: {len(e24)}; "
      f"com marca: {sum('removed_in_load_id' in a for a in e24)}; anos de Y: {len(d['years'])}")
    try:
        tt.update_one({"_id": x["_id"]}, {"$pull": {"years": {"year": 2024}}})
        p("  $pull do único ano de X: ACEITE")
    except WriteError as e:
        p(f"  $pull do único ano de X: recusado (código {e.code}; years com minItems 1)")
    try:
        tt.insert_one(chave(y) | {"years": [y24]})
        p("  inserir outro documento com a chave natural de Y: ACEITE")
    except DuplicateKeyError as e:
        p(f"  inserir outro documento com a chave natural de Y: recusado (código {e.code}, índice chave_unica)")
    try:
        tt.update_one({"_id": y["_id"]}, {"$set": {"years.$[e].value_1000usd": float(y24["value_1000usd"])}},
                      array_filters=[{"e.year": 2024}])
        p("  valor de 2024 de Y escrito como double (como vem do Parquet): ACEITE")
    except WriteError as e:
        p(f"  valor de 2024 de Y escrito como double ({float(y24['value_1000usd'])}, como vem do Parquet): recusado "
          f"(código {e.code})")


# =====================================================================================================================
# PARTE B — operações CRUD (cada função é o código que se mostra no relatório)
# =====================================================================================================================
def ler_fluxo(db, k):
    """R1 — um fluxo pela chave natural (índice chave_unica), com os nomes (D8) e a carga/release de cada ano (D2)."""
    return next(db.trade_flows.aggregate([
        {"$match": k},
        {"$lookup": {"from": "countries", "localField": "reporter_code", "foreignField": "_id", "as": "declarante"}},
        {"$lookup": {"from": "countries", "localField": "partner_code", "foreignField": "_id", "as": "parceiro"}},
        {"$lookup": {"from": "items", "localField": "item_code", "foreignField": "_id", "as": "produto"}},
        {"$lookup": {"from": "loads", "localField": "years.load_id", "foreignField": "_id", "as": "cargas"}},
        {"$lookup": {"from": "loads", "localField": "years.removed_in_load_id", "foreignField": "_id",
                     "as": "cargas_que_removeram"}}]), None)


def fluxos_com_ano(db, pais, sentido, a):
    """R2 — fluxos de um país declarante com o ano `a` em vigor (índice declarante_flow; marca filtrada POR ENTRADA)."""
    f = {"reporter_code": pais, "flow": sentido, "years": {"$elemMatch": {"year": a, **EM_VIGOR}}}
    return f, db.trade_flows.count_documents(f)


def maiores_fluxos(db, f, a, n=3):
    """R2 — os n fluxos de maior valor no ano `a` (só a entrada desse ano, em vigor), com os nomes."""
    return list(db.trade_flows.aggregate([
        {"$match": f}, {"$unwind": "$years"}, {"$match": {"years.year": a, "years.removed_in_load_id": {"$exists": False}}},
        {"$sort": {"years.value_1000usd": -1}}, {"$limit": n},
        {"$lookup": {"from": "countries", "localField": "partner_code", "foreignField": "_id", "as": "parceiro"}},
        {"$lookup": {"from": "items", "localField": "item_code", "foreignField": "_id", "as": "produto"}}]))


RUSSIA = 185


def cereais(db):
    """Produtos da P1 usados como exemplo na T3.11 (script 26): CPC a começar por 011 (cereais em grão)."""
    return db.items.distinct("_id", {"cpc": {"$regex": "^011"}})


def filtro_p1(db, pais=None):
    """R3 — filtro da P1 (T3.1): Import, cereais, algum ano em vigor em 2016–2023 (janela com $elemMatch, G44)."""
    f = {"flow": "Import", "item_code": {"$in": cereais(db)},
         "years": {"$elemMatch": {"year": {"$gte": 2016, "$lte": 2023}, **EM_VIGOR}}}
    return {"reporter_code": pais, **f} if pais else f


def filtro_p3(pais=None):
    """R4 — filtro da P3 (T3.1): parceiro Rússia, Import (quem declara comprar à Rússia), algum ano em vigor em 2017–2023."""
    f = {"partner_code": RUSSIA, "flow": "Import",
         "years": {"$elemMatch": {"year": {"$gte": 2017, "$lte": 2023}, **EM_VIGOR}}}
    return {"reporter_code": pais, **f} if pais else f


def apagar_fluxo(k):
    """D1 — Delete físico de um fluxo inteiro (administração: anular uma carga feita por engano)."""
    return tf.delete_one(k)


def apagar_ano(k, a):
    """D1 — Delete físico de um ano de um fluxo (recusado pelo validador se for o único: minItems 1)."""
    return tf.update_one(k, {"$pull": {"years": {"year": a}}})


def escrever_f1(docs):
    """C1/U1/U2 — Create ou Update pela F1 (b2_operacoes.op_f1): cria o fluxo se não existe; substitui ou acrescenta o
    ano se existe. A mesma operação do carregador (D12, ponto 7)."""
    return tf.bulk_write([op_f1(d) for d in docs], ordered=False)


def criar_fluxo(doc):
    """C2 — Create com insert_one (como a carga inicial): a chave única recusa um fluxo repetido."""
    return tf.insert_one(doc)


def mudar_valor(k, a, valor):
    """U3 — Update de um valor de um ano (operador posicional filtrado; o validador confere o tipo)."""
    return tf.update_one(k, {"$set": {"years.$[e].value_1000usd": valor}}, array_filters=[{"e.year": a}])


def canon(x):
    if isinstance(x, dict):
        return {k: canon(x[k]) for k in sorted(x)}
    if isinstance(x, list):
        return [canon(v) for v in x]
    return x


def impressao_digital(db):
    """Estado da base: nº de documentos e sha256 de cada coleção. Na trade_flows sem o `_id` (um fluxo recriado tem um
    ObjectId novo, como numa carga real; nada aponta para ele — a chave são os 4 campos, D11) e com os anos ordenados
    (a ordem de `years` não conta — D11, ponto 6). Tipos BSON preservados (int/long/double)."""
    r = {}
    hs, ent = [], 0
    for d in db.trade_flows.find({}, {"_id": 0}):
        d["years"] = sorted(d["years"], key=lambda e: e["year"])
        ent += len(d["years"])
        hs.append((tuple(d[k] for k in CAMPOS_CHAVE), hashlib.sha256(bson.encode(canon(d))).hexdigest()))
    hs.sort()
    r["trade_flows"] = (len(hs), ent, hashlib.sha256("".join(h for _, h in hs).encode()).hexdigest()[:16])
    for col in ("countries", "items", "flags", "loads"):
        docs = sorted(db[col].find(), key=lambda d: d["_id"])
        h = hashlib.sha256(b"".join(bson.encode(canon(d)) for d in docs)).hexdigest()[:16]
        r[col] = (len(docs), None, h)
    return r


def mostrar_impressao(rot, r):
    p(f"  {rot}: " + "; ".join(f"{c} {n:,} docs" + (f" / {e:,} entradas" if e is not None else "") + f" sha256 {h}"
                               for c, (n, e, h) in r.items()))


def mostrar_doc(rot, d, anos=3, simulacao=False):
    pre = "[SIMULAÇÃO] " if simulacao else ""
    if d is None:
        p(f"    {pre}{rot}: (não existe)")
        return
    ys = sorted(d["years"], key=lambda e: e["year"])
    p(f"    {pre}{rot}: {len(ys)} anos; últimos: " + "; ".join(
        f"{e['year']} valor={e['value_1000usd']} q={e['quantity']} load_id={e['load_id']}"
        + (f" REMOVIDO(carga {e['removed_in_load_id']})" if "removed_in_load_id" in e else "") for e in ys[-anos:]))


def entradas_total():
    return next(tf.aggregate([{"$group": {"_id": None, "n": {"$sum": {"$size": "$years"}}}}]))["n"]


def sem_id(d):
    return canon(dict({k: v for k, v in d.items() if k != "_id"}, years=sorted(d["years"], key=lambda e: e["year"])))


def iguais_ao_guardado(guardados):
    """Cada documento guardado está na base com o mesmo conteúdo (sem o `_id`, anos ordenados)?"""
    return all((lambda a: a is not None and sem_id(a) == sem_id(g))(tf.find_one(chave(g))) for g in guardados)


class FalhaSimulada(Exception):
    pass


def repor(guardados):
    """Repõe documentos guardados (com o `_id` original): apaga o que tiver a mesma chave e volta a inserir."""
    ops = []
    for d in guardados:
        ops += [DeleteOne(chave(d)), InsertOne(d)]
    if ops:
        tf.bulk_write(ops, ordered=True)


def parte_b():
    # ---------------- proteções e estado de partida ----------------
    if MONGO_DB in ("faostat_trade", MONGO_DB_COMPLETA):
        raise SystemExit(f"RECUSADO: a parte B escreve; não corre na {MONGO_DB} (usar o protótipo, D12/T3.8).")
    cargas = list(proto.loads.find({}, sort=[("_id", 1)]))
    marcadas = tf.count_documents({"years.removed_in_load_id": {"$exists": True}})
    if ([c["_id"] for c in cargas] != [1, 2] or any("finished_at" not in c for c in cargas)
            or {c.get("reporter_code") for c in cargas} != {PORTUGAL} or marcadas):
        raise SystemExit(f"RECUSADO: o protótipo não está no estado da T3.8 (cargas 1 e 2 de Portugal terminadas, 0 "
                         f"marcas): cargas {[c['_id'] for c in cargas]}, marcadas {marcadas}. Recuperar com o 23 "
                         f"(1986-2023_r174 --recomecar e depois 2024_r174).")
    # revisão do PR #52: os 4 índices da D10/D11 (T3.11) têm de existir — senão o explain de R1–R4 mostra outro plano
    for db in (proto, completa):
        falta = {"chave_unica", "declarante_flow", "flow_item"} - set(db.trade_flows.index_information())
        if falta:
            raise SystemExit(f"RECUSADO: a {db.name} não tem os índices {sorted(falta)} (T3.11); criá-los correndo outra "
                             f"vez a carga de 2024 com o 23 (\"já carregado\": cria o índice em falta e não escreve dados).")
    with open(os.path.join(PREP_2024, "manifesto.json"), encoding="utf-8") as fh:
        man = json.load(fh)
    f_tf = os.path.join(PREP_2024, man["files"]["trade_flows"]["file"])
    with open(f_tf, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    if sha != man["files"]["trade_flows"]["sha256"] or man["years"] != [2024] or man["reporter_code"] != PORTUGAL:
        raise SystemExit("RECUSADO: o ficheiro de 2024 de Portugal (preparado/2024_r174) não confere com o manifesto.")
    comecar_a_gravar()
    linhas_2024 = pq.read_table(f_tf).to_pylist()  # ficheiro REAL do release de 23/12/2025 (script 22)
    p(f"Ficheiro do release: {os.path.relpath(f_tf, BASE).replace(os.sep, '/')} ({len(linhas_2024):,} fluxos de 2024; "
      f"sha256 = manifesto)")

    antes = impressao_digital(proto)
    p("\n== Estado de partida (impressão digital)")
    mostrar_impressao("antes", antes)

    x, y = escolher_x_y()
    kx, ky = chave(x), chave(y)
    linha = {tuple(r[k] for k in CAMPOS_CHAVE): r for r in linhas_2024}
    x_rel = documento(linha[tuple(x[k] for k in CAMPOS_CHAVE)], 2)  # X e Y tal como vêm no ficheiro do release
    y_rel = documento(linha[tuple(y[k] for k in CAMPOS_CHAVE)], 2)
    p(f"X = {resumo(proto, x)}\nY = {resumo(proto, y)}   (regra fixa do 23: o de maior valor em 2024)")
    guardados = [x, y]
    guardados_2024 = []
    load3_criada = False
    try:
        # ---------------- R ----------------
        p("\n== R1 · Read — \"o que exporta Portugal para Espanha em azeite, ano a ano, e de que release vem cada valor?\"")
        d = ler_fluxo(proto, ky)
        rel = {c["_id"]: c for c in d["cargas"]}
        p(f"  {d['declarante'][0]['name']} -> {d['parceiro'][0]['name']}, {d['produto'][0]['name']} "
          f"(CPC {d['produto'][0]['cpc']}), {d['flow']}: {len(d['years'])} anos")
        for e in sorted(d["years"], key=lambda e: e["year"])[-4:]:
            c = rel[e["load_id"]]
            p(f"    {e['year']}: {e['value_1000usd']:,} mil USD, {e['quantity'].get('t', '-')} t — carga {c['_id']} "
              f"(release {c['release']:%Y-%m-%d}, {c['release_type']}, anos {c['years_loaded'][0]}–"
              f"{c['years_loaded'][-1]})")
        for db in (proto, completa):
            p(f"  explain em {db.name}: {plano(db, ky)}")

        p("\n== R2 · Read — \"que fluxos de exportação de Portugal têm 2024 em vigor?\"")
        for db in (proto, completa):
            f, n = fluxos_com_ano(db, PORTUGAL, "Export", 2024)
            p(f"  {db.name}: {n:,} fluxos; {plano(db, f)}")
        f, _ = fluxos_com_ano(proto, PORTUGAL, "Export", 2024)
        for e in maiores_fluxos(proto, f, 2024):
            p(f"    {e['parceiro'][0]['name']}, {e['produto'][0]['name']}: {e['years']['value_1000usd']:,} mil USD, "
              f"{e['years']['quantity'].get('t', '-')} t em 2024")

        # ---------------- R3 e R4 (ligação às perguntas; leituras simples) ----------------
        p("\n== R3 · Read (P1, pandemia) — \"que cereais importou Portugal com algum ano em 2016–2023?\"")
        p("  (não é a resposta à P1: essa soma todos os declarantes do painel — agregação, T3.13/Fase 2)")
        f = filtro_p1(proto, PORTUGAL)
        p(f"  {proto.name}: {proto.trade_flows.count_documents(f):,} fluxos ({len(cereais(proto))} produtos CPC 011); "
          f"{plano(proto, f)}")
        for e in maiores_fluxos(proto, f, 2020):
            d = proto.trade_flows.find_one(chave(e))
            v = {a: (ano_em_vigor(d, a) or {}).get("value_1000usd") for a in (2019, 2020, 2021)}
            p(f"    {e['produto'][0]['name']} de {e['parceiro'][0]['name']}: 2019 {v[2019]}, 2020 {v[2020]}, "
              f"2021 {v[2021]} mil USD")
        f = filtro_p1(completa)
        p(f"  {completa.name} (filtro da P1 com os cereais, todos os declarantes): "
          f"{completa.trade_flows.count_documents(f):,} fluxos; {plano(completa, f)}")

        p("\n== R4 · Read (P3, Rússia) — \"o que Portugal declara importar da Rússia em 2017–2023, e com que flag?\"")
        p("  (a P3 junta o que TODOS os parceiros declaram — agregação, T3.13/Fase 2; flag ausente = A, oficial)")
        f = filtro_p3(PORTUGAL)
        p(f"  {proto.name}: {proto.trade_flows.count_documents(f):,} fluxos; {plano(proto, f)}")
        for e in maiores_fluxos(proto, f, 2022):
            a = e["years"]
            p(f"    2022, {e['produto'][0]['name']}: {a['value_1000usd']:,} mil USD (flag {a.get('flag_value', 'A')}), "
              f"{a['quantity'].get('t', '-')} t (flag {a.get('flag_t', 'A') if 't' in a['quantity'] else '-'})")
        f = filtro_p3()
        p(f"  {completa.name} (filtro da P3, todos os declarantes): {completa.trade_flows.count_documents(f):,} fluxos; "
          f"{plano(completa, f)}")
        for db, pais in ((proto, PORTUGAL), (completa, None)):  # Veracidade: quantos fluxos têm alguma flag não A
            n = {fl: db.trade_flows.count_documents({**{k: v for k, v in filtro_p3(pais).items() if k != "years"},
                                                    "years": {"$elemMatch": {"year": {"$gte": 2017, "$lte": 2023},
                                                                             fl: {"$exists": True}, **EM_VIGOR}}})
                 for fl in ("flag_value", "flag_t")}
            p(f"  {db.name}: fluxos com algum ano 2017–2023 com flag não A (E/I/X): no valor {n['flag_value']:,}, "
              f"nas toneladas {n['flag_t']:,}")

        # ---------------- D1 ----------------
        p("\n== D1 · Delete físico — \"anular a carga de 2024 em dois fluxos\" (administração: carga feita por engano)")
        n0, e0 = tf.count_documents({}), entradas_total()
        mostrar_doc("X antes", tf.find_one(kx))
        mostrar_doc("Y antes", tf.find_one(ky))
        try:
            apagar_ano(kx, 2024)
            p("    $pull do único ano de X: ACEITE (inesperado)")
        except WriteError as e:
            p(f"    $pull do único ano de X: recusado (código {e.code}, years com minItems 1) -> apaga-se o fluxo")
        r1 = apagar_fluxo(kx)
        r2 = apagar_ano(ky, 2024)
        p(f"    delete_one(X): apagados {r1.deleted_count}; $pull do 2024 de Y: modificados {r2.modified_count}")
        mostrar_doc("X depois", tf.find_one(kx))
        mostrar_doc("Y depois", tf.find_one(ky))
        p(f"    base: documentos {n0:,} -> {tf.count_documents({}):,}; entradas {e0:,} -> {entradas_total():,}")
        mostrar_impressao("impressão digital a meio (deve diferir da de partida)", impressao_digital(proto))
        if args.falhar_em == "D1":
            raise FalhaSimulada("depois do D1")

        # ---------------- C1 e U1 ----------------
        p("\n== C1 · Create — \"um fluxo novo aparece num release\" (X, linha real do ficheiro de 2024)")
        r = escrever_f1([x_rel])
        p(f"    F1 (upsert): criados {r.upserted_count}, modificados {r.modified_count}")
        mostrar_doc("X depois", tf.find_one(kx))
        if args.falhar_em == "C1":
            raise FalhaSimulada("depois do C1, antes do U1 (X criado, Y ainda sem 2024)")
        p("\n== U1 · Update — \"chega o ano novo de um fluxo que já existia\" (Y, linha real do ficheiro de 2024)")
        r = escrever_f1([y_rel])
        p(f"    F1 (upsert): criados {r.upserted_count}, modificados {r.modified_count}")
        mostrar_doc("Y depois", tf.find_one(ky))
        p(f"    base: documentos {tf.count_documents({}):,} (= {n0:,}); entradas {entradas_total():,} (= {e0:,})")

        p("\n== U2 · a mesma F1 outra vez (a carga corre duas vezes)")
        r = escrever_f1([x_rel, y_rel])
        rep = sum(len(d["years"]) - len({e["year"] for e in d["years"]}) for d in tf.find({"$or": [kx, ky]}))
        p(f"    criados {r.upserted_count}, modificados {r.modified_count}; anos repetidos em X e Y: {rep}")

        p("\n== C2 · Create recusado — o mesmo fluxo duas vezes (insert_one com a chave de Y)")
        try:
            criar_fluxo(chave(y_rel) | {"years": y_rel["years"]})
            p("    ACEITE (inesperado)")
        except DuplicateKeyError as e:
            p(f"    recusado: código {e.code} (índice chave_unica); documentos {tf.count_documents({}):,}")

        p("\n== U3 · Update recusado — o valor de 2024 de Y com o tipo do Parquet (double)")
        v24 = ano(y_rel, 2024)["value_1000usd"]
        try:
            mudar_valor(ky, 2024, float(v24))
            p("    ACEITE (inesperado)")
        except WriteError as e:
            p(f"    {float(v24)} recusado: código {e.code} (validador: value_1000usd int/long); com int({v24}) seria "
              f"aceite — o 23 converte assim")
        p(f"    Y continua com {ano(tf.find_one(ky), 2024)['value_1000usd']:,} em 2024")
        igual = iguais_ao_guardado([x, y])
        p(f"    X e Y iguais ao estado de partida (sem o _id): {'sim' if igual else 'NÃO'}; _id de X "
          f"{'igual' if tf.find_one(kx)['_id'] == x['_id'] else 'novo (ObjectId gerado pelo upsert)'}")

        # ---------------- D2 ----------------
        S = "[SIMULAÇÃO]"
        p(f"\n== D2 · Soft delete — \"o release seguinte deixou de trazer X e Y\" — {S} (★2 = A)")
        p(f"  {S} Não há nenhum caso real (parte A, A2: 0 entradas em todas as cargas). Simula-se só a AUSÊNCIA: a "
          f"carga 3 escreve o ficheiro REAL de 2024 de Portugal SEM X e Y; nenhum valor é inventado.")
        # para repor no fim, com os _id de antes da carga 3 (o de X já é o novo, gerado pelo C1)
        guardados_2024 = list(tf.find({"years.year": 2024}))
        p(f"  {S} guardados {len(guardados_2024):,} documentos com 2024 (para repor)")
        c2 = proto.loads.find_one({"_id": 2})
        load3 = {"_id": 3, "release": c2["release"], "release_type": "full", "years_loaded": [2024],
                 "started_at": datetime.datetime.now(datetime.timezone.utc), "reporter_code": PORTUGAL,
                 "docs_before": tf.count_documents({})}
        proto.loads.insert_one(load3)
        load3_criada = True
        docs3 = [documento(r, 3) for r in linhas_2024 if tuple(r[k] for k in CAMPOS_CHAVE) not in
                 {tuple(x[k] for k in CAMPOS_CHAVE), tuple(y[k] for k in CAMPOS_CHAVE)}]
        r = escrever_f1(docs3)
        p(f"  {S} carga 3 (release {c2['release']:%Y-%m-%d}, full, anos [2024], Portugal): F1 de {len(docs3):,} "
          f"fluxos -> criados {r.upserted_count}, modificados {r.modified_count}")
        if args.falhar_em == "D2":
            raise FalhaSimulada("depois da escrita da carga 3 simulada, antes de marcar")
        n_marc = marcar_removidos(tf, load3)  # b2_operacoes: o mesmo código que o 23 corre no fim de uma carga full
        proto.loads.update_one({"_id": 3}, {"$set": {
            "finished_at": datetime.datetime.now(datetime.timezone.utc), "rows_read": len(docs3), "docs_created": 0,
            "docs_updated": r.modified_count, "entries_removed": n_marc}})
        p(f"  {S} marcar_removidos (b2_operacoes, = 23): {n_marc} entradas marcadas com removed_in_load_id = 3; "
          f"entries_removed = {proto.loads.find_one({'_id': 3})['entries_removed']}")
        mostrar_doc("X depois", tf.find_one(kx), simulacao=True)
        mostrar_doc("Y depois", tf.find_one(ky), simulacao=True)
        d = ler_fluxo(proto, ky)
        e24 = ano(d, 2024)
        cr = {c["_id"]: c for c in d["cargas_que_removeram"]}[e24["removed_in_load_id"]]
        p(f"  {S} R1 (histórico) de Y, 2024: {e24['value_1000usd']:,} mil USD — já não vem no release de "
          f"{cr['release']:%Y-%m-%d} (carga {cr['_id']}); continua guardado (D2: marcar, não apagar)")
        p(f"  {S} Leituras com as entradas marcadas (protótipo inteiro, {tf.count_documents({}):,} documentos):")
        for rot, f in (('fluxos com algum ano em vigor: {years: {$elemMatch: {removed_in_load_id: {$exists: false}}}}',
                        {"years": {"$elemMatch": EM_VIGOR}}),
                       ('filtro da D11 p. 8 (por documento): {"years.removed_in_load_id": {$exists: false}}',
                        {"years.removed_in_load_id": {"$exists": False}}),
                       ("Portugal Export com 2024 em vigor ($elemMatch, R2)",
                        fluxos_com_ano(proto, PORTUGAL, "Export", 2024)[0]),
                       ('Portugal Export com 2024, sem olhar para a marca: {"years.year": 2024}',
                        {"reporter_code": PORTUGAL, "flow": "Export", "years.year": 2024})):
            p(f"    {rot:<100} {tf.count_documents(f):>7,}")
        soma = {r["_id"]: r["v"] for r in tf.aggregate([
            {"$match": {"reporter_code": PORTUGAL, "flow": "Export", "years.year": 2024}}, {"$unwind": "$years"},
            {"$match": {"years.year": 2024}},
            {"$group": {"_id": {"$cond": [{"$eq": [{"$type": "$years.removed_in_load_id"}, "missing"]},
                                          "em vigor", "marcado"]}, "v": {"$sum": "$years.value_1000usd"}}}])}
        p(f"    exportações de Portugal em 2024 (mil USD): em vigor {soma.get('em vigor', 0):,}; marcadas "
          f"{soma.get('marcado', 0):,} (= X + Y: {ano(x, 2024)['value_1000usd'] + ano(y, 2024)['value_1000usd']:,}) "
          f"-> sem o filtro por entrada, a soma inclui valores que o release já não traz")
        inv = {"removed_in_load_id sem carga na loads": len(set(tf.distinct("years.removed_in_load_id"))
                                                           - set(proto.loads.distinct("_id"))),
               "marcadas pela sua carga ou por uma anterior": next(tf.aggregate([
                   {"$match": {"years.removed_in_load_id": {"$exists": True}}}, {"$unwind": "$years"},
                   {"$match": {"years.removed_in_load_id": {"$exists": True},
                               "$expr": {"$lte": ["$years.removed_in_load_id", "$years.load_id"]}}},
                   {"$count": "n"}]), {"n": 0})["n"],
               "marcar outra vez (idempotente): novas marcas": marcar_removidos(tf, load3) - n_marc}
        p(f"  {S} invariantes (como a verificação (c) do 23): {inv}")
    finally:
        # ---------------- repor ----------------
        p("\n== Repor o estado de partida")
        if guardados_2024:
            repor(guardados_2024)
            p(f"  repostos {len(guardados_2024):,} documentos com 2024 (os guardados antes da carga 3 simulada)")
        if load3_criada:
            proto.loads.delete_one({"_id": 3})
            p("  loads 3 (simulada) apagada")
        if not iguais_ao_guardado(guardados):  # falhou entre o D1 e o fim do U1 (revisão do PR #52: comparar o conteúdo)
            repor(guardados)
            p("  X e Y repostos a partir dos documentos guardados (diferiam do estado de partida)")
        depois = impressao_digital(proto)
        mostrar_impressao("antes ", antes)
        mostrar_impressao("depois", depois)
        ok = antes == depois and tf.count_documents({"years.removed_in_load_id": {"$exists": True}}) == 0
        p(f"\n{'OK' if ok else 'FALHA'}: o protótipo {'está' if ok else 'NÃO está'} como estava "
          f"(impressão digital {'igual' if antes == depois else 'diferente'}; marcas "
          f"{tf.count_documents({'years.removed_in_load_id': {'$exists': True}})}).")
        if not ok:
            p("Recuperar com o 23: 1986-2023_r174 --recomecar e depois 2024_r174 (MONGO_DB=faostat_trade_proto).")
    return ok


if args.parte == "A":
    parte_a()
    p(f"\nFim: {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}")
else:
    try:
        ok = parte_b()
    except FalhaSimulada as e:
        p(f"FALHA SIMULADA ({e}; --falhar-em): a reposição acima correu no `finally`. Saída: código 3")
        raise SystemExit(3)
    p(f"Fim: {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}")
    raise SystemExit(0 if ok else 1)
