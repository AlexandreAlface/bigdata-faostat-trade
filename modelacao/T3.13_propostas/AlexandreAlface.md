# T3.13 — Proposta de AlexandreAlface: consultas de demonstração (Read) com os filtros de P1, P2 e P3 (Issue #25)

AlexandreAlface faz a secção 3 sozinho; mppc-dev faz a secção 4 e **revê o PR** (divisão de 2026-12-07). Não há proposta
paralela para comparar.

**Formato pedido por AlexandreAlface:** primeiro os factos; depois **só as perguntas ★** (as que mudam código ou uma
decisão — respondes tu); o resto são **propostas do tutor**, explicadas com fonte e medição, que confirmas de uma vez
("sim", ou "muda a proposta X").

**Já decidido (não se reabre aqui):** D1 v8 (P1: Import, quantidade e valor, painel constante 2016–2023, subconjunto CPC
por definir), D1 v5–v7 (P2: Export, top 5 em toneladas/cabeças + RCA em valor, 4 blocos de 6 anos), ficha da P3 (parceiro
185, Import, 2017–2023, flag); D9 (respostas completas a P1–P3 → Fase 2, #38); D10/D11 revisão T3.11 (4 índices; janela de
anos sempre com `$elemMatch`; fronteira T3.13/T5.3 = proposta E da T3.11); D11 revisão T3.12 (entradas marcadas filtradas
**por entrada**); D12 revisão T3.12 (R3/R4 do CRUD já leem com os filtros de P1 e P3 — não se repetem).

**Base:** `faostat_trade`, **só lida**. Não foi preciso escrever: **nenhuma base temporária** `t313_*` (lista de bases
igual antes e depois). **Evidência:** `analises/28_consultas.py` → `resultados/28_consultas_faostat_trade.txt` (MongoDB
8.0.38, esta máquina; 49 s; tempos do `explain` indicativos, uma corrida). Fontes novas G50–G54
(`docs/fontes/REFERENCIAS.md`, **a ler**).

---

## 1. Factos

### 1.1 O que o enunciado e as decisões dizem (lido; não medido)

- **Fase 1** (secção 3): *"Apresentação do código de criação e operações CRUD (Create, Read, Update, Delete)"*. A palavra
  "consultas" só aparece no critério *"Modelação e implementação MongoDB, CRUD e consultas — 40%"*.
- **Fase 2, alínea c) MapReduce / Aggregation:** *"Demonstração prática do seu uso. Para cada operação, os estudantes deverão
  apresentar o objetivo, o código, os resultados e a respetiva interpretação."* Peso na Fase 2: *Aggregation Pipeline e map
  reduce* 25%.
- **D9:** as respostas completas a P1–P3 passam para a Fase 2 (#38); *"Na Fase 1 a T3.13 fica com consultas de demonstração
  que usam os índices."*
- **⚠ Contradição registada:** a D12 (revisão T3.12, ponto 6 = proposta F da T3.12) diz *"T3.13 = **agregações** de P1–P3
  na `faostat_trade`"*, e o acrescento R3/R4 diz *"As agregações ficam na T3.13 (e são da Fase 2 no enunciado)"*. Isto choca
  com a D9 e com a alínea c). É o que a ★1 resolve.

### 1.2 O que o manual do MongoDB diz (fontes G50–G54, a ler)

| Fonte | Afirmação | Consequência para a T3.13 |
|---|---|---|
| G51 `countDocuments()` | *"wraps the following aggregation operation"*: `$match` + `$group: {_id: null, n: {$sum: 1}}` | **até contar é uma agregação por baixo** (o CRUD da T3.12 já a usa) |
| G50 *Aggregation Operations* | `distinct()`, `count()`, `estimatedDocumentCount()` são *"single purpose aggregation methods"*, com *"less functionality than an aggregation pipeline"* | a fronteira não pode ser "nenhuma agregação"; tem de ser "nenhuma **pipeline** analítica escrita por nós" |
| G52 `find()` | *"The find() … projection can accept aggregation expressions and syntax."* | um `find` pode cortar `years` à janela (`$filter`) e mostrar a flag A (`$ifNull`) **sem** `aggregate()` |
| G53 `distinct()` | *"can use indexes"*; resultado limitado ao tamanho máximo de um BSON | os `distinct` de códigos de país (≤ 162) cabem à vontade |
| G54 `$filter` | *"Selects a subset of an array to return based on the specified condition."* | — |

### 1.3 As consultas medidas (script 28; `faostat_trade`, 3.319.673 documentos, 4 índices, 0 entradas marcadas)

Todas usam a linguagem de consulta (`find` com projeção, `sort`/`limit`, `countDocuments`, `distinct`) e **nenhum
`aggregate()` escrito por nós** (é a opção A da ★1 — se escolheres outra, o 28 muda). "Índice" = `explain("executionStats")`
do filtro.

| # | Pergunta | Consulta (operação) | Índice escolhido | Docs examinados → devolvidos | ms | Resultado |
|---|---|---|---|---:|---:|---|
| C1 | P1 | painel constante 2016–2023: `distinct("reporter_code")` de Import por ano (8×) + interseção | `flow_item` (só `flow`) | 1.742.699 → 547.175 (a = 2019) | 3.905 | 156, 162, 160, 160, 158, 159, 158, 152 declarantes; **painel 130** |
| C2 | P1 | fluxos de cereais do painel com algum ano em 2016–2023 (`countDocuments`; `explain` do `$match` + `$group`) | `flow_item` | 42.587 → contagem 23.948 | 80 | **23.948** fluxos |
| C3 | P1 | um fluxo só com os anos da janela em vigor (`findOne` + projeção `$filter`) — PT ← França, trigo | `chave_unica` | 1 → 1 | 0 | 8 de 39 anos; 2016–2023 valor e t |
| C4 | P2 | exportadores de azeite em cada bloco de 6 anos (`distinct`) e fluxos (`countDocuments`) | `flow_item` | 6.074 → 4.209 (2018–23) | 18 | 112 / 122 / 137 / 147 exportadores (Portugal nos 4 blocos); 2.424 / 3.156 / 3.808 / 4.209 fluxos |
| C5 | P2 | unidade de cada produto (`items.find`) + ovinos 2000–2023 em cabeças vs t (`distinct`, `countDocuments`) | `flow_item` | 1.851 → 1.442 | 4 | azeite `["t"]`, ovinos `["head","t"]`; **137** declarantes em cabeças, **115** em t (22 só em cabeças); 968 fluxos com as duas no mesmo ano (com e sem auto-comércio) |
| C6 | P2 | Rússia como exportador, por ano (`countDocuments`) | `declarante_flow` | 14.812 → contagem 0 (2022) | 83 | 2020 6.513, 2021 7.753, **2022–2024 0** |
| C7 | P3 | quem declara comércio com a Rússia, por ano (`distinct`), 2 sentidos e só Import | `chave_unica` (prefixo) | 33.938 → 11.334 / 15.628 → 5.795 (2022) | 101 / 40 | 2 sentidos 150, 150, 150, 151, 152, **149, 141**; Import 149, 149, 148, 148, 150, 145, 138 (2017–2023) |
| C8 | P3 | flags das importações da Rússia em 2022 (`countDocuments` por flag; A = sem o campo) + 3 exemplos (`find` + `$map`/`$ifNull`, `sort`, `limit`) | `chave_unica` | 15.628 → contagem 98 (flag_t I) | 111 | toneladas: A 5.520 (97,6%), E 39, I 98, X 1; valor: A 5.754 (99,3%), E 39, I 2, X 0 |
| C9 | regra | 2024 incompleto: declarantes em 2023 e 2024 (`distinct`) | **`COLLSCAN`** | 3.319.673 → 996.310 | 2.442 | 152 vs 117: 37 de 2023 sem 2024 e 2 de 2024 sem 2023 (Chile, Maurícia) → 152 − 37 + 2 = 117 |

Tempos da corrida gravada em `resultados/28_consultas_faostat_trade.txt` (variam entre corridas; indicativos). Nas consultas
com `countDocuments` o `explain` é o da operação que ele corre (`$match` + `$group`, G51): o plano sai `GROUP <- FETCH <- IXSCAN`.

**Conferências: 71, todas iguais** (64 na 1.ª versão; +7 na revisão do PR #54) — cada número contra o Parquet (DuckDB no mesmo script, independente do MongoDB) e, quando
já existia, contra o resultado de outro script (§3, proposta D). O script sai com código 1 se alguma falhar.

### 1.4 Achados

1. **A conferência apanhou um erro meu:** na 1.ª corrida a C5 contou os ovinos em 1986–2024 e deu 147/116 contra os 137/115
   do script 09 (2 FALHAs; o MongoDB batia com o Parquet). O 09 conta **2000–2023**; a C5 passou a usar a janela da P2
   (2000–2023), que é a certa para a P2 — 64/64.
2. **C1 é mais um "índice pouco seletivo":** `distinct` com `flow: "Import"` + ano faz o planeador escolher o `flow_item`
   só pelo prefixo `flow` e examinar 1.742.699 documentos (52,5%) para 547.175 — como a P1b com o `declarante_flow` na T3.11
   (G41, G42). **Não medi sem índice** (é da T5.3; proposta E).
3. **A P2 de um produto é seletiva:** com `{flow, item_code}` o azeite lê 6.074 documentos (18 ms). Na T3.11 só se mediu a
   P2 com **todos** os Export (~47% da coleção, ~23 s a agregação). Facto novo para a T5.3 e para a Fase 2 (a P2 pode correr
   produto a produto).
4. **C9 lê a coleção inteira** (2,4 s): é o preço medido de não haver índice nos anos (rejeitado na T3.11). Para uma
   consulta de controlo é aceitável (dedução).
5. **Entradas marcadas: 0 na `faostat_trade`.** O filtro por entrada está em todas as consultas (`$elemMatch` e `$filter`),
   mas hoje não muda nenhum número; o efeito foi demonstrado na T3.12 (D2, carga 3 simulada). Isto diz-se no relatório.
6. **Veracidade da P3 (C8):** em 2022 a flag não A é mais frequente nas toneladas (2,4%) do que no valor (0,7%) — o mesmo
   padrão do B2 inteiro (`CONTEXTO.md`, flags por medida). R4 (T3.12) contou fluxos com alguma flag não A em 2017–2023; a C8
   separa por flag e por medida num ano (não repete).

---

## 2. Pergunta ★ (muda o código e uma decisão)

**★1 — Até onde vão as consultas da Fase 1?** (muda o 28 e a D12, revisão T3.12, ponto 6)

| Opção | O que entra | A favor | Contra |
|---|---|---|---|
| **A** *(recomendação; é o que o 28 faz hoje)* | só linguagem de consulta: `find` (filtro, projeção com `$filter`/`$map`/`$ifNull`), `sort`, `limit`, `countDocuments`, `distinct`. **Nenhum `aggregate()` escrito por nós** | fronteira clara com a alínea c) e com a D9; mostra os filtros, a projeção e o índice de cada pergunta; os nomes vêm com um 2.º `find` (D8, do lado da aplicação) | não há somas: nenhuma consulta "mostra o impacto"; o `countDocuments` é agregação por baixo (G51) — diz-se no relatório |
| B | A + `aggregate()` "de leitura" **sem `$group`** (`$unwind`, `$sort`, `$limit`, `$lookup`), como o R1/R3/R4 da T3.12 | permite "os maiores fluxos num ano" e nomes com `$lookup` | repete o que o R1 (nomes), o R2/R3/R4 (os 3 maiores) já mostram; esbate a fronteira |
| C | A + um `$group`/`$sum` por pergunta (somas por ano, bloco ou destino) | a apresentação "mostra resultados" | responde já, em parte, à P1/P3 com o subconjunto **provisório** (cereais); esvazia a Fase 2 (25%); contra a D9 |

Facto a pesar: as *pipelines* com `$group` de P1, P2 e P3 **já existem** no script 26 (T3.11), mas como medição de
desempenho, não como demonstração — a Fase 2 parte delas.

Se A: a D12 (revisão T3.12, ponto 6) fica revista — "T3.13 = **consultas de leitura** com os filtros de P1–P3 (linguagem de
consulta, sem *pipeline* analítica)", e a frase do acrescento R3/R4 ("as agregações ficam na T3.13") corrige-se para
"Fase 2 (#38)".

---

## 3. Propostas do tutor (por confirmar de uma vez)

**Proposta A — as 9 consultas da §1.3** (uma regra da pergunta por consulta, e nenhuma resposta):

| Pergunta | Consultas | O que mostram (Fase 1) | O que **não** fazem (Fase 2, #38) |
|---|---|---|---|
| P1 | C1 painel, C2 fluxos do painel, C3 um fluxo na janela | o painel constante (D1 v8) calculado na base; o índice `flow_item` a servir o filtro; a projeção a cortar `years` | somar valor e toneladas por ano do painel; o subconjunto alimentar (T3.2) |
| P2 | C4 exportadores por bloco, C5 unidades, C6 quem deixa de declarar | o universo do top 5 de um produto (azeite, o produto do caso Y da T3.12); a regra das unidades; o caso da Rússia | top 5 (soma por exportador e bloco), RCA, sensibilidade 0/10/50/100 M USD |
| P3 | C7 quem declara com a Rússia, C8 flags | os dados espelhados (a Rússia não declara, 149/141 parceiros sim); a Veracidade por medida | somar por destino; comparar com o Export russo (T1.7) |
| regras | C9 (e §1.4, 5) | 2024 incompleto; entradas marcadas | — |

Porquê estas e não outras: cada uma usa o filtro da ficha da pergunta (T3.1, `modelacao/padroes_de_acesso.md`) e **um**
índice (os 3 secundários aparecem: `flow_item` C1/C2/C4/C5, `chave_unica` C3/C7/C8, `declarante_flow` C6; nenhum na C9); não
repetem o R1–R4 (um fluxo pela chave com nomes e release; Portugal com 2024; cereais de Portugal 267/27.484; Rússia →
Portugal 60/10.792).

**Proposta B — formato de cada consulta** (o da alínea c), aplicado já na Fase 1, como no CRUD): **objetivo, código,
índice, resultado, interpretação, conferência**. O "código" é o filtro **executado** (o mesmo dicionário que vai ao pymongo),
escrito como no mongosh — assim o que se mostra é o que correu (regra 5 do enunciado). Listas longas abreviam-se com o tamanho
(ex.: `[1, 8, 9, … (130 valores)]`).

**Proposta C — regras em todas as consultas** (como se aplicam e onde se vê):

| Regra | Como | Evidência |
|---|---|---|
| janela de anos com `$elemMatch` | `years: {$elemMatch: {year: {$gte, $lte}, …}}` em C2, C4, C5 | G44; +354 documentos sem ela (script 26) — não se volta a medir |
| entradas marcadas por entrada | `EM_VIGOR` (de `b2_operacoes.py`) dentro de cada `$elemMatch`; na projeção, `$type: "missing"` no `$filter` | D11 revista (T3.12); 0 marcas hoje (§1.4, 5) |
| flag ausente = A | contar A = entradas **sem** `flag_*` com a medida presente; mostrar com `$ifNull: ["$$e.flag_t", "A"]` | C8: as 8 contagens = Parquet |
| nunca somar unidades | nenhuma soma; a unidade vem de `items.quantity_units` | C5 (968 fluxos com cabeças e t no mesmo ano) |
| Import ≠ Export | P1/P3 só Import (CIF, quem compra); P2 só Export (FOB); C7 mostra os dois sentidos lado a lado | C6/C7 |
| 2024 incompleto | janelas até 2023 | C9 (152 vs 117) |

**Proposta D — conferências (tema c): dois níveis, no próprio 28.**
1. **Parquet** (DuckDB, independente do MongoDB) — **todos** os números novos (C1 por ano, C4 por bloco, C7 Import, C8 por
   flag, C3 valor e toneladas ano a ano…).
2. **Resultados já medidos:** `13`/`23` (3.319.673 documentos), `14` (painel 130; 160 declarantes em 2019), `26` (painel 130;
   P1b 23.948), `27` (R3: trigo de França 139.201 / 154.615 / 160.051), `09` (ovinos 137 / 115), `06` (Rússia não declara
   2022–2024; 150…141 parceiros), `02_por_ano.csv` (152 / 117).
Os números do R3/R4 (27.484, 10.792) **não** se repetem: já estão conferidos no 27.

**Proposta E — fronteiras (tema d): o que fica escrito para a T5.3 (#37) e para a F2 (#38).**
- **T5.3** (desempenho, "a mesma consulta com e sem índice"): o exemplo principal continua a P1a da T3.11 (proposta E da
  T3.11). A T3.13 deixa **três candidatos novos**, sem os medir: (i) **C1** — o `flow_item` examina 52,5% da coleção; é mais
  rápido do que o `COLLSCAN`? (`hint: {$natural: 1}`); (ii) **C4** — a P2 de um produto com e sem `flow_item`; (iii) **C9** —
  o custo de não haver índice nos anos.
- **F2 (#38):** os filtros de C1/C2 (painel + produtos + janela), C4 (produto + bloco) e C7/C8 (Rússia + Import + janela) são
  o `$match` das *pipelines* da Fase 2. Falta lá: `$group`/`$sum` por ano/bloco/destino (cada unidade à parte), top 5 + RCA,
  sensibilidade, subconjunto CPC (T3.2), `$lookup` dos nomes no fim (D8), e a regra "assinalar quem deixou de declarar" (C6).
- **Proposta:** escrever estas duas listas como **comentário nas Issues #37 e #38** (é o sítio que o outro membro vê sem esperar
  pelo merge — `COLABORACAO.md`). Só com o teu "sim".

**Proposta F — no relatório (máx. 20 páginas para tudo):** 3 consultas com o formato completo — uma por pergunta: **C2**
(P1, índice novo da T3.11), **C4** (P2, por produto), **C8** (P3, Veracidade) — e as outras numa tabela como a §1.3; o texto
inteiro fica em `resultados/28_consultas_faostat_trade.txt` (anexo / repositório).

**Proposta G — o script 28** (já assim): `MONGO_URI`/`MONGO_DB`, `encoding="utf-8"`, `--sufixo`; **só leitura**; recusa sem
os 4 índices da T3.11, com cargas por terminar ou de um subconjunto (protótipo: testado — recusa sem criar ficheiro) e sem o
Parquet; a saída só se escreve depois das proteções; sem bases temporárias. Corre na máquina de 8 GB com
`--sufixo _mppc-dev` (opcional, para a revisão).

| Proposta | Estado |
|---|---|
| ★1 | **A** — AlexandreAlface (2026-12-07) |
| A–G | ✔ confirmadas por AlexandreAlface ("sim, todas", incluindo os comentários nas Issues #37 e #38) — **propostas do tutor** |

---

## Conclusão (2026-12-07)

- **★1 = A:** as consultas da Fase 1 usam só a linguagem de consulta (`find` com projeção, `sort`, `limit`,
  `countDocuments`, `distinct`); nenhum `aggregate()` escrito por nós. A D12 (revisão T3.12, ponto 6) fica revista
  (`DECISOES.md`, D12, revisão T3.13); a frase do acrescento R3/R4 da T3.12 ("as agregações ficam na T3.13") passa a ler-se
  "Fase 2 (#38)". No relatório diz-se que o `countDocuments` embrulha um `$match` + `$group` (G51) e que o `distinct` é um
  método de agregação de uso único (G50) — ver "Revisão do PR #54", ponto 6.
- **Código:** `analises/28_consultas.py` (como estava na §1.3; nada mudou com as respostas) → `resultados/28_consultas_faostat_trade.txt`:
  9 consultas, **71 conferências iguais** (64 antes da revisão do PR #54) (Parquet + scripts 06, 09, 13/23, 14, 26, 27, `02_por_ano.csv`), 49 s; só leitura,
  sem bases temporárias; recusa testada no protótipo (sem criar ficheiro).
- **Fronteiras (proposta E):** comentários nas Issues #37 (T5.3: candidatos C1, C4, C9) e #38 (F2: os filtros de C1/C2,
  C4, C7/C8 são o `$match` das *pipelines*; o que falta).
- **Relatório (proposta F):** C2, C4 e C8 com o formato completo; as outras na tabela da §1.3.
- Para a T6.2: ★1 respondida por AlexandreAlface; propostas A–G do tutor, confirmadas.

---

## Revisão do PR #54 por mppc-dev (2026-12-07)

mppc-dev conferiu as contagens e as 64 conferências (batem) e testou a recusa na máquina de 8 GB (a `faostat_trade` dele ainda
não tem o `flow_item`: recusou sem criar ficheiro). Levantou 9 pontos; **todos se confirmaram** (conferidos nos ficheiros e no
Parquet). Decisão de AlexandreAlface: "sim, (b), com o 27".
1. **Tempos errados (erro do tutor, o mesmo do PR #52):** a ficha, a D12, o `CONTEXTO.md` e a Issue #37 tinham os tempos da 1.ª
   corrida (antes da correção da C5), não os da corrida gravada. Agora todos vêm da corrida gravada depois destas correções
   (conferido por script: cada tempo citado existe no resultado).
2. **Auto-comércio na C5:** o 09 exclui `reporter = partner`, a C5 não. Medido no Parquet: 137 / 115 declarantes com e sem
   auto-comércio (27 linhas de cabeças e 27 de valor de ovinos em Export 2000–2023; 106 de azeite; 63.949 no dataset). A C5
   continua sem o excluir (nenhuma consulta exclui; é decisão da F2, #38) e ganhou a conferência com o recorte exato do 09.
3. **C4:** o `countDocuments` dos fluxos passou para o `Código:` e tem 4 conferências contra o Parquet.
4. **★ = (b):** nas consultas com `countDocuments` (C2, C6, C8) o `explain` é o da operação que ele corre (`$match` + `$group`,
   G51), já não o de um `find`. Medido antes de mudar: o mesmo índice e os mesmos documentos examinados, mas outros tempos
   (C8: 73 ms no `find`, 110 ms no `$match` + `$group`).
5. **Windows:** `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` no 28 e no 27 (`←`, `≠` e `★` não existem em cp1252);
   testado com `PYTHONIOENCODING=cp1252` e a saída redirecionada: código 0.
6. **Ressalva mais precisa:** o `countDocuments` embrulha um `$match` + `$group` (G51); o `distinct` é um comando próprio,
   classificado como método de agregação de uso único (G50); as projeções da C3 e da C8 usam expressões de agregação dentro do
   `find` (G52, G54); e o CRUD da T3.12 já usa `aggregate()` (`$lookup`, `$unwind`, `$sort`, `$limit`). A Fase 2 (alínea c) fica
   com as *pipelines* analíticas (`$group`/`$sum`) que respondem a P1–P3.
7. **C9:** 152 − 37 + 2 = 117 — Chile (40) e Maurícia (137) declaram em 2024 sem terem declarado em 2023; está na saída e
   conferido contra o Parquet.
8. **Issues:** #37 com os tempos certos e a nota de que a C9 não tem par "com/sem índice" na `faostat_trade` (o `{years.year}`
   só existiu numa cópia, no script 26); #38 com "o `flow_item` serve o top 5 produto a produto, não o RCA" (dedução: o RCA
   precisa do total exportado por país em todos os produtos) e com o auto-comércio e as abelhas (`number`) na lista do que falta.
   Os dois comentários foram editados (não duplicados).
9. **Cosmética:** resultado de `items.find` em `Resultado:`; RAM com `n()`; docstring do `b2_operacoes.py` com o 28.

Resultado: **71 conferências, todas iguais** (`resultados/28_consultas_faostat_trade.txt`, 49 s).

