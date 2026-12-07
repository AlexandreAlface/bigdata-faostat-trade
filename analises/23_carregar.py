"""T3.8 — Carregador: ficheiros intermédios do script 22 -> MongoDB (B2 `trade_flows` + `countries`, `items`,
`flags`, `loads`). O mesmo script serve o protótipo (T3.8, Portugal) e a carga completa (T3.9). Decisões: D2, D11,
D12 e as respostas da T3.8 (`modelacao/T3.8_propostas/AlexandreAlface.md`, "R<n>" abaixo).

O que faz, por ordem:
  1. Lê `manifesto.json` da pasta (sem manifesto = preparação que não terminou -> recusa; R3); o subconjunto (anos,
     declarante) vem SÓ do manifesto. Confere o sha256 de cada ficheiro contra o manifesto (R3). Procura o release
     (data, tipo) pelos sha256 dos zips em `docs/fontes/releases.json`; release desconhecido -> recusa (R12).
  2. Proteções (R3, R4, R15): um subconjunto, `--recomecar` e `--falhar-depois-de` nunca na base `faostat_trade`.
  3. Cria as 5 coleções com o validador da D11 (strict/error) — `trade_flows` com zstd (T3.9) — se não existirem; se existirem com outro validador ->
     recusa (mudar um validador é um `collMod` de propósito). Índices antes da carga: chave única e
     {reporter_code, flow} (o único é preciso para a F1 e para retomar — R6; o momento do 2.º mede-se no script 24) e,
     desde a T3.11, {flow, item_code} (P1; script 26). Numa base já carregada, o índice que falte cria-se aqui
     mesmo quando a carga dá "já carregado" (T3.11, proposta B).
  4. `loads` (R12–R14): uma base, um subconjunto; "já carregado" (carga com `finished_at` e o mesmo release, anos e
     subconjunto) -> não escreve, só verifica; uma carga não terminada com a mesma chave -> retoma com o mesmo
     `load_id`; de outra chave ou mais de uma -> recusa; senão carga nova, `_id` = maior + 1, com `docs_before`.
  5. `countries`, `items`, `flags`: ReplaceOne com upsert por `_id`, em todas as cargas (R9).
  6. B2: lê o Parquet em blocos de `--lote` documentos (omissão 5.000; R10), tira os nulos e põe `load_id` em cada ano (R7).
     Coleção vazia no início -> `insert_many`; com documentos -> F1 ($filter + $concatArrays, upsert) (R8).
     Qualquer recusado é falha: acaba o bloco, regista o 1.º erro de cada código e pára sem `finished_at` (R24).
  6c. Soft delete (T3.12; D2; D12, ponto 8), só num release `full`: depois de escritos todos os blocos e antes das
     verificações, marca com `removed_in_load_id` as entradas dos anos desta carga que ela não escreveu (no seu
     subconjunto). Idempotente: numa retoma corre outra vez com o mesmo resultado. Código em `b2_operacoes.py`.
  7. Verificações (R17, R23): (a) desta carga contra o seu manifesto (entradas com este `load_id`); (b) referências
     (0 códigos órfãos; 221/572/4); (c) invariantes da base (anos repetidos, `null`, `load_id` desconhecido, índices,
     `docs_created` coerente; desde a T3.12: `removed_in_load_id` desconhecido e marca que não é de uma carga
     posterior à que escreveu a entrada); (d) contadores do pymongo = números da base (carga sem retoma).
  8. Se tudo bate: `finished_at`, `rows_read`, `docs_created`, `docs_updated` e (release `full`) `entries_removed` na
     `loads` (`finished_at` = terminou e conferiu; R25). Tamanhos ($collStats), tempos por fase e pico de memória no
     resultado (R21). Exemplos para a demonstração (R18).

T3.9 (`modelacao/T3.9_propostas/AlexandreAlface.md`, respostas "T3.9-R<n>"): cabeçalho com a máquina (SO, RAM, CPUs,
cache do WiredTiger, `--lote`; R16); tempo de cada verificação (R13); verificação (e) medidas por ano no MongoDB =
linhas por ano do `tm_long.parquet` (cada linha do Parquet é uma medida; R20, R21); tamanhos lidos depois de `fsync`
(sem ele o disco sai baixo — G36, G37), com o total da base (`dbStats`) e a memória do `mongod` no fim (R2, R3);
ligação perdida durante a escrita -> FALHA registada, sem `finished_at`, e a carga retoma-se na corrida seguinte (R11).

Opções:
  pasta                       pasta do script 22, ex.: dados/processados/preparado/1986-2023_r174
  --recomecar                 apaga a base antes de carregar (e recomeça o registo em resultados/)
  --falhar-depois-de N        simula uma falha: mata o processo (os._exit) depois do bloco N, sem `finished_at`
  --conferir-estado PASTA     no fim, compara a base INTEIRA com o manifesto de outra pasta (só leitura)
  --lote N                    documentos por bloco (omissão 5.000); não muda o resultado, só a memória e o tempo
                              (ideia de mppc-dev para a máquina de 8 GB; comparação da T3.8, divergência 6)
Variáveis de ambiente: MONGO_URI (omissão mongodb://127.0.0.1:27017), MONGO_DB (omissão faostat_trade).
  O carregador não usa o DuckDB (lê o Parquet com o pyarrow, em blocos): DUCKDB_MEMORY_LIMIT não se aplica aqui.
Saída: resultados/23_carregar_<MONGO_DB>.txt (cada corrida acrescenta; `--recomecar` recomeça o ficheiro).
Código de saída: 0 ok; 1 verificação ou escrita falhou; 2 recusado antes de escrever; 3 falha simulada.

Uso (protótipo): MONGO_DB=faostat_trade_proto .venv/bin/python analises/23_carregar.py \
                   dados/processados/preparado/1986-2023_r174 --recomecar
"""
import argparse
import datetime
import hashlib
import json
import os
import platform
import sys
import time

import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq
from pymongo import MongoClient, ReplaceOne
from pymongo.errors import BulkWriteError, ConnectionFailure, DuplicateKeyError, OperationFailure

from b2_operacoes import CAMPOS_CHAVE, EM_VIGOR, documento, marcar_removidos, op_f1  # T3.12 (★1 A): o mesmo código no 27

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAL = os.path.join(BASE, "modelacao", "T3.5_propostas", "AlexandreAlface_validadores.json")
RELEASES = os.path.join(BASE, "docs", "fontes", "releases.json")
BASE_COMPLETA = "faostat_trade"  # D12, ponto 1
LOTE_OMISSAO = 5_000  # documentos por bloco lido e por envio ao MongoDB (scripts 18 e 20); --lote muda
CHAVE = [("partner_code", 1), ("flow", 1), ("reporter_code", 1), ("item_code", 1)]  # índice único (D11)
IDX_DECLARANTE = [("reporter_code", 1), ("flow", 1)]
IDX_PRODUTO = [("flow", 1), ("item_code", 1)]  # T3.11 (D10, candidato 3): P1 de 3,32 M para 42.587 docs (script 26)
# T3.9 (revisão da D11): trade_flows com o compressor zstd (script 25: disco −44,5% face ao snappy, mesmo tempo de
# inserir); as outras coleções ficam com o de omissão. Escolhe-se ao criar a coleção (G36).
MOTOR = {"trade_flows": {"wiredTiger": {"configString": "block_compressor=zstd"}}}
MiB = 1024 * 1024

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("pasta")
ap.add_argument("--recomecar", action="store_true")
ap.add_argument("--falhar-depois-de", type=int, default=None, metavar="N")
ap.add_argument("--conferir-estado", default=None, metavar="PASTA")
ap.add_argument("--lote", type=int, default=LOTE_OMISSAO, metavar="N")
args = ap.parse_args()
if args.lote < 1:
    ap.error("--lote tem de ser >= 1")
LOTE = args.lote

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB = os.environ.get("MONGO_DB", BASE_COMPLETA)
OUT = os.path.join(BASE, "resultados", f"23_carregar_{MONGO_DB}.txt")
PASTA = os.path.abspath(args.pasta)

out = []


def p(s=""):
    out.append(s)
    print(s, flush=True)


def gravar():
    modo = "w" if args.recomecar or not os.path.exists(OUT) else "a"
    with open(OUT, modo, encoding="utf-8") as f:
        f.write("\n".join(out) + "\n\n")
    out.clear()


def sair(codigo, motivo=None):
    if motivo:
        p(motivo)
    p(f"Saída: código {codigo}")
    gravar()
    sys.exit(codigo)


def rel(x):
    return os.path.relpath(x, BASE).replace("\\", "/")


def sha256(ficheiro):
    h = hashlib.sha256()
    with open(ficheiro, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def pico_mib():  # como no script 21
    try:
        import resource
        r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return r / 1024 if sys.platform != "darwin" else r / MiB
    except ImportError:
        try:
            import psutil
            return psutil.Process().memory_info().peak_wset / MiB
        except Exception:
            return None


def ler_manifesto(pasta):
    f = os.path.join(pasta, "manifesto.json")
    if not os.path.exists(f):
        return None
    with open(f, encoding="utf-8") as fh:
        return json.load(fh)


fases = {}


def fase(nome, t0):
    fases[nome] = fases.get(nome, 0.0) + time.time() - t0


t_inicio = time.time()
agora = datetime.datetime.now(datetime.timezone.utc)
p("=" * 100)
p(f"Corrida {agora.isoformat(timespec='seconds')} · pasta {rel(PASTA)} · base {MONGO_DB} · "
  f"opções: {' '.join(sys.argv[2:]) or '-'}")

# ---------------- 1. Manifesto, ficheiros e release ----------------
t = time.time()
man = ler_manifesto(PASTA)
if man is None:
    sair(2, "RECUSADO: a pasta não tem manifesto.json (preparação que não terminou ou pasta errada).")
anos = man["years"]
declarante = man["reporter_code"]
p(f"Manifesto: anos {anos[0]}–{anos[-1]} ({len(anos)}), declarante {declarante or 'todos'}, "
  f"preparado em {man['prepared_at']}")
for k, info in man["files"].items():
    f = os.path.join(PASTA, info["file"])
    if not os.path.exists(f) or sha256(f) != info["sha256"]:
        sair(2, f"RECUSADO: {info['file']} falta ou tem sha256 diferente do manifesto (mudou depois da preparação).")
with open(RELEASES, encoding="utf-8") as fh:
    releases = json.load(fh)["releases"]
zips = {z["sha256"] for z in man["source_files"]}
rel_info = next((r for r in releases if {z["sha256"] for z in r["zips"]} == zips), None)
if rel_info is None:
    sair(2, "RECUSADO: os zips do manifesto não estão em docs/fontes/releases.json (registar o release primeiro).")
RELEASE = datetime.datetime.fromisoformat(rel_info["release"]).replace(tzinfo=datetime.timezone.utc)
p(f"Ficheiros conferidos (sha256 = manifesto). Release {rel_info['release']} ({rel_info['release_type']}).")
fase("1. manifesto e sha256", t)

# ---------------- 2. Proteções ----------------
if MONGO_DB == BASE_COMPLETA and (declarante is not None or args.recomecar or args.falhar_depois_de):
    sair(2, f"RECUSADO: na base {BASE_COMPLETA} não se carrega um subconjunto nem se usa --recomecar / "
            f"--falhar-depois-de (usar MONGO_DB=<outra base>).")

cli = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
_hi = cli.admin.command("hostInfo")
_sis, _so = _hi.get("system", {}), _hi.get("os", {})
_cache = cli.admin.command("serverStatus").get("wiredTiger", {}).get("cache", {}).get("maximum bytes configured")
p(f"MongoDB {cli.server_info()['version']}; pymongo; pico de memória medido com "
  f"{'resource' if sys.platform != 'win32' else 'psutil'}")
p(f"Máquina (T3.9-R16): cliente {platform.system()} {platform.release()}, Python {platform.python_version()}; "
  f"servidor {_so.get('name', '?')} {_so.get('version', '')}, RAM {_sis.get('memSizeMB', 0):,} MB"
  + (f" (limite {_sis['memLimitMB']:,} MB)" if _sis.get("memLimitMB") not in (None, _sis.get("memSizeMB")) else "")
  + f", {_sis.get('numCores', '?')} CPUs; cache do WiredTiger "
  + (f"{_cache / MiB:,.0f} MiB" if _cache else "n/d") + f"; --lote {LOTE:,}")
if args.recomecar:
    cli.drop_database(MONGO_DB)
    p(f"--recomecar: base {MONGO_DB} apagada.")
db = cli[MONGO_DB]

# ---------------- 3. Coleções, validadores, índices ----------------
t = time.time()
with open(VAL, encoding="utf-8") as fh:
    v = json.load(fh)
VALIDADORES = {"trade_flows": {"$and": [{"$jsonSchema": v["b2"]["$jsonSchema"]}, v["b2_expr"]]},
               "countries": v["countries"], "items": v["items"], "loads": v["loads"], "flags": v["flags"]}
existentes = {c["name"]: c.get("options", {}) for c in db.list_collections()}
for nome, val in VALIDADORES.items():
    if nome not in existentes:
        extra = {"storageEngine": MOTOR[nome]} if nome in MOTOR else {}
        db.create_collection(nome, validator=val, validationLevel="strict", validationAction="error", **extra)
    else:
        o = existentes[nome]
        if (o.get("validator") != val or o.get("validationLevel", "strict") != "strict"
                or o.get("validationAction", "error") != "error"):
            sair(2, f"RECUSADO: a coleção {nome} existe com outro validador (mudar com collMod, de propósito).")
        if o.get("storageEngine") != MOTOR.get(nome):
            sair(2, f"RECUSADO: a coleção {nome} existe com outro compressor ({o.get('storageEngine')}); o compressor "
                    f"só se escolhe ao criar a coleção — recarregar numa base nova (D11, revisão T3.9).")
tf = db.trade_flows
tf.create_index(CHAVE, unique=True, name="chave_unica")
tf.create_index(IDX_DECLARANTE, name="declarante_flow")
tf.create_index(IDX_PRODUTO, name="flow_item")
fase("3. coleções e índices", t)

# ---------------- 4. loads ----------------
loads = db.loads
todas = list(loads.find({}, sort=[("_id", 1)]))
outros = {c.get("reporter_code") for c in todas} - {declarante}
if outros:
    sair(2, f"RECUSADO: a base já tem cargas de outro subconjunto ({outros}); uma base, um subconjunto "
            f"(usar --recomecar ou outra MONGO_DB).")


def mesma_chave(c):
    return (c["release"].replace(tzinfo=datetime.timezone.utc) == RELEASE and c["years_loaded"] == anos
            and c.get("reporter_code") == declarante)


# ---------------- funções de verificação ----------------
def contar(filtro_load=None, so_em_vigor=False):
    """Contagens do B2 comparáveis com o manifesto; filtro_load = só as entradas desse load_id; so_em_vigor = sem as
    entradas marcadas pelo soft delete, filtradas POR ENTRADA (D11 revista na T3.12; --conferir-estado)."""
    m_doc = {"years.load_id": filtro_load} if filtro_load else {}
    if so_em_vigor:
        m_doc = {"years": {"$elemMatch": EM_VIGOR}}
    pipe = ([{"$match": m_doc}] if m_doc else []) + [{"$unwind": "$years"}]
    if filtro_load:
        pipe.append({"$match": {"years.load_id": filtro_load}})
    if so_em_vigor:
        pipe.append({"$match": {f"years.{k}": v for k, v in EM_VIGOR.items()}})

    def tem(campo):
        return {"$sum": {"$cond": [{"$ne": [{"$type": f"$years.{campo}"}, "missing"]}, 1, 0]}}

    pipe.append({"$group": {
        "_id": None, "anos": {"$sum": 1}, "value": tem("value_1000usd"), "t": tem("quantity.t"),
        "head": tem("quantity.head"), "number": tem("quantity.number"),
        "vazia": {"$sum": {"$cond": [{"$eq": ["$years.quantity", {}]}, 1, 0]}},
        "fv": tem("flag_value"), "ft": tem("flag_t"), "fh": tem("flag_head"), "fn": tem("flag_number"),
        "soma": {"$sum": "$years.value_1000usd"}}})
    r = next(tf.aggregate(pipe, allowDiskUse=True), None) or {}
    return {
        "documentos": tf.count_documents(m_doc),
        "anos (documento + ano)": r.get("anos", 0), "value_1000usd": r.get("value", 0),
        "quantity.t": r.get("t", 0), "quantity.head": r.get("head", 0), "quantity.number": r.get("number", 0),
        "anos sem quantidade (quantity = {})": r.get("vazia", 0), "flag não A no valor": r.get("fv", 0),
        "flag não A em t": r.get("ft", 0), "flag não A nas cabeças": r.get("fh", 0),
        "flag não A em No": r.get("fn", 0), "soma de value_1000usd": r.get("soma", 0)}


def repetidos():
    r = list(tf.aggregate([
        {"$project": {"d": {"$subtract": [{"$size": "$years"}, {"$size": {"$setUnion": ["$years.year"]}}]}}},
        {"$match": {"d": {"$gt": 0}}}, {"$count": "n"}], allowDiskUse=True))
    return r[0]["n"] if r else 0


tempos_verif = {}


def cronometrar(nome, t0):
    tempos_verif[nome] = tempos_verif.get(nome, 0.0) + time.time() - t0


def medidas_por_ano(load_id):
    """(e) T3.9-R21: cada linha do Parquet de origem é exatamente uma medida no B2 (valor, t, cabeças ou No).
    Medidas por ano nas entradas deste load_id vs linhas por ano do tm_long.parquet (anos e declarante do manifesto)."""
    src = os.path.join(BASE, man["source_parquet"]["file"])
    sha_ok = os.path.exists(src) and sha256(src) == man["source_parquet"]["sha256"]
    filtro = ds.field("year").isin(anos)
    if declarante is not None:
        filtro = filtro & (ds.field("reporter_code") == declarante)
    parquet = {}
    if os.path.exists(src):
        vc = pc.value_counts(ds.dataset(src).to_table(columns=["year"], filter=filtro).column("year"))
        parquet = {int(x["values"]): int(x["counts"]) for x in vc.to_pylist()}

    def tem(campo):
        return {"$cond": [{"$ne": [{"$type": f"$years.{campo}"}, "missing"]}, 1, 0]}

    mongo = {r["_id"]: r["n"] for r in tf.aggregate([
        {"$match": {"years.load_id": load_id}}, {"$unwind": "$years"}, {"$match": {"years.load_id": load_id}},
        {"$group": {"_id": "$years.year", "n": {"$sum": {"$add": [
            tem("value_1000usd"), tem("quantity.t"), tem("quantity.head"), tem("quantity.number")]}}}}],
        allowDiskUse=True)}
    difs = sorted(a for a in set(parquet) | set(mongo) if parquet.get(a, 0) != mongo.get(a, 0))
    for a in difs[:10]:
        p(f"     ano {a}: Parquet {parquet.get(a, 0):,} linhas, MongoDB {mongo.get(a, 0):,} medidas")
    return ({"sha256 do tm_long.parquet = manifesto (1 = sim)": 1, "linhas do Parquet / medidas no MongoDB (total)":
             sum(parquet.values()), "anos em que diferem": 0},
            {"sha256 do tm_long.parquet = manifesto (1 = sim)": int(sha_ok),
             "linhas do Parquet / medidas no MongoDB (total)": sum(mongo.values()), "anos em que diferem": len(difs)})


def comparar(titulo, esperado, obtido):
    p(f"  -- {titulo}")
    p(f"  {'verificação':<44} {'esperado':>16} {'MongoDB':>16}")
    falhas = 0
    for k, o in obtido.items():
        e = esperado.get(k)
        ok = e == o
        falhas += not ok
        p(f"  {k:<44} {e:>16,} {o:>16,}  {'ok' if ok else 'FALHA'}")
    return falhas


def verificar(load_id, carga_da_vez, ids_loads):
    """(a) desta carga; (b) referências; (c) invariantes. Devolve o nº de falhas."""
    falhas = 0
    p("\n== 7. Verificações")
    posteriores = [c for c in loads.find({"_id": {"$gt": load_id}}) if set(c["years_loaded"]) & set(anos)]
    if posteriores:
        p(f"  (a) não se aplica: as cargas {[c['_id'] for c in posteriores]} reescreveram anos desta carga; "
          f"só (b) e (c).")
    else:
        t = time.time()
        obtido = contar(load_id)
        cronometrar("(a) contagens desta carga", t)
        falhas += comparar(f"(a) entradas com load_id {load_id} vs manifesto desta carga",
                           {k: man["expected"][k] for k in obtido}, obtido)
        t = time.time()
        esp, obt_e = medidas_por_ano(load_id)
        cronometrar("(e) medidas por ano vs Parquet", t)
        falhas += comparar(f"(e) medidas por ano (load_id {load_id}) vs linhas por ano do tm_long.parquet", esp, obt_e)
    t = time.time()
    obt = {"anos repetidos dentro de um documento": repetidos(),
           "países (countries)": db.countries.count_documents({}),
           "produtos (items, da lista da FAO)": db.items.count_documents({}),
           "flags": db.flags.count_documents({})}
    cronometrar("(b) anos repetidos e referências", t)
    falhas += comparar("(b) referências e anos repetidos (base inteira)",
                       {k: man["expected"][k] for k in obt}, obt)
    t = time.time()
    paises = set(db.countries.distinct("_id"))
    orfaos = {"reporter_code sem país em countries": len(set(tf.distinct("reporter_code")) - paises),
              "partner_code sem país em countries": len(set(tf.distinct("partner_code")) - paises),
              "item_code sem produto em items": len(set(tf.distinct("item_code")) - set(db.items.distinct("_id"))),
              "campos do tipo null (B2)": tf.count_documents({"$or": [
                  {c: {"$type": "null"}} for c in CAMPOS_CHAVE + (
                      "years.year", "years.value_1000usd", "years.load_id", "years.removed_in_load_id",
                      "years.quantity", "years.quantity.t",
                      "years.quantity.head", "years.quantity.number", "years.flag_value", "years.flag_t",
                      "years.flag_head", "years.flag_number")]}),
              "load_id que não existe na loads": len(set(tf.distinct("years.load_id")) - ids_loads)}
    # T3.12: a marca do soft delete aponta para uma carga que existe e é posterior à que escreveu a entrada.
    # Sem nenhuma marca (o caso normal) o 2.º teste não corre: poupa uma leitura da coleção (revisão do PR #52).
    marcas = set(tf.distinct("years.removed_in_load_id"))
    orfaos["removed_in_load_id que não existe na loads"] = len(marcas - ids_loads)
    orfaos["entrada marcada pela sua carga ou por uma anterior"] = 0 if not marcas else next(tf.aggregate([
        {"$match": {"years.removed_in_load_id": {"$exists": True}}}, {"$unwind": "$years"},
        # o $exists é preciso: no $expr um campo ausente compara como menor do que qualquer número
        {"$match": {"years.removed_in_load_id": {"$exists": True},
                    "$expr": {"$lte": ["$years.removed_in_load_id", "$years.load_id"]}}},
        {"$count": "n"}]), {"n": 0})["n"]
    idx = tf.index_information()
    orfaos["índice único em falta"] = int(not idx.get("chave_unica", {}).get("unique", False))
    orfaos["índice declarante_flow em falta"] = int("declarante_flow" not in idx)
    orfaos["índice flow_item em falta"] = int("flow_item" not in idx)
    cronometrar("(c) órfãos, null, load_id, índices", t)
    falhas += comparar("(c) invariantes da base inteira", {k: 0 for k in orfaos}, orfaos)
    if carga_da_vez is not None:
        criados, alterados, docs_carga = carga_da_vez
        coer = {"docs_created entre 0 e os docs da carga": int(not 0 <= criados <= docs_carga)}
        falhas += comparar("(c) coerência de docs_created", {k: 0 for k in coer}, coer)
    return falhas


def conferir_estado(pasta):
    m2 = ler_manifesto(os.path.abspath(pasta))
    if m2 is None:
        p(f"\n--conferir-estado: {pasta} sem manifesto; não conferido.")
        return 1
    p(f"\n== --conferir-estado: base inteira vs manifesto de {rel(os.path.abspath(pasta))} "
      f"(anos {m2['years'][0]}–{m2['years'][-1]})")
    t = time.time()
    marcadas = tf.count_documents({"years.removed_in_load_id": {"$exists": True}})
    if marcadas:
        p(f"  AVISO: {marcadas:,} documentos com entradas marcadas (soft delete) — contam-se só as entradas em vigor "
          f"(D11 revista, T3.12); um manifesto descreve um release, e as marcadas são valores que ele já não traz.")
    obtido = contar(None, so_em_vigor=True)
    cronometrar("--conferir-estado", t)
    return comparar("base inteira (entradas em vigor)", {k: m2["expected"][k] for k in obtido}, obtido)


def tabela_loads():
    p("\n== loads")
    p(f"  {'_id':>3} {'anos':<11} {'decl.':>5} {'release':<10} {'tipo':<5} {'início (UTC)':<19} {'fim (UTC)':<19} "
      f"{'antes':>9} {'lidos':>9} {'criados':>9} {'alterados':>9} {'removidas':>9}")
    for c in loads.find({}, sort=[("_id", 1)]):
        y = c["years_loaded"]
        p(f"  {c['_id']:>3} {f'{y[0]}–{y[-1]}':<11} {c.get('reporter_code') or 'todos':>5} "
          f"{c['release']:%Y-%m-%d} {c['release_type']:<5} {c['started_at']:%Y-%m-%d %H:%M:%S} "
          f"{c['finished_at'].strftime('%Y-%m-%d %H:%M:%S') if 'finished_at' in c else '(não terminou)':<19} "
          f"{c.get('docs_before', '-'):>9} {c.get('rows_read', '-'):>9} {c.get('docs_created', '-'):>9} "
          f"{c.get('docs_updated', '-'):>9} {c.get('entries_removed', '-'):>9}")


def resumo_doc(d, ultimos=4):
    ys = sorted(d["years"], key=lambda a: a["year"])
    nome = lambda col, c: (db[col].find_one({"_id": c}) or {}).get("name", "?")
    cab = (f"{nome('countries', d['reporter_code'])} ({d['reporter_code']}) -> {nome('countries', d['partner_code'])} "
           f"({d['partner_code']}), {nome('items', d['item_code'])} ({d['item_code']}), {d['flow']}: {len(ys)} anos")
    return cab + "; últimos: " + "; ".join(
        f"{a['year']} valor={a['value_1000usd']} q={a['quantity']} load_id={a['load_id']}" for a in ys[-ultimos:])


def exemplos(load_id):
    p("\n== Exemplos para a demonstração (regra fixa: o de maior valor desta carga)")
    base = [{"$match": {"years.load_id": load_id}},
            {"$addFields": {"_desta": {"$filter": {"input": "$years", "cond": {"$eq": ["$$this.load_id", load_id]}}},
                            "_outras": {"$size": {"$filter": {"input": "$years",
                                                              "cond": {"$ne": ["$$this.load_id", load_id]}}}}}},
            {"$addFields": {"_v": {"$max": "$_desta.value_1000usd"}}}]
    for rot, cond in (("alterado (já tinha anos de outras cargas)", {"_outras": {"$gt": 0}}),
                      ("criado por esta carga", {"_outras": 0})):
        d = next(tf.aggregate(base + [{"$match": cond}, {"$sort": {"_v": -1}}, {"$limit": 1}],
                              allowDiskUse=True), None)
        p(f"  {rot}: " + (resumo_doc(d) if d else "nenhum"))


# ---------------- 4. (cont.) estado da loads ----------------
ids_loads = {c["_id"] for c in todas}
feita = next((c for c in todas if "finished_at" in c and mesma_chave(c)), None)
if feita:
    p(f"\nJÁ CARREGADO: a carga {feita['_id']} (terminada em {feita['finished_at']:%Y-%m-%d %H:%M:%S} UTC) tem o "
      f"mesmo release, anos e subconjunto. Não se escreve nada; só se verifica.")
    t = time.time()
    falhas = verificar(feita["_id"], None, ids_loads)
    if args.conferir_estado:
        falhas += conferir_estado(args.conferir_estado)
    fase("7. verificações", t)
    tabela_loads()
    p(f"\nTempos (s): " + "; ".join(f"{k} {x:.2f}" for k, x in fases.items()))
    p("Tempos das verificações (s): " + "; ".join(f"{k} {x:.2f}" for k, x in tempos_verif.items()))
    sair(1 if falhas else 0, f"\n{'FALHA' if falhas else 'OK'}: {falhas} verificação(ões) falharam.")

abertas = [c for c in todas if "finished_at" not in c]
if len(abertas) > 1:
    sair(2, f"RECUSADO: há {len(abertas)} cargas não terminadas ({[c['_id'] for c in abertas]}); estado inesperado.")
retoma = False
if abertas:
    c = abertas[0]
    if not mesma_chave(c):
        sair(2, f"RECUSADO: a carga {c['_id']} (anos {c['years_loaded'][0]}–{c['years_loaded'][-1]}, declarante "
                f"{c.get('reporter_code') or 'todos'}) não terminou; retomá-la primeiro (correr com a pasta dela).")
    load_id, docs_before, retoma = c["_id"], c["docs_before"], True
    p(f"\nRETOMA da carga {load_id} (começada em {c['started_at']:%Y-%m-%d %H:%M:%S} UTC, sem finished_at); "
      f"mesmo load_id; docs_before = {docs_before:,}.")
else:
    load_id = (todas[-1]["_id"] + 1) if todas else 1
    docs_before = tf.count_documents({})
    doc_load = {"_id": load_id, "release": RELEASE, "release_type": rel_info["release_type"],
                "years_loaded": anos, "started_at": agora,
                "source_files": [{"file": z["file"], "sha256": z["sha256"]} for z in man["source_files"]]
                + [{"file": man["source_parquet"]["file"], "sha256": man["source_parquet"]["sha256"]}]
                + [{"file": rel(os.path.join(PASTA, i["file"])), "sha256": i["sha256"]} for i in man["files"].values()],
                "docs_before": docs_before}
    if declarante is not None:
        doc_load["reporter_code"] = declarante
    try:
        loads.insert_one(doc_load)
    except DuplicateKeyError:
        sair(2, f"RECUSADO: outra carga escreveu a loads {load_id} ao mesmo tempo; nada foi escrito no B2.")
    p(f"\nCARGA NOVA {load_id}: escrita na loads sem finished_at; docs_before = {docs_before:,}.")
ids_loads.add(load_id)

# ---------------- 5. Coleções de referência ----------------
t = time.time()
for nome in ("countries", "items", "flags"):
    linhas = pq.read_table(os.path.join(PASTA, man["files"][nome]["file"])).to_pylist()
    r = db[nome].bulk_write([ReplaceOne({"_id": d["_id"]}, d, upsert=True) for d in linhas], ordered=True)
    p(f"{nome}: {len(linhas)} lidos; criados {r.upserted_count}, alterados {r.modified_count}")
fase("5. referências", t)


# ---------------- 6. B2 ----------------
# documento() e op_f1() (a F1) estão em b2_operacoes.py desde a T3.12 (o mesmo código no CRUD, script 27).
# T3.9: find_one e não estimated_document_count — depois de uma paragem brusca do servidor a contagem rápida fica
# errada (medido: 3.125.627 em vez de 3.264.379); se desse 0 com documentos lá dentro, a retoma escolhia insert_many.
forma = "insert_many" if docs_before == 0 and tf.find_one({}, {"_id": 1}) is None else "F1"
p(f"\n== 6. B2: forma {forma} (coleção {'vazia' if forma == 'insert_many' else 'com documentos'} no início); "
  f"blocos de {LOTE:,}")
lidos = inseridos = criados_f1 = modificados_f1 = 0
erros = {}
t_conv = t_esc = 0.0
for n_bloco, bloco in enumerate(pq.ParquetFile(os.path.join(PASTA, man["files"]["trade_flows"]["file"]))
                                .iter_batches(batch_size=LOTE), start=1):
    t = time.time()
    docs = [documento(d, load_id) for d in bloco.to_pylist()]
    t_conv += time.time() - t
    lidos += len(docs)
    t = time.time()
    try:
        if forma == "insert_many":
            inseridos += len(tf.insert_many(docs, ordered=False).inserted_ids)
        else:
            r = tf.bulk_write([op_f1(d) for d in docs], ordered=False)
            criados_f1 += r.upserted_count
            modificados_f1 += r.modified_count
    except ConnectionFailure as e:  # T3.9-R11: servidor parado a meio da carga
        p(f"LIGAÇÃO PERDIDA no bloco {n_bloco} ({type(e).__name__}: {str(e)[:160]}); lidos {lidos:,} documentos.")
        sair(1, "FALHA: o MongoDB deixou de responder; a carga fica sem finished_at (correr outra vez -> retoma com F1).")
    except BulkWriteError as e:
        det = e.details
        inseridos += det.get("nInserted", 0)
        criados_f1 += det.get("nUpserted", 0)
        modificados_f1 += det.get("nModified", 0)
        for w in det["writeErrors"]:
            erros.setdefault(w["code"], [0, w["errmsg"][:300]])[0] += 1
    t_esc += time.time() - t
    if erros:
        p(f"RECUSADOS no bloco {n_bloco}: " + "; ".join(f"código {c}: {n} (1.º: {m})" for c, (n, m) in erros.items()))
        sair(1, "FALHA: há documentos recusados; a carga pára sem finished_at (corrigir a preparação e correr outra vez).")
    if args.falhar_depois_de and n_bloco == args.falhar_depois_de:
        p(f"--falhar-depois-de {n_bloco}: FALHA SIMULADA (os._exit) depois de {lidos:,} documentos lidos; "
          f"a loads fica sem finished_at.")
        p("Saída: código 3")
        gravar()
        os._exit(3)
fases["6a. B2 ler e converter"] = t_conv
fases["6b. B2 escrever"] = t_esc
p(f"lidos {lidos:,} documentos; " + (f"inseridos {inseridos:,}" if forma == "insert_many" else
                                     f"criados {criados_f1:,}, modificados {modificados_f1:,}") +
  f"; {lidos / max(t_esc, 1e-9):,.0f} documentos/s na escrita")

# ---------------- 6c. Soft delete (T3.12) ----------------
t = time.time()
try:
    entries_removed = marcar_removidos(tf, loads.find_one({"_id": load_id}))
except ConnectionFailure as e:  # como no passo 6 (T3.9-R11); revisão do PR #52
    p(f"LIGAÇÃO PERDIDA no soft delete ({type(e).__name__}: {str(e)[:160]}).")
    sair(1, "FALHA: o MongoDB deixou de responder; a carga fica sem finished_at (correr outra vez -> retoma com F1 "
            "e o soft delete corre outra vez, idempotente).")
fase("6c. soft delete", t)
p(f"Soft delete (D12, ponto 8): " + (f"release {rel_info['release_type']}, não se aplica" if entries_removed is None
                                     else f"{entries_removed:,} entradas marcadas com removed_in_load_id = {load_id} "
                                          f"(anos {anos[0]}–{anos[-1]} que esta carga não escreveu)"))

# ---------------- 7. Verificações ----------------
t = time.time()
docs_agora = tf.count_documents({})
docs_created = docs_agora - docs_before
docs_tocados = tf.count_documents({"years.load_id": load_id})
docs_updated = docs_tocados - docs_created
falhas = verificar(load_id, (docs_created, docs_updated, docs_tocados), ids_loads)
contador_pymongo = {"criados (pymongo)": inseridos + criados_f1,
                    "alterados (pymongo)": modificados_f1}
if not retoma:
    falhas += comparar("(d) contadores do pymongo vs números calculados na base",
                       {"criados (pymongo)": docs_created, "alterados (pymongo)": docs_updated}, contador_pymongo)
else:
    p(f"  (d) retoma: contadores do pymongo desta corrida {contador_pymongo} (não comparáveis com o total da carga)")
if args.conferir_estado:
    falhas += conferir_estado(args.conferir_estado)
fase("7. verificações", t)

if falhas:
    tabela_loads()
    sair(1, f"\nFALHA: {falhas} verificação(ões) falharam; a carga {load_id} fica sem finished_at.")

# ---------------- 8. Fechar a carga ----------------
fecho = {"finished_at": datetime.datetime.now(datetime.timezone.utc), "rows_read": lidos,
         "docs_created": docs_created, "docs_updated": docs_updated}
if entries_removed is not None:
    fecho["entries_removed"] = entries_removed
loads.update_one({"_id": load_id}, {"$set": fecho})
p(f"\nCarga {load_id} terminada e conferida: criados {docs_created:,}, alterados {docs_updated:,} "
  f"(calculados na base: documentos agora {docs_agora:,} − antes {docs_before:,}; tocados {docs_tocados:,}).")
t = time.time()
exemplos(load_id)
cronometrar("exemplos para a demonstração", t)
tabela_loads()
t = time.time()
try:
    cli.admin.command("fsync")  # T3.9-R2: sem ele o disco sai baixo (checkpoints de 60 s — G36, G37)
    nota_fsync = "depois de fsync"
except OperationFailure as e:  # ex.: sem permissão num serviço gerido
    nota_fsync = f"SEM fsync ({e.code}): o disco pode sair baixo"
p(f"\n== Tamanhos ($collStats e dbStats, {nota_fsync}; MiB = 2^20 bytes)")
for nome in ("trade_flows", "countries", "items", "flags", "loads"):
    s = next(db[nome].aggregate([{"$collStats": {"storageStats": {}}}]))["storageStats"]
    if nome == "trade_flows" and s["count"] != docs_agora:
        p(f"  AVISO: o $collStats diz {s['count']:,} documentos e a contagem real é {docs_agora:,} (contagem rápida "
          f"errada depois de uma paragem brusca do servidor); dados e disco desta linha também são estimativas")
    compr = next((x.split("=")[1] for x in s.get("wiredTiger", {}).get("creationString", "").split(",")
                   if x.startswith("block_compressor=")), "?")
    p(f"  {nome:<12} [{compr}] {s['count']:>10,} docs; dados {s['size'] / MiB:>9.1f} MiB; disco {s['storageSize'] / MiB:>8.1f} "
      f"MiB; índices {s['totalIndexSize'] / MiB:.1f} MiB (" +
      ", ".join(f"{k} {x / MiB:.1f}" for k, x in s["indexSizes"].items()) + ")")
d = db.command("dbStats")
p(f"  base {MONGO_DB}: dados {d['dataSize'] / MiB:,.1f} MiB; disco {d['storageSize'] / MiB:,.1f} MiB; índices "
  f"{d['indexSize'] / MiB:,.1f} MiB; disco + índices {(d['storageSize'] + d['indexSize']) / MiB:,.1f} MiB")
ss = cli.admin.command("serverStatus")
c = ss.get("wiredTiger", {}).get("cache", {})
p(f"  mongod no fim (T3.9-R3): memória residente {ss.get('mem', {}).get('resident', 0):,} MiB; cache do WiredTiger "
  f"{c.get('bytes currently in the cache', 0) / MiB:,.0f} de {c.get('maximum bytes configured', 0) / MiB:,.0f} MiB")
fase("8. fsync e tamanhos", t)
pico = pico_mib()
p(f"\nTempos (s, indicativos): " + "; ".join(f"{k} {x:.2f}" for k, x in fases.items()) +
  f"; total {time.time() - t_inicio:.2f}")
p("Tempos das verificações (s): " + "; ".join(f"{k} {x:.2f}" for k, x in tempos_verif.items()))
p(f"Pico de memória do processo: {pico:,.0f} MiB" if pico else "Pico de memória: n/d (sem psutil no Windows)")
sair(0, "\nOK")
