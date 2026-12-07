# T2.1 — Proposta de `mppc-dev`: comparação de modelos NoSQL e justificação de documento/MongoDB (Issue #11)

Ficha de trabalho guiada pelo tutor (IA) na branch `t2.1-modelos-nosql-mppc-dev`.
Responder por palavras próprias; o tutor analisa, aponta lacunas ou contra-argumentos e comenta passo a passo. Só propõe soluções explicadas quando pedido explicitamente (registadas como *"proposta do tutor, confirmada por `mppc-dev`"*).

Referências lidas (ritual do `CLAUDE.md`): `CLAUDE.md`, `CONTEXTO.md`, `DECISOES.md` (D0–D12), `COLABORACAO.md`, `PLANO_FASE1.md`, `docs/enunciado/ProjetoBigData2026.pdf`, `modelacao/padroes_de_acesso.md`, `modelacao/esquema_final.md`, `modelacao/T3.1_propostas/comparacao.md`, `docs/fontes/REFERENCIAS.md` e resultados `02`, `11`, `12`, `13`, `15`, `16`, `18`, `23` e `25`.

**O que o enunciado e a Issue #11 pedem (15% da nota técnica da Fase 1 + 15% de profundidade crítica transversal):**
- Comparar os principais modelos NoSQL — **documento, chave-valor, família de colunas e grafo** — e o **modelo relacional como referência**, **a partir dos padrões de acesso de P1–P3** (e dos requisitos de Veracidade, CRUD e Velocidade/D2).
- Justificar a seleção do **modelo de documentos** e, em concreto, do **MongoDB**.
- Tratar honestamente o ponto fraco da **Variedade** (D0: dataset tabular uniforme na origem).
- Fundamentar com fontes consultadas e verificadas em `docs/fontes/REFERENCIAS.md` (Regra 4 do enunciado).

**Já decidido (contexto fixo; não se reabre aqui — se algo divergir, regista-se revisão em `DECISOES.md`):**
- **D0:** manter o dataset FAOSTAT Detailed Trade Matrix (Velocidade fraca e Variedade baixa assumidas como pontos fracos; condição da docente sobre Velocidade).
- **D1:** perguntas prioritárias P1 (pandemia), P2 (nichos de Portugal) e P3 (exportações russas via parceiros).
- **D2 / D3 / D12:** ingestão incremental idempotente por *upsert* atómico (`F1`), rastreabilidade via `years.load_id` + `loads` + *soft delete* (`removed_in_load_id`); Change Streams na Fase 2.
- **D5 / D7 / D8 / D10 / D11:** coleção principal `trade_flows` (modelo B2) + 4 coleções de referência/sistema (`countries`, `items`, `loads`, `flags`) com `$lookup` no fim + coleção derivada `mirror_flows` (modelo C, Fase 2, *soft state*); validação `$jsonSchema` + `$expr` (`strict`/`error`); compressor `zstd` na `trade_flows`; 4 índices (após PR #51 / T3.11 integrado via `origin/main`: `_id`, único composto `{partner_code, flow, reporter_code, item_code}`, `{reporter_code, flow}` e `{flow, item_code}` — `flow_item` acelerou P1 cereais `6,8×`, `2.460 → 362 ms`; `{years.year}` e `{years.load_id}` rejeitados no script `26`).

---

## Factos medidos e estado das fontes (base para a comparação)

### 1. Dimensão e modelos medidos

| Facto | Valor medido | Fonte |
|---|---:|---|
| Linhas no CSV / Parquet | `52.410.630` (`8,5 GB` CSV / `404 MB` Parquet) | `01_…`, `02_perfil.txt` |
| Cardinalidades com dados | `195` declarantes · `220` parceiros (`26` só-parceiros) · `558` produtos (`572` na lista) · `221` países na lista · `4` flags | `02_perfil.txt`, `16_esquema_campos.txt` |
| Modelo A (1 doc / observação) | `52.410.630` docs (nomes repetidos: `2.467 MiB`, `49,4 B/linha` vs `~15 KB` em referência) | `02_…`, `11_custo_nomes.txt` |
| Modelo B1 (1 doc / série por elemento) | `6.640.547` séries (média `7,89` anos; preenchimento `20,2%` em `1986–2024`) | `02_perfil.txt` |
| Modelo B2 (`trade_flows`) | `3.319.673` docs · `26.313.458` entradas de ano (média `7,93`, máx. `39`) · `2.249,8 MiB` BSON (`710,6 B/doc`, máx. `4.344 B` vs limite `16 MiB`) | `12_…`, `15_…`, `16_esquema_campos.txt` |
| Modelo C (`mirror_flows`, Fase 2) | `18.740.781` docs (`40,2%` com os dois lados; `29,4%` só exportador; `30,4%` só importador) | `12_tamanho_modelos.txt` |
| `faostat_trade` final (`zstd`, 2 cargas) | Máquina 31 GiB: `465,1 MiB` disco + `139,4 MiB` índices = **`604,7 MiB`** · Máquina 8 GiB (`mppc-dev`): `366,2 MiB` + `139,5 MiB` = **`505,9 MiB`** (cache WT `2.734 / 3.543 MiB`) | `23_carregar_faostat_trade*.txt` |

### 2. Padrões de acesso (leitura e escrita) medidos

| Operação / Pergunta | Filtro principal | Agrupa / devolve | Seletividade em B2 | Desempenho medido (script 18, 31 GiB) |
|---|---|---|---:|---|
| **P1 · Pandemia** | `flow: "Import"` + subconjunto CPC (via `items`) + painel `130` declarantes + `2016–2023` | por declarante e ano; soma `quantity` e `value_1000usd` | até `1.742.699` (`52,5%`); `1.124.305` (`33,9%`) em `2016–2023` | alargada (referência `COLLSCAN ~1 s`) |
| **P2 · Nichos PT** | `flow: "Export"` + `2000–2023` | por `reporter_code`, `item_code`, 4 blocos de 6 anos; soma `quantity` (top 5 por unidade) e `value_1000usd` (RCA) | `1.576.974` (`47,5%`); `1.403.953` em `2000–2023` | `COLLSCAN`, `994–1.013 ms` |
| **P3 · Rússia** | `partner_code: 185` + `flow: "Import"` + `2017–2023` | por `reporter_code` (destino), ano e `flag_*` (Veracidade) | **`15.628` (`0,5%`)**; `10.792` em `2017–2023` | `IXSCAN` (chave única), **`12 ms`** |
| **Consulta por declarante** (ex.: Portugal `174`, CRUD T3.12) | `reporter_code: 174` (+ `flow`) | séries do país | `33.860` (`~1,0%`, dedução); `20.086` Export | sem índice: `961–1.183 ms` (`COLLSCAN`); com `{reporter_code, flow}`: **`13–23 ms`** (`IXSCAN`) |
| **Veracidade (C, Fase 2)** | fluxo bilateral `exportador + importador + item + year` | compara declarações CIF vs FOB (`40,2%` com dois lados) | `18,74 M` docs C (`718.345` em 2024 = `3,8%`) | regeneração parcial por `load_id` / Change Streams (Fase 2) |
| **Escrita anual (D2)** | chave única `{partner_code, flow, reporter_code, item_code}` | *upsert* atómico por documento (`F1`: `$filter` + `$concatArrays`) | `2024` toca `996.310` docs: **`94,5%` alterações** (`941.016`) + `5,5%` criações (`55.294`); `2,32 M` intocados | `277,0 s` (31 GiB) / `539,0 s` (8 GiB, `zstd`, incl. verificações) |

### 3. Heterogeneidade real dentro do CSV tabular uniforme (Variedade)

- **Ponto fraco assumido (D0):** a fonte é um CSV tabular uniforme (`16` colunas fixas), sem texto livre nem JSON semi-estruturado na origem.
- **Heterogeneidade medida nos dados (`16_esquema_campos.txt`, `03_validacao_01_02.txt`):**
  - **7 combinações de medidas** por entrada de ano: `valor + t` (`97,633%`), `só valor` (`1,209%` = `318.128` entradas, `quantity: {}`), `valor + An` (`0,509%`), `valor + t + An` (`0,254%`), `valor + 1000 An` (`0,238%`), `valor + t + 1000 An` (`0,133%`), `valor + No` (`0,024%`, só *Bees*). Em `101.842` entradas coexistem toneladas e cabeças; `0` entradas sem valor.
  - **Flags opcionais por medida:** `A` (`98,74%`) omitida; `309.328` entradas de ano (`1,18%`) têm flags diferentes entre medidas e `169.403` documentos (`5,1%`) têm mais de uma flag.
  - **Séries esparsas e de comprimento variável:** de `1` a `39` anos por documento B2 (média `7,93`; preenchimento temporal `~20%`).
  - **Campos de ciclo de vida opcionais:** `removed_in_load_id` existe apenas nas entradas marcadas por *soft delete*; na coleção derivada C, `59,8%` dos fluxos têm só um dos dois lados declarados.

### 4. Estado das fontes em `docs/fontes/REFERENCIAS.md`

- Já verificadas: dados (`D1–D3`), métodos (`M1–M5`), enunciado (`E1`) e MongoDB modelação/operação (`G1–G40`).
- **Lacuna identificada:** ainda **não existe nenhuma fonte** em `docs/fontes/REFERENCIAS.md` sobre taxonomia e comparação de modelos NoSQL (documento, chave-valor, família de colunas, grafo) nem sobre a comparação com o modelo relacional.

---

## Tema a) Critérios de comparação e leitura dos padrões de acesso

1. **Critérios da matriz comparativa:** para comparar os 5 modelos (documento, chave-valor, família de colunas, grafo e relacional) sem fazer uma lista genérica de manual, que **critérios concretos** (ligados aos nossos dados, a P1–P3, a D2, à Veracidade e à Fase 2) escolhes colocar nas linhas/colunas da tabela comparativa?
2. **Perfil misto de acesso:** em B2, P1 (`≤52,5%`) e P2 (`47,5%`) fazem leituras alargadas com agregações multi-dimensão, enquanto P3 (`0,5%`) e consultas por país declarante (`~1,0%`, Portugal) são seletivas, e a carga anual D2 faz `94,5%` de atualizações a séries existentes. O que é que esta combinação exige de um modelo de dados?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| a1 | 7 critérios escolhidos (confirmados por `mppc-dev`): (1) filtros por múltiplos atributos / índices secundários; (2) agregações analíticas alargadas (P1/P2); (3) estrutura dos dados e Variedade medida; (4) atualização incremental idempotente (D2); (5) relações: multi-salto vs referências pequenas (`~15 KB`); (6) integridade e validação; (7) escalabilidade horizontal e replicação nativa (Fase 2 / 8 GB). | Proposta do tutor (explicada), confirmada por `mppc-dev` (a partir da v1/v2). | ✔ proposta do tutor, confirmada por `mppc-dev` |
| a2 | v1: "penso que a combinaçao será de embeddings, etc" · v2: (1) acesso não apenas por chave fixa (filtros por vários atributos); (2) agregações analíticas (juntando medidas); (3) permitir atualizar um registo existente sem duplicar. | Certo nos 3 eixos: (1) índices secundários / filtros flexíveis; (2) agregação sobre ~50% dos dados com quantidade + valor juntos; (3) atualização parcial/atómica idempotente (`94,5%` alterações em `2024`). | ✔ escolha de `mppc-dev` (guiada) |

---

## Tema b) Os outros três modelos NoSQL à luz de P1–P3

3. **Chave-Valor (ex.: Redis, DynamoDB em modo K-V simples):** se guardasses cada fluxo B2 como um valor opaco associado a uma chave (ex.: `reporter:partner:item:flow`), o que ficaria simples e rápido, e onde é que **P1, P2, P3** e a filtragem por CPC/flags/anos falhariam ou ficariam demasiado penosas?
4. **Família de Colunas / *Wide-Column* (ex.: Apache Cassandra, HBase):** atenção a não confundir *wide-column* NoSQL (orientado a *partition key* + *clustering key* pré-definidas por consulta) com motores **colunares analíticos / OLAP** (como Parquet ou DuckDB, já usados na preparação). Num modelo *wide-column* como Cassandra, o que acontece quando precisas de servir **ao mesmo tempo** filtros tão distintos como P1 (`flow` + lista de produtos CPC), P2 (`flow` + todos os países/produtos), P3 (`partner_code = 185`) e consultas por `reporter_code` (Portugal)? Que custos traria (ex.: duplicação de tabelas por padrão de acesso, agregações)?
5. **Grafo (ex.: Neo4j):** à primeira vista, comércio bilateral (`país A → país B`) parece um grafo dirigido! Olhando para os **nossos dados** (`221` países vs `3,32 M` séries / `26,3 M` fluxos anuais × `558` produtos) e para o que **P1, P2 e P3** realmente fazem (repara se P1 e P2 usam sequer `partner_code`, e quantos saltos faz P3), porque é que um modelo de grafo **não** é a melhor escolha aqui — e em que tipo de pergunta futura sobre comércio internacional um grafo *seria* mais adequado?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| b3 | Confirmada por `mppc-dev` (após pedir proposta explicada). | Chave-Valor (ex.: Redis, DynamoDB simples) é rápido no acesso por chave exata (`reporter:partner:item:flow`), mas o valor é opaco: P1 (`≤52,5%`), P2 (`47,5%`) e P3 (`partner_code=185`, `0,5%`) filtram por atributos diferentes e fazem agregações multi-dimensão — obrigaria a manter índices manuais e agregações na aplicação; na D2 (`94,5%` alterações em `2024`), exige *read-modify-write* do valor inteiro. | ✔ proposta do tutor, confirmada por `mppc-dev` |
| b4 | Confirmada por `mppc-dev` (após pedir proposta explicada). | Família de Colunas / *Wide-Column* (ex.: Cassandra, HBase — distinto de colunar OLAP como Parquet/DuckDB) exige modelação *query-driven* por *partition key*. Com `flow` criava 2 partições gigantes (*hot partitions*); com `partner_code` servia P3 mas não P1/P2/Portugal; obrigaria a duplicar os dados em várias tabelas (multiplicando custo de disco e complexidade nas atualizações D2 de `996k` séries), além de suporte limitado a agregações analíticas (top 5 + RCA da P2). | ✔ proposta do tutor, confirmada por `mppc-dev` |
| b5 | Confirmada por `mppc-dev` (após pedir proposta explicada). | Grafo (ex.: Neo4j) parece intuitivo para comércio bilateral, mas otimiza travessias multi-salto — e P1/P2 nem usam `partner_code`, enquanto P3 tem 1 só salto (`IXSCAN 12 ms`). Além disso, é um multigrafo muito denso (`221` países para `3,32 M` séries / `26,3 M` fluxos anuais × `558` produtos) dominado por agregações numéricas e difícil de particionar (*sharding*). Faria sentido em perguntas multi-salto (ex.: reexportação / triangulação / cadeias de abastecimento). | ✔ proposta do tutor, confirmada por `mppc-dev` |

---

## Tema c) O ponto fraco da Variedade e o Relacional como referência

6. **Modelo Relacional como referência (ex.: PostgreSQL):** imagina a pergunta direta da docente na defesa de 5 minutos: *"O vosso dataset de origem é um CSV tabular uniforme e a base final ocupa apenas ~506–605 MiB em disco — porque não usaram simplesmente PostgreSQL?"* Quais são os pontos onde reconheces **honestamente** que o relacional seria forte (ou até mais forte) neste problema, e quais os motivos técnicos (além da exigência do enunciado) que suportam a escolha de um modelo NoSQL documental?
7. **Argumentar com o ponto fraco da Variedade:** a D0 assume que a Variedade é baixa. Como integras isso na justificação sem cair no cliché *"os dados são não estruturados"*? Que aspetos **medidos** do dataset (unidades múltiplas/ausentes, flags por medida, séries esparsas, *soft delete*, coleção C) encaixam naturalmente num documento semi-estruturado — e como explicas o aparente paradoxo de terem escolhido um modelo flexível mas depois aplicado `$jsonSchema` `strict` (D11) e referências externas (`countries`/`items`, D8)?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| c6 | v1: "1- o relacional nao é melhor, pois estamos a falar de milhoes de dados..." · v2: "a favor do relacional apenas as relaçoes e melhor organizaçao, razoes tecnicas seriam as agregaçoes tornarem as consultas mais rapidas." · v3: confirmou o afinamento do tutor. | **Certo nas relações/organização** a favor do relacional (integridade referencial nativa + SQL forte em P1/P2; corrigido o mito de que 52,4 M linhas / ~600 MiB ultrapassam PostgreSQL). **Afinamento do tutor confirmado:** as vantagens técnicas reais do documental aqui são (i) **estrutura agregada** (série de anos + quantidade + valor + flags num só documento, sem *joins* por leitura), (ii) **campos opcionais/esparsos** sem colunas `NULL` nem `ALTER TABLE`, e (iii) **escalabilidade horizontal, replicação e Change Streams nativos** para a Fase 2 (além do âmbito da UC). | ✔ escolha de `mppc-dev` + afinamento do tutor confirmado |
| c7 | v1: "variedade é baixa pois os dados sao atualizados anualmente..." · v2: "lidam melhor pois permitem consultas mais rapidas sem queries muito grandes e especificas. usamos strict para termos a certeza do que buscamos." · v3: confirmou o afinamento do tutor. | **Corrigida na v1 a confusão Velocidade vs Variedade** (atualização anual = Velocidade; Variedade baixa = CSV tabular uniforme de 16 colunas). **Excelente intuição na v2 sobre `strict`** (**flexibilidade controlada**: estrutura flexível nos campos opcionais, tipos/gamas rigorosos contra `85.0`, `NaN` e anos futuros). **Afinamento do tutor confirmado:** o ganho documental na heterogeneidade medida está em **omitir campos ausentes** (7 combinações de medidas; flags só não-A poupando `792,3 MiB` de BSON — V5 `+801,8` vs V9 `+9,6 MiB`, script 16; séries esparsas `1–39` anos; `removed_in_load_id` opcional; `59,8%` unilaterais em C) e manter `countries`/`items`/`flags` fora (D8) para evitar `2,4 GiB` de nomes repetidos. | ✔ escolha de `mppc-dev` + afinamento do tutor confirmado |

---

## Tema d) Porquê Modelo de Documentos e porquê MongoDB

8. **Síntese para o modelo de documentos:** como é que o desenho em documentos (B2 + referências pequenas `countries`/`items`/`flags` + C derivada) resolve melhor o conjunto **P1–P3 + CRUD + D2 + Veracidade** do que chave-valor, família de colunas e grafo? E que **compromissos / limitações** do modelo de documentos aceitam explicitamente (ex.: ausência de integridade referencial nativa, `COLLSCAN` em P1/P2, *soft state* em C, limite de 16 MiB)?
9. **Porquê MongoDB dentro dos motores documentais:** além de ser a tecnologia indicada no enunciado, que capacidades concretas do **MongoDB** (comparando brevemente com alternativas documentais, ex.: CouchDB) já foram ou vão ser essenciais para o vosso caso (ex.: índices compostos/multikey, `$jsonSchema` + `$expr`, Aggregation Pipeline com `$lookup`/`$merge`, atualização atómica com pipeline F1, Change Streams, WiredTiger `zstd`, replicação e sharding nativos na Fase 2)?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| d8 | v1: "pois é o ideal para buscar agregaçoes, 2- as limitaçoes do document sao as vantanges do outros data stores." · v2: confirmou o afinamento do tutor. | **Direção certa, concretizada com números medidos (afinamento do tutor confirmado):** (1) **Porquê Documento:** é o único dos 4 NoSQL que reúne *numa só coleção principal* (sem duplicar tabelas nem índices manuais na aplicação) índices secundários sobre vários campos (`IXSCAN` P3 `12 ms`, Portugal `13–23 ms`), séries completas (`quantity` + `value` + `flag_*` + `1–39` anos) num só documento, Aggregation Pipeline + `$lookup` no fim (`~15 KB`), atualização atómica idempotente `F1` (`94,5%` alterações em `2024`) e 0–1 salto de relação. (2) **4 compromissos aceites:** sem *foreign keys* nativas (mitigado no `23_carregar.py`: `0` órfãos); P1/P2 em `COLLSCAN ~1 s` (aceite pelo tamanho `506–605 MiB`; candidatos a medir na T5.3); duplicação controlada em `C` → *soft state* BASE (aceite por atualização anual, D4/D5); limite `16 MiB`/doc longe do teto (máx. medido `4.344 B`). | ✔ escolha de `mppc-dev` + afinamento do tutor confirmado |
| d9 | v1: "o motor mongodb é melhor pois dá melhor performance ao meu portatil de 8gb" · v2: confirmou a correção da Regra 5 e o afinamento do tutor. | **Corrigido risco da Regra 5:** não medimos outros motores documentais nos 8 GB, pelo que não afirmamos "melhor performance" comparativa; o **medido** é a **viabilidade comprovada do MongoDB 8.0.23 + WiredTiger `zstd` em 8 GB** (`505,9 MiB` disco + índices; cache `2.734 / 3.543 MiB`; `0` falhas na T3.9). **Proposta do tutor confirmada:** justificar o MongoDB pelas capacidades concretas usadas/previstas — índices compostos/únicos/*multikey* (G4, G5, G11), `$jsonSchema` + `$expr` `$$NOW` com tipos BSON exatos (G7, G8, G24), Aggregation Pipeline com `$lookup`/`$merge`, atualização atómica com pipeline `F1` (G29–G31), Change Streams na Fase 2 (G3), WiredTiger `zstd` (`−44,5%` disco, script 25), *replica set*, *sharding* e RBAC nativos (Fase 2), e foco do enunciado. | ✔ proposta do tutor, confirmada por `mppc-dev` |

---

## Tema e) Fontes bibliográficas e organização do entregável

10. **Fontes para `docs/fontes/REFERENCIAS.md` (Regra 4):** que fontes externas queres consultar para fundamentar a comparação dos modelos (ex.: livros de referência como Sadalage & Fowler ou Kleppmann, apontamentos da UC, documentação oficial de MongoDB / Redis / Cassandra / Neo4j / PostgreSQL)? Quais queres que eu pesquise/registe já como **"a ler"** para depois confirmares?
11. **Registo final desta tarefa (T2.1, Issue #11):** quando fecharmos as tuas respostas, além de registar a decisão no `DECISOES.md` (ex.: nova **D13 — Seleção e justificação do modelo NoSQL**, articulada com D0 e D5) e as fontes em `docs/fontes/REFERENCIAS.md`, queres deixar o texto estruturado pronto para a Secção 2 do relatório já nesta branch (por ex., em `relatorio/02_modelo_nosql.md` ou numa secção final desta ficha até existir a T6.1)?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| e10 | Delegou no tutor a seleção das melhores fontes de referência ("qualquer um que aches melhor"). | **Proposta do tutor, confirmada por `mppc-dev`:** registadas **7 fontes (`N1`–`N7`)** em `docs/fontes/REFERENCIAS.md` com URLs oficiais verificados e estado **`a ler`** — Sadalage & Fowler (*NoSQL Distilled*, `N1`), Kleppmann (*Designing Data-Intensive Applications*, `N2`), documentação oficial de Redis (`N3`), Apache Cassandra (`N4`), Neo4j (`N5`), PostgreSQL (`N6`) e MongoDB Data Modeling (`N7`). **Obrigatório (Regra 4):** ler e marcar como `verificada` antes da versão final do relatório. | ✔ proposta do tutor, confirmada por `mppc-dev` |
| e11 | Confirmou avançar com a estrutura proposta pelo tutor ("podes avançar e depois faz push/commit"). | **Proposta do tutor, confirmada por `mppc-dev`:** registada a decisão **D13** em `DECISOES.md`, fechado o resumo nesta ficha e criado o rascunho estruturado da Secção 2 em `relatorio/02_modelo_nosql.md` (com matriz comparativa 7 critérios × 5 modelos, pronto para integração na T6.1 após leitura/verificação de `N1–N7`). | ✔ proposta do tutor, confirmada por `mppc-dev` |

---

## Conclusão (`mppc-dev`, 2026-12-07)

- **Critérios e perfil misto (`a1`, `a2`):** avaliação dos 5 modelos (Documento, Chave-Valor, Família de Colunas, Grafo e Relacional como referência) segundo **7 critérios objetivos** ligados aos padrões de acesso medidos: P1 (`≤52,5%`) e P2 (`47,5%`) são agregações analíticas alargadas; P3 (`0,5%`, `15.628` docs) e consultas por declarante (`~1,0%`, `33.860` docs de Portugal) são seletivas por campos diferentes; e a carga anual D2 faz `94,5%` de atualizações a séries existentes (`941.016` em `996.310` docs em `2024`).
- **Modelos NoSQL rejeitados (`b3`, `b4`, `b5`):**
  - **Chave-Valor:** valor opaco sem índices secundários nem agregação declarativa no modelo puro → impraticável para P1–P3 sem reimplementar índices/agregações na aplicação; D2 obrigaria a *read-modify-write* do bloco inteiro.
  - **Família de Colunas / *Wide-Column*** (distinto de colunar OLAP como Parquet/DuckDB): modelação *query-driven* por *partition key* obrigaria a duplicar dados em várias tabelas para servir P1, P2, P3 e declarante (evitando *hot partitions* sobre `flow`), agravando espaço e consistência na carga anual D2, além de agregação analítica limitada.
  - **Grafo:** apesar da aparência de rede bilateral, P1 e P2 nem usam `partner_code` e P3 tem 1 só salto (`IXSCAN 12 ms`); com apenas `221` países para `3,32 M` séries / `26,3 M` fluxos anuais × `558` produtos, dominam agregações numéricas e não travessias multi-salto (grafo só compensaria em perguntas futuras de reexportação / cadeias de abastecimento multi-salto).
- **Relacional como referência e Variedade (`c6`, `c7`):** reconhece-se honestamente que um SGBD relacional moderno (ex.: PostgreSQL) suportaria `52,4 M` de linhas / `~600 MiB` com integridade referencial nativa (*foreign keys*) e SQL forte em P1/P2. Assume-se a **Variedade baixa** na origem (CSV tabular uniforme de `16` colunas — distinto de Velocidade anual), mas evidencia-se a **heterogeneidade medida** dentro das observações (7 combinações de medidas, flags opcionais cuja omissão em `A` poupou `792,3 MiB` de BSON no script 16, séries esparsas `1–39` anos, `removed_in_load_id` opcional, `59,8%` unilaterais em C), tratada em documentos sem tabelas cheias de `NULL`, com **flexibilidade controlada** via `$jsonSchema` `strict` (D11) e referências pequenas (`~15 KB`, D8).
- **Modelo de Documentos e MongoDB (`d8`, `d9`):** o modelo documental é o único dos 4 NoSQL que responde ao conjunto P1–P3 + CRUD + D2 numa só coleção principal (`trade_flows`), assumindo explicitamente 4 compromissos (verificação referencial no carregador `23_carregar.py`, `COLLSCAN ~1 s` em P1/P2, *soft state* BASE em `C` e limite `16 MiB`/doc longe do teto com máx. medido `4.344 B`). O **MongoDB** justifica-se pelas capacidades concretas usadas/previstas (índices compostos/únicos/*multikey*, `$jsonSchema` + `$expr`, Aggregation Pipeline com `$lookup`/`$merge`, atualização atómica `F1`, Change Streams, WiredTiger `zstd` comprovadamente viável em 8 GB com `505,9 MiB` e cache `2.734 / 3.543 MiB`, *replica set*, *sharding* e RBAC na Fase 2), sem afirmar desempenho comparativo não medido face a outros motores documentais (Regra 5).
- **Fontes e entregáveis (`e10`, `e11`):** fontes `N1`–`N7` registadas em `docs/fontes/REFERENCIAS.md` como **`a ler`** (a validar pelo grupo antes do relatório final); decisão **D13** em `DECISOES.md`; rascunho da Secção 2 em `relatorio/02_modelo_nosql.md`.

*Nota de transparência (Regra 1):* resposta direta/guiada de `mppc-dev` em `a2`; intuições iniciais de `mppc-dev` afinadas pelo tutor (com correção explícita de 3 armadilhas: mito de escala do relacional em `c6`, confusão Variedade/Velocidade em `c7` e afirmação de desempenho comparativo não medido em `d9`) e confirmadas por `mppc-dev` em `c6`, `c7` e `d8`; **propostas do tutor, confirmadas por `mppc-dev`** em `a1`, `b3`, `b4`, `b5`, `d9`, `e10` e `e11`.

