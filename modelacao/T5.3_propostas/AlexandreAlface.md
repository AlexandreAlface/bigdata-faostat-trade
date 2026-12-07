# T5.3 — A mesma consulta com e sem índice (`explain("executionStats")`) — nota de AlexandreAlface (Issue #37)

Modo leve: AlexandreAlface faz sozinho; mppc-dev revê o PR (só números e código). Sem pergunta ★ — não há decisão nova
(os 4 índices ficam como na D10, revisão T3.11); há uma proposta do tutor no fim, confirmada por AlexandreAlface ("sim, todas").

**Já decidido (não se reabre):** D10 revisão T3.11 (4 índices; `{years.year}` e `{years.load_id}` rejeitados; ponto 6 =
fronteira T3.13/T5.3); D12 revisão T3.13 (consultas só com `find`/`countDocuments`/`distinct`; ponto 4 = candidatos C1, C4,
C9 para aqui).

**Evidência:**
- já medido, não repetido: `resultados/26_indices_faostat_trade.txt` (script 26, T3.11; P1a, P1b, P2, `{years.year}`);
- novo: `analises/29_desempenho.py` → `resultados/29_desempenho_faostat_trade.txt` (MongoDB 8.0.38, esta máquina, 31 GB,
  cache 15.380 MiB; `faostat_trade` **só lida**, nenhuma base temporária; 79 s). A mesma consulta do script 28, uma vez com o
  plano que o MongoDB escolhe e outra com o `COLLSCAN` forçado (`hint: {$natural: 1}`); mediana de 5 depois de 1 corrida de
  aquecimento, variantes alternadas; **7 conferências iguais** (as duas variantes devolvem os mesmos códigos e o número do 28).

Tempos indicativos (cache quente, uma máquina). Os da tabela são os da corrida gravada.

## Tabela com/sem índice

`trade_flows`: 3.319.673 documentos. "Com" = plano escolhido pelo MongoDB; "sem" = `COLLSCAN`.

| Consulta | Operação | Com índice: plano · docs examinados · ms | Sem índice: docs examinados · ms | Resultado | Fonte |
|---|---|---|---|---|---|
| **C4** azeite exportado, bloco 2018–2023 (P2, um produto) | `distinct` | `IXSCAN(flow_item)` · **6.074** · **16** | 3.319.673 · **2.280** | índice **147×** mais rápido | 29 |
| **P1a** cereais importados 2016–2023 (todos os declarantes) | `$match` da agregação | `IXSCAN(flow_item)` · 42.587 · 362 (agregação) | 3.319.673 · 2.460 (agregação) | índice **6,8×** mais rápido | 26 (cópia; índice criado vs não) |
| **C1** declarantes de Import em 2019 (P1, painel) | `distinct` | `IXSCAN(flow_item)` · 1.742.699 (52,5%) · **4.055** | 3.319.673 · **2.312** | índice **1,75× mais lento** | 29 |
| P1b cereais só no painel (130 declarantes), índices de antes | `$match` da agregação | `IXSCAN(declarante_flow)` · 1.438.965 · 2.755 | 3.319.673 · 2.499 | índice 10% mais lento | 26 |
| P1a com `{years.year}` (candidato rejeitado) | `$match` da agregação | `IXSCAN(anos, multikey)` · 2.140.795 (8,6 M chaves) · 8.163 | 3.319.673 · 2.460 | índice **3,3× mais lento** | 26 |
| **C9** declarantes com 2024 | `distinct` | — (não há índice nos anos) | 3.319.673 · **2.625** | só o custo de ler tudo | 29 |

Factos medidos que explicam a tabela (script 29):
- Na C1 e na C4 o `explain` mostra **0 planos rejeitados**: o `flow_item` foi o único plano candidato. Com o índice
  disponível, o planeador não comparou com o `COLLSCAN` — só se vê o `COLLSCAN` com o `hint`.
- A C1 usa só o prefixo `flow` do `{flow, item_code}` (não filtra por produto): lê 1.742.699 entradas do índice e vai
  buscar 1.742.699 documentos para devolver 547.175 (31%) — mais tempo do que ler os 3.319.673 seguidos.
- A C4 filtra pelas duas chaves do índice: 6.074 documentos (0,18%).

Dedução (não medida): ler 52% dos documentos pela ordem do índice obriga a saltar pela coleção, documento a documento; o
`COLLSCAN` lê tudo por ordem. É o que a G42 diz (*"some queries may perform faster without indexes"* quando se lê uma
parte grande da coleção). A C1 corre 8 vezes no script 28 (um `distinct` por ano); se cada ano custar como 2019, são
~32 s com o índice contra ~18 s sem ele — **dedução**, só 2019 foi medido.

## O que vai para o relatório (proposta do tutor — **confirmada** por AlexandreAlface, 2026-12-07: "sim, todas")

1. **Exemplo principal: C4** — é uma consulta da Fase 1 (`distinct`, sem agregação), a mesma consulta na mesma coleção, só
   muda o `hint`; 6.074 vs 3.319.673 documentos examinados, 16 vs 2.280 ms. Mostrar as duas saídas do `explain`
   (`IXSCAN` → `FETCH`, e `COLLSCAN`), `totalKeysExamined`, `totalDocsExamined`, `nReturned`, `executionTimeMillis`.
2. **P1a (script 26)** como a medição que justificou criar o `flow_item` (D10, revisão T3.11): 6,8×, custo de 21,2 MiB e
   +7,5% a inserir. Muda a ordem da D10 revisão T3.11, ponto 6 (lá a P1a era o exemplo principal): a C4 é mais simples de
   mostrar e não usa `aggregate()`.
3. **Contra-exemplo: C1** (mais `{years.year}` numa linha) — um índice que serve um filtro pouco seletivo (52,5%) deixa a
   consulta mais lenta, e o MongoDB 8.0 escolhe-o na mesma (único candidato). Liga à G41/G42.
4. **C9** numa frase: sem índice nos anos, cada consulta por ano lê a coleção inteira (~2,6 s); o índice foi rejeitado
   porque deixava P1 e P2 mais lentas (3,3× e +45%) — aceita-se o `COLLSCAN` numa consulta de controlo.
5. **Não se muda código:** não se põe `hint: {$natural: 1}` na C1 do 28. Porquê: o `hint` fixa o plano para sempre — se o
   filtro mudar (ex.: um ano com poucos declarantes) ou os dados crescerem, o plano fixado pode passar a ser o pior; e a C1
   é uma consulta de controlo que corre uma vez por release. Fica registado como facto.

Ressalva: uma máquina (31 GB, toda a coleção na cache). Na máquina de 8 GB (mppc-dev) a coleção pode não caber na cache
(3.543 MiB vs 2.249,8 MiB de BSON + índices) — se houver tempo, o 29 corre lá com `--sufixo _mppc-dev` (~1–2 min).

*Correção (2026-12-07, T5.2 — erro do tutor, apontado por AlexandreAlface):* a frase acima ("a coleção pode não caber na
cache") não é sustentada pelos números que cita: 2.249,8 MiB de dados (BSON) + 160,6 MiB de índices (4 índices, esta
máquina) = **2.410,4 MiB < 3.543 MiB** de cache na máquina de mppc-dev (com os 3 índices que ele mediu, 139,5 MiB: 2.389,3
MiB). O que foi medido lá: cache do WiredTiger com 2.734 de 3.543 MiB ocupados no fim da carga 2
(`resultados/23_carregar_faostat_trade_mppc-dev.txt`). Se a coleção inteira fica na cache durante as consultas do 29 **não
foi medido** — dedução: a cache guarda as páginas descomprimidas num formato próprio, por isso a soma do BSON é uma
aproximação, não uma garantia. Correr o 29 lá continua a ser a forma de o saber.
