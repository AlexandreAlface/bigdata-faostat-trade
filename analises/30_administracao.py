"""T5.2 — Administração: backups (mongodump/mongorestore), monitorização e ambiente reprodutível (docker-compose)
(Issue #36; nota `modelacao/T5.2_propostas/AlexandreAlface.md`).

A base MONGO_DB (omissão faostat_trade) é SÓ LIDA: impressão digital (`dbHash`) no início e no fim, que têm de ser
iguais. O contentor `mongodb` atual não é tocado: as ferramentas correm num contentor descartável da mesma imagem
(`--rm --network host`) ou, com `--ferramentas local`, as que estiverem no PATH.

Partes (`--partes`, omissão todas):
  backup        mongodump da base (sem e com --gzip: tempo e tamanho); durante o 1.º, amostras do `$currentOp` e
                diferença do `serverStatus` (operações, cache, rede). mongorestore do dump sem gzip para a base
                temporária `t52_restauro` (--nsFrom/--nsTo); confere contagens, índices, opções (validador, compressor),
                `dbHash` por coleção e que o validador recusa um documento inválido; `validate`; tamanhos (depois de
                `fsync`) da original e da restaurada; `compact` com `dryRun` (estimativa, não compacta — G57; testado
                primeiro na t52_restauro); profiler ligado só na t52_restauro, para uma consulta.
  monitorizacao serverStatus, dbStats, $collStats e nível do profiler da base (leitura).
  ambiente      mongodb/docker-compose.yml num contentor/porta/volume temporários (t52_mongodb, 27018,
                t52_mongodb_data): sobe, confirma versão e porta só em 127.0.0.1, restaura lá o dump com --gzip e
                confere o `dbHash` com a original; `down -v` e confirma que o contentor e o volume desapareceram.
No fim apaga a t52_restauro e os dumps (salvo --manter-dump).

Variáveis de ambiente: MONGO_URI (omissão mongodb://127.0.0.1:27017), MONGO_DB (omissão faostat_trade).
Com Podman, o compose precisa do serviço do Podman: `podman compose` (socket do utilizador) ou `docker compose` com
DOCKER_HOST a apontar para `podman system service` (ver README).
Uso: .venv/bin/python analises/30_administracao.py [--partes backup,monitorizacao,ambiente] [--motor podman]
     [--ferramentas contentor|local] [--compose "podman compose"] [--manter-dump] [--recomecar] [--sufixo _mppc-dev]
Saída: resultados/30_administracao_<MONGO_DB><sufixo>.txt — só se escreve depois das proteções. Código de saída 1 se
alguma conferência falhar.
"""
import argparse
import datetime
import json
import os
import platform
import re
import shlex
import shutil
import socket
import subprocess
import sys
import threading
import time
from urllib.parse import urlparse

from pymongo import MongoClient
from pymongo.errors import OperationFailure, WriteError

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b2_operacoes import EM_VIGOR  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # ←/≠ não existem em cp1252 (Windows)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMPOSE_FILE = os.path.join(BASE, "mongodb", "docker-compose.yml")
INDICES = {"_id_", "chave_unica", "declarante_flow", "flow_item"}  # D10/D11, revisão T3.11
PREFIXO = "t52_"
DESTINO = "t52_restauro"
TESTE = {"MONGO_CONTAINER": "t52_mongodb", "MONGO_PORT": "27018", "MONGO_VOLUME": "t52_mongodb_data",
         "COMPOSE_PROJECT_NAME": "t52"}
REAIS = {"container": "mongodb", "volume": "mongodb-data", "port": 27017}  # o que nunca se toca
AZEITE = 261
PARTES = ["backup", "monitorizacao", "ambiente"]

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--partes", default=",".join(PARTES), help="subconjunto de " + ",".join(PARTES))
ap.add_argument("--motor", default=os.environ.get("CONTAINER_ENGINE", "podman"), help="podman ou docker")
ap.add_argument("--ferramentas", choices=["contentor", "local"], default="contentor",
                help="mongodump/mongorestore num contentor descartável (omissão) ou os do PATH")
ap.add_argument("--imagem", default="docker.io/library/mongo:8.0", help="imagem das ferramentas (a do contentor)")
ap.add_argument("--compose", default=None, help='comando do compose (omissão: "<motor> compose")')
ap.add_argument("--dir-dump", default=os.path.join(BASE, "dados", "backups", "t52"),
                help="pasta dos dumps (fora do Git); tem de não existir ou estar vazia")
ap.add_argument("--manter-dump", action="store_true", help="não apagar os dumps no fim")
ap.add_argument("--recomecar", action="store_true",
                help="apaga restos de uma corrida anterior (só nomes t52_: base, contentor, volume, pasta)")
ap.add_argument("--sufixo", default="", help="acrescentado ao nome da saída, ex.: _mppc-dev")
args = ap.parse_args()
partes = [x.strip() for x in args.partes.split(",") if x.strip()]
if not partes or set(partes) - set(PARTES):
    raise SystemExit(f"RECUSADO: --partes tem de ser um subconjunto de {PARTES}.")
COMPOSE = shlex.split(args.compose or f"{args.motor} compose")  # o projeto vai sempre com -p (TESTE), nunca o real

COMPOSE_TESTE = COMPOSE + ["-p", TESTE["COMPOSE_PROJECT_NAME"], "-f", COMPOSE_FILE]

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB = os.environ.get("MONGO_DB", "faostat_trade")
OUT = os.path.join(BASE, "resultados", f"30_administracao_{MONGO_DB}{args.sufixo}.txt")
DIR = os.path.abspath(args.dir_dump)
out, gravar, conferencias = [], False, []


def p(s=""):
    print(s, flush=True)
    out.append(s)
    if gravar:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(out) + "\n")


def n(x):
    return f"{x:,}".replace(",", ".") if isinstance(x, int) else str(x)


def mib(b):
    return f"{b / 2**20:,.1f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def sg(x, casas=1):
    return f"{x:.{casas}f}".replace(".", ",")


def vezes(x):
    return f"{x:.3f}×".replace(".", ",")


def pct(x):
    return f"{x:.1%}".replace(".", ",")


def conferir(o_que, valor, esperado, fonte=""):
    ok = valor == esperado
    conferencias.append((o_que, ok))
    mostra = (lambda v: n(v) if isinstance(v, int) and not isinstance(v, bool) else
              (repr(v) if len(repr(v)) <= 60 else ("(igual)" if ok else repr(v)[:300])))
    p(f"    {'ok   ' if ok else 'FALHA'} {o_que}: {mostra(valor)}{'' if ok else ' ≠ ' + mostra(esperado)}"
      f"{f' ({fonte})' if fonte else ''}")
    return ok


def correr(cmd, env=None, verificar=True):
    """Corre um comando externo; devolve (segundos, stdout+stderr)."""
    t = time.perf_counter()
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, **(env or {})})
    seg = time.perf_counter() - t
    saida = (r.stdout or "") + (r.stderr or "")
    if verificar and r.returncode != 0:
        raise RuntimeError(f"comando falhou ({r.returncode}): {' '.join(cmd)}\n{saida[-3000:]}")
    return seg, saida


def ferramenta(nome, argumentos):
    """mongodump/mongorestore. `{D}` nos argumentos = pasta dos dumps (no contentor: /dump)."""
    if args.ferramentas == "local":
        return [nome] + [a.replace("{D}", DIR) for a in argumentos]
    # --entrypoint: o docker-entrypoint.sh da imagem passaria para o utilizador mongodb (uid 999), que não pode
    # escrever na pasta montada (1.ª corrida: "mkdir /dump/sem_gzip: permission denied")
    return [args.motor, "run", "--rm", "--network", "host", "-v", f"{DIR}:/dump:z", "--entrypoint", nome,
            args.imagem] + [a.replace("{D}", "/dump") for a in argumentos]


def tamanho_pasta(caminho):
    total, ficheiros = 0, 0
    for raiz, _, fs in os.walk(caminho):
        for f in fs:
            total += os.path.getsize(os.path.join(raiz, f))
            ficheiros += 1
    return total, ficheiros


def existe(tipo, nome):
    """Contentor ou volume do motor (podman/docker)."""
    cmd = [args.motor, tipo, "inspect", nome]
    return subprocess.run(cmd, capture_output=True).returncode == 0


def id_imagem(nome, tipo="image"):
    fmt = "{{.Id}}" if tipo == "image" else "{{.Image}}"
    return subprocess.run([args.motor, tipo, "inspect", nome, "--format", fmt],
                          capture_output=True, text=True).stdout.strip().removeprefix("sha256:")


def porta_livre(porta):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", porta)) != 0


def db_hash(cliente, nome):
    t = time.perf_counter()
    r = cliente[nome].command("dbHash")
    return time.perf_counter() - t, dict(r["collections"]), r["md5"]


def coll_stats(dbx, nome):
    s = next(dbx[nome].aggregate([{"$collStats": {"storageStats": {}}}]))["storageStats"]
    compr = next((x.split("=")[1] for x in s.get("wiredTiger", {}).get("creationString", "").split(",")
                  if x.startswith("block_compressor=")), "?")
    return s, compr


# ---------------- proteções (antes de escrever a saída) ----------------
t0 = time.time()
url = urlparse(MONGO_URI)
if ("backup" in partes or "ambiente" in partes) and args.ferramentas == "contentor" and \
        url.hostname not in ("127.0.0.1", "localhost"):
    raise SystemExit("RECUSADO: com --ferramentas contentor (--network host) o MONGO_URI tem de ser local.")
cli = MongoClient(MONGO_URI, serverSelectionTimeoutMS=10000)
db = cli[MONGO_DB]
if MONGO_DB.startswith(PREFIXO):
    raise SystemExit(f"RECUSADO: MONGO_DB={MONGO_DB} é um nome temporário ({PREFIXO}*); a origem é a base do projeto.")
if MONGO_DB not in cli.list_database_names():
    raise SystemExit(f"RECUSADO: a base {MONGO_DB} não existe em {MONGO_URI}.")
falta = INDICES - set(db.trade_flows.index_information())
if falta:
    raise SystemExit(f"RECUSADO: a {MONGO_DB}.trade_flows não tem os índices {sorted(falta)} (T3.11).")
cargas = list(db.loads.find({}, sort=[("_id", 1)]))
if not cargas or any("finished_at" not in c for c in cargas):
    raise SystemExit(f"RECUSADO: a {MONGO_DB} tem cargas por terminar (a cópia seria de um estado intermédio).")
if "backup" in partes or "ambiente" in partes:
    if args.ferramentas == "contentor" and shutil.which(args.motor) is None:
        raise SystemExit(f"RECUSADO: o motor {args.motor} não está no PATH (ou usar --ferramentas local).")
    if args.ferramentas == "local" and not (shutil.which("mongodump") and shutil.which("mongorestore")):
        raise SystemExit("RECUSADO: mongodump/mongorestore não estão no PATH (instalar as Database Tools).")
    if os.path.commonpath([DIR, BASE]) == BASE and \
            os.path.commonpath([DIR, os.path.join(BASE, "dados")]) != os.path.join(BASE, "dados"):
        raise SystemExit(f"RECUSADO: --dir-dump dentro do repositório tem de ficar em dados/ (fora do Git): {DIR}")
    if os.path.basename(DIR.rstrip(os.sep)) == "" or not os.path.basename(DIR).startswith(PREFIXO.rstrip("_")):
        raise SystemExit(f"RECUSADO: a pasta dos dumps tem de se chamar t52* (é apagada no fim): {DIR}")
restos = []
if DESTINO in cli.list_database_names():
    restos.append(f"base {DESTINO}")
if os.path.isdir(DIR) and os.listdir(DIR):
    restos.append(f"pasta {DIR}")
if "ambiente" in partes:
    if int(TESTE["MONGO_PORT"]) == (url.port or 27017) or int(TESTE["MONGO_PORT"]) == REAIS["port"] or \
            TESTE["MONGO_CONTAINER"] == REAIS["container"] or TESTE["MONGO_VOLUME"] == REAIS["volume"]:
        raise SystemExit("RECUSADO: o teste do compose usaria a porta, o contentor ou o volume reais.")
    if not os.path.isfile(COMPOSE_FILE):
        raise SystemExit(f"RECUSADO: falta {COMPOSE_FILE}.")
    if existe("container", TESTE["MONGO_CONTAINER"]):
        restos.append(f"contentor {TESTE['MONGO_CONTAINER']}")
    if existe("volume", TESTE["MONGO_VOLUME"]):
        restos.append(f"volume {TESTE['MONGO_VOLUME']}")
if restos and not args.recomecar:
    raise SystemExit(f"RECUSADO: restos de uma corrida anterior: {restos}. Usar --recomecar para os apagar.")


def limpar_teste(pasta_tambem=False):
    """Apaga só o que é temporário (nomes t52_). Devolve a lista do que apagou."""
    feito = []
    for nome in cli.list_database_names():
        if nome.startswith(PREFIXO):
            cli.drop_database(nome)
            feito.append(f"base {nome}")
    if "ambiente" in partes:
        if existe("container", TESTE["MONGO_CONTAINER"]):
            correr(COMPOSE_TESTE + ["down", "-v"], env=TESTE, verificar=False)
            if existe("container", TESTE["MONGO_CONTAINER"]):
                correr([args.motor, "rm", "-f", TESTE["MONGO_CONTAINER"]], verificar=False)
            feito.append(f"contentor {TESTE['MONGO_CONTAINER']}")
        if existe("volume", TESTE["MONGO_VOLUME"]):
            correr([args.motor, "volume", "rm", TESTE["MONGO_VOLUME"]], verificar=False)
            feito.append(f"volume {TESTE['MONGO_VOLUME']}")
    if os.path.isdir(DIR) and (pasta_tambem or not args.manter_dump):
        shutil.rmtree(DIR)
        feito.append(f"pasta {os.path.relpath(DIR, BASE)}")
    return feito


if restos:
    limpar_teste(pasta_tambem=True)
gravar = True

hi = cli.admin.command("hostInfo")
ss0 = cli.admin.command("serverStatus")
cache_max = ss0["wiredTiger"]["cache"]["maximum bytes configured"]
p("=" * 110)
p(f"T5.2 — administração · {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}"
  f" · MongoDB {cli.server_info()['version']} · base {MONGO_DB} (só lida) · cliente {platform.system()} "
  f"{platform.release()}, Python {platform.python_version()} · servidor {n(hi['system']['memSizeMB'])} MB RAM, "
  f"{hi['system']['numCores']} CPUs, cache do WiredTiger {mib(cache_max)} MiB")
p(f"(saída: {os.path.relpath(OUT, BASE).replace(os.sep, '/')}; partes {partes}; ferramentas: {args.ferramentas}"
  f"{f' ({args.motor}, {args.imagem})' if args.ferramentas == 'contentor' else ''}; MiB = 2^20 bytes; "
  f"tempos indicativos, uma corrida)")
if restos:
    p(f"  --recomecar: apagados os restos {restos}")

dumps = {}


# ---------------- backup ----------------
def parte_dumps():
    os.makedirs(DIR, exist_ok=True)
    if args.ferramentas == "contentor":
        _, v = correr(ferramenta("mongodump", ["--version"]))
        img = id_imagem(args.imagem)
        tempos_vazio = [correr(ferramenta("mongodump", ["--version"]))[0] for _ in range(3)]
        p(f"\n== Ferramentas: {v.splitlines()[0]} · imagem {args.imagem} (ID {img[:12]})")
        if existe("container", REAIS["container"]):
            conferir(f"a mesma imagem do contentor {REAIS['container']} (ID; só lido com inspect)",
                     img, id_imagem(REAIS["container"], "container"))
        p(f"  custo de arrancar o contentor das ferramentas (mongodump --version, 3×): "
          f"{'; '.join(sg(x, 2) for x in tempos_vazio)} s — incluído nos tempos abaixo")
    else:
        _, v = correr(["mongodump", "--version"])
        p(f"\n== Ferramentas: {v.splitlines()[0]} (PATH)")

    amostras, parar = [], threading.Event()

    def vigiar():
        mon = MongoClient(MONGO_URI, serverSelectionTimeoutMS=10000)
        while not parar.is_set():
            ops = list(mon.admin.aggregate([{"$currentOp": {"allUsers": True, "idleConnections": False}},
                                            {"$match": {"ns": {"$regex": f"^{re.escape(MONGO_DB)}\\."}}}]))
            for o in ops:
                amostras.append({"t": time.time(), "op": o.get("op"), "ns": o.get("ns"), "app": o.get("appName"),
                                 "secs": o.get("secs_running"), "plano": o.get("planSummary"),
                                 "cmd": next(iter(o.get("command", {})), None)})
            parar.wait(0.5)
        mon.close()

    for rotulo, extra in [("sem_gzip", []), ("com_gzip", ["--gzip"])]:
        ss_a = cli.admin.command("serverStatus") if rotulo == "sem_gzip" else None
        th = None
        if rotulo == "sem_gzip":
            th = threading.Thread(target=vigiar, daemon=True)
            th.start()
        seg, saida = correr(ferramenta("mongodump", [f"--uri={MONGO_URI}", f"--db={MONGO_DB}",
                                                     f"--out={{D}}/{rotulo}"] + extra))
        if th:
            parar.set()
            th.join()
        ss_b = cli.admin.command("serverStatus") if rotulo == "sem_gzip" else None
        tam, nf = tamanho_pasta(os.path.join(DIR, rotulo))
        feitos = dict((ns, int(c)) for ns, c in re.findall(r"done dumping `?([^`\s]+?)`? \((\d+) documents?\)", saida))
        dumps[rotulo] = {"seg": seg, "bytes": tam}
        p(f"\n== mongodump {' '.join(extra) or '(sem --gzip)'} → {os.path.relpath(os.path.join(DIR, rotulo), BASE)}")
        p(f"  tempo {sg(seg)} s · {nf} ficheiros · {mib(tam)} MiB")
        for ns, c in sorted(feitos.items()):
            p(f"    {ns}: {n(c)} documentos")
        conferir(f"documentos da trade_flows no dump ({rotulo})", feitos.get(f"{MONGO_DB}.trade_flows"),
                 db.trade_flows.count_documents({}), "count_documents da origem")
        if rotulo == "sem_gzip":
            p("  -- monitorização durante este dump ($currentOp a cada 0,5 s; serverStatus antes/depois)")
            if amostras:
                tf = [a for a in amostras if a["ns"] == f"{MONGO_DB}.trade_flows"]
                ult = (tf or amostras)[-1]
                p(f"  $currentOp: {len(amostras)} registos em {len({round(a['t'], 1) for a in amostras})} amostras com operações;"
                  f" na trade_flows a última: op={ult['op']} cmd={ult['cmd']} appName={ult['app']} "
                  f"plano={ult['plano']} secs_running={ult['secs']}")
            else:
                p("  $currentOp: nenhuma operação apanhada (dump mais rápido do que a amostragem)")
            oa, ob = ss_a["opcounters"], ss_b["opcounters"]
            p("  opcounters (diferença): " + ", ".join(f"{k} +{n(ob[k] - oa[k])}" for k in
                                                       ["insert", "query", "update", "delete", "getmore", "command"]))
            ca, cb = ss_a["wiredTiger"]["cache"], ss_b["wiredTiger"]["cache"]
            p(f"  cache WiredTiger: em uso {mib(ca['bytes currently in the cache'])} → "
              f"{mib(cb['bytes currently in the cache'])} MiB de {mib(cb['maximum bytes configured'])}; lidos do disco "
              f"para a cache +{mib(cb['bytes read into cache'] - ca['bytes read into cache'])} MiB; "
              f"sujos {mib(cb['tracked dirty bytes in the cache'])} MiB")
            p(f"  rede: enviados +{mib(ss_b['network']['bytesOut'] - ss_a['network']['bytesOut'])} MiB; "
              f"ligações atuais {ss_b['connections']['current']}")
    p(f"\n  --gzip: {mib(dumps['com_gzip']['bytes'])} vs {mib(dumps['sem_gzip']['bytes'])} MiB "
      f"({pct(dumps['com_gzip']['bytes'] / dumps['sem_gzip']['bytes'])} do tamanho); tempo "
      f"{sg(dumps['com_gzip']['seg'])} vs {sg(dumps['sem_gzip']['seg'])} s")


def parte_restauro():
    seg, saida = correr(ferramenta("mongorestore", [f"--uri={MONGO_URI}", f"--nsInclude={MONGO_DB}.*",
                                                    f"--nsFrom={MONGO_DB}.*", f"--nsTo={DESTINO}.*",
                                                    "{D}/sem_gzip"]))
    m = re.search(r"(\d+) document\(s\) restored successfully\. (\d+) document\(s\) failed to restore", saida)
    p(f"\n== mongorestore do dump sem gzip → base {DESTINO} (--nsFrom/--nsTo; sem --drop)")
    p(f"  tempo {sg(seg)} s (inclui recriar os índices) · {m.group(0) if m else 'resumo não encontrado'}")
    conferir("documentos que falharam no restauro", int(m.group(2)) if m else None, 0)
    dst = cli[DESTINO]
    for c in sorted(h0):
        conferir(f"contagem {c}", dst[c].count_documents({}), db[c].count_documents({}), "origem")
    conferir("índices da trade_flows (nome, chaves, unique, …)", dst.trade_flows.index_information(),
             db.trade_flows.index_information())
    opc = {c["name"]: c.get("options", {}) for c in db.list_collections()}
    opd = {c["name"]: c.get("options", {}) for c in dst.list_collections()}
    conferir("opções das coleções (validador, validationLevel/Action, storageEngine)", opd, opc)
    p(f"    validador da trade_flows: validationLevel={opd['trade_flows'].get('validationLevel', '(omissão)')}, "
      f"validationAction={opd['trade_flows'].get('validationAction', '(omissão)')}; compressor "
      f"{coll_stats(dst, 'trade_flows')[1]} (origem {coll_stats(db, 'trade_flows')[1]})")
    seg, h1, md5_1 = db_hash(cli, DESTINO)
    conferir(f"dbHash por coleção ({sg(seg)} s)", h1, h0, "origem")
    try:
        dst.trade_flows.insert_one({"_id": "t52_invalido", "flow": "Import"})
        conferir("validador da cópia recusa um documento inválido", "aceite", "recusado (121)")
    except WriteError as e:
        conferir("validador da cópia recusa um documento inválido", f"recusado ({e.code})", "recusado (121)")

    t = time.perf_counter()
    v = dst.command("validate", "trade_flows")
    p(f"\n== validate {DESTINO}.trade_flows ({sg(time.perf_counter() - t)} s): valid={v['valid']}, "
      f"nrecords={n(v['nrecords'])}, nIndexes={v['nIndexes']}, erros={len(v['errors'])}, avisos={len(v['warnings'])}")
    conferir("validate sem erros", (v["valid"], len(v["errors"])), (True, 0))

    cli.admin.command("fsync")  # G36/G37: sem ele o disco sai baixo
    p("\n== Tamanhos da trade_flows depois de fsync: origem (duas cargas, índices antes dos dados) vs cópia "
      "restaurada (uma inserção em sequência, índices depois dos dados)")
    p(f"  {'':<14} {'docs':>11} {'dados':>9} {'disco':>9} {'livre p/ reuso':>15} {'índices':>9}  por índice")
    st = {}
    for rot, dbx in [("origem", db), ("restaurada", dst)]:
        s, _ = coll_stats(dbx, "trade_flows")
        st[rot] = s
        p(f"  {rot:<14} {n(s['count']):>11} {mib(s['size']):>9} {mib(s['storageSize']):>9} "
          f"{mib(s.get('freeStorageSize', 0)):>15} {mib(s['totalIndexSize']):>9}  "
          + ", ".join(f"{k} {mib(x)}" for k, x in sorted(s["indexSizes"].items())))
    o, r = st["origem"], st["restaurada"]
    p(f"  origem/restaurada: disco {vezes(o['storageSize'] / r['storageSize'])} · índices "
      f"{vezes(o['totalIndexSize'] / r['totalIndexSize'])} · disco + índices {mib(o['storageSize'] + o['totalIndexSize'])}"
      f" vs {mib(r['storageSize'] + r['totalIndexSize'])} MiB")
    p(f"  origem: disco − livre para reuso = {mib(o['storageSize'] - o.get('freeStorageSize', 0))} MiB")

    p("\n== compact com dryRun (MongoDB 8.0: só estima o espaço que libertaria; não compacta)")
    antes = coll_stats(dst, "trade_flows")[0]["storageSize"]
    try:
        rt = dst.command("compact", "trade_flows", dryRun=True)
    except OperationFailure as e:
        rt = {"erro": f"{e.code} {e.details.get('errmsg')}"}
    cli.admin.command("fsync")
    depois = coll_stats(dst, "trade_flows")[0]["storageSize"]
    p(f"  teste na {DESTINO}: {rt} · disco {mib(antes)} → {mib(depois)} MiB")
    seguro = "estimatedBytesFreed" in rt and depois == antes
    conferir("dryRun respeitado na cópia (devolve a estimativa e o disco não muda)", seguro, True)
    if seguro:
        ro = db.command("compact", "trade_flows", dryRun=True)
        est = int(ro["estimatedBytesFreed"])
        p(f"  {MONGO_DB}.trade_flows: estimatedBytesFreed = {n(est)} bytes ({mib(est)} MiB); "
          f"disco − estimativa = {mib(o['storageSize'] - est)} MiB")
    else:
        p(f"  {MONGO_DB}: NÃO corrido (o dryRun não se comportou como esperado na cópia)")

    p(f"\n== Profiler só na {DESTINO} (nível 2 durante uma consulta, depois 0; a base é apagada no fim)")
    nivel_origem = db.command("profile", -1)
    p(f"  {MONGO_DB} (só lido, profile -1): nível {nivel_origem['was']}, slowms {nivel_origem['slowms']}, "
      f"sampleRate {nivel_origem.get('sampleRate')}")
    dst.command("profile", 2)
    filtro = {"flow": "Export", "item_code": AZEITE,
              "years": {"$elemMatch": {"year": {"$gte": 2018, "$lte": 2023}, **EM_VIGOR}}}
    exportadores = dst.trade_flows.distinct("reporter_code", filtro)
    dst.command("profile", 0)
    pr = dst["system.profile"].find_one({"op": "command", "command.distinct": "trade_flows"}, sort=[("ts", -1)])
    p(f"  C4 do script 28 (exportadores de azeite 2018–2023): {len(exportadores)} declarantes")
    if pr:
        p(f"  system.profile: op={pr['op']} ns={pr['ns']} planSummary={pr.get('planSummary')} "
          f"keysExamined={n(pr.get('keysExamined'))} docsExamined={n(pr.get('docsExamined'))} millis={pr.get('millis')}")
    conferir("C4 na cópia = script 28", len(exportadores), 147, "28/29")
    conferir("profiler da cópia desligado no fim", dst.command("profile", -1)["was"], 0)


# ---------------- monitorização (leitura) ----------------
def parte_monitorizacao():
    ss = cli.admin.command("serverStatus")
    c = ss["wiredTiger"]["cache"]
    p("\n== serverStatus (instantâneo)")
    p(f"  versão {ss['version']}, uptime {n(int(ss['uptime']))} s, ligações {ss['connections']['current']} atuais / "
      f"{n(ss['connections']['available'])} disponíveis; memória residente {n(ss['mem']['resident'])} MiB")
    p("  opcounters (desde o arranque): " + ", ".join(f"{k} {n(v)}" for k, v in ss["opcounters"].items()))
    p(f"  cache WiredTiger: {mib(c['bytes currently in the cache'])} de {mib(c['maximum bytes configured'])} MiB "
      f"({pct(c['bytes currently in the cache'] / c['maximum bytes configured'])}); sujos "
      f"{mib(c['tracked dirty bytes in the cache'])} MiB; lidos para a cache {mib(c['bytes read into cache'])} MiB; "
      f"escritos da cache {mib(c['bytes written from cache'])} MiB")
    d = db.command("dbStats", freeStorage=1)
    p(f"\n== dbStats {MONGO_DB}: {d['collections']} coleções, {n(d['objects'])} documentos, dados {mib(d['dataSize'])} "
      f"MiB, disco {mib(d['storageSize'])} MiB, índices {mib(d['indexSize'])} MiB, total {mib(d['totalSize'])} MiB; "
      f"livre para reuso {mib(d.get('freeStorageSize', 0))} MiB; sistema de ficheiros {mib(d['fsUsedSize'])} de "
      f"{mib(d['fsTotalSize'])} MiB")
    p(f"\n== $collStats {MONGO_DB} (storageStats)")
    for nome in sorted(h0):
        s, compr = coll_stats(db, nome)
        p(f"  {nome:<12} [{compr}] {n(s['count']):>11} docs; dados {mib(s['size']):>8} MiB; disco "
          f"{mib(s['storageSize']):>7} MiB; livre {mib(s.get('freeStorageSize', 0)):>7} MiB; índices "
          f"{mib(s['totalIndexSize']):>7} MiB ({len(s['indexSizes'])})")


# ---------------- ambiente reprodutível ----------------
def parte_ambiente():
    p(f"\n== docker-compose ({os.path.relpath(COMPOSE_FILE, BASE)}) com {TESTE} — {' '.join(COMPOSE_TESTE).replace(COMPOSE_FILE, os.path.relpath(COMPOSE_FILE, BASE))}")
    if not porta_livre(int(TESTE["MONGO_PORT"])):
        raise SystemExit(f"RECUSADO: a porta {TESTE['MONGO_PORT']} está ocupada.")
    try:
        seg, saida = correr(COMPOSE_TESTE + ["up", "-d"], env=TESTE)
        t = time.perf_counter()
        tc = MongoClient(f"mongodb://127.0.0.1:{TESTE['MONGO_PORT']}", serverSelectionTimeoutMS=2000)
        while True:
            try:
                tc.admin.command("ping")
                break
            except Exception:
                if time.perf_counter() - t > 90:
                    raise
                time.sleep(1)
        p(f"  up -d {sg(seg)} s; responde ao ping {sg(time.perf_counter() - t)} s depois")
        _, insp = correr([args.motor, "inspect", TESTE["MONGO_CONTAINER"], "--format",
                          "{{.Config.Image}}|{{json .HostConfig.PortBindings}}|{{range .Mounts}}{{.Name}}:"
                          "{{.Destination}} {{end}}"])
        imagem, portas, montagens = insp.strip().split("|")
        tv = tc.server_info()["version"]
        p(f"  imagem {imagem}; portas {portas}; volumes {montagens.strip()}; MongoDB {tv}")
        conferir("mesma versão do MongoDB que o contentor atual", tv, cli.server_info()["version"])
        if existe("container", REAIS["container"]):
            conferir("mesma imagem (ID) que o contentor atual", id_imagem(TESTE["MONGO_CONTAINER"], "container"),
                     id_imagem(REAIS["container"], "container"))
        conferir("porta publicada só em 127.0.0.1", sorted({b["HostIp"] for v in json.loads(portas).values() for b in v}), ["127.0.0.1"])
        conferir(f"volume {TESTE['MONGO_VOLUME']} em /data/db", f"{TESTE['MONGO_VOLUME']}:/data/db" in montagens, True)
        seg, saida = correr(ferramenta("mongorestore", [f"--uri=mongodb://127.0.0.1:{TESTE['MONGO_PORT']}",
                                                        "--gzip", f"--nsInclude={MONGO_DB}.*", "{D}/com_gzip"]))
        m = re.search(r"(\d+) document\(s\) restored successfully\. (\d+) document\(s\) failed to restore", saida)
        p(f"  mongorestore --gzip para o contentor novo: {sg(seg)} s · {m.group(0) if m else 'resumo não encontrado'}")
        seg, h2, _ = db_hash(tc, MONGO_DB)
        conferir(f"dbHash por coleção no contentor novo ({sg(seg)} s)", h2, h0, "origem")
        conferir("índices da trade_flows no contentor novo", tc[MONGO_DB].trade_flows.index_information(),
                 db.trade_flows.index_information())
        tc.close()
    finally:
        seg, _ = correr(COMPOSE_TESTE + ["down", "-v"], env=TESTE, verificar=False)
        p(f"  down -v {sg(seg)} s")
    conferir(f"contentor {TESTE['MONGO_CONTAINER']} ainda existe depois do down -v", existe("container", TESTE["MONGO_CONTAINER"]), False)
    conferir(f"volume {TESTE['MONGO_VOLUME']} ainda existe depois do down -v", existe("volume", TESTE["MONGO_VOLUME"]), False)
    conferir(f"contentor {REAIS['container']} e volume {REAIS['volume']} continuam",
             (existe("container", REAIS["container"]), existe("volume", REAIS["volume"])), (True, True))

# ---------------- corrida (limpeza garantida mesmo se algo falhar) ----------------
terminou = False
try:
    seg, h0, md5_0 = db_hash(cli, MONGO_DB)
    p(f"\n== Impressão digital da origem (dbHash, {sg(seg)} s): md5 {md5_0}; {len(h0)} coleções {sorted(h0)}")
    if "backup" in partes or "ambiente" in partes:
        parte_dumps()
    if "backup" in partes:
        parte_restauro()
    if "monitorizacao" in partes:
        parte_monitorizacao()
    if "ambiente" in partes:
        parte_ambiente()
    terminou = True
finally:
    if not terminou:
        p(f"\n!! Interrompido: a apagar o temporário: {limpar_teste()}")

# ---------------- fim ----------------
apagado = limpar_teste()
p(f"\n== Limpeza: {apagado or 'nada a apagar'}{' (dumps mantidos: --manter-dump)' if args.manter_dump else ''}")
conferir("nenhuma base t52_ no servidor", [x for x in cli.list_database_names() if x.startswith(PREFIXO)], [])
seg, h9, md5_9 = db_hash(cli, MONGO_DB)
conferir(f"origem inalterada (dbHash no fim, {sg(seg)} s)", md5_9, md5_0, "início")
nf = sum(1 for _, ok in conferencias if not ok)
p(f"\n== Conferências: {len(conferencias)} feitas, {len(conferencias) - nf} iguais, {nf} FALHA")
p(f"Tempo total: {time.time() - t0:.0f} s")
sys.exit(1 if nf else 0)
