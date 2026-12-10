"""T6.4 — CRUD ao vivo para a apresentação: um menu com os casos da Tabela 4 do relatório (script 27), já escritos.

Cada opção diz o que faz, mostra o código que vai correr, espera por Enter e mostra o resultado. As operações são as
mesmas do script 27 (as funções abaixo são cópias das dele; a F1 e o soft delete vêm de `b2_operacoes.py`, o mesmo
código do carregador).

Segurança:
  - Só escreve no protótipo `faostat_trade_proto` (Portugal, cargas 1 e 2 dos scripts 22/23); a `faostat_trade` só é
    lida (R3, R4). Recusa correr se MONGO_DB for a base completa.
  - Repor (opção R, e ao sair): apaga as cargas simuladas (>= 3) e volta a escrever pela F1 o ficheiro REAL de 2024 de
    Portugal (`preparado/2024_r174`), como a carga 2 o escreveu; confere a impressão digital (a do script 27: sem o
    `_id`, anos ordenados) com a do início. Nenhum valor é inventado.
  - Ao arrancar, se o protótipo não estiver no estado de partida (demonstração anterior interrompida), repõe-o primeiro.

Uso:  .venv/bin/python analises/35_demo_crud.py            menu interativo (não grava ficheiros)
      .venv/bin/python analises/35_demo_crud.py --teste    corre todas as opções por ordem, sem perguntas, repõe e
                                                           confere -> resultados/35_demo_crud_teste.txt (código 1 se
                                                           alguma verificação falhar)
Variáveis: MONGO_URI (omissão mongodb://127.0.0.1:27017), MONGO_DB (omissão faostat_trade_proto),
           MONGO_DB_COMPLETA (omissão faostat_trade).
Precisa: MongoDB a correr, o protótipo carregado (README, passo 6) e a base completa (passo 5).
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
import textwrap
import time

import bson
import pyarrow.parquet as pq
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError, ServerSelectionTimeoutError, WriteError

from b2_operacoes import CAMPOS_CHAVE, EM_VIGOR, chave, documento, marcar_removidos, op_f1

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if os.name == "nt":
    os.system("")  # liga as cores ANSI na consola do Windows

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREP_2024 = os.path.join(BASE, "dados", "processados", "preparado", "2024_r174")
OUT_TESTE = os.path.join(BASE, "resultados", "35_demo_crud_teste.txt")
PORTUGAL, RUSSIA = 174, 185
REF_RELATORIO = (33860, 302816, "b7bceaa098f05ddf")  # trade_flows do protótipo no script 27 (igual nos dois portáteis)

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--teste", action="store_true", help="corre todas as opções sem perguntas e grava o resultado")
args = ap.parse_args()
TESTE = args.teste

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB = os.environ.get("MONGO_DB", "faostat_trade_proto")
MONGO_DB_COMPLETA = os.environ.get("MONGO_DB_COMPLETA", "faostat_trade")

# ------------------------------------------------------------------------------------------------- ecrã e cores
COR = not TESTE and sys.stdout.isatty() and "NO_COLOR" not in os.environ
_c = (lambda cod: f"\033[{cod}m" if COR else "")
B, DIM, VERDE, VERM, AMAR, CIANO, MAG, FIM = (_c(x) for x in ("1", "2", "32", "31", "33", "36", "35", "0"))
LARG = max(80, min(110, shutil.get_terminal_size((100, 30)).columns - 1))
registo = []


def p(s=""):
    print(s, flush=True)
    registo.append(re.sub(r"\033\[[0-9;]*m", "", s))


def limpar_ecra():
    if COR:
        print("\033[2J\033[H", end="")


def n(x):
    """Número com o ponto dos milhares, como no relatório (33.860)."""
    return f"{x:,}".replace(",", ".") if isinstance(x, int) else f"{x:,.1f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def titulo(cod, texto):
    limpar_ecra()
    p(f"{B}{CIANO}{'━' * LARG}{FIM}")
    p(f"{B}{CIANO}  {cod}  {FIM}{B}{texto}{FIM}")
    p(f"{B}{CIANO}{'━' * LARG}{FIM}")


def explica(texto):
    for par in texto.split("\n"):
        for linha in textwrap.wrap(par, LARG - 4) or [""]:
            p(f"  {linha}")


def codigo(texto):
    p(f"\n  {DIM}Código (pymongo){FIM}")
    for linha in textwrap.dedent(texto).strip("\n").split("\n"):
        p(f"  {CIANO}│{FIM} {linha}")


def perguntar(txt):
    """input() em minúsculas; no fim da entrada (Ctrl+D) devolve "" (= a resposta por omissão: correr, repor)."""
    try:
        return input(txt).strip().lower()
    except EOFError:
        print()
        return ""


def correr():
    """Espera por Enter antes de escrever (para se explicar primeiro). Devolve False se for para voltar ao menu."""
    if TESTE:
        p("")
        return True
    r = perguntar(f"\n  {B}[Enter]{FIM} corre   {DIM}[v] volta ao menu{FIM}  ")
    p("")
    return r != "v"


def certo(msg):
    p(f"  {VERDE}{B}✔{FIM} {msg}")


def errado(msg):
    p(f"  {VERM}{B}✘{FIM} {msg}")


def info(msg):
    p(f"  {AMAR}•{FIM} {msg}")


def pausa():
    if not TESTE:
        perguntar(f"\n  {DIM}[Enter] volta ao menu{FIM}  ")


# ------------------------------------------------------------------------------------------------- ligação
try:
    cli = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    VERSAO = cli.server_info()["version"]
except ServerSelectionTimeoutError:
    print(f"\nNão consegui ligar ao MongoDB em {MONGO_URI}. Arranca-o primeiro:\n"
          f"  podman start mongodb      (ou: docker compose -f mongodb/docker-compose.yml up -d)\n")
    raise SystemExit(2)
if MONGO_DB in ("faostat_trade", MONGO_DB_COMPLETA):
    raise SystemExit(f"RECUSADO: esta demonstração escreve; não corre na {MONGO_DB} (usar o protótipo).")
proto, completa = cli[MONGO_DB], cli[MONGO_DB_COMPLETA]
tf = proto.trade_flows
for db in (proto, completa):
    falta = {"chave_unica", "declarante_flow", "flow_item"} - set(db.trade_flows.index_information())
    if db.trade_flows.estimated_document_count() == 0 or falta:
        raise SystemExit(f"RECUSADO: a base {db.name} está vazia ou sem os índices {sorted(falta)}: carregá-la como no "
                         f"README (passos 5 e 6).")
with open(os.path.join(PREP_2024, "manifesto.json"), encoding="utf-8") as fh:
    MAN = json.load(fh)
F_2024 = os.path.join(PREP_2024, MAN["files"]["trade_flows"]["file"])
with open(F_2024, "rb") as fh:
    if hashlib.sha256(fh.read()).hexdigest() != MAN["files"]["trade_flows"]["sha256"] or MAN["years"] != [2024]:
        raise SystemExit("RECUSADO: o ficheiro de 2024 de Portugal (preparado/2024_r174) não confere com o manifesto.")
LINHAS_2024 = pq.read_table(F_2024).to_pylist()  # ficheiro REAL do release de 23/12/2025 (script 22)


# ------------------------------------------------------------------------------------------------- operações (= script 27)
def ler_fluxo(db, k):
    """R1 — um fluxo pela chave natural (índice chave_unica), com os nomes e a carga/release de cada ano."""
    return next(db.trade_flows.aggregate([
        {"$match": k},
        {"$lookup": {"from": "countries", "localField": "reporter_code", "foreignField": "_id", "as": "declarante"}},
        {"$lookup": {"from": "countries", "localField": "partner_code", "foreignField": "_id", "as": "parceiro"}},
        {"$lookup": {"from": "items", "localField": "item_code", "foreignField": "_id", "as": "produto"}},
        {"$lookup": {"from": "loads", "localField": "years.load_id", "foreignField": "_id", "as": "cargas"}},
        {"$lookup": {"from": "loads", "localField": "years.removed_in_load_id", "foreignField": "_id",
                     "as": "cargas_que_removeram"}}]), None)


def fluxos_com_ano(db, pais, sentido, a):
    """R2 — fluxos de um país com o ano `a` em vigor (índice declarante_flow; a marca filtra-se POR ENTRADA)."""
    f = {"reporter_code": pais, "flow": sentido, "years": {"$elemMatch": {"year": a, **EM_VIGOR}}}
    return f, db.trade_flows.count_documents(f)


def maiores_fluxos(db, f, a, k=3):
    return list(db.trade_flows.aggregate([
        {"$match": f}, {"$unwind": "$years"},
        {"$match": {"years.year": a, "years.removed_in_load_id": {"$exists": False}}},
        {"$sort": {"years.value_1000usd": -1}}, {"$limit": k},
        {"$lookup": {"from": "countries", "localField": "partner_code", "foreignField": "_id", "as": "parceiro"}},
        {"$lookup": {"from": "items", "localField": "item_code", "foreignField": "_id", "as": "produto"}}]))


def cereais(db):
    return db.items.distinct("_id", {"cpc": {"$regex": "^011"}})


def filtro_p1(db, pais=None):
    f = {"flow": "Import", "item_code": {"$in": cereais(db)},
         "years": {"$elemMatch": {"year": {"$gte": 2016, "$lte": 2023}, **EM_VIGOR}}}
    return {"reporter_code": pais, **f} if pais else f


def filtro_p3(pais=None):
    f = {"partner_code": RUSSIA, "flow": "Import",
         "years": {"$elemMatch": {"year": {"$gte": 2017, "$lte": 2023}, **EM_VIGOR}}}
    return {"reporter_code": pais, **f} if pais else f


def apagar_fluxo(k):
    return tf.delete_one(k)


def apagar_ano(k, a):
    return tf.update_one(k, {"$pull": {"years": {"year": a}}})


def escrever_f1(docs):
    return tf.bulk_write([op_f1(d) for d in docs], ordered=False)


def criar_fluxo(doc):
    return tf.insert_one(doc)


def mudar_valor(k, a, valor):
    return tf.update_one(k, {"$set": {"years.$[e].value_1000usd": valor}}, array_filters=[{"e.year": a}])


def canon(x):
    if isinstance(x, dict):
        return {k: canon(x[k]) for k in sorted(x)}
    if isinstance(x, list):
        return [canon(v) for v in x]
    return x


def impressao_digital():
    """Como no script 27: trade_flows sem o `_id` e com os anos ordenados (docs, entradas, sha256); e a `loads`."""
    hs, ent = [], 0
    for d in tf.find({}, {"_id": 0}):
        d["years"] = sorted(d["years"], key=lambda e: e["year"])
        ent += len(d["years"])
        hs.append((tuple(d[k] for k in CAMPOS_CHAVE), hashlib.sha256(bson.encode(canon(d))).hexdigest()))
    hs.sort()
    cargas = tuple(sorted(proto.loads.distinct("_id")))
    return len(hs), ent, hashlib.sha256("".join(h for _, h in hs).encode()).hexdigest()[:16], cargas


def plano(db, filtro):
    e = db.trade_flows.find(filtro).explain()
    s, pl, est = e["executionStats"], e["queryPlanner"]["winningPlan"], []
    while pl:
        est.append(pl["stage"] + (f"({pl['indexName']})" if "indexName" in pl else ""))
        pl = pl.get("inputStage")
    return " ← ".join(est), s["totalDocsExamined"], s["nReturned"], s["executionTimeMillis"]


def mostrar_plano(db, filtro):
    est, exam, dev, ms = plano(db, filtro)
    est = re.sub(r"IXSCAN\((\w+)\)", lambda m: f"IXSCAN({B}{m.group(1)}{FIM})", est)
    if "IXSCAN" not in est:
        est += f" {VERM}(sem índice){FIM}"
    p(f"    {DIM}plano:{FIM} {est} · examinados {n(exam)} · devolvidos {n(dev)} · {ms} ms")


# ------------------------------------------------------------------------------------------------- X, Y e repor
def nome(col, c):
    return (proto[col].find_one({"_id": c}) or {}).get("name", "?")


def escolher_x_y():
    """Regra fixa do script 27 (a dos exemplos do 23): o de maior valor em 2024 entre os criados pela carga 2 (só 2024)
    e entre os alterados por ela. Só se chama com o protótipo no estado de partida."""
    base = [{"$match": {"years.load_id": 2}},
            {"$addFields": {"_n": {"$size": "$years"},
                            "_v": {"$max": {"$map": {"input": {"$filter": {"input": "$years",
                                                                          "cond": {"$eq": ["$$this.year", 2024]}}},
                                                     "in": "$$this.value_1000usd"}}}}}]
    fim = [{"$sort": {"_v": -1}}, {"$limit": 1}, {"$unset": ["_n", "_v"]}]
    return next(tf.aggregate(base + [{"$match": {"_n": 1}}] + fim)), next(tf.aggregate(base + [{"$match": {"_n": {"$gt": 1}}}] + fim))


def repor():
    """Apaga as cargas simuladas e volta a escrever o ficheiro real de 2024 de Portugal como a carga 2 (F1)."""
    t = time.time()
    r_loads = proto.loads.delete_many({"_id": {"$gte": 3}})
    r = escrever_f1([documento(l, 2) for l in LINHAS_2024])
    return r_loads.deleted_count, r.upserted_count, r.modified_count, time.time() - t


def no_inicio():
    """Estado de partida: só as cargas 1 e 2 terminadas, sem marcas, e o ficheiro de 2024 todo lá, da carga 2."""
    cargas = list(proto.loads.find({}, {"finished_at": 1}).sort("_id", 1))
    if [c["_id"] for c in cargas] != [1, 2] or any("finished_at" not in c for c in cargas):
        return False
    if tf.count_documents({"years.removed_in_load_id": {"$exists": True}}):
        return False
    return tf.count_documents({"years": {"$elemMatch": {"year": 2024, "load_id": 2}}}) == len(LINHAS_2024)


p(f"{DIM}A preparar a demonstração (MongoDB {VERSAO}, {MONGO_DB})…{FIM}")
if not no_inicio():
    p(f"{AMAR}O protótipo tem alterações de uma demonstração anterior.{FIM}")
    if not TESTE and perguntar("Repor agora (recomendado)? [S/n] ") == "n":
        raise SystemExit("Sem repor, X e Y não são os do relatório: saio sem mexer em nada.")
    d, c, m, s = repor()
    p(f"Reposto: {d} carga(s) simulada(s) apagada(s), {c} fluxo(s) recriado(s), {m} alterado(s), {s:.1f} s.")
INICIO = impressao_digital()
X, Y = escolher_x_y()
KX, KY = chave(X), chave(Y)
LINHA = {tuple(r[k] for k in CAMPOS_CHAVE): r for r in LINHAS_2024}
X_REL = documento(LINHA[tuple(X[k] for k in CAMPOS_CHAVE)], 2)  # X e Y como vêm no ficheiro do release
Y_REL = documento(LINHA[tuple(Y[k] for k in CAMPOS_CHAVE)], 2)
NOME_X = f"{nome('countries', X['partner_code'])}, {nome('items', X['item_code'])}"
NOME_Y = f"{nome('countries', Y['partner_code'])}, {nome('items', Y['item_code'])}"
verificacoes = []  # (descrição, passou) — usadas no --teste


def verificar(desc, ok):
    verificacoes.append((desc, bool(ok)))
    return ok


def mostrar_anos(rot, k, ultimos=4):
    d = tf.find_one(k)
    if d is None:
        p(f"    {B}{rot}{FIM}: {VERM}não existe{FIM}")
        return None
    ys = sorted(d["years"], key=lambda e: e["year"])
    p(f"    {B}{rot}{FIM}: {len(ys)} ano(s) ({ys[0]['year']}–{ys[-1]['year']}); últimos {min(ultimos, len(ys))}:")
    p(f"      {DIM}{'ano':>5} {'valor (mil USD)':>16} {'quantidade':>16} {'carga':>6}  estado{FIM}")
    for e in ys[-ultimos:]:
        q = e["quantity"]
        qt = (f"{n(q['t'])} t" if "t" in q else f"{n(q['head'])} cab." if "head" in q else
              f"{n(q['number'])} un." if "number" in q else "-")
        est = (f"{VERM}retirado (carga {e['removed_in_load_id']}){FIM}" if "removed_in_load_id" in e
               else f"{VERDE}em vigor{FIM}")
        v = e["value_1000usd"]
        p(f"      {e['year']:>5} {n(v) if isinstance(v, int) else v:>16} {qt:>16} {e['load_id']:>6}  {est}")
    return d


def chave_txt(k):
    return json.dumps(k)


# ------------------------------------------------------------------------------------------------- as opções
def op_r1():
    titulo("R1 · Ler", f"Um fluxo pela chave: Portugal → {NOME_Y}, com os nomes e a carga de cada ano")
    explica("Lê um documento pela sua chave natural (declarante, parceiro, produto e sentido), que é o índice único "
            "chave_unica. Os nomes vêm das coleções de referência e a origem de cada ano vem da coleção loads, com "
            "$lookup: é assim que a base guarda de que release veio cada valor.")
    codigo(f"""
        Y = {chave_txt(KY)}
        trade_flows.aggregate([
          {{"$match": Y}},
          {{"$lookup": {{"from": "countries", "localField": "partner_code",
                       "foreignField": "_id", "as": "parceiro"}}}},
          {{"$lookup": {{"from": "items", "localField": "item_code",
                       "foreignField": "_id", "as": "produto"}}}},
          {{"$lookup": {{"from": "loads", "localField": "years.load_id",
                       "foreignField": "_id", "as": "cargas"}}}}])""")
    if not correr():
        return
    d = ler_fluxo(proto, KY)
    if d is None:
        errado("o fluxo não existe")
        return
    cargas = {c["_id"]: c for c in d["cargas"]}
    certo(f"{d['declarante'][0]['name']} → {d['parceiro'][0]['name']}, {d['produto'][0]['name']} "
          f"(CPC {d['produto'][0]['cpc']}), {d['flow']}: {len(d['years'])} anos")
    p(f"      {DIM}{'ano':>5} {'valor (mil USD)':>16} {'toneladas':>12}   carga e release{FIM}")
    for e in sorted(d["years"], key=lambda e: e["year"])[-5:]:
        c = cargas[e["load_id"]]
        p(f"      {e['year']:>5} {n(e['value_1000usd']):>16} {n(e['quantity'].get('t', 0)):>12}   carga {c['_id']} · "
          f"release {c['release']:%d/%m/%Y} ({c['release_type']}), anos {c['years_loaded'][0]}–{c['years_loaded'][-1]}")
    mostrar_plano(proto, KY)
    verificar("R1 lê Y pela chave", len(d["years"]) == len(Y["years"]))


def op_r2():
    titulo("R2 · Ler", "Exportações de Portugal com o ano 2024 em vigor (e as 3 maiores)")
    explica("Conta os fluxos de exportação de Portugal que têm 2024 em vigor. O filtro do ano fica dentro de "
            "$elemMatch, para olhar só para a entrada de 2024 e ignorar as entradas retiradas (soft delete). No protótipo "
            "só há Portugal, por isso o MongoDB prefere o índice flow_item; na base completa usa o declarante_flow.")
    f, _ = fluxos_com_ano(proto, PORTUGAL, "Export", 2024)
    codigo(f"""
        trade_flows.count_documents({{"reporter_code": 174, "flow": "Export",
            "years": {{"$elemMatch": {{"year": 2024,
                                     "removed_in_load_id": {{"$exists": False}}}}}}}})""")
    if not correr():
        return
    for db in (proto, completa):
        _, k = fluxos_com_ano(db, PORTUGAL, "Export", 2024)
        certo(f"{db.name}: {B}{n(k)}{FIM} fluxos")
        mostrar_plano(db, f)
    p(f"\n    {DIM}as 3 maiores em 2024 (protótipo):{FIM}")
    for e in maiores_fluxos(proto, f, 2024):
        p(f"      {e['parceiro'][0]['name']}, {e['produto'][0]['name']}: {n(e['years']['value_1000usd'])} mil USD")
    verificar("R2 conta as exportações com 2024", fluxos_com_ano(proto, PORTUGAL, "Export", 2024)[1] > 0)


def op_r3():
    titulo("R3 · Ler (P1, pandemia)", "Cereais importados com algum ano entre 2016 e 2023")
    explica("O filtro da P1: importações de cereais (CPC a começar por 011) com algum ano em vigor entre 2016 e 2023. "
            "Corre no protótipo (só Portugal) e na base completa, onde usa o índice flow_item. Não é a resposta à P1: "
            "essa precisa de somas (agregações), que ficam para a Fase 2.")
    codigo("""
        trade_flows.count_documents({"flow": "Import", "item_code": {"$in": cereais},
            "years": {"$elemMatch": {"year": {"$gte": 2016, "$lte": 2023},
                                     "removed_in_load_id": {"$exists": False}}}})""")
    if not correr():
        return
    for db, pais in ((proto, PORTUGAL), (completa, None)):
        f = filtro_p1(db, pais)
        certo(f"{db.name}{' (Portugal)' if pais else ' (todos os países)'}: {B}{n(db.trade_flows.count_documents(f))}{FIM} fluxos")
        mostrar_plano(db, f)
    verificar("R3 filtro da P1 na base completa", completa.trade_flows.count_documents(filtro_p1(completa)) > 0)


def op_r4():
    titulo("R4 · Ler (P3, Rússia)", "Quem declara importar da Rússia entre 2017 e 2023")
    explica("O filtro da P3: como a Rússia deixou de declarar, olha-se para o que os outros países dizem ter-lhe "
            "comprado (parceiro = Rússia, sentido = importação). Usa o início do índice único (partner_code, flow).")
    codigo("""
        trade_flows.count_documents({"partner_code": 185, "flow": "Import",
            "years": {"$elemMatch": {"year": {"$gte": 2017, "$lte": 2023},
                                     "removed_in_load_id": {"$exists": False}}}})""")
    if not correr():
        return
    for db, pais in ((proto, PORTUGAL), (completa, None)):
        f = filtro_p3(pais)
        certo(f"{db.name}{' (Portugal)' if pais else ' (todos os países)'}: {B}{n(db.trade_flows.count_documents(f))}{FIM} fluxos")
        mostrar_plano(db, f)
    verificar("R4 filtro da P3 na base completa", completa.trade_flows.count_documents(filtro_p3()) > 0)


def op_d1():
    titulo("D1 · Apagar", "Anular a carga de 2024 em dois fluxos (como se tivesse sido feita por engano)")
    explica(f"X = Portugal → {NOME_X} só tem o ano 2024. Y = Portugal → {NOME_Y} tem {len(Y['years'])} anos.\n"
            "Tentamos tirar o único ano de X (o validador recusa: um fluxo tem de ter pelo menos um ano), por isso "
            "apaga-se o fluxo X inteiro; em Y tira-se só o ano 2024. É um Delete físico, só para administração: o "
            "caso normal, quando um valor deixa de vir, é o soft delete (D2).")
    codigo(f"""
        X = {chave_txt(KX)}
        Y = {chave_txt(KY)}
        trade_flows.update_one(X, {{"$pull": {{"years": {{"year": 2024}}}}}})  # recusado
        trade_flows.delete_one(X)
        trade_flows.update_one(Y, {{"$pull": {{"years": {{"year": 2024}}}}}})""")
    mostrar_anos("X antes", KX, 2)
    mostrar_anos("Y antes", KY, 2)
    if not correr():
        return
    n0 = tf.count_documents({})
    if tf.find_one(KX) is None:
        info("X já estava apagado (corre o C1 para o recriar)")
    else:
        try:
            apagar_ano(KX, 2024)
            errado("$pull do único ano de X aceite (inesperado)")
            verificar("D1 recusa tirar o único ano", False)
        except WriteError as e:
            certo(f"$pull do único ano de X {B}recusado{FIM} pelo validador (código {e.code}) → apaga-se o fluxo")
            verificar("D1 recusa tirar o único ano (121)", e.code == 121)
        r = apagar_fluxo(KX)
        certo(f"delete_one(X): {r.deleted_count} documento apagado")
    r = apagar_ano(KY, 2024)
    certo(f"$pull do 2024 de Y: {r.modified_count} documento alterado") if r.modified_count else info("Y já não tinha 2024")
    p("")
    mostrar_anos("X depois", KX, 2)
    mostrar_anos("Y depois", KY, 2)
    p(f"\n    documentos no protótipo: {n(n0)} → {B}{n(tf.count_documents({}))}{FIM}")
    verificar("D1 apaga X e o 2024 de Y", tf.find_one(KX) is None and all(e["year"] != 2024 for e in tf.find_one(KY)["years"]))


def op_c1():
    titulo("C1 · Criar", "Um fluxo novo aparece num release: X volta, tal como vem no ficheiro real de 2024")
    explica("A escrita das cargas é a F1: um upsert pela chave única. Se o fluxo não existe, cria-o; se existe, "
            "substitui os anos que chegam e acrescenta os novos. É a mesma operação que o carregador (script 23) usa "
            "em cada release.")
    codigo(f"""
        X = {chave_txt(KX)}
        trade_flows.update_one(X,
          [{{"$set": {{"years": {{"$concatArrays": [
              {{"$filter": {{"input": {{"$ifNull": ["$years", []]}}, "as": "a",
                           "cond": {{"$not": [{{"$in": ["$$a.year", [2024]]}}]}}}}}},
              {{"$literal": anos_que_chegam}}]}}}}}}],
          upsert=True)""")
    if tf.find_one(KX) is not None:
        info("X existe: corre primeiro o D1 (opção 5) para o ver a ser criado; agora a F1 não vai mudar nada")
    if not correr():
        return
    r = escrever_f1([X_REL])
    (certo if r.upserted_count else info)(f"F1: criados {B}{r.upserted_count}{FIM}, alterados {r.modified_count}")
    mostrar_anos("X depois", KX, 2)
    verificar("C1 recria X", tf.find_one(KX) is not None)


def op_u1():
    titulo("U1 · Atualizar", "Chega o ano novo de um fluxo que já existia: o 2024 de Y volta")
    explica(f"A mesma F1, agora num fluxo que já existe: os {len(Y['years']) - 1} anos que lá estão ficam iguais e o ano 2024 é "
            "acrescentado (ou substituído, se já lá estivesse). Nada é apagado e nada fica repetido.")
    codigo(f"""
        Y = {chave_txt(KY)}
        trade_flows.update_one(Y, [ ...a mesma F1, com o ano 2024 de Y... ], upsert=True)""")
    if any(e["year"] == 2024 for e in tf.find_one(KY)["years"]):
        info("Y já tem 2024: corre primeiro o D1 (opção 5); agora a F1 não vai mudar nada")
    if not correr():
        return
    r = escrever_f1([Y_REL])
    (certo if r.modified_count else info)(f"F1: criados {r.upserted_count}, alterados {B}{r.modified_count}{FIM}")
    mostrar_anos("Y depois", KY, 3)
    verificar("U1 repõe o 2024 de Y", any(e["year"] == 2024 for e in tf.find_one(KY)["years"]))


def op_u2():
    titulo("U2 · Atualizar outra vez", "A mesma carga corre duas vezes: nada muda")
    explica("É a garantia da Velocidade: repetir ou retomar uma carga não duplica nada. A F1 substitui os anos que "
            "chegam, por isso correr a mesma escrita outra vez deixa os documentos iguais.")
    codigo("""
        trade_flows.bulk_write([F1(X), F1(Y)], ordered=False)   # outra vez""")
    if not correr():
        return
    r = escrever_f1([X_REL, Y_REL])
    rep = sum(len(d["years"]) - len({e["year"] for e in d["years"]}) for d in tf.find({"$or": [KX, KY]}))
    ok = r.upserted_count == 0 and r.modified_count == 0 and rep == 0
    (certo if ok else info)(f"criados {B}{r.upserted_count}{FIM}, alterados {B}{r.modified_count}{FIM}, "
                            f"anos repetidos {B}{rep}{FIM}")
    if not ok:
        info("houve escrita porque X ou Y não estavam como no release (corre o C1 e o U1 antes)")
    verificar("U2 não muda nada", ok)


def op_c2():
    titulo("C2 · Criar (recusado)", "Inserir o mesmo fluxo duas vezes")
    explica("Com insert_one (como na 1.ª carga), tentamos criar outra vez o fluxo Y. O índice único chave_unica recusa: "
            "não pode haver dois documentos com o mesmo declarante, parceiro, produto e sentido.")
    codigo(f"""
        Y = {chave_txt(KY)}
        trade_flows.insert_one({{**Y, "years": [...]}})""")
    if not correr():
        return
    n0 = tf.count_documents({})
    try:
        criar_fluxo(chave(Y_REL) | {"years": Y_REL["years"]})
        errado("aceite (inesperado)")
        verificar("C2 recusado (11000)", False)
    except DuplicateKeyError as e:
        certo(f"{B}recusado{FIM}: código {e.code} (índice único chave_unica); documentos {n(n0)} → {n(tf.count_documents({}))}")
        verificar("C2 recusado (11000)", e.code == 11000)


def op_u3():
    titulo("U3 · Atualizar (recusado)", "Gravar um valor com o tipo errado")
    ys = sorted(tf.find_one(KY)["years"], key=lambda e: e["year"])
    a = 2024 if any(e["year"] == 2024 for e in ys) else ys[-1]["year"]
    v = next(e["value_1000usd"] for e in ys if e["year"] == a)
    explica(f"O valor vem do Parquet como número decimal (double). O validador da coleção só aceita inteiros no valor, "
            f"por isso recusa {float(v)} e aceitaria {v}. É assim que o validador protege a base na escrita.")
    codigo(f"""
        Y = {chave_txt(KY)}
        trade_flows.update_one(Y, {{"$set": {{"years.$[e].value_1000usd": {float(v)}}}}},
                               array_filters=[{{"e.year": {a}}}])""")
    if not correr():
        return
    try:
        mudar_valor(KY, a, float(v))
        errado("aceite (inesperado)")
        verificar("U3 recusado (121)", False)
    except WriteError as e:
        certo(f"{B}recusado{FIM} pelo validador (código {e.code}); Y continua com {n(v)} em {a}")
        verificar("U3 recusado (121)", e.code == 121)


def op_d2():
    titulo("D2 · Soft delete [simulação]", "O release seguinte deixa de trazer X e Y")
    explica("Ainda não houve nenhum caso real (só há um release), por isso simula-se a ausência: uma carga 3 escreve o "
            "ficheiro real de 2024 de Portugal SEM X e Y. Nenhum valor é inventado. No fim da carga, as entradas de 2024 "
            "que ela não trouxe ficam marcadas como retiradas (removed_in_load_id), mas continuam guardadas.")
    codigo("""
        loads.insert_one({"_id": 3, "release_type": "full", "years_loaded": [2024], ...})
        trade_flows.bulk_write([F1(fluxo) for fluxo in ficheiro_2024_sem_X_e_Y])
        # no fim da carga: marcar as entradas de 2024 que ela não escreveu
        trade_flows.update_many(
          {"reporter_code": 174, "years": {"$elemMatch": {"year": {"$in": [2024]},
              "load_id": {"$ne": 3}, "removed_in_load_id": {"$exists": False}}}},
          {"$set": {"years.$[e].removed_in_load_id": 3}}, array_filters=[...])""")
    if proto.loads.find_one({"_id": 3}):
        info("a carga 3 simulada já foi feita: usa R (repor) para a desfazer e voltar a correr")
        return
    if not correr():
        return
    if tf.find_one(KX) is None or not any(e["year"] == 2024 for e in tf.find_one(KY)["years"]):
        r = escrever_f1([X_REL, Y_REL])
        info(f"X ou Y estavam sem 2024 (D1 sem C1/U1): repostos primeiro pela F1 (criados {r.upserted_count}, "
             f"alterados {r.modified_count})")
    c2 = proto.loads.find_one({"_id": 2})
    load3 = {"_id": 3, "release": c2["release"], "release_type": "full", "years_loaded": [2024],
             "started_at": datetime.datetime.now(datetime.timezone.utc), "reporter_code": PORTUGAL,
             "docs_before": tf.count_documents({})}  # os mesmos campos do script 27 (o validador da loads não aceita outros)
    proto.loads.insert_one(load3)
    fora = {tuple(X[k] for k in CAMPOS_CHAVE), tuple(Y[k] for k in CAMPOS_CHAVE)}
    docs3 = [documento(l, 3) for l in LINHAS_2024 if tuple(l[k] for k in CAMPOS_CHAVE) not in fora]
    t = time.time()
    r = escrever_f1(docs3)
    marcadas = marcar_removidos(tf, load3)  # o mesmo código que o carregador corre no fim de uma carga full
    proto.loads.update_one({"_id": 3}, {"$set": {"finished_at": datetime.datetime.now(datetime.timezone.utc),
                                                  "entries_removed": marcadas}})
    certo(f"carga 3: {n(len(docs3))} fluxos escritos pela F1 em {time.time() - t:.1f} s; "
          f"{B}{marcadas} entradas marcadas{FIM} como retiradas")
    mostrar_anos("X depois", KX, 1)
    mostrar_anos("Y depois", KY, 2)
    em_vigor = fluxos_com_ano(proto, PORTUGAL, "Export", 2024)[1]
    sem_filtro = tf.count_documents({"reporter_code": PORTUGAL, "flow": "Export", "years.year": 2024})
    p(f"\n    exportações de Portugal com 2024 {B}em vigor{FIM}: {n(em_vigor)}   ·   "
      f"com 2024, sem olhar para a marca: {n(sem_filtro)}")
    info("por isso as consultas filtram a marca em cada ano ($elemMatch): sem isso contam valores")
    p("    que o release já não traz")
    verificar("D2 marca X e Y (2 entradas)", marcadas == 2 and sem_filtro - em_vigor == 2)


def op_estado(final=False):
    titulo("Estado", "O protótipo agora, comparado com o início da demonstração")
    docs, ent, h, cargas = impressao_digital()
    marcas = tf.count_documents({"years.removed_in_load_id": {"$exists": True}})
    p(f"    documentos {n(docs)} · entradas (documento + ano) {n(ent)} · cargas {list(cargas)} · marcas {marcas}")
    p(f"    impressão digital da trade_flows: {B}{h}{FIM}   (início: {INICIO[2]})")
    if (docs, ent, h) == REF_RELATORIO:
        certo("igual à do relatório (script 27, nos dois portáteis)")
    if (docs, ent, h, cargas) == INICIO:
        certo(f"{B}igual ao início{FIM}: nada a repor")
    else:
        info(f"{B}diferente do início{FIM}: há alterações da demonstração (R repõe)")
    return (docs, ent, h, cargas) == INICIO


def op_repor():
    titulo("Repor", "Voltar ao estado de partida")
    explica("Apaga a carga simulada e volta a escrever pela F1 o ficheiro real de 2024 de Portugal, como a carga 2 o "
            "escreveu. No fim, a impressão digital tem de ser igual à do início.")
    if not TESTE and perguntar(f"\n  {B}[Enter]{FIM} repõe   {DIM}[v] volta{FIM}  ") == "v":
        return
    d, c, m, s = repor()
    certo(f"cargas simuladas apagadas {d}; fluxos recriados {c}, alterados {m} ({s:.1f} s)")
    igual = impressao_digital() == INICIO
    (certo if igual else errado)(f"impressão digital {'igual' if igual else 'DIFERENTE'} à do início")
    verificar("Repor deixa o protótipo igual ao início", igual)


OPCOES = [("Ler (Read)", [("1", "R1", f"Um fluxo pela chave: Portugal → {NOME_Y}", op_r1),
                          ("2", "R2", "Exportações de Portugal com 2024 em vigor", op_r2),
                          ("3", "R3", "Filtro da P1: cereais importados em 2016–2023", op_r3),
                          ("4", "R4", "Filtro da P3: quem declara importar da Rússia", op_r4)]),
          ("Apagar, criar e atualizar (melhor por esta ordem)",
           [("5", "D1", "Apagar: anular a carga de 2024 em X e Y", op_d1),
            ("6", "C1", "Criar: X volta, do ficheiro real de 2024 (F1)", op_c1),
            ("7", "U1", "Atualizar: o 2024 de Y volta (F1)", op_u1),
            ("8", "U2", "A mesma carga outra vez: nada muda", op_u2),
            ("9", "C2", "Criar o mesmo fluxo duas vezes: recusado", op_c2),
            ("10", "U3", "Valor com o tipo errado: recusado pelo validador", op_u3),
            ("11", "D2", "Soft delete: o release seguinte deixa de trazer X e Y", op_d2)])]
SEQUENCIA = [f for _, ops in OPCOES for _, _, _, f in ops]


def op_tudo():
    """Todas as opções pela ordem do menu, com Enter entre cada uma (e o estado no fim)."""
    for f in SEQUENCIA + [op_estado]:
        f()
        if not TESTE and perguntar(f"\n  {DIM}[Enter] seguinte   [v] volta ao menu{FIM}  ") == "v":
            return


POR_TECLA = {t: f for _, ops in OPCOES for t, cod, _, f in ops} | \
            {cod.lower(): f for _, ops in OPCOES for _, cod, _, f in ops} | \
            {"e": op_estado, "r": op_repor, "t": op_tudo}


def menu():
    limpar_ecra()
    docs = tf.estimated_document_count()
    p(f"{B}{CIANO}╭{'─' * (LARG - 2)}╮{FIM}")
    for linha in (f"  CRUD ao vivo · MongoDB {VERSAO} · protótipo (Portugal): {n(docs)} fluxos",
                  f"  base completa: {n(completa.trade_flows.estimated_document_count())} fluxos (só lida, em R2–R4)",
                  f"  X = Portugal → {NOME_X} · só 2024",
                  f"  Y = Portugal → {NOME_Y} · {len(Y['years'])} anos"):
        linha = linha if len(linha) <= LARG - 2 else linha[:LARG - 3] + "…"
        p(f"{B}{CIANO}│{FIM}{linha:<{LARG - 2}}{B}{CIANO}│{FIM}")
    p(f"{B}{CIANO}╰{'─' * (LARG - 2)}╯{FIM}")
    for sec, ops in OPCOES:
        p(f"\n  {B}{sec}{FIM}")
        for t, cod, txt, _ in ops:
            p(f"   {B}{t:>2}{FIM}  {MAG}{cod}{FIM}  {txt}")
    p(f"\n   {B} T{FIM}  todas por ordem, com Enter entre cada uma")
    p(f"   {B} E{FIM}  estado do protótipo     {B}R{FIM}  repor o estado de partida     {B}0{FIM}  sair")


def sair():
    if impressao_digital() != INICIO:
        if TESTE or perguntar("\nO protótipo tem alterações da demonstração. Repor antes de sair? [S/n] ") != "n":
            op_repor()
    p(f"\n{DIM}Fim da demonstração.{FIM}")


def interativo():
    while True:
        menu()
        try:
            t = input(f"\n  Escolhe uma opção: ").strip().lower()
        except EOFError:
            t = "0"
        if t in ("0", "q", "sair"):
            sair()
            return
        f = POR_TECLA.get(t)
        if f is None:
            continue
        try:
            f()
        except PyMongoError as e:
            errado(f"erro do MongoDB: {e}")
        if f is not op_tudo:
            pausa()


def teste():
    p("=" * 100)
    p(f"35_demo_crud --teste — {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')} · "
      f"MongoDB {VERSAO} · protótipo {MONGO_DB} · base completa {MONGO_DB_COMPLETA} (só lida)")
    p(f"início: trade_flows {n(INICIO[0])} docs / {n(INICIO[1])} entradas, impressão digital {INICIO[2]}, cargas "
      f"{list(INICIO[3])}; igual à do relatório (script 27): {'sim' if INICIO[:3] == REF_RELATORIO else 'não'}")
    op_tudo()
    op_repor()
    p("\n" + "=" * 100)
    for desc, ok in verificacoes:
        p(f"  {'ok   ' if ok else 'FALHA'} {desc}")
    tudo = all(ok for _, ok in verificacoes)
    p(f"\n{'OK' if tudo else 'FALHA'}: {sum(ok for _, ok in verificacoes)}/{len(verificacoes)} verificações; "
      f"protótipo igual ao início: {'sim' if impressao_digital() == INICIO else 'NÃO'}")
    with open(OUT_TESTE, "w", encoding="utf-8") as fh:
        fh.write("\n".join(registo) + "\n")
    print(f"(saída: {os.path.relpath(OUT_TESTE, BASE)})")
    raise SystemExit(0 if tudo else 1)


if TESTE:
    teste()
else:
    try:
        interativo()
    except KeyboardInterrupt:  # Ctrl+C a meio: oferece repor antes de sair
        print()
        sair()
