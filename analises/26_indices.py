"""T3.11 — Índices da `trade_flows`: consultas de P1, P2 e P3, índices candidatos, custo nas escritas e tamanhos
(Issue #23; ficha `modelacao/T3.11_propostas/AlexandreAlface.md`).

A base carregada (MONGO_DB, omissão `faostat_trade`) só é LIDA. Tudo o que cria ou apaga índices corre em bases
temporárias, apagadas no fim:
  A. Inventário (faostat_trade): índices, chaves, multikey, tamanho, compressão de cada índice vs dados e disco.
  B. Consultas com os filtros da T3.1 (fichas de P1, P2, P3 em `modelacao/padroes_de_acesso.md`) na faostat_trade,
     com os índices que tem: `explain("executionStats")` do filtro (plano, chaves e documentos examinados,
     devolvidos) e tempo da agregação inteira ($match + $unwind + $match do ano + $group; mediana de --rep, depois de
     uma corrida de aquecimento). P1a = cereais (CPC 011, 15 produtos) de todos os declarantes; P1b = os mesmos
     cereais só no painel constante 2016–2023 (130 declarantes, calculado do Parquet como no script 14).
     Também: P1 sem `$elemMatch` (quantos documentos a mais apanha) e as consultas por país (Portugal 174
     declarante; Rússia 185 parceiro nos dois sentidos) que o CRUD (T3.12) usa.
  C. Cópia da trade_flows (base `t311_teste_indices`, zstd, sem índices; `$out`): os 3 índices criados DEPOIS dos
     dados (tamanho vs os da faostat_trade, criados antes da carga); índices candidatos da D10 — {flow, item_code}
     (P1) e {years.year} (P1, multikey) — e {years.load_id} (multikey, verificações do script 23): tempo de criar,
     tamanho, plano escolhido e tempo das consultas; verificações (a), (e) e exemplos do 23 (as mesmas pipelines) das
     cargas 1 e 2, com e sem {years.load_id} (mediana de --rep-verif).
  D. Custo nas escritas de {years.load_id} e de {flow, item_code} (base `t311_teste_escritas`): amostra aleatória de 300.000 documentos da
     faostat_trade; inserir (como a carga inicial) e F1 do último ano de cada documento com load_id 3 (como uma
     carga anual que reescreve um ano — a mesma operação do script 23), com 3 índices vs 3 + {years.load_id} vs 3 + {flow, item_code};
     validador da D11; mediana de --rep-escrita, variantes alternadas.

Variáveis de ambiente: MONGO_URI (omissão mongodb://127.0.0.1:27017), MONGO_DB (omissão faostat_trade),
DUCKDB_MEMORY_LIMIT (omissão 4GB; só para o painel da P1b, lido do Parquet).
Uso: .venv/bin/python analises/26_indices.py [--rep 5] [--rep-verif 3] [--rep-escrita 3] [--amostra 300000] [--sufixo _mppc-dev]
     [--so-inventario]   só a parte A (T3.11: depois de o 23 criar o {flow, item_code} na faostat_trade)
Saída: resultados/26_indices_<MONGO_DB>.txt (com --so-inventario: …_inventario.txt)
"""
import argparse
import atexit
import datetime
import json
import os
import platform
import statistics
import time

import duckdb
from pymongo import MongoClient, UpdateOne

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
VAL = os.path.join(BASE, "modelacao", "T3.5_propostas", "AlexandreAlface_validadores.json")
MOTOR = {"wiredTiger": {"configString": "block_compressor=zstd"}}  # como a trade_flows (D11, revisão T3.9)
CHAVE = [("partner_code", 1), ("flow", 1), ("reporter_code", 1), ("item_code", 1)]
IDX_DECLARANTE = [("reporter_code", 1), ("flow", 1)]
CANDIDATOS = {"flow_item": [("flow", 1), ("item_code", 1)],  # D10, candidato 3 (P1)
              "anos": [("years.year", 1)],  # D10, candidato 4 (P1), multikey
              "load_id": [("years.load_id", 1)]}  # ponto da T3.9 para a T3.11 (verificações), multikey
BD_COPIA, BD_ESCRITAS = "t311_teste_indices", "t311_teste_escritas"
MiB = 1024 * 1024

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--rep", type=int, default=5)
ap.add_argument("--rep-verif", type=int, default=3)
ap.add_argument("--rep-escrita", type=int, default=3)
ap.add_argument("--amostra", type=int, default=300_000)
ap.add_argument("--sufixo", default="", help="acrescentado ao nome da saída, ex.: _mppc-dev")
ap.add_argument("--so-inventario", action="store_true",
                help="só a parte A (só leitura); saída resultados/26_indices_<MONGO_DB>_inventario.txt")
args = ap.parse_args()

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB = os.environ.get("MONGO_DB", "faostat_trade")
MEM = os.environ.get("DUCKDB_MEMORY_LIMIT", "4GB")
OUT = os.path.join(BASE, "resultados",
                   f"26_indices_{MONGO_DB}{'_inventario' if args.so_inventario else ''}{args.sufixo}.txt")
out = []


def p(s=""):
    print(s, flush=True)
    out.append(s)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")


def med(xs):
    return statistics.median(xs)


t_inicio = time.time()
cli = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
src = cli[MONGO_DB]
tf = src.trade_flows
# Revisão do PR #51 (mppc-dev): não mexer em bases temporárias que já existam; apagá-las mesmo se o script falhar a meio
# ou for interrompido (atexit corre depois de uma exceção ou de Ctrl+C; não depois de um SIGKILL).
assert not {BD_COPIA, BD_ESCRITAS} & set(cli.list_database_names()), \
    f"{BD_COPIA} ou {BD_ESCRITAS} já existe (corrida anterior interrompida?): ver e apagar à mão; não se mexe nelas"


@atexit.register
def _limpar():
    for bd in (BD_COPIA, BD_ESCRITAS):
        try:
            cli.drop_database(bd)
        except Exception:  # noqa: BLE001 — servidor em baixo: nada a fazer
            pass


hi = cli.admin.command("hostInfo")
cache = cli.admin.command("serverStatus")["wiredTiger"]["cache"]["maximum bytes configured"]
p(f"Corrido em {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%dT%H:%M:%S}+00:00; MongoDB "
  f"{cli.server_info()['version']}; base lida: {MONGO_DB}; cliente {platform.system()} {platform.release()}, "
  f"Python {platform.python_version()}; servidor RAM {hi['system']['memSizeMB']:,} MB, {hi['system']['numCores']} CPUs, "
  f"cache do WiredTiger {cache / MiB:,.0f} MiB")
p(f"Opções: --rep {args.rep} --rep-verif {args.rep_verif} --rep-escrita {args.rep_escrita} --amostra {args.amostra:,}; "
  f"tempos indicativos (cache quente: as consultas têm uma corrida de aquecimento antes; as verificações e as escritas não "
  f"— vêm logo a seguir às consultas, na mesma cópia; ver o intervalo [mín–máx])")


# ---------------- utilitários ----------------
def stats(col):
    try:
        cli.admin.command("fsync")  # G37: sem ele o disco sai baixo
    except Exception:  # noqa: BLE001 — serviço gerido sem permissão: segue sem fsync
        pass
    return next(col.aggregate([{"$collStats": {"storageStats": {}}}]))["storageStats"]


def config_indice(s, nome):
    cs = s.get("indexDetails", {}).get(nome, {}).get("creationString", "")
    d = dict(x.split("=", 1) for x in cs.split(",") if "=" in x and x.split("=", 1)[0] in
             ("block_compressor", "prefix_compression"))
    return f"block_compressor={d.get('block_compressor') or '(nenhum)'}, prefix_compression={d.get('prefix_compression', '?')}"


def desc(s):
    nome = s["stage"] + (f"({s['indexName']}{', multikey' if s.get('isMultiKey') else ''})" if "indexName" in s else "")
    filhos = [s["inputStage"]] if "inputStage" in s else s.get("inputStages", [])
    return nome + ("" if not filhos else " <- " + " + ".join(desc(f) for f in filhos))


def explicar(db, filtro, hint=None):
    cmd = {"find": "trade_flows", "filter": filtro}
    if hint is not None:
        cmd["hint"] = hint
    e = db.command("explain", cmd, verbosity="executionStats")
    qp, es = e["queryPlanner"], e["executionStats"]
    wp = qp["winningPlan"]
    wp = wp.get("queryPlan", wp)
    return {"plano": desc(wp), "chaves": es["totalKeysExamined"], "docs": es["totalDocsExamined"],
            "devolvidos": es["nReturned"], "ms_explain": es["executionTimeMillis"],
            "rejeitados": len(qp.get("rejectedPlans", []))}


def cronometrar(fn, rep):
    fn()  # aquecimento
    ts = []
    for _ in range(rep):
        t = time.time()
        fn()
        ts.append(time.time() - t)
    return med(ts), min(ts), max(ts)


def pipeline(c):
    return [{"$match": c["filtro"]}, {"$unwind": "$years"}, {"$match": c["anos"]}, {"$group": c["grupo"]}]


CAB = (f"  {'consulta':<44} {'plano escolhido':<52} {'chaves':>9} {'docs exam.':>10} {'devolvidos':>10} "
       f"{'agregação ms (méd. [mín–máx])':>30}")


def medir_consulta(db, c, rep, hint=None):
    e = explicar(db, c["filtro"], hint)
    opt = {"allowDiskUse": True} | ({"hint": hint} if hint is not None else {})
    n_grupos = []

    def corre():
        n_grupos[:] = [len(list(db.trade_flows.aggregate(pipeline(c), **opt)))]
    m, lo, hi_ = cronometrar(corre, rep)
    e |= {"ms": m * 1000, "min": lo * 1000, "max": hi_ * 1000, "grupos": n_grupos[0]}
    return e


def linha(nome, e):
    p(f"  {nome:<44} {e['plano'][:52]:<52} {e['chaves']:>9,} {e['docs']:>10,} {e['devolvidos']:>10,} "
      f"{e['ms']:>12,.0f} [{e['min']:,.0f}–{e['max']:,.0f}]")


# ---------------- filtros da T3.1 ----------------
cereais = sorted(d["_id"] for d in src.items.find({"cpc": {"$regex": "^011"}}, {"_id": 1}))
con = duckdb.connect()
con.execute(f"SET memory_limit='{MEM}'")
painel = [r[0] for r in con.execute(f"""SELECT reporter_code FROM read_parquet('{PQ}')
    WHERE element_code = 5622 AND year BETWEEN 2016 AND 2023 GROUP BY 1
    HAVING count(DISTINCT year) = 8 ORDER BY 1""").fetchall()]  # como o script 14 (Import value, 2016–2023)
con.close()


def janela(a, b):
    return {"years": {"$elemMatch": {"year": {"$gte": a, "$lte": b}}}}


G_DECL_ANO = {"_id": {"r": "$reporter_code", "y": "$years.year"}, "v": {"$sum": "$years.value_1000usd"},
              "t": {"$sum": "$years.quantity.t"}}
CONSULTAS = {
    "P1a cereais, todos os declarantes": {
        "filtro": {"flow": "Import", "item_code": {"$in": cereais}} | janela(2016, 2023),
        "anos": {"years.year": {"$gte": 2016, "$lte": 2023}}, "grupo": G_DECL_ANO},
    "P1b cereais, painel 2016–2023": {
        "filtro": {"flow": "Import", "item_code": {"$in": cereais}, "reporter_code": {"$in": painel}} | janela(2016, 2023),
        "anos": {"years.year": {"$gte": 2016, "$lte": 2023}}, "grupo": G_DECL_ANO},
    "P2 todos os Export 2000–2023": {
        "filtro": {"flow": "Export"} | janela(2000, 2023), "anos": {"years.year": {"$gte": 2000, "$lte": 2023}},
        "grupo": {"_id": {"r": "$reporter_code", "i": "$item_code", "b": {"$floor": {"$divide": [
            {"$subtract": ["$years.year", 2000]}, 6]}}}, "v": {"$sum": "$years.value_1000usd"},
            "t": {"$sum": "$years.quantity.t"}, "h": {"$sum": "$years.quantity.head"}}},
    "P3 Rússia parceiro, Import 17–23": {
        "filtro": {"partner_code": 185, "flow": "Import"} | janela(2017, 2023),
        "anos": {"years.year": {"$gte": 2017, "$lte": 2023}}, "grupo": G_DECL_ANO},
    "CRUD Portugal declarante (174)": {
        "filtro": {"reporter_code": 174}, "anos": {}, "grupo": {"_id": "$flow", "v": {"$sum": "$years.value_1000usd"}}},
    "CRUD Rússia parceiro, 2 sentidos": {
        "filtro": {"partner_code": 185}, "anos": {}, "grupo": {"_id": "$flow", "v": {"$sum": "$years.value_1000usd"}}},
}
p(f"\nFiltros: cereais = items com CPC a começar por 011 ({len(cereais)}: {cereais}); painel P1b = declarantes com "
  f"Import value em todos os anos 2016–2023 no tm_long.parquet: {len(painel)}")

# ---------------- A. inventário ----------------
p("\n######## A. Inventário dos índices da trade_flows (" + MONGO_DB + ", depois de fsync; MiB = 2^20 bytes)")
s = stats(tf)
info = tf.index_information()
p(f"  documentos {s['count']:,}; dados (BSON) {s['size'] / MiB:,.1f} MiB; disco (zstd) {s['storageSize'] / MiB:,.1f} MiB; "
  f"índices {s['totalIndexSize'] / MiB:,.1f} MiB = {100 * s['totalIndexSize'] / s['storageSize']:.1f}% do disco dos dados; "
  f"disco + índices {(s['storageSize'] + s['totalIndexSize']) / MiB:,.1f} MiB")
cs_col = s.get("wiredTiger", {}).get("creationString", "")
p(f"  compressor da coleção: {next((x for x in cs_col.split(',') if x.startswith('block_compressor=')), '?')}")
p(f"  {'índice':<16} {'chaves':<62} {'único':<6} {'MiB':>7} {'bytes/doc':>10}  configuração WiredTiger do índice")
for nome, d in info.items():
    tam = s["indexSizes"].get(nome, 0)
    p(f"  {nome:<16} {str(d['key']):<62} {str(d.get('unique', False)):<6} {tam / MiB:>7.1f} {tam / s['count']:>10.1f}  "
      f"{config_indice(s, nome)}")
p(f"  cache do WiredTiger: {cache / MiB:,.0f} MiB; índices = {100 * s['totalIndexSize'] / cache:.1f}% da cache; "
  f"dados (BSON, como ficam na cache) = {100 * s['size'] / cache:.1f}%")

if args.so_inventario:
    p(f"\n--so-inventario: só a parte A. Tempo total: {time.time() - t_inicio:.0f} s")
    raise SystemExit(0)

# ---------------- B. consultas na faostat_trade ----------------
p(f"\n######## B. Consultas com os filtros da T3.1 na {MONGO_DB} (índices atuais: {', '.join(info)})")
p("explain do filtro ($match); agregação = $match + $unwind + $match do ano + $group (mediana de "
  f"{args.rep}, cache quente)")
p(CAB)
base_b = {}
for nome, c in CONSULTAS.items():
    base_b[nome] = medir_consulta(src, c, args.rep)
    linha(nome, base_b[nome])
p("  As mesmas consultas com o COLLSCAN forçado (hint {$natural: 1}), para comparar com o plano escolhido:")
for nome in ("P1a cereais, todos os declarantes", "P1b cereais, painel 2016–2023", "P2 todos os Export 2000–2023"):
    linha(nome + " [COLLSCAN]", medir_consulta(src, CONSULTAS[nome], args.rep, hint={"$natural": 1}))

c = CONSULTAS["P1a cereais, todos os declarantes"]
sem_elem = {"flow": "Import", "item_code": {"$in": cereais}, "years.year": {"$gte": 2016, "$lte": 2023}}
n_com, n_sem = tf.count_documents(c["filtro"]), tf.count_documents(sem_elem)
p(f"\n  P1a com $elemMatch (o mesmo ano entre 2016 e 2023): {n_com:,} documentos; sem $elemMatch "
  f"({{'years.year': {{$gte: 2016, $lte: 2023}}}}: cada condição pode ser cumprida por um ano diferente): {n_sem:,} "
  f"(+{n_sem - n_com:,})")
n_imp = tf.count_documents({"flow": "Import"})
n_cer = tf.count_documents({"flow": "Import", "item_code": {"$in": cereais}})
p(f"  seletividade: Import {n_imp:,} ({100 * n_imp / s['count']:.1f}%); Import + cereais {n_cer:,} "
  f"({100 * n_cer / s['count']:.2f}%); + janela 2016–2023 {n_com:,} ({100 * n_com / s['count']:.2f}%)")

# ---------------- C. cópia sem índices ----------------
p(f"\n######## C. Cópia da trade_flows em {BD_COPIA} (zstd), índices criados DEPOIS dos dados")
cli.drop_database(BD_COPIA)
dc = cli[BD_COPIA]
dc.create_collection("trade_flows", storageEngine=MOTOR)
t = time.time()
tf.aggregate([{"$out": {"db": BD_COPIA, "coll": "trade_flows"}}])
cp = dc.trade_flows
n_cp = cp.count_documents({})
sc = stats(cp)
cs_cp = sc.get("wiredTiger", {}).get("creationString", "")
p(f"  $out: {n_cp:,} documentos (origem {s['count']:,}) em {time.time() - t:.1f} s; disco {sc['storageSize'] / MiB:,.1f} MiB; "
  f"{next((x for x in cs_cp.split(',') if x.startswith('block_compressor=')), '?')}")
for nome, chave, uni in (("chave_unica", CHAVE, True), ("declarante_flow", IDX_DECLARANTE, False)):
    t = time.time()
    cp.create_index(chave, unique=uni, name=nome)
    p(f"  {nome} criado em {time.time() - t:.1f} s")
sc = stats(cp)
p(f"  {'índice':<16} {'faostat_trade (criado antes da carga) MiB':>42} {'cópia (criado depois) MiB':>27} {'diferença':>10}")
comuns = [n for n in info if n in sc["indexSizes"]]  # revisão do PR #51: só os que existem nas duas
for nome in comuns:
    a, b = s["indexSizes"][nome], sc["indexSizes"][nome]
    p(f"  {nome:<16} {a / MiB:>42.1f} {b / MiB:>27.1f} {100 * (a - b) / b:>+9.1f}%")
ta, tb = sum(s["indexSizes"][n] for n in comuns), sum(sc["indexSizes"][n] for n in comuns)
p(f"  total ({len(comuns)} comuns) {ta / MiB:>37.1f} {tb / MiB:>27.1f} {100 * (ta - tb) / tb:>+9.1f}%")
outros = [n for n in info if n not in sc["indexSizes"]]
if outros:
    p(f"  (na {MONGO_DB} há também {outros}: não se criam na cópia, que tem só os índices de antes da T3.11 — "
      f"os candidatos medem-se abaixo, um de cada vez)")


def com_indice(nome):
    t = time.time()
    cp.create_index(CANDIDATOS[nome], name=nome)
    dur = time.time() - t
    tam = stats(cp)["indexSizes"][nome]
    p(f"\n  -- candidato {nome} {CANDIDATOS[nome]}: criado em {dur:.1f} s; {tam / MiB:.1f} MiB "
      f"({tam / n_cp:.1f} bytes/doc); multikey: "
      f"{explicar(dc, {CANDIDATOS[nome][0][0]: {'$exists': True}}, hint=nome)['plano'].count('multikey') > 0}")


p("\n  Consultas da P1 e da P2 na cópia (mesmos documentos, disco novo): referência só com os 3 índices")
p(CAB)
cons_c = ["P1a cereais, todos os declarantes", "P1b cereais, painel 2016–2023", "P2 todos os Export 2000–2023"]
for nome in cons_c:
    linha(nome, medir_consulta(dc, CONSULTAS[nome], args.rep))
for cand in ("flow_item", "anos"):
    com_indice(cand)
    p(CAB)
    for nome in cons_c:
        linha(nome, medir_consulta(dc, CONSULTAS[nome], args.rep))
    cp.drop_index(cand)


# verificações do script 23 (as mesmas pipelines; só a parte do MongoDB)
def tem(campo):
    return {"$cond": [{"$ne": [{"$type": f"$years.{campo}"}, "missing"]}, 1, 0]}


def verif_a(L):
    pipe = [{"$match": {"years.load_id": L}}, {"$unwind": "$years"}, {"$match": {"years.load_id": L}},
            {"$group": {"_id": None, "anos": {"$sum": 1}, "value": {"$sum": tem("value_1000usd")},
                        "t": {"$sum": tem("quantity.t")}, "head": {"$sum": tem("quantity.head")},
                        "number": {"$sum": tem("quantity.number")},
                        "vazia": {"$sum": {"$cond": [{"$eq": ["$years.quantity", {}]}, 1, 0]}},
                        "fv": {"$sum": tem("flag_value")}, "ft": {"$sum": tem("flag_t")},
                        "fh": {"$sum": tem("flag_head")}, "fn": {"$sum": tem("flag_number")},
                        "soma": {"$sum": "$years.value_1000usd"}}}]
    r = next(cp.aggregate(pipe, allowDiskUse=True))
    return cp.count_documents({"years.load_id": L}), r["anos"], r["soma"]


def verif_e(L):
    return sum(r["n"] for r in cp.aggregate([
        {"$match": {"years.load_id": L}}, {"$unwind": "$years"}, {"$match": {"years.load_id": L}},
        {"$group": {"_id": "$years.year", "n": {"$sum": {"$add": [
            tem("value_1000usd"), tem("quantity.t"), tem("quantity.head"), tem("quantity.number")]}}}}],
        allowDiskUse=True))


def verif_ex(L):
    base = [{"$match": {"years.load_id": L}},
            {"$addFields": {"_desta": {"$filter": {"input": "$years", "cond": {"$eq": ["$$this.load_id", L]}}},
                            "_outras": {"$size": {"$filter": {"input": "$years",
                                                              "cond": {"$ne": ["$$this.load_id", L]}}}}}},
            {"$addFields": {"_v": {"$max": "$_desta.value_1000usd"}}}]
    return [next(cp.aggregate(base + [{"$match": cond}, {"$sort": {"_v": -1}}, {"$limit": 1}], allowDiskUse=True),
                 {}).get("_id") for cond in ({"_outras": {"$gt": 0}}, {"_outras": 0})]


VERIF = {"(a) contagens": verif_a, "(e) medidas por ano": verif_e, "exemplos": verif_ex}


def medir_verif(rot):
    res = {}
    for L in (1, 2):
        e = explicar(dc, {"years.load_id": L})
        p(f"  {rot}, load_id {L}: plano do $match {e['plano']}; chaves {e['chaves']:,}; docs exam. {e['docs']:,}; "
          f"devolvidos {e['devolvidos']:,}")
        for nome, fn in VERIF.items():
            val = []
            ts = []
            for _ in range(args.rep_verif):
                t = time.time()
                val = fn(L)
                ts.append(time.time() - t)
            res[(L, nome)] = (med(ts), min(ts), max(ts), val)
    return res


p(f"\n  Verificações do script 23 (mesmas pipelines; mediana de {args.rep_verif}) sem e com {{years.load_id}}")
sem = medir_verif("sem índice")
com_indice("load_id")
com = medir_verif("com índice")
p(f"  {'verificação':<24} {'load':>4} {'sem índice s':>22} {'com índice s':>22} {'diferença':>10}  resultado igual")
for (L, nome), (m0, a0, b0, v0) in sem.items():
    m1, a1, b1, v1 = com[(L, nome)]
    p(f"  {nome:<24} {L:>4} {m0:>8.1f} [{a0:.1f}–{b0:.1f}] {m1:>9.1f} [{a1:.1f}–{b1:.1f}] {100 * (m1 - m0) / m0:>+9.1f}%  "
      f"{v0 == v1}")
for L in (1, 2):
    t0 = sum(sem[(L, n)][0] for n in VERIF)
    t1 = sum(com[(L, n)][0] for n in VERIF)
    p(f"  soma carga {L}: sem {t0:.1f} s, com {t1:.1f} s ({100 * (t1 - t0) / t0:+.1f}%)")
cli.drop_database(BD_COPIA)
p(f"  base {BD_COPIA} apagada")

# ---------------- D. custo nas escritas ----------------
p(f"\n######## D. Custo de {{years.load_id}} e de {{flow, item_code}} nas escritas ({BD_ESCRITAS}; amostra aleatória de {args.amostra:,} "
  f"documentos da {MONGO_DB}; validador da D11; mediana de {args.rep_escrita})")
with open(VAL, encoding="utf-8") as fh:
    v = json.load(fh)
VALIDADOR = {"$and": [{"$jsonSchema": v["b2"]["$jsonSchema"]}, v["b2_expr"]]}
amostra = list(tf.aggregate([{"$sample": {"size": args.amostra}}, {"$project": {"_id": 0}}], allowDiskUse=True))
n_anos = sum(len(d["years"]) for d in amostra)
p(f"  amostra: {len(amostra):,} documentos, {n_anos:,} anos")
CAMPOS_CHAVE = ("reporter_code", "partner_code", "item_code", "flow")


def op_f1(doc, ano):  # = op_f1 do script 23
    novos = [ano["year"]]
    return UpdateOne({k: doc[k] for k in CAMPOS_CHAVE}, [{"$set": {"years": {"$concatArrays": [
        {"$filter": {"input": {"$ifNull": ["$years", []]}, "as": "a",
                     "cond": {"$not": [{"$in": ["$$a.year", novos]}]}}},
        {"$literal": [ano]}]}}}], upsert=True)


ops = [op_f1(d, dict(max(d["years"], key=lambda a: a["year"]), load_id=3)) for d in amostra]
ed = cli[BD_ESCRITAS]
VARIANTES = {"3 índices": None, "3 + load_id": "load_id", "3 + flow_item": "flow_item"}
resultados = {v: {"insert": [], "F1": []} for v in VARIANTES}
tamanhos = {}
for r in range(args.rep_escrita):
    ordem = list(VARIANTES)[r % len(VARIANTES):] + list(VARIANTES)[:r % len(VARIANTES)]  # ordem rodada
    for var in ordem:
        cli.drop_database(BD_ESCRITAS)
        ed.create_collection("trade_flows", validator=VALIDADOR, validationLevel="strict", validationAction="error",
                             storageEngine=MOTOR)
        col = ed.trade_flows
        col.create_index(CHAVE, unique=True, name="chave_unica")
        col.create_index(IDX_DECLARANTE, name="declarante_flow")
        if VARIANTES[var]:
            col.create_index(CANDIDATOS[VARIANTES[var]], name=VARIANTES[var])
        docs = [dict(d) for d in amostra]  # insert_many acrescenta _id aos dicionários
        t = time.time()
        for k in range(0, len(docs), 5000):
            col.insert_many(docs[k:k + 5000], ordered=False)
        resultados[var]["insert"].append(time.time() - t)
        t = time.time()
        mod = 0
        for k in range(0, len(ops), 5000):
            mod += col.bulk_write(ops[k:k + 5000], ordered=False).modified_count
        resultados[var]["F1"].append(time.time() - t)
        if mod != len(ops):
            p(f"  AVISO: F1 modificou {mod:,} de {len(ops):,}")
        tamanhos[var] = stats(col)["indexSizes"]
p(f"  {'variante':<16} {'insert s (med. [todas])':>36} {'vs 3 índices':>13} {'F1 s (med. [todas])':>36} {'vs 3 índices':>13}")
a0, f0 = med(resultados["3 índices"]["insert"]), med(resultados["3 índices"]["F1"])
for var, rr in resultados.items():
    a, f_ = rr["insert"], rr["F1"]
    p(f"  {var:<16} {med(a):>8.2f} {str([round(x, 2) for x in a]):>27} {100 * (med(a) - a0) / a0:>+12.1f}% "
      f"{med(f_):>8.2f} {str([round(x, 2) for x in f_]):>27} {100 * (med(f_) - f0) / f0:>+12.1f}%")
for var, tam in tamanhos.items():
    p(f"  índices depois de insert + F1 ({var}, {len(amostra):,} docs): " +
      ", ".join(f"{k} {x / MiB:.1f} MiB" for k, x in tam.items()))
cli.drop_database(BD_ESCRITAS)
p(f"  base {BD_ESCRITAS} apagada")

p(f"\nTempo total: {time.time() - t_inicio:.0f} s")
