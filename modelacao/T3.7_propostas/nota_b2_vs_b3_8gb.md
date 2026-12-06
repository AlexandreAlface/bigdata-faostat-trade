# Nota de referência para o relatório (T3.7 / T5.1) — Preparação B2 vs B3 em 8 GB vs 31 GiB de RAM

Registo estruturado do achado experimental obtido ao correr `analises/20_factos_preparacao.py` nas duas máquinas do grupo (2026-12-06), para uso nas secções de **preparação dos dados (T3.7)** e **desempenho/escalabilidade (T5.1)** do relatório da Fase 1.

- **Evidência máquina 1 (31 GiB RAM, 20 CPUs, Linux, MongoDB 8.0.38, `memory_limit=12GB`):** `resultados/20_factos_preparacao.txt`
- **Evidência máquina 2 (8 GB RAM, 12 CPUs lógicas, Windows, MongoDB 8.0.23, `DUCKDB_MEMORY_LIMIT=4GB`):** `resultados/20_factos_preparacao_mppc-dev.txt`

---

## 1. Comparação medida (B2 inteiro: 52.410.630 linhas → 3.319.673 documentos / 26.313.458 entradas de ano)

| Passo | Máquina 1 (31 GiB, `12GB`) | Máquina 2 (8 GB, `4GB`) | Resultado |
|---|---:|---:|---|
| **Parte A** (limpeza/contagens) | idêntico | idêntico | 0 divergências (`52.410.630` linhas) |
| **B1** DuckDB: linhas → documento + ano (`26.313.458` linhas) | `2,4 s` | `36,7 s` | Passou em ambas |
| **B2** `ORDER BY` no DuckDB + ciclo streaming em Python (`to_arrow_reader`) | `51,2 s` | `203,8 s` | **Passou em ambas** (`3.319.673` docs) |
| **B3** DuckDB agrupa em listas (`list(struct_pack(...) ORDER BY y)`) + Python converte | `8,8 s + 27,9 s = 36,7 s` | **FALHOU (`OutOfMemoryException`, `3.7 GiB / 3.7 GiB`)** | Só corre com mais RAM |
| **Parte C** (amostra 1%: C1, F0, F1, F2, C3, C4 no MongoDB) | idêntico (`1,36 s` F1 1.ª / `0,74 s` 2.ª) | idêntico (`3,52 s` F1 1.ª / `2,02 s` 2.ª) | 0 divergências nas contagens |

---

## 2. Porquê a diferença (explicação técnica para o relatório)

- **Na abordagem B3:** a agregação `list(struct_pack(y, v, fv, t, ft, cab, fcab, no, fno) ORDER BY y) GROUP BY r, p, i, s` obriga o DuckDB a acumular em memória todos os 3.319.673 grupos com listas aninhadas de structs (26,3 M entradas) durante a hash-agregação. Com `memory_limit='12GB'` (31 GiB RAM) termina em `8,8 s` + `27,9 s` em Python (`36,7 s` no total), sendo mais rápida do que B2 (`51,2 s`). Porém, com `DUCKDB_MEMORY_LIMIT=4GB` (portátil de 8 GB), excede o limite de memória e aborta com `OutOfMemoryException` (além de o script não definir `preserve_insertion_order=false` nem reduzir `threads`, como o próprio erro do DuckDB sugere).
- **Na abordagem B2:** o DuckDB ordena as 26,3 M linhas por `(r, p, i, s, y)` (operação que faz *spill* eficiente para disco quando necessário) e entrega-as ao Python em blocos de 1 milhão via `to_arrow_reader(1_000_000)`, onde o agrupamento mantém em memória apenas **um documento de cada vez** (`resto_doc` no limite do bloco). É mais lenta (`51,2 s` / `203,8 s`), mas tem **consumo de memória limitado e previsível** — corre de forma reprodutível em ambas as máquinas do grupo.

---

## 3. Conclusão prática para a T3.7 e para o relatório

1. **Trade-off velocidade vs. portabilidade/memória:** escolher uma estratégia de preparação apenas pelo tempo medido numa máquina com 31 GiB RAM (B3) tornaria o pipeline **irreprodutível** num portátil de 8 GB RAM.
2. **Ligação ao V de Volume (Big Data):** mesmo depois de comprimido em Parquet (`404 MiB`), o agrupamento de 52,4 M linhas em 3,3 M documentos compostos já exige processamento em *streaming* / memória limitada em hardware modesto — evidência concreta para justificar arquitetura Big Data e desenho cuidadoso da preparação.
3. **Implicação para o ficheiro intermédio (secção 2 da T3.7):** se existir um ficheiro intermédio em Parquet entre preparação e carga, o formato **B1** (`261,7 MiB`, uma linha por documento + ano) evita a falha de memória da B3 em máquinas de 8 GB.
