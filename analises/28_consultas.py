"""T3.13 — Consultas de demonstração (Read) com os filtros de P1, P2 e P3 (Issue #25; ficha
`modelacao/T3.13_propostas/AlexandreAlface.md`).

SÓ LEITURA: a base MONGO_DB (omissão faostat_trade) não é alterada e não se cria nenhuma base temporária.
Linguagem de consulta do MongoDB — `find` (filtro, projeção, sort, limit), `countDocuments`, `distinct` — **sem
`aggregate()` escrito por nós**: as agregações analíticas ($group/$sum das medidas) e as respostas a P1–P3 são da Fase 2
(enunciado, alínea c; D9; Issue #38). (O `countDocuments` é, por baixo, um $match + $group do próprio MongoDB — G51.)
Cada consulta imprime: objetivo, código (o filtro executado, escrito como no mongosh), índice (`explain`
"executionStats" do filtro: plano, chaves e documentos examinados, tempo indicativo), resultado, interpretação e
conferência — o mesmo número calculado no Parquet com DuckDB (independente do MongoDB) e, quando existe, o número já
medido noutro script.

Regras em todas as consultas (D10/D11, revisões T3.11 e T3.12; `modelacao/esquema_final.md`):
  - janela de anos sempre com $elemMatch (G44; script 26: +354 documentos sem ele);
  - entradas marcadas (soft delete) filtradas POR ENTRADA: EM_VIGOR dentro do $elemMatch e no $filter da projeção;
  - flag ausente = A ($ifNull na projeção; contagens de A = entradas sem o campo);
  - nunca somar unidades diferentes (aqui não se soma nada; a unidade de cada produto vem de `items.quantity_units`);
  - Import ≠ Export (P1 e P3 = Import, declarado pelo importador, CIF; P2 = Export, FOB); 2024 incompleto.

Consultas:
  P1 (pandemia)              C1 painel constante 2016–2023 (distinct por ano + interseção)
                             C2 fluxos de cereais do painel (countDocuments; o subconjunto final é da T3.2/Fase 2)
                             C3 um fluxo só com os anos da janela (find + projeção com $filter)
  P2 (nichos de Portugal)    C4 exportadores de um produto em cada bloco de 6 anos (distinct; índice flow_item)
                             C5 unidade de cada produto e declarantes em cabeças vs toneladas (items + distinct)
                             C6 quem deixa de declarar: a Rússia como exportador (countDocuments; declarante_flow)
  P3 (Rússia, parceiros)     C7 quem declara comércio com a Rússia, por ano, nos dois sentidos e só Import (distinct)
                             C8 flags das toneladas e do valor em 2022 (countDocuments por flag) + exemplos (projeção)
  Regras                     C9 2024 incompleto: declarantes em 2023 vs 2024 (distinct; sem índice — COLLSCAN)

Variáveis de ambiente: MONGO_URI (omissão mongodb://127.0.0.1:27017), MONGO_DB (omissão faostat_trade),
DUCKDB_MEMORY_LIMIT (omissão 4GB; conferências no Parquet).
Uso: .venv/bin/python analises/28_consultas.py [--sufixo _mppc-dev]
Saída: resultados/28_consultas_<MONGO_DB><sufixo>.txt — só se escreve depois das proteções (uma recusa não apaga a
anterior). Código de saída 1 se alguma conferência falhar.
"""
import argparse
import datetime
import json
import os
import platform
import re
import sys
import time

import duckdb
from pymongo import MongoClient

from b2_operacoes import EM_VIGOR

# Revisão do PR #54 (mppc-dev): ←/≠ não existem em cp1252 — com a saída redirecionada no Windows, o print rebentava.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet").replace(os.sep, "/")
INDICES = {"_id_", "chave_unica", "declarante_flow", "flow_item"}  # D10/D11, revisão T3.11
PORTUGAL, FRANCA, RUSSIA = 174, 68, 185
TRIGO, AZEITE, OVINOS = 15, 261, 976
BLOCOS = [(2000, 2005), (2006, 2011), (2012, 2017), (2018, 2023)]  # D1 v6 (P2)
IMPORT = "element_code IN (5607, 5608, 5609, 5610, 5622)"  # elementos de Import no Parquet
EXPORT = "element_code IN (5907, 5908, 5909, 5910, 5922)"
IDENT = re.compile(r"[A-Za-z_$][\w$]*")  # chaves que o mongosh aceita sem aspas

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--sufixo", default="", help="acrescentado ao nome da saída, ex.: _mppc-dev")
args = ap.parse_args()

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB = os.environ.get("MONGO_DB", "faostat_trade")
MEM = os.environ.get("DUCKDB_MEMORY_LIMIT", "4GB")
OUT = os.path.join(BASE, "resultados", f"28_consultas_{MONGO_DB}{args.sufixo}.txt")
out, gravar, conferencias = [], False, []


def p(s=""):
    print(s, flush=True)
    out.append(s)
    if gravar:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(out) + "\n")


def n(x):
    return f"{x:,}".replace(",", ".") if isinstance(x, int) else str(x)


# ---------------- proteções (antes de escrever a saída) ----------------
t0 = time.time()
cli = MongoClient(MONGO_URI, serverSelectionTimeoutMS=10000)
db = cli[MONGO_DB]
tf = db.trade_flows
falta = INDICES - set(tf.index_information())
if falta:
    raise SystemExit(f"RECUSADO: a {MONGO_DB}.trade_flows não tem os índices {sorted(falta)} (T3.11). Criá-los correndo "
                     f"outra vez a carga de 2024 com o 23 (\"já carregado\": cria o índice em falta e não escreve dados).")
cargas = list(db.loads.find({}, sort=[("_id", 1)]))
if not cargas or any("finished_at" not in c for c in cargas) or any(c.get("reporter_code") is not None for c in cargas):
    raise SystemExit(f"RECUSADO: a {MONGO_DB} não tem só cargas terminadas e de todos os declarantes "
                     f"(cargas {[(c['_id'], c.get('reporter_code'), 'finished_at' in c) for c in cargas]}); as "
                     f"conferências são contra o Parquet inteiro (usar a faostat_trade da T3.9).")
if not os.path.exists(PQ):
    raise SystemExit(f"RECUSADO: falta {PQ} (script 01) — as conferências precisam dele.")
gravar = True

hi = cli.admin.command("hostInfo")
p("=" * 110)
p(f"T3.13 — consultas de demonstração · {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')} · "
  f"MongoDB {cli.server_info()['version']} · base {MONGO_DB} (só lida) · cliente {platform.system()} "
  f"{platform.release()}, Python {platform.python_version()} · servidor {n(hi['system']['memSizeMB'])} MB RAM, "
  f"{hi['system']['numCores']} CPUs")
p(f"(saída: {os.path.relpath(OUT, BASE).replace(os.sep, '/')}; tempos do explain indicativos, uma corrida, cache quente "
  f"ou fria conforme a ordem — a comparação com/sem índice é da T5.3)")

con = duckdb.connect()
con.execute(f"SET memory_limit='{MEM}'")
con.execute(f"CREATE VIEW t AS SELECT * FROM read_parquet('{PQ}')")


def pq_um(sql):
    return con.execute(sql).fetchone()[0]


# ---------------- utilitários ----------------
def js(x):
    """O filtro executado escrito como no mongosh (listas longas abreviadas, com o tamanho)."""
    if isinstance(x, dict):
        return "{" + ", ".join(f"{k if IDENT.fullmatch(k) else json.dumps(k)}: {js(v)}"
                               for k, v in x.items()) + "}"
    if isinstance(x, (list, tuple, set)):
        x = list(x)
        if len(x) > 12:
            return "[" + ", ".join(js(v) for v in x[:6]) + f", … ({len(x)} valores)]"
        return "[" + ", ".join(js(v) for v in x) + "]"
    if isinstance(x, bool):
        return "true" if x else "false"
    return json.dumps(x, ensure_ascii=False)


def desc(s):
    nome = s["stage"] + (f"({s['indexName']}{', multikey' if s.get('isMultiKey') else ''})" if "indexName" in s else "")
    filhos = [s["inputStage"]] if "inputStage" in s else s.get("inputStages", [])
    return nome + ("" if not filhos else " <- " + " + ".join(desc(f) for f in filhos))


def explicar(cmd):
    e = db.command("explain", cmd, verbosity="executionStats")
    wp = e["queryPlanner"]["winningPlan"]
    es = e["executionStats"]
    return (f"{desc(wp.get('queryPlan', wp))}; chaves {n(es['totalKeysExamined'])}, documentos examinados "
            f"{n(es['totalDocsExamined'])}, devolvidos {n(es['nReturned'])}, {es['executionTimeMillis']} ms")


def plano_find(filtro, proj=None, sort=None, limit=0):
    cmd = {"find": "trade_flows", "filter": filtro}
    if proj:
        cmd["projection"] = proj
    if sort:
        cmd["sort"] = sort
    if limit:
        cmd["limit"] = limit
    return explicar(cmd)


def plano_count(filtro):
    """explain do que o countDocuments corre de facto: $match + $group (G51) — revisão do PR #54, ★ = (b)."""
    return explicar({"aggregate": "trade_flows", "cursor": {},
                     "pipeline": [{"$match": filtro}, {"$group": {"_id": None, "n": {"$sum": 1}}}]})


def plano_distinct(campo, filtro):
    return explicar({"distinct": "trade_flows", "key": campo, "query": filtro})


def conferir(o_que, valor, esperado, fonte):
    ok = valor == esperado
    conferencias.append((o_que, ok))
    p(f"    {'ok   ' if ok else 'FALHA'} {o_que}: MongoDB {n(valor) if not isinstance(valor, (list, set)) else len(valor)}"
      f" {'=' if ok else '≠'} {n(esperado) if not isinstance(esperado, (list, set)) else len(esperado)} ({fonte})")


def cabecalho(cid, titulo, objetivo):
    p(f"\n== {cid} · {titulo}")
    p(f"  Objetivo: {objetivo}")


def nomes(col, codigos):
    return {d["_id"]: d["name"] for d in db[col].find({"_id": {"$in": list(codigos)}}, {"name": 1})}


def em_vigor(cond=None):
    """Condição de UMA entrada de `years`, sempre com a entrada em vigor (D11, revisão T3.12)."""
    return {"$elemMatch": {**(cond or {}), **EM_VIGOR}}


def janela_proj(a, b, extra=None):
    """$filter da projeção: só as entradas da janela [a, b] em vigor (a mesma regra, aplicada no servidor)."""
    cond = [{"$gte": ["$$e.year", a]}, {"$lte": ["$$e.year", b]},
            {"$eq": [{"$type": "$$e.removed_in_load_id"}, "missing"]}] + (extra or [])
    return {"$filter": {"input": "$years", "as": "e", "cond": {"$and": cond}}}


# ---------------- estado da base ----------------
p("\n== Estado da base (antes das consultas)")
ndocs = tf.count_documents({})
marcadas = tf.count_documents({"years.removed_in_load_id": {"$exists": True}})
p(f"  trade_flows: {n(ndocs)} documentos; índices {sorted(tf.index_information())}; cargas "
  f"{[(c['_id'], c['release'].strftime('%Y-%m-%d'), c['release_type'], c['years_loaded'][0], c['years_loaded'][-1]) for c in cargas]}")
p(f"  documentos com alguma entrada marcada (soft delete): {n(marcadas)} — o filtro por entrada (EM_VIGOR) está em todas "
  f"as consultas; com 0 marcas não muda nenhum número (o efeito foi demonstrado na T3.12, D2)")
conferir("documentos B2", ndocs, 3_319_673, "scripts 12/13/23")
cereais = sorted(db.items.distinct("_id", {"cpc": {"$regex": "^011"}}))
p(f"  cereais (CPC a começar por 011, exemplo da T3.11/T3.12 — o subconjunto alimentar da P1 é da T3.2/Fase 2): "
  f"{len(cereais)} produtos {cereais}")

# =====================================================================================================================
# P1 — pandemia (Import; quantidade e valor; subconjunto alimentar; painel constante 2016–2023 — D1 v8)
# =====================================================================================================================
cabecalho("C1", "P1 — painel constante de declarantes 2016–2023",
          "quem declarou importações em TODOS os anos 2016–2023 (o painel que a P1 compara ano a ano: D1 v8)")
f_ano = {a: {"flow": "Import", "years": em_vigor({"year": a})} for a in range(2016, 2024)}
p(f"  Código:   para cada ano a de 2016 a 2023: db.trade_flows.distinct(\"reporter_code\", {js(f_ano[2019]).replace('2019', 'a')})")
p("            painel = interseção dos 8 conjuntos (no cliente)")
p(f"  Índice (a = 2019): {plano_distinct('reporter_code', f_ano[2019])}")
por_ano = {a: set(tf.distinct("reporter_code", f)) for a, f in f_ano.items()}
painel = sorted(set.intersection(*por_ano.values()))
p(f"  Resultado: declarantes de Import por ano: " + ", ".join(f"{a} {len(s)}" for a, s in por_ano.items()))
p(f"             painel constante 2016–2023: {len(painel)} declarantes")
p(f"  Interpretação: entre {min(len(s) for s in por_ano.values())} e {max(len(s) for s in por_ano.values())} países declaram "
  f"importações em cada ano, mas só {len(painel)} declaram em todos; comparar 2020 com 2016–2019 só nestes evita "
  f"confundir \"menos comércio\" com \"menos países a declarar\". A soma por ano (o impacto) é uma agregação — Fase 2.")
pq_ano = dict(con.execute(f"SELECT year, count(DISTINCT reporter_code) FROM t WHERE {IMPORT} AND year BETWEEN 2016 "
                          f"AND 2023 GROUP BY 1").fetchall())
pq_painel = sorted(r[0] for r in con.execute(f"SELECT reporter_code FROM t WHERE {IMPORT} AND year BETWEEN 2016 AND 2023 "
                                             f"GROUP BY 1 HAVING count(DISTINCT year) = 8").fetchall())
p("  Conferência:")
for a in range(2016, 2024):
    conferir(f"declarantes de Import em {a}", len(por_ano[a]), pq_ano[a], "Parquet")
conferir("declarantes de Import em 2019", len(por_ano[2019]), 160, "script 14: Import value em 2019")
conferir("painel 2016–2023 (os mesmos códigos)", painel, pq_painel, "Parquet")
conferir("painel 2016–2023", len(painel), 130, "scripts 14 e 26")

cabecalho("C2", "P1 — fluxos de cereais importados pelo painel, com algum ano em 2016–2023",
          "os documentos que a P1 leria com o filtro completo (painel + produtos + janela) e o índice que os encontra")
f_p1 = {"flow": "Import", "item_code": {"$in": cereais}, "reporter_code": {"$in": painel},
        "years": em_vigor({"year": {"$gte": 2016, "$lte": 2023}})}
p(f"  Código:   db.trade_flows.countDocuments({js(f_p1)})")
p(f"  Índice (countDocuments = $match + $group): {plano_count(f_p1)}")
n_p1 = tf.count_documents(f_p1)
p(f"  Resultado: {n(n_p1)} fluxos (declarante + parceiro + produto) de {len(painel)} declarantes e {len(cereais)} cereais")
p("  Interpretação: o índice {flow, item_code} (T3.11) encontra os documentos pelos produtos; o painel e a janela filtram "
  "depois (FETCH). Somar estes fluxos por ano (valor e toneladas à parte) é a resposta à P1 — Fase 2, com o subconjunto "
  "alimentar da T3.2.")
p("  Conferência:")
pq_p1 = pq_um(f"SELECT count(*) FROM (SELECT DISTINCT reporter_code, partner_code, item_code FROM t WHERE {IMPORT} AND "
              f"item_code IN ({','.join(map(str, cereais))}) AND reporter_code IN ({','.join(map(str, painel))}) AND year "
              f"BETWEEN 2016 AND 2023)")
conferir("fluxos de cereais do painel", n_p1, pq_p1, "Parquet")
conferir("fluxos de cereais do painel", n_p1, 23_948, "script 26, P1b")

cabecalho("C3", "P1 — um fluxo, só com os anos da janela e em vigor (projeção no servidor)",
          "ver os números que a P1 soma, sem trazer os 39 anos do documento: Portugal importa trigo de França")
k_trigo = {"partner_code": FRANCA, "flow": "Import", "reporter_code": PORTUGAL, "item_code": TRIGO}
proj_p1 = {"_id": 0, "reporter_code": 1, "partner_code": 1, "item_code": 1, "flow": 1, "years": janela_proj(2016, 2023)}
p(f"  Código:   db.trade_flows.findOne({js(k_trigo)},")
p(f"              {js(proj_p1)})")
p(f"  Índice:   {plano_find(k_trigo, proj_p1, limit=1)}")
d = tf.find_one(k_trigo, proj_p1)
n_anos_doc = len(tf.find_one(k_trigo, {"years.year": 1})["years"])
p(f"  Resultado: {len(d['years'])} de {n_anos_doc} anos do documento (Portugal ← França, Wheat, Import):")
for e in sorted(d["years"], key=lambda e: e["year"]):
    p(f"    {e['year']}: {n(e['value_1000usd'])} mil USD; {e['quantity'].get('t', '-')} t"
      f"{'; flag valor ' + e['flag_value'] if 'flag_value' in e else ''}{'; flag t ' + e['flag_t'] if 'flag_t' in e else ''}")
p("  Interpretação: a projeção com $filter corta a lista no servidor (menos bytes na rede) e aplica a regra das entradas "
  "em vigor; valor e toneladas vêm do mesmo documento (B2, D5) e nunca se somam entre si.")
p("  Conferência:")
pq_v = dict(con.execute(f"SELECT year, value FROM t WHERE reporter_code = {PORTUGAL} AND partner_code = {FRANCA} AND "
                        f"item_code = {TRIGO} AND element_code = 5622 AND year BETWEEN 2016 AND 2023").fetchall())
pq_t = dict(con.execute(f"SELECT year, value FROM t WHERE reporter_code = {PORTUGAL} AND partner_code = {FRANCA} AND "
                        f"item_code = {TRIGO} AND element_code = 5610 AND year BETWEEN 2016 AND 2023").fetchall())
mv = {e["year"]: e["value_1000usd"] for e in d["years"]}
mt = {e["year"]: e["quantity"].get("t") for e in d["years"]}
conferir("valores 2016–2023 (mil USD), ano a ano", sum(mv[a] == int(pq_v[a]) for a in pq_v) if set(mv) == set(pq_v) else -1,
         len(pq_v), "Parquet: anos iguais")
conferir("toneladas 2016–2023, ano a ano", sum(mt.get(a) == pq_t[a] for a in pq_t) if set(mt) == set(pq_t) else -1,
         len(pq_t), "Parquet: anos iguais")
conferir("valores de 2019, 2020, 2021", [mv.get(2019), mv.get(2020), mv.get(2021)] == [139_201, 154_615, 160_051] and 1 or 0,
         1, "script 27, R3: 139.201, 154.615, 160.051")

# =====================================================================================================================
# P2 — nichos de Portugal (Export; top 5 em toneladas/cabeças + RCA em valor; 4 blocos de 6 anos — D1 v5–v7)
# =====================================================================================================================
cabecalho("C4", "P2 — exportadores de um produto em cada bloco de 6 anos (azeite)",
          "o universo do top 5 de um produto: quem declara exportar azeite em cada bloco da D1 v6, e se Portugal está lá")
f_c4 = {a: {"flow": "Export", "item_code": AZEITE, "years": em_vigor({"year": {"$gte": a, "$lte": b}})} for a, b in BLOCOS}
p(f"  Código:   para cada bloco [a, b]: db.trade_flows.distinct(\"reporter_code\", "
  f"{js(f_c4[2018]).replace('2018', 'a').replace('2023', 'b')})")
p("            e os fluxos: db.trade_flows.countDocuments(<o mesmo filtro>)")
p(f"  Índice (distinct, 2018–2023): {plano_distinct('reporter_code', f_c4[2018])}")
p("  Resultado:")
res_c4, flx_c4 = {}, {}
for a, b in BLOCOS:
    exps = set(tf.distinct("reporter_code", f_c4[a]))
    res_c4[a], flx_c4[a] = exps, tf.count_documents(f_c4[a])
    p(f"    {a}–{b}: {len(exps)} exportadores declarantes; Portugal {'está' if PORTUGAL in exps else 'NÃO está'}; "
      f"{n(flx_c4[a])} fluxos (exportador + destino)")
p("  Interpretação: com {flow, item_code} a P2 de UM produto lê só os seus documentos (na T3.11 só se mediu a P2 com todos "
  "os Export, ~47% da coleção). O top 5 é a soma das toneladas de cada exportador por todos os destinos, no bloco — um "
  "$group, Fase 2.")
p("  Conferência:")
for a, b in BLOCOS:
    pq_e = pq_um(f"SELECT count(DISTINCT reporter_code) FROM t WHERE {EXPORT} AND item_code = {AZEITE} AND year BETWEEN "
                 f"{a} AND {b}")
    conferir(f"exportadores de azeite {a}–{b}", len(res_c4[a]), pq_e, "Parquet")
    pq_f = pq_um(f"SELECT count(*) FROM (SELECT DISTINCT reporter_code, partner_code FROM t WHERE {EXPORT} AND item_code = "
                 f"{AZEITE} AND year BETWEEN {a} AND {b})")
    conferir(f"fluxos de azeite {a}–{b}", flx_c4[a], pq_f, "Parquet")

cabecalho("C5", "P2 — em que unidade se compara cada produto (nunca somar unidades diferentes)",
          "saber, antes do top 5, se um produto se mede em toneladas ou cabeças: azeite vs ovinos (animais vivos, D1 v7)")
q_items = {"_id": {"$in": [AZEITE, OVINOS]}}
p(f"  Código:   db.items.find({js(q_items)}, {{name: 1, quantity_units: 1}})")
unidades = list(db.items.find(q_items, {"name": 1, "quantity_units": 1}))
JP2 = {"year": {"$gte": 2000, "$lte": 2023}}  # janela da P2 (D1 v6); a mesma do script 09
f_head = {"flow": "Export", "item_code": OVINOS, "years": em_vigor({**JP2, "quantity.head": {"$exists": True}})}
f_t = {"flow": "Export", "item_code": OVINOS, "years": em_vigor({**JP2, "quantity.t": {"$exists": True}})}
f_ambos = {"flow": "Export", "item_code": OVINOS, "years": em_vigor({**JP2, "quantity.head": {"$exists": True},
                                                                     "quantity.t": {"$exists": True}})}
p(f"            db.trade_flows.distinct(\"reporter_code\", {js(f_head)})   (e o mesmo com \"quantity.t\")")
p(f"            db.trade_flows.countDocuments({js(f_ambos)})")
p(f"  Índice:   {plano_distinct('reporter_code', f_head)}")
d_head, d_t = set(tf.distinct("reporter_code", f_head)), set(tf.distinct("reporter_code", f_t))
n_ambos = tf.count_documents(f_ambos)
p("  Resultado: " + "; ".join(f"{it['_id']} {it['name']}: quantity_units = {it['quantity_units']}" for it in unidades))
p(f"             ovinos exportados (2000–2023): {len(d_head)} declarantes com cabeças, {len(d_t)} com toneladas, "
  f"{len(d_head - d_t)} só com cabeças; {n(n_ambos)} fluxos têm, no mesmo ano, cabeças E toneladas")
p("  Interpretação: o top 5 dos animais vivos faz-se em cabeças (mais declarantes — D1 v7); as toneladas do mesmo fluxo são "
  "outra medida do mesmo comércio, por isso somá-las às cabeças (ou toneladas de animais às de azeite) não tem sentido.")
p("  Conferência:")
JP2_SQL = "year BETWEEN 2000 AND 2023"
pq_head = pq_um(f"SELECT count(DISTINCT reporter_code) FROM t WHERE element_code IN (5908, 5909) AND item_code = {OVINOS} "
                f"AND {JP2_SQL}")
pq_tt = pq_um(f"SELECT count(DISTINCT reporter_code) FROM t WHERE element_code = 5910 AND item_code = {OVINOS} AND {JP2_SQL}")
pq_amb = pq_um(f"""SELECT count(*) FROM (SELECT DISTINCT a.reporter_code, a.partner_code FROM t a JOIN t b ON
    a.reporter_code = b.reporter_code AND a.partner_code = b.partner_code AND a.item_code = b.item_code AND
    a.year = b.year WHERE a.item_code = {OVINOS} AND a.element_code IN (5908, 5909) AND b.element_code = 5910 AND
    a.{JP2_SQL})""")
conferir("declarantes em cabeças", len(d_head), pq_head, "Parquet")
SEM_AUTO = "AND reporter_code <> partner_code"  # recorte exato do script 09 (a C5 não o aplica: decisão da F2, #38)
pq_head_s = pq_um(f"SELECT count(DISTINCT reporter_code) FROM t WHERE element_code IN (5908, 5909) AND item_code = {OVINOS} "
                  f"AND {JP2_SQL} {SEM_AUTO}")
pq_tt_s = pq_um(f"SELECT count(DISTINCT reporter_code) FROM t WHERE element_code = 5910 AND item_code = {OVINOS} AND "
                f"{JP2_SQL} {SEM_AUTO}")
conferir("declarantes em cabeças", len(d_head), pq_head_s, "Parquet sem auto-comércio, o recorte do 09")
conferir("declarantes em cabeças", len(d_head), 137, "script 09: Sheep, An, 2000–2023, sem auto-comércio")
conferir("declarantes em toneladas", len(d_t), pq_tt, "Parquet")
conferir("declarantes em toneladas", len(d_t), pq_tt_s, "Parquet sem auto-comércio, o recorte do 09")
conferir("declarantes em toneladas", len(d_t), 115, "script 09: Sheep, t, 2000–2023, sem auto-comércio")
conferir("fluxos com cabeças e toneladas no mesmo ano", n_ambos, pq_amb, "Parquet")

cabecalho("C6", "P2 — quem deixa de declarar: a Rússia como exportador",
          "ver que um exportador some do ranking por não declarar (não por deixar de exportar) — regra da ficha da P2")
f_c6 = {a: {"reporter_code": RUSSIA, "flow": "Export", "years": em_vigor({"year": a})} for a in range(2020, 2025)}
p(f"  Código:   para cada ano a: db.trade_flows.countDocuments({js(f_c6[2022]).replace('2022', 'a')})")
p(f"  Índice (countDocuments, a = 2022): {plano_count(f_c6[2022])}")
res_c6 = {a: tf.count_documents(f) for a, f in f_c6.items()}
p("  Resultado: fluxos de exportação declarados pela Rússia: " + ", ".join(f"{a} {n(v)}" for a, v in res_c6.items()))
p("  Interpretação: a Rússia não declara desde 2022; no bloco 2018–2023 da P2 só entra com 2018–2021. A Fase 2 assinala os "
  "produtos em que um país que deixou de declarar estava no top 5 do bloco anterior (ficha da P2). Os parceiros continuam a "
  "declarar comércio com ela — é a base da P3 (C7).")
p("  Conferência:")
for a in range(2020, 2025):
    pq_r = pq_um(f"SELECT count(*) FROM (SELECT DISTINCT partner_code, item_code FROM t WHERE reporter_code = {RUSSIA} "
                 f"AND {EXPORT} AND year = {a})")
    conferir(f"fluxos de exportação da Rússia em {a}", res_c6[a], pq_r, "Parquet")
conferir("a Rússia declara em 2021 e não em 2022–2024", [res_c6[2021] > 0, res_c6[2022], res_c6[2023], res_c6[2024]] ==
         [True, 0, 0, 0] and 1 or 0, 1, "script 06: declarou 2021 sim, 2022–2024 não")

# =====================================================================================================================
# P3 — exportações russas segundo os parceiros (partner_code 185; Import; 2017–2023; flag — D1, ficha da P3)
# =====================================================================================================================
cabecalho("C7", "P3 — quem declara comércio com a Rússia, por ano (dados espelhados)",
          "quantos países declaram comércio com a Rússia como parceiro (dois sentidos) e quantos declaram importar dela "
          "(o filtro da P3), antes e depois de 2022")
f_c7 = {a: {"partner_code": RUSSIA, "years": em_vigor({"year": a})} for a in range(2017, 2024)}
f_c7i = {a: {"partner_code": RUSSIA, "flow": "Import", "years": em_vigor({"year": a})} for a in range(2017, 2024)}
p(f"  Código:   para cada ano a: db.trade_flows.distinct(\"reporter_code\", {js(f_c7[2022]).replace('2022', 'a')})")
p(f"            e só Import: db.trade_flows.distinct(\"reporter_code\", {js(f_c7i[2022]).replace('2022', 'a')})")
p(f"  Índice (dois sentidos, a = 2022): {plano_distinct('reporter_code', f_c7[2022])}")
p(f"  Índice (Import, a = 2022):        {plano_distinct('reporter_code', f_c7i[2022])}")
r_dois = {a: set(tf.distinct("reporter_code", f)) for a, f in f_c7.items()}
r_imp = {a: set(tf.distinct("reporter_code", f)) for a, f in f_c7i.items()}
p("  Resultado:")
p("    ano  | declarantes com a Rússia como parceiro (2 sentidos) | só Import (P3)")
for a in range(2017, 2024):
    p(f"    {a} | {len(r_dois[a]):>51} | {len(r_imp[a]):>14}")
p("  Interpretação: sem as declarações da Rússia (C6), a P3 vê as exportações russas pelo lado de quem compra (Import, "
  "CIF). O índice único serve pelo prefixo {partner_code, flow} (D10). Comparar Import dos parceiros com Export russo "
  "(T1.7) e somar por destino são da Fase 2.")
p("  Conferência:")
pq_dois = dict(con.execute(f"SELECT year, count(DISTINCT reporter_code) FROM t WHERE partner_code = {RUSSIA} AND year "
                           f"BETWEEN 2017 AND 2023 GROUP BY 1").fetchall())
pq_imp = dict(con.execute(f"SELECT year, count(DISTINCT reporter_code) FROM t WHERE partner_code = {RUSSIA} AND {IMPORT} "
                          f"AND year BETWEEN 2017 AND 2023 GROUP BY 1").fetchall())
for a in range(2017, 2024):
    conferir(f"parceiros da Rússia em {a} (2 sentidos)", len(r_dois[a]), pq_dois[a], "Parquet")
    conferir(f"declarantes de Import da Rússia em {a}", len(r_imp[a]), pq_imp[a], "Parquet")
s06 = {2018: 150, 2019: 150, 2020: 151, 2021: 152, 2022: 149, 2023: 141}
for a, v in s06.items():
    conferir(f"parceiros da Rússia em {a} (2 sentidos)", len(r_dois[a]), v, "script 06")

cabecalho("C8", "P3 — oficial ou estimado? flags das importações da Rússia em 2022",
          "a Veracidade da P3: quantos fluxos têm toneladas e valor oficiais (A) vs estimados/imputados (E/I/X)")
fl_desc = {f["_id"]: f["description"] for f in db.flags.find()}
p_base = {"partner_code": RUSSIA, "flow": "Import"}


def f_flag(medida, campo, codigo):
    cond = {"year": 2022, medida: {"$exists": True}}
    cond[campo] = {"$exists": False} if codigo == "A" else codigo  # flag ausente = A (D11, ponto 7)
    return {**p_base, "years": em_vigor(cond)}


p(f"  Código:   para cada flag: db.trade_flows.countDocuments({js(f_flag('quantity.t', 'flag_t', 'I'))})")
p(f"            e para A (ausente): {js(f_flag('quantity.t', 'flag_t', 'A')['years'])}")
p(f"  Índice (countDocuments, flag_t I): {plano_count(f_flag('quantity.t', 'flag_t', 'I'))}")
p("  Resultado (fluxos com essa medida em 2022, por flag):")
res_c8 = {}
for medida, campo, el in (("quantity.t", "flag_t", 5610), ("value_1000usd", "flag_value", 5622)):
    res_c8[campo] = {c: tf.count_documents(f_flag(medida, campo, c)) for c in ("A", "E", "I", "X")}
    tot = sum(res_c8[campo].values())
    p(f"    {medida:<14} " + "; ".join(f"{c} ({fl_desc[c]}) {n(v)} ({100 * v / tot:.1f}%)" for c, v in res_c8[campo].items())
      + f"; total {n(tot)}")
f_ex = {**p_base, "years": em_vigor({"year": 2022, "flag_t": {"$exists": True}})}
proj_ex = {"_id": 0, "reporter_code": 1, "item_code": 1, "years": {"$map": {
    "input": janela_proj(2022, 2022), "as": "e",
    "in": {"year": "$$e.year", "t": "$$e.quantity.t", "flag_t": {"$ifNull": ["$$e.flag_t", "A"]},
           "value_1000usd": "$$e.value_1000usd", "flag_value": {"$ifNull": ["$$e.flag_value", "A"]}}}}}
ordem = {"reporter_code": 1, "item_code": 1}
p(f"  Exemplos: db.trade_flows.find({js(f_ex)},")
p(f"              {js(proj_ex)}).sort({js(ordem)}).limit(3)")
p(f"  Índice:   {plano_find(f_ex, proj_ex, sort=ordem, limit=3)}")
ex = list(tf.find(f_ex, proj_ex).sort(list(ordem.items())).limit(3))
nm_c, nm_i = nomes("countries", {e["reporter_code"] for e in ex}), nomes("items", {e["item_code"] for e in ex})
for e in ex:
    a = e["years"][0]
    p(f"    {nm_c[e['reporter_code']]} ← Rússia, {nm_i[e['item_code']]}, 2022: {a['t']} t (flag {a['flag_t']}), "
      f"{n(a['value_1000usd'])} mil USD (flag {a['flag_value']})")
p("  Interpretação: o MongoDB só guarda a flag quando não é A (D11); a consulta mostra-a com $ifNull. Nas toneladas há mais "
  "flags não A do que no valor (como no B2 inteiro — CONTEXTO, flags por medida): a P3 deve dizer, por medida, que parte "
  "assenta em números oficiais.")
p("  Conferência:")
for campo, el in (("flag_t", 5610), ("flag_value", 5622)):
    pq_f = dict(con.execute(f"SELECT flag, count(*) FROM t WHERE partner_code = {RUSSIA} AND element_code = {el} AND "
                            f"year = 2022 GROUP BY 1").fetchall())
    for c in ("A", "E", "I", "X"):
        conferir(f"{campo} = {c} em 2022", res_c8[campo][c], pq_f.get(c, 0), f"Parquet, elemento {el}")

# =====================================================================================================================
# Regras — 2024 incompleto
# =====================================================================================================================
cabecalho("C9", "Regra — 2024 incompleto",
          "mostrar porque é que as janelas acabam em 2023: quantos países declaram em 2023 e em 2024")
f_c9 = {a: {"years": em_vigor({"year": a})} for a in (2023, 2024)}
p(f"  Código:   db.trade_flows.distinct(\"reporter_code\", {js(f_c9[2024])})   (e o mesmo com 2023)")
p(f"  Índice:   {plano_distinct('reporter_code', f_c9[2024])}")
r9 = {a: set(tf.distinct("reporter_code", f)) for a, f in f_c9.items()}
so24 = sorted(r9[2024] - r9[2023])
nm9 = nomes("countries", so24)
p(f"  Resultado: declarantes com algum fluxo em 2023: {len(r9[2023])}; em 2024: {len(r9[2024])} — "
  f"{len(r9[2023] - r9[2024])} de 2023 ainda sem 2024 e {len(so24)} de 2024 sem 2023 "
  f"({', '.join(f'{nm9[c]} ({c})' for c in so24)}): {len(r9[2023])} − {len(r9[2023] - r9[2024])} + {len(so24)} = "
  f"{len(r9[2024])}")
p("  Interpretação: sem índice sobre os anos (rejeitado na T3.11: deixava P1 e P2 mais lentas), esta consulta lê a coleção "
  "inteira (COLLSCAN) — aceitável para uma consulta de controlo. Comparar 2024 com 2023 mediria a falta de declarações, "
  "não o comércio; o ano chega completo no release seguinte (D2).")
p("  Conferência:")
pq9 = dict(con.execute("SELECT year, count(DISTINCT reporter_code) FROM t WHERE year IN (2023, 2024) GROUP BY 1").fetchall())
for a in (2023, 2024):
    conferir(f"declarantes em {a}", len(r9[a]), pq9[a], "Parquet")
conferir("declarantes em 2023", len(r9[2023]), 152, "02_por_ano.csv")
conferir("declarantes em 2024", len(r9[2024]), 117, "02_por_ano.csv")
pq_so24 = sorted(r[0] for r in con.execute("SELECT DISTINCT reporter_code FROM t WHERE year = 2024 EXCEPT "
                                           "SELECT DISTINCT reporter_code FROM t WHERE year = 2023").fetchall())
conferir("declarantes de 2024 sem 2023 (os mesmos códigos)", so24, pq_so24, "Parquet")

# ---------------- fim ----------------
falhas = [o for o, ok in conferencias if not ok]
p(f"\n== Conferências: {len(conferencias)} feitas, {len(conferencias) - len(falhas)} iguais, {len(falhas)} FALHA"
  + (f": {falhas}" if falhas else ""))
p(f"Tempo total: {time.time() - t0:.0f} s (inclui as conferências no Parquet)")
raise SystemExit(1 if falhas else 0)
