# T3.7 — Comparação das propostas (AlexandreAlface vs mppc-dev)

Feita pelo tutor (IA) a pedido de AlexandreAlface (2026-12-06). Compara `AlexandreAlface.md` (16 respostas, D12 em
análise) com o que mppc-dev entregou na branch `t3.7-preparacao-mppc-dev` (commit 9c52068):
`nota_b2_vs_b3_8gb.md` e `resultados/20_factos_preparacao_mppc-dev.txt` (o script 20, 1.ª versão, corrido na
máquina dele). **mppc-dev não respondeu às 16 perguntas** (não há `mppc-dev.md`): a comparação cobre só o que a nota
trata — o formato do ficheiro intermédio e onde se agrupa (D12, pontos 3 e 4). Evidência nova: script 21
(`resultados/21_preparacao_memoria.txt`).

---

## 1. Coincidências (as duas máquinas dão os mesmos números)

- Parte A (limpeza) e parte C (C1, F0, F1, F2, C3, C4): **0 divergências** nas contagens entre as duas máquinas
  (Linux 31 GiB / MongoDB 8.0.38 e Windows 8 GB / MongoDB 8.0.23 — esta reportada por mppc-dev). Os factos em que a
  D12 assenta (F1 idempotente, F0 e F2 duplicam, `insert_many` recusa tudo na 2.ª corrida, o validador recusa `null`)
  **reproduzem-se** noutra máquina e noutra versão do MongoDB.
- Tempos: a máquina de mppc-dev é 2,6–15× mais lenta (B1 2,4 → 36,7 s; B2 51,2 → 203,8 s; F1 1,36 → 3,52 s). As
  conclusões (qual forma é mais rápida) não mudam.

## 2. Divergência: o ficheiro intermédio e onde se agrupa

| | AlexandreAlface (D12, pontos 3–4) | mppc-dev (nota, secção 3) |
|---|---|---|
| Intermédio | Parquet com os **documentos já agrupados** (B3 do script 20), 202,6 MiB | Parquet com as **linhas "documento + ano"** (B1), 261,7 MiB |
| Quem agrupa | o DuckDB, na preparação | o Python, a ler as linhas ordenadas (como B2 do script 20) |
| Porquê | B3 mais rápida: 9,2 + 28,1 s vs 52,3 s (máquina de 31 GiB) | **B3 falhou por falta de memória com 4 GB** (OutOfMemoryException); B2 passou nas duas máquinas |

**mppc-dev encontrou um erro contra os dados na proposta de AlexandreAlface:** a D12 escolheu a B3 pelo tempo medido
numa só máquina, e ela não corre na outra máquina do grupo. É exatamente o risco que a nota aponta.

## 3. O que o script 21 acrescenta (máquina de AlexandreAlface com `DUCKDB_MEMORY_LIMIT=4GB`)

Cada variante escreve o B2 inteiro num Parquet intermédio, com os tipos da D12 (flag A → nula), num processo à parte:

| Var. | O quê | Resultado | Tempo | Pico de memória | Ficheiro |
|---|---|---|---:|---:|---:|
| V0 | como o script 20 (tabela em memória + listas com `ORDER BY y`) | **falhou** (OOM, 3,7/3,7 GiB) | — | — | — |
| V1 | listas direto do Parquet, `ORDER BY y` | **falhou** (OOM) | — | — | — |
| V2 | V1 + `preserve_insertion_order=false` (sugestão do erro) | **falhou** (OOM) | — | — | — |
| V4 | V2 + `threads=4` (sugestão do erro) | **falhou** (OOM) | — | — | — |
| **V3** | V2 **sem `ORDER BY` dentro da lista** | ok | 12,8 s | 4.011 MiB | 209,1 MiB |
| **V5** | linhas "documento + ano" ordenadas (proposta de mppc-dev) | ok | 4,8 s | 4.095 MiB | 158,2 MiB |
| V6 | DuckDB ordena, Python agrupa e escreve (pyarrow) | ok | 49,9 s | 5.333 MiB | 154,9 MiB |

Todas as que terminaram têm 3.319.673 documentos e 26.313.458 anos.

- A V0 falha aqui com 4 GB como na máquina de mppc-dev: o limite do DuckDB reproduz o problema.
- **A causa é o `ORDER BY y` dentro da lista**, não agrupar no DuckDB: com ele falham V0, V1, V2 e V4 (nem as duas
  sugestões do erro chegam); sem ele (V3) passa em 12,8 s. Dedução: ordenar dentro de cada grupo obriga a guardar as
  listas antes de as ordenar. A D11 (ponto 6) já diz que **`years` não tem ordem obrigatória**.
- O pico de memória fica perto do limite em todas (o DuckDB usa o que lhe dão); a V6 passa-o (5,3 GiB), porque o
  Python guarda os seus objetos fora do limite do DuckDB. Numa máquina de 8 GB, essa é a mais arriscada (dedução).
- **Não medido na máquina de mppc-dev:** se a V3 e a V5 passam lá. É preciso que ele corra o script 21.

## 4. Para decidir (o melhor de cada um)

Proposta do tutor, para o grupo decidir:
- **Fica de mppc-dev:** a regra **"escolher pela máquina mais fraca do grupo, não pela mais rápida"** e o teste com
  4 GB como condição. Vai para o relatório (T3.7 e T5.1: Volume — a nota de mppc-dev, secção 3, ponto 2).
- **Formato do intermédio — duas opções que passam com 4 GB:**
  - **V3** (documentos agrupados no DuckDB, sem ordenar os anos): mantém a D12 — a preparação agrupa (como diz a Issue
    #19) e o carregador só omite nulos, por isso a T3.9 mede só a carga. 12,8 s. Custo: os anos ficam por ordem
    qualquer dentro de cada documento (permitido pela D11; o carregador pode ordená-los documento a documento se
    quiserem ler os documentos à mão — não medido).
  - **V5** (linhas ordenadas, mppc-dev): a mais rápida e mais pequena (4,8 s, 158,2 MiB), mas **o agrupamento passa
    para o carregador** (~50 s aqui, ~204 s na máquina de mppc-dev, no B2 do script 20) e entra no tempo da carga da
    T3.9 — o que a D12 (ponto 2) quis separar.
  - Inclinação do tutor: **V3**, pelo argumento da T3.9; confirmar primeiro que passa na máquina de mppc-dev.
- **O resto da D12** (nomes, F1, `insert_many`, *soft delete*, `loads`, verificações) não tem proposta de mppc-dev
  para comparar: ou ele responde às 16 perguntas, ou revê a D12 no PR da `t3.7-final`.

| # | Decisão | AlexandreAlface | mppc-dev | Estado |
|---|---|---|---|---|
| 1 | Formato do intermédio: V3 ou V5? | **V3** | acompanhou a decisão neste chat (segundo AlexandreAlface) | ✔ V3 (2026-12-06) |
| 2 | mppc-dev responde às 16 perguntas, ou revê a D12 no PR? | — | não faz proposta própria: ajudou a decidir neste chat (segundo AlexandreAlface); revê no PR | ✔ D12 decidida pelo grupo |

## 5. Depois da decisão (script 22 — o script de preparação, com a V3)

- B2 inteiro com `DUCKDB_MEMORY_LIMIT=4GB`: 21,3 s, pico 4,3 GiB; com **3GB** também passa (25,6 s, pico 3,6 GiB);
  com 2GB falha (OOM) — `resultados/22_margem_memoria.txt`. Folga de 1 GB abaixo do limite da máquina de mppc-dev
  (dedução: deve passar lá; **não medido lá**).
- Teste rápido (não guardado em `resultados/`; o formal é a T3.8): o subconjunto de Portugal (32.971 documentos) e as
  coleções de referência entram no MongoDB com os validadores da D11 sem nenhuma recusa, depois de omitir os nulos e
  acrescentar `load_id` — o que o carregador vai fazer.
