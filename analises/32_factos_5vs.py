"""Factos para o capítulo 2 do relatório (secção 1 do plano: T1.1–T1.6, T1.8): os 5 Vs.

Não mede nada de novo no MongoDB. Junta, a partir das saídas já gravadas em `resultados/`, os números que o capítulo
cita e faz as **contas derivadas** (conversões de unidades, rácios entre máquinas, medianas de corridas repetidas,
percentagens), para que cada número do texto tenha uma saída gravada. Confere também números que aparecem em mais de
um ficheiro (ex.: documentos de 2024 no script 15, no 22 e no 23) e reconta no Parquet as linhas por ano.

Partes: A Volume · B Variedade · C Velocidade · D Veracidade. (O Valor usa diretamente o script 28.)

Unidades: MiB = 2^20 bytes, GiB = 2^30 bytes; "MB" nas saídas do carregador (RAM) também são 2^20 bytes.
Números no formato português (ponto nos milhares, vírgula nas casas decimais).

Uso:    .venv/bin/python analises/32_factos_5vs.py
Saída:  resultados/32_factos_5vs.txt (código 1 se uma conferência falhar ou se um valor não for encontrado)
Ambiente: DUCKDB_MEMORY_LIMIT (omissão 4GB — regra da máquina mais fraca, D12).
"""
import csv
import os
import re
import statistics
import sys
from pathlib import Path

import duckdb

BASE = Path(__file__).resolve().parent.parent
RES = BASE / "resultados"
PQ = BASE / "dados" / "processados" / "tm_long.parquet"
OUT = RES / "32_factos_5vs.txt"
MEM = os.environ.get("DUCKDB_MEMORY_LIMIT", "4GB")

out = []
falhas = []


def pt(x, casas=0):
    """Número no formato português: 1.234.567,8."""
    s = f"{x:,.{casas}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def ler(nome):
    p = RES / nome
    if not p.exists():
        falhas.append(f"ficheiro em falta: {nome}")
        return ""
    return p.read_text(encoding="utf-8")


def um(nome, padrao, texto=None, grupo=1, conv=float):
    """Devolve o grupo do único sítio onde o padrão aparece; falha se aparecer 0 ou 2+ vezes."""
    t = ler(nome) if texto is None else texto
    m = re.findall(padrao, t, flags=re.M)
    if len(m) != 1:
        falhas.append(f"{nome}: padrão {padrao!r} encontrado {len(m)} vezes (esperado 1)")
        return float("nan")
    v = m[0] if isinstance(m[0], str) else m[0][grupo - 1]
    return conv(v.replace(",", ""))


def todos(nome, padrao, conv=float):
    return [conv(v.replace(",", "")) for v in re.findall(padrao, ler(nome), flags=re.M)]


def confere(desc, a, b):
    ok = a == b
    def f(x):
        return ("sim" if x else "não") if isinstance(x, bool) else pt(x) if isinstance(x, (int, float)) else x
    out.append(f"  {'ok   ' if ok else 'FALHA'} {desc}: {f(a)} = {f(b)}")
    if not ok:
        falhas.append(desc)


def tempos(nome):
    """Linhas 'Tempos (s, indicativos): …' de uma saída do 23, por ordem: (escrita 6b, total)."""
    t = ler(nome)
    return [(float(a), float(b)) for a, b in
            re.findall(r"6b\. B2 escrever ([\d.]+);.*total ([\d.]+)$", t, flags=re.M)]


# ---------------------------------------------------------------------------------------------------------------
out.append("Factos para o capítulo 2 (5 Vs) — contas derivadas das saídas gravadas em resultados/ (script 32)")
out.append(f"DuckDB {duckdb.__version__}, memory_limit {MEM}; MiB = 2^20 bytes, GiB = 2^30 bytes")
out.append("")

# ===================================== A. Volume ===============================================================
out.append("######## A. Volume")
csv_b = um("01_csv_para_parquet.txt", r"^CSV: ([\d,]+) bytes")
pq_b = um("01_csv_para_parquet.txt", r"^Parquet \(zstd\): ([\d,]+) bytes")
linhas01 = um("01_csv_para_parquet.txt", r"^Linhas de dados: ([\d,]+)")
out.append("== A1. CSV e Parquet (01_csv_para_parquet.txt)")
out.append(f"  CSV {pt(csv_b)} bytes = {pt(csv_b / 2**30, 2)} GiB = {pt(csv_b / 2**20, 1)} MiB "
           f"(= {pt(csv_b / 1e9, 2)} GB decimais)")
out.append(f"  Parquet {pt(pq_b)} bytes = {pt(pq_b / 2**20, 1)} MiB (= {pt(pq_b / 1e6, 1)} MB decimais); "
           f"rácio CSV/Parquet {pt(csv_b / pq_b, 1)}×")
out.append(f"  linhas de dados {pt(linhas01)}")

out.append("")
out.append("== A2. Linhas por ano (02_por_ano.csv) e recontagem no Parquet")
with open(RES / "02_por_ano.csv", encoding="utf-8") as f:
    por_ano = {int(r["year"]): r for r in csv.DictReader(f)}
soma = sum(int(r["registos"]) for r in por_ano.values())
confere("soma das linhas por ano (02_por_ano.csv) = linhas do 01", soma, int(linhas01))
if PQ.exists():
    con = duckdb.connect()
    con.execute(f"SET memory_limit='{MEM}'")
    pq_ano = dict(con.execute(f"SELECT year, count(*) FROM read_parquet('{PQ.as_posix()}') GROUP BY 1").fetchall())
    pq_decl = dict(con.execute(f"SELECT year, count(DISTINCT reporter_code) FROM read_parquet('{PQ.as_posix()}') "
                               "GROUP BY 1").fetchall())
    iguais = all(pq_ano.get(a) == int(r["registos"]) and pq_decl.get(a) == int(r["declarantes"])
                 for a, r in por_ano.items()) and len(pq_ano) == len(por_ano)
    confere("linhas e declarantes por ano no Parquet = 02_por_ano.csv (39 anos)", iguais, True)
else:
    falhas.append(f"Parquet em falta: {PQ}")


def ano(a, campo):
    return int(por_ano[a][campo])


l86, l23, l24 = ano(1986, "registos"), ano(2023, "registos"), ano(2024, "registos")
d86, d23, d24 = ano(1986, "declarantes"), ano(2023, "declarantes"), ano(2024, "declarantes")
r86, r23 = float(por_ano[1986]["registos_por_declarante"]), float(por_ano[2023]["registos_por_declarante"])
out.append(f"  1986: {pt(l86)} linhas, {d86} declarantes, {pt(r86)} linhas por declarante")
out.append(f"  2023: {pt(l23)} linhas, {d23} declarantes, {pt(r23)} linhas por declarante")
out.append(f"  2024: {pt(l24)} linhas, {d24} declarantes (incompleto)")
out.append(f"  1986 → 2023: linhas ×{pt(l23 / l86, 2)}; declarantes ×{pt(d23 / d86, 2)}; "
           f"linhas por declarante ×{pt(r23 / r86, 2)} (produto dos dois: ×{pt(d23 / d86 * r23 / r86, 2)})")
out.append(f"  2023 = {pt(100 * l23 / soma, 1)}% das linhas; 2024 = {pt(100 * l24 / soma, 1)}%")
maxa = max(por_ano, key=lambda a: ano(a, "registos"))
out.append(f"  ano com mais linhas: {maxa} ({pt(ano(maxa, 'registos'))})")

out.append("")
out.append("== A3. B2 no MongoDB (26_indices_faostat_trade_inventario.txt; cache: saídas do 23)")
inv = "26_indices_faostat_trade_inventario.txt"
docs = um(inv, r"documentos ([\d,]+); dados")
bson = um(inv, r"dados \(BSON\) ([\d,.]+) MiB")
disco = um(inv, r"disco \(zstd\) ([\d,.]+) MiB")
indices = um(inv, r"índices ([\d,.]+) MiB = ")
total_disco = um(inv, r"disco \+ índices ([\d,.]+) MiB")
caches_aqui = set(todos("23_carregar_faostat_trade.txt", r"cache do WiredTiger ([\d,]+) MiB; --lote"))
caches_8gb = set(todos("23_carregar_faostat_trade_mppc-dev.txt", r"cache do WiredTiger ([\d,]+) MiB; --lote"))
rams_8gb = set(todos("23_carregar_faostat_trade_mppc-dev.txt", r"RAM ([\d,]+) MB, 12 CPUs"))
confere("cache do WiredTiger igual em todas as corridas (aqui)", len(caches_aqui), 1)
confere("cache do WiredTiger igual em todas as corridas (8 GB)", len(caches_8gb), 1)
confere("RAM igual em todas as corridas (8 GB)", len(rams_8gb), 1)
c_aqui, c_8gb, ram_8gb = min(caches_aqui), min(caches_8gb), min(rams_8gb)
out.append(f"  {pt(docs)} documentos; BSON {pt(bson, 1)} MiB; disco (zstd) {pt(disco, 1)} MiB; "
           f"índices {pt(indices, 1)} MiB; disco + índices {pt(total_disco, 1)} MiB")
out.append(f"  BSON / disco = {pt(bson / disco, 1)}×; CSV / (disco + índices) = {pt(csv_b / 2**20 / total_disco, 1)}×")
out.append(f"  BSON + índices = {pt(bson + indices, 1)} MiB = {pt(100 * (bson + indices) / c_8gb, 1)}% da cache da "
           f"máquina de 8 GB ({pt(c_8gb)} MiB) e {pt(100 * (bson + indices) / c_aqui, 1)}% da cache daqui "
           f"({pt(c_aqui)} MiB)")
# crescimento com a chegada de 2024 (ano incompleto): trade_flows depois da carga 1 e depois da carga 2 (zstd)
tf = todos("23_carregar_faostat_trade.txt", r"^  trade_flows  \[zstd\]\s+[\d,]+ docs; dados\s+([\d.]+) MiB")
if len(tf) >= 2:
    out.append(f"  trade_flows (BSON) depois da carga 1 (1986–2023) {pt(tf[0], 1)} MiB; depois da carga 2 (2024) "
               f"{pt(tf[1], 1)} MiB: +{pt(tf[1] - tf[0], 1)} MiB (+{pt(100 * (tf[1] / tf[0] - 1), 1)}%) com um ano incompleto")
    confere("trade_flows depois da carga 2 (23) = BSON do inventário (26)", round(tf[1], 1), round(bson, 1))
else:
    falhas.append("23_carregar_faostat_trade.txt: tamanhos da trade_flows depois das cargas 1 e 2 não encontrados")

out.append("")
out.append("== A4. Volume relativo à máquina (aqui: 31.784 MB, 20 CPUs; 8 GB: mppc-dev, reportado por ele)")
out.append(f"  RAM da máquina de 8 GB: {pt(ram_8gb)} MiB = {pt(ram_8gb / 1024, 2)} GiB; CSV = {pt(csv_b / 2**30, 2)} GiB "
           f"({pt(100 * csv_b / 2**20 / ram_8gb, 1)}% da RAM)")
prep_aqui = um("22_preparar_b2_todos.txt", r"^Tempo total: ([\d.]+) s")
prep_8gb = um("22_preparar_b2_todos_mppc-dev.txt", r"^Tempo total: ([\d.]+) s")
out.append(f"  preparação do B2 inteiro (22, 4 GB): aqui {pt(prep_aqui, 1)} s; 8 GB {pt(prep_8gb, 1)} s "
           f"(×{pt(prep_8gb / prep_aqui, 1)})")
mm = ler("22_margem_memoria.txt")
blocos = re.split(r"^== DUCKDB_MEMORY_LIMIT=", mm, flags=re.M)[1:]
for b in blocos:
    lim = b.split("\n", 1)[0].strip()
    ex = re.search(r"^exit: (\d+)", b, flags=re.M)
    rss = re.search(r"Maximum resident set size \(kbytes\): (\d+)", b)
    tt = re.search(r"^Tempo total: ([\d.]+) s", b, flags=re.M)
    out.append(f"  DuckDB {lim}: {'passa' if ex and ex.group(1) == '0' else 'não passa (sem memória)'}"
               + (f", {pt(float(tt.group(1)), 1)} s" if tt else "")
               + (f", pico {pt(int(rss.group(1)) / 2**20, 2)} GiB ({pt(int(rss.group(1)) / 1024)} MiB)" if rss else ""))
v6 = re.search(r"^V6 .*?ok\s+([\d.]+)\s+([\d,]+)", ler("21_preparacao_memoria.txt"), flags=re.M)
if v6:
    pico_py = float(v6.group(2).replace(",", ""))
    out.append(f"  agrupar em Python (21, V6): {pt(float(v6.group(1)), 1)} s, pico {pt(pico_py)} MiB "
               f"= {pt(pico_py / 1024, 2)} GiB ({pt(100 * pico_py / ram_8gb)}% da RAM da máquina de 8 GB)")
else:
    falhas.append("21_preparacao_memoria.txt: linha V6 não encontrada")
t_aqui = tempos("23_carregar_faostat_trade.txt")[:2]
t_8gb = tempos("23_carregar_faostat_trade_mppc-dev.txt")[:2]
for i, (a, b) in enumerate(zip(t_aqui, t_8gb), start=1):
    out.append(f"  carga {i} (zstd, 1 corrida cada): aqui {pt(a[1], 2)} s; 8 GB {pt(b[1], 2)} s (×{pt(b[1] / a[1], 2)})")

# ===================================== B. Variedade ============================================================
out.append("")
out.append("######## B. Variedade")
with open(RES / "02_elementos_unidades.csv", encoding="utf-8") as f:
    el = list(csv.DictReader(f))
por_unidade = {}
for r in el:
    por_unidade[r["unit"]] = por_unidade.get(r["unit"], 0) + int(r["n"])
out.append(f"== B1. Elementos × unidades (02_elementos_unidades.csv): {len(el)} combinações")
for u, n in por_unidade.items():
    out.append(f"  {u:>9}: {pt(n)} linhas ({pt(100 * n / linhas01, 2)}%)")
confere("soma das linhas por unidade = linhas do 01", sum(por_unidade.values()), int(linhas01))
val = um("03_validacao_01_02.txt", r"^Linhas de valor: ([\d,]+)")
sem_q = um("03_validacao_01_02.txt", r"^Valor sem quantidade: ([\d,]+)")
duas = um("03_validacao_01_02.txt", r"^Fluxos com 2\+ linhas de quantidade: ([\d,]+)")
out.append(f"  valor sem quantidade: {pt(sem_q)} de {pt(val)} ({pt(100 * sem_q / val, 2)}%); "
           f"fluxos-ano com quantidade em duas unidades: {pt(duas)}")
out.append("")
out.append("== B2. Dados espelhados (12_tamanho_modelos.txt)")
c_docs = um("12_tamanho_modelos.txt", r"^Documentos: ([\d,]+)$")
c_dois = um("12_tamanho_modelos.txt", r"com os dois lados declarados: ([\d,]+)")
c_exp = um("12_tamanho_modelos.txt", r"só o exportador declarou: +([\d,]+)")
c_imp = um("12_tamanho_modelos.txt", r"só o importador declarou: +([\d,]+)")
confere("dois lados + só exportador + só importador = documentos C", c_dois + c_exp + c_imp, c_docs)
out.append(f"  C: {pt(c_docs)}; dois lados {pt(100 * c_dois / c_docs, 1)}%; só um lado "
           f"{pt(100 * (c_exp + c_imp) / c_docs, 1)}%")

# ===================================== C. Velocidade ===========================================================
out.append("")
out.append("######## C. Velocidade")
out.append("== C1. O que a chegada de 2024 toca (15_ingestao_incremental.txt, 22, 23)")
m24 = re.search(r"^2024\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+[\d.]+%\s+([\d,]+)\s+([\d,]+)",
                ler("15_ingestao_incremental.txt"), flags=re.M)
toc, cria, alt, exist, nao_toc = (float(m24.group(i).replace(",", "")) for i in range(1, 6))
b2_total = um("15_ingestao_incremental.txt", r"^== Documentos B2 no fim .*: ([\d,]+)")
docs22_24 = um("22_preparar_b2_2024.txt", r"^\s+documentos\s+([\d,]+)\s+[\d,]+\s+ok")
med24 = todos("23_carregar_faostat_trade.txt", r"linhas do Parquet / medidas no MongoDB \(total\)\s+([\d,]+)")
confere("documentos de 2024: script 15 = script 22", toc, docs22_24)
confere("criados + alterados (15) = tocados", cria + alt, toc)
confere("existentes + criados (15) = B2 no fim", exist + cria, b2_total)
confere("criados em 2024: script 15 = carregador (23)",
        cria, um("23_carregar_faostat_trade.txt", r"^lidos [\d,]+ documentos; criados ([\d,]+), modificados"))
out.append(f"  2024 toca {pt(toc)} de {pt(b2_total)} documentos ({pt(100 * toc / b2_total, 1)}%): cria {pt(cria)}, "
           f"altera {pt(alt)} ({pt(100 * alt / toc, 1)}% dos tocados); {pt(nao_toc)} não tocados")
med_24 = med24[1]
out.append(f"  medidas de 2024 (= linhas do Parquet, verificação (e) do 23): {pt(med_24)} de {pt(linhas01)} "
           f"({pt(100 * med_24 / linhas01, 2)}%)")
confere("medidas de 2024 (23) = linhas de 2024 (02_por_ano.csv)", med_24, l24)
p24 = um("22_preparar_b2_2024.txt", r"^Tempo total: ([\d.]+) s")
out.append(f"  preparação (22): só 2024 {pt(p24, 1)} s; B2 inteiro {pt(prep_aqui, 1)} s")

out.append("")
out.append("== C2. Carga incremental de 2024 (F1) vs recarga de tudo (insert_many) — mesma máquina, snappy")
snappy = ["23_carregar_faostat_trade_snappy.txt", "23_carregar_t39_medicao_2.txt", "23_carregar_t39_medicao_3.txt"]
c1 = [tempos(f)[0] for f in snappy]
c2 = [tempos(f)[1] for f in snappy]
direta = tempos("23_carregar_t39_todos.txt")
confere("a carga direta (t39_todos) é uma só corrida", len(direta), 1)
d_esc, d_tot = direta[0]
c1_esc, c1_tot = statistics.median(x[0] for x in c1), statistics.median(x[1] for x in c1)
c2_esc, c2_tot = statistics.median(x[0] for x in c2), statistics.median(x[1] for x in c2)
out.append(f"  carga 1 (1986–2023, insert_many), mediana de 3: escrita {pt(c1_esc, 1)} s, total {pt(c1_tot, 1)} s "
           f"({pt((b2_total - cria) / c1_esc)} docs/s na escrita)")
out.append(f"  carga 2 (2024, F1), mediana de 3: escrita {pt(c2_esc, 1)} s, total {pt(c2_tot, 1)} s "
           f"({pt(toc / c2_esc)} docs/s na escrita) — as 3 corridas com --conferir-estado (verificação a mais)")
out.append(f"  carga direta 1986–2024 (insert_many numa base vazia), 1 corrida: escrita {pt(d_esc, 1)} s, "
           f"total {pt(d_tot, 1)} s ({pt(b2_total / d_esc)} docs/s na escrita)")
out.append(f"  incremental vs recarga: total {pt(c2_tot, 1)} vs {pt(d_tot, 1)} s ({pt(100 * (c2_tot / d_tot - 1), 1)}%); "
           f"escrita {pt(c2_esc, 1)} vs {pt(d_esc, 1)} s (×{pt(c2_esc / d_esc, 2)}) com "
           f"{pt(100 * toc / b2_total, 1)}% dos documentos")
out.append(f"  por documento na escrita: F1 {pt(c2_esc / toc * 1e6, 1)} µs vs insert_many "
           f"{pt(d_esc / b2_total * 1e6, 1)} µs (×{pt((c2_esc / toc) / (d_esc / b2_total), 1)})")

out.append("")
out.append("== C3. Cargas finais (zstd) nas duas máquinas — ver A4; retomas (B2 inteiro, aqui)")
ret_c = um("23_carregar_t39_teste_retoma.txt", r"^lidos 3,264,379 documentos; criados ([\d,]+), modificados 0")
ret_s = um("23_carregar_t39_teste_servidor.txt", r"^lidos 3,264,379 documentos; criados ([\d,]+), modificados 0")
lidos_falha = um("23_carregar_t39_teste_retoma.txt", r"FALHA SIMULADA \(os\._exit\) depois de ([\d,]+) documentos lidos")
lidos_serv = um("23_carregar_t39_teste_servidor.txt", r"LIGAÇÃO PERDIDA no bloco 142 .*; lidos ([\d,]+) documentos")
for nome, n, crit in [("23_carregar_t39_teste_retoma.txt", ret_c, lidos_falha),
                      ("23_carregar_t39_teste_servidor.txt", ret_s, lidos_serv)]:
    conf = um(nome, r"^Carga 1 terminada e conferida: criados ([\d,]+), alterados 0")
    out.append(f"  {nome}: falha depois de {pt(crit)} lidos; a retoma (F1) cria {pt(n)}; "
               f"carga terminada e conferida com {pt(conf)} documentos; já estavam {pt(conf - n)}")
    confere(f"{nome}: carga conferida = documentos de 1986–2023", conf, b2_total - cria)

# ===================================== D. Veracidade ===========================================================
out.append("")
out.append("######## D. Veracidade")
perf = ler("02_perfil.txt")
fl = {m[0]: (int(m[1]), float(m[2])) for m in re.findall(r"^\s+([AEIX])\s+[A-Za-z ]+?\s+(\d+)\s+([\d.]+)$", perf,
                                                         flags=re.M)}
confere("flags A+E+I+X = linhas", sum(v[0] for v in fl.values()), int(linhas01))
nao_a = sum(v[0] for k, v in fl.items() if k != "A")
out.append(f"== D1. Flags (02_perfil.txt): " + "; ".join(f"{k} {pt(v[1], 2)}%" for k, v in fl.items())
           + f"; não A {pt(nao_a)} linhas ({pt(100 * nao_a / linhas01, 2)}%)")
ent = ler("16_esquema_campos.txt")
dist = re.findall(r"^\s+(\d)\s+(\d)\s+(\d+)$", ent.split("== Flags distintas dentro da mesma entrada de ano")[1]
                  .split("==")[0], flags=re.M)
n_ent = sum(int(x[2]) for x in dist)
n_dif = sum(int(x[2]) for x in dist if int(x[1]) > 1)
confere("entradas de ano (16) = linhas de valor (03)", n_ent, val)
out.append(f"  entradas de ano com flags diferentes entre medidas: {pt(n_dif)} de {pt(n_ent)} "
           f"({pt(100 * n_dif / n_ent, 2)}%)")
# o rácio calcula-se com as contagens (as percentagens do 16 estão arredondadas a 3 casas: 0,001% no valor)
n_t = sum(int(x) for x in re.findall(r"^\s+t\s+[AEIX]\s+(\d+)\s+[\d.]+$", ent, flags=re.M))
n_v = sum(int(x) for x in re.findall(r"^\s+valor\s+[AEIX]\s+(\d+)\s+[\d.]+$", ent, flags=re.M))
fi_t = um("16_esquema_campos.txt", r"^\s+t\s+I\s+(\d+)\s+[\d.]+$")
fi_v = um("16_esquema_campos.txt", r"^\s+valor\s+I\s+(\d+)\s+[\d.]+$")
confere("medidas em t (16) = linhas em t (02_elementos_unidades.csv)", n_t, por_unidade["t"])
confere("medidas de valor (16) = linhas de valor (03)", n_v, val)
out.append(f"  flag I: {pt(fi_t)} de {pt(n_t)} toneladas ({pt(100 * fi_t / n_t, 3)}%) vs {pt(fi_v)} de {pt(n_v)} "
           f"valores ({pt(100 * fi_v / n_v, 4)}%): ×{pt((fi_t / n_t) / (fi_v / n_v))}")
out.append("")
out.append("== D2. Quantidades não inteiras (02_perfil.txt; a nota TM_e.pdf diz arredondadas à tonelada)")
for m in re.findall(r"^(Export|Import) quantity\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)$", perf, flags=re.M):
    out.append(f"  {m[0]}: {pt(float(m[2]))} de {pt(int(m[1]))} não inteiros ({pt(float(m[3]), 2)}%); "
               f"entre 0 e 1: {pt(float(m[4]))}")
out.append("")
out.append(f"== D3. 2024 incompleto: {d24} declarantes vs {d23} em 2023 ({pt(d23 - d24)} a menos, "
           f"{pt(100 * (d24 / d23 - 1), 1)}%)")

# ---------------------------------------------------------------------------------------------------------------
out.append("")
if falhas:
    out.append(f"FALHAS ({len(falhas)}):")
    out += [f"  - {f}" for f in falhas]
else:
    out.append("Todas as conferências ok; todos os valores encontrados uma só vez.")
OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
sys.exit(1 if falhas else 0)
