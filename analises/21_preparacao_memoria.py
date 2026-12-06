"""Preparação do B2 com memória limitada (T3.7, achado de mppc-dev: a variante B3 do script 20 — o DuckDB agrupa em
listas — falhou por falta de memória com DUCKDB_MEMORY_LIMIT=4GB numa máquina de 8 GB).

Cada variante corre num processo à parte (para medir o pico de memória de cada uma), com o mesmo limite do DuckDB
(variável DUCKDB_MEMORY_LIMIT; por omissão 4GB, o da máquina de mppc-dev), e escreve o B2 inteiro num Parquet
intermédio, com os tipos da D12 (valor/cabeças/No inteiros, t double, flag A -> nula):
  V0  como o script 20: tabela "documento + ano" materializada em memória, depois agrupar em listas (ORDER BY y);
  V1  agrupar em listas direto do Parquet de origem (sem tabela materializada), ORDER BY y dentro da lista;
  V2  V1 + SET preserve_insertion_order = false (sugestão do erro do DuckDB);
  V3  V2 sem ORDER BY dentro da lista (a D11 não obriga a ordem dos anos);
  V4  V2 + SET threads = 4;
  V5  sem agrupar: as linhas "documento + ano" ordenadas por documento (o formato B1 que mppc-dev propõe);
  V6  DuckDB ordena e entrega em blocos; o Python agrupa um documento de cada vez e escreve com pyarrow
      (o caminho B2 do script 20, que passou nas duas máquinas).
Mede: terminou ou não (erro), tempo, pico de memória do processo, tamanho do ficheiro, nº de documentos e de anos.
Pico de memória: `resource` (Linux/macOS); no Windows usa `psutil` se existir (senão "n/d").

Uso: .venv/bin/python analises/21_preparacao_memoria.py   (sem MongoDB; ~10 min; ficheiros temporários apagados)
Saída: resultados/21_preparacao_memoria.txt
"""
import datetime
import json
import os
import subprocess
import sys
import tempfile
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet").replace("\\", "/")
OUT = os.path.join(BASE, "resultados", "21_preparacao_memoria.txt")
LIMITE = os.environ.get("DUCKDB_MEMORY_LIMIT", "4GB")
MiB = 1024 * 1024

# uma linha por documento + ano, com os tipos e as flags da D12 (flag A -> nula)
LINHAS = f"""
  SELECT reporter_code AS r, partner_code AS p, item_code AS i, split_part(element, ' ', 1) AS s, year::INTEGER AS y,
    max(value) FILTER (WHERE unit = '1000 USD')::BIGINT AS v,
    nullif(max(flag) FILTER (WHERE unit = '1000 USD'), 'A') AS fv,
    max(value) FILTER (WHERE unit = 't')::DOUBLE AS t,
    nullif(max(flag) FILTER (WHERE unit = 't'), 'A') AS ft,
    coalesce(max(value) FILTER (WHERE unit = 'An'), 1000 * max(value) FILTER (WHERE unit = '1000 An'))::BIGINT AS cab,
    nullif(coalesce(max(flag) FILTER (WHERE unit = 'An'), max(flag) FILTER (WHERE unit = '1000 An')), 'A') AS fcab,
    max(value) FILTER (WHERE unit = 'No')::BIGINT AS no,
    nullif(max(flag) FILTER (WHERE unit = 'No'), 'A') AS fno
  FROM read_parquet('{PQ}') GROUP BY ALL"""
CAMPOS = "y, v, fv, t, ft, cab, fcab, no, fno"


def listas(origem, ordem=True):
    return (f"SELECT r, p, i, s, list(struct_pack({CAMPOS}){' ORDER BY y' if ordem else ''}) AS anos "
            f"FROM ({origem}) GROUP BY r, p, i, s")


VARIANTES = {
    "V0": "como o script 20: tabela materializada + listas (ORDER BY y)",
    "V1": "listas direto do Parquet (ORDER BY y)",
    "V2": "V1 + preserve_insertion_order=false",
    "V3": "V2 sem ORDER BY na lista",
    "V4": "V2 + threads=4",
    "V5": "linhas documento + ano ordenadas (formato B1)",
    "V6": "DuckDB ordena, Python agrupa e escreve (pyarrow)",
}


def pico_mib():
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


def filho(var, destino, tmpdir):
    import duckdb
    con = duckdb.connect()
    con.execute(f"SET memory_limit='{LIMITE}'")
    con.execute(f"SET temp_directory='{tmpdir.replace(chr(92), '/')}'")
    if var in ("V2", "V3", "V4", "V5", "V6"):
        con.execute("SET preserve_insertion_order=false")
    if var == "V4":
        con.execute("SET threads=4")
    dest = destino.replace("\\", "/")
    t0 = time.time()
    if var == "V0":
        con.execute("CREATE TABLE e AS " + LINHAS)
        con.execute(f"COPY ({listas('SELECT * FROM e')}) TO '{dest}' (FORMAT parquet)")
    elif var in ("V1", "V2", "V4"):
        con.execute(f"COPY ({listas(LINHAS)}) TO '{dest}' (FORMAT parquet)")
    elif var == "V3":
        con.execute(f"COPY ({listas(LINHAS, ordem=False)}) TO '{dest}' (FORMAT parquet)")
    elif var == "V5":
        con.execute(f"COPY ({LINHAS} ORDER BY r, p, i, s, y) TO '{dest}' (FORMAT parquet)")
    elif var == "V6":
        import pyarrow as pa
        import pyarrow.parquet as pq
        cols = ["r", "p", "i", "s"] + CAMPOS.split(", ")
        tipo_ano = pa.struct([("y", pa.int32()), ("v", pa.int64()), ("fv", pa.string()), ("t", pa.float64()),
                              ("ft", pa.string()), ("cab", pa.int64()), ("fcab", pa.string()), ("no", pa.int64()),
                              ("fno", pa.string())])
        esquema = pa.schema([("r", pa.int32()), ("p", pa.int32()), ("i", pa.int32()), ("s", pa.string()),
                             ("anos", pa.list_(tipo_ano))])
        escritor = pq.ParquetWriter(destino, esquema)
        buf = {k: [] for k in ("r", "p", "i", "s", "anos")}

        def despeja():
            escritor.write_table(pa.table(buf, schema=esquema))
            for k in buf:
                buf[k].clear()

        chave_atual, anos = None, []
        leitor = con.sql(f"SELECT * FROM ({LINHAS}) ORDER BY r, p, i, s, y").to_arrow_reader(1_000_000)
        for bloco in leitor:
            d = bloco.to_pydict()
            for j in range(bloco.num_rows):
                chave = (d["r"][j], d["p"][j], d["i"][j], d["s"][j])
                if chave != chave_atual:
                    if chave_atual is not None:
                        for k, x in zip(("r", "p", "i", "s"), chave_atual):
                            buf[k].append(x)
                        buf["anos"].append(anos)
                        if len(buf["r"]) == 200_000:
                            despeja()
                    chave_atual, anos = chave, []
                anos.append({c: d[c][j] for c in cols[4:]})
        for k, x in zip(("r", "p", "i", "s"), chave_atual):
            buf[k].append(x)
        buf["anos"].append(anos)
        despeja()
        escritor.close()
    t = time.time() - t0
    if var == "V5":
        n = con.execute(f"SELECT count(DISTINCT (r, p, i, s)), count(*) FROM '{dest}'").fetchall()[0]
    else:
        n = con.execute(f"SELECT count(*), sum(len(anos)) FROM '{dest}'").fetchall()[0]
    print(json.dumps({"ok": True, "s": t, "pico": pico_mib(), "mib": os.path.getsize(destino) / MiB,
                      "docs": n[0], "anos": int(n[1])}))


if __name__ == "__main__":
    if len(sys.argv) == 4:
        filho(*sys.argv[1:])
        sys.exit(0)
    out = []

    def p(s=""):
        out.append(s)
        print(s, flush=True)

    import duckdb
    p(f"Corrido em {datetime.date.today().isoformat()}; DuckDB {duckdb.__version__}; DUCKDB_MEMORY_LIMIT={LIMITE}; "
      f"{os.cpu_count()} CPUs; {sys.platform}")
    p("Esperado: 3.319.673 documentos e 26.313.458 anos (script 12/20).\n")
    p(f"{'var.':<5} {'descrição':<52} {'resultado':<11} {'tempo (s)':>10} {'pico (MiB)':>11} {'ficheiro (MiB)':>15} "
      f"{'documentos':>11} {'anos':>12}")
    with tempfile.TemporaryDirectory(prefix="t37_mem_") as tmp:
        for var, desc in VARIANTES.items():
            destino = os.path.join(tmp, f"{var}.parquet")
            spill = os.path.join(tmp, f"spill_{var}")
            os.makedirs(spill)
            r = subprocess.run([sys.executable, os.path.abspath(__file__), var, destino, spill],
                               capture_output=True, text=True, encoding="utf-8")
            linha = [x for x in r.stdout.splitlines() if x.startswith("{")]
            if r.returncode == 0 and linha:
                d = json.loads(linha[-1])
                pico = f"{d['pico']:,.0f}" if d["pico"] else "n/d"
                p(f"{var:<5} {desc:<52} {'ok':<11} {d['s']:>10.1f} {pico:>11} {d['mib']:>15,.1f} "
                  f"{d['docs']:>11,} {d['anos']:>12,}")
            else:
                erro = (r.stderr.strip().splitlines() or ["?"])
                erro = next((x for x in erro if "Error" in x or "Exception" in x), erro[-1])
                p(f"{var:<5} {desc:<52} {'FALHOU':<11}  {erro[:150]}")
            if os.path.exists(destino):
                os.remove(destino)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
