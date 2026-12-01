"""Quanto pesam os nomes (país, produto) repetidos em cada registo? Base para decidir embeber vs referenciar.

Mede, sobre as 52 M linhas: bytes (UTF-8) dos nomes de declarante, parceiro e produto, total e por linha,
e o tamanho das tabelas de referência se os nomes ficassem numa coleção à parte.
Não inclui o overhead do BSON (nomes de campos, tipos) — só o conteúdo dos textos.

Uso: .venv/bin/python analises/11_custo_nomes.py
Saída: resultados/11_custo_nomes.txt
"""
import os
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "11_custo_nomes.txt")

con = duckdb.connect()
con.execute(f"CREATE VIEW t AS SELECT * FROM read_parquet('{PQ}')")
n, rep, par, ite = con.execute("""SELECT count(*), sum(strlen(reporter)), sum(strlen(partner)), sum(strlen(item))
                                  FROM t""").fetchone()
ref = con.execute("""SELECT
   (SELECT sum(strlen(n)) FROM (SELECT DISTINCT reporter AS n FROM t UNION SELECT DISTINCT partner FROM t)),
   (SELECT sum(strlen(item)) FROM (SELECT DISTINCT item FROM t))""").fetchone()

mb = lambda b: b / 1024 ** 2
out = [
    "== Custo dos nomes repetidos (só o texto, sem overhead BSON)",
    f"Linhas: {n:,}",
    f"Nomes de declarante: {mb(rep):,.0f} MiB ({rep / n:.1f} bytes/linha)",
    f"Nomes de parceiro:   {mb(par):,.0f} MiB ({par / n:.1f} bytes/linha)",
    f"Nomes de produto:    {mb(ite):,.0f} MiB ({ite / n:.1f} bytes/linha)",
    f"Total dos nomes:     {mb(rep + par + ite):,.0f} MiB ({(rep + par + ite) / n:.1f} bytes/linha)",
    "",
    "== Se os nomes ficassem em coleções à parte (uma vez cada)",
    f"Países (nomes distintos): {ref[0]:,} bytes",
    f"Produtos (nomes distintos): {ref[1]:,} bytes",
]
open(OUT, "w").write("\n".join(out) + "\n")
print("\n".join(out))
