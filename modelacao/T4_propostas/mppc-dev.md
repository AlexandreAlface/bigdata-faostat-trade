# Ficha de trabalho (tutor) — Secção 4: Arquitetura distribuída, CAP e BASE (T4.1–T4.4)

- **Membro:** `mppc-dev` (revisão futura em PR por `AlexandreAlface`)
- **Branch:** `t4-arquitetura-distribuida-mppc-dev`
- **Issues cobertas:** `#26` (T4.1), `#27` (T4.2), `#28` (T4.3), `#29` (T4.4)
- **Data:** 2026-12-07
- **Regra do tutor (Regra 3 do enunciado):** o tutor apresenta factos medidos e coloca perguntas orientadoras; o estudante analisa e decide passo a passo. Só quando `mppc-dev` pedir explicitamente uma proposta é que o tutor a formula explicada, registando-a como **"proposta do tutor, confirmada por `mppc-dev`"**.
- **Regra de evidência (Regras 4 e 5):** todos os números abaixo provêm de `resultados/` ou de fontes verificadas; qualquer projeção ou inferência tem de ser marcada como **`dedução:`**. Fontes novas entram em `docs/fontes/REFERENCIAS.md` com URL validado em HTTP 200 e estado **`a ler`**.

---

## 0. Factos medidos do projeto relevantes para a Secção 4

| Dimensão | Facto medido | Fonte |
|---|---|---|
| Coleção principal (`trade_flows`, B2) | `3.319.673` documentos (`26.313.458` entradas de ano; média `7,93`, máx. `39` anos/doc); BSON descomprimido `2.249,8 MiB` (`711 bytes/doc`, máx. `4.344 bytes`) | `resultados/12_tamanho_modelos.txt`, `15_ingestao_incremental.txt`, `16_esquema_campos.txt` |
| Espaço em disco e índices (`zstd`, 4 índices) | Máquina 31 GiB: disco dados `446,8 MiB` + índices `160,6 MiB` (`_id_` `35,5`, `chave_unica` `80,2`, `declarante_flow` `23,7`, `flow_item` `21,2`) = **`607,3 MiB`**. Máquina 8 GB (T3.9, 3 índices): disco `366,2 MiB` + índices `139,5 MiB` = `505,9 MiB`, cache WiredTiger `2.734 / 3.543 MiB` | `resultados/26_indices_faostat_trade_inventario.txt`, `23_carregar_faostat_trade_mppc-dev.txt` |
| Coleções de referência / sistema | `countries` (`221` docs), `items` (`572`), `flags` (`4`), `loads` (`2`) — `< 0,2 MiB` no total | `resultados/23_carregar_faostat_trade.txt` |
| Coleção derivada (`mirror_flows`, modelo C, Fase 2) | `18.740.781` docs (`40,2%` com os dois lados); chegada de `2024` regenera `718.345` docs (`3,8%`) | `resultados/12_tamanho_modelos.txt`, `15_ingestao_incremental.txt` |
| Ritmo da fonte e da ingestão incremental (D2, D12) | Releases `full` anuais em dezembro (dois em 2020 e 2023) + `revision`/`partial` pontuais que também alteram anos antigos (`D3`); atraso da fonte ~1 ano (`2024` chega incompleto: `117` declarantes vs `152` em `2023`). Carga 2 (`2024`, lotes de `5.000`, pipeline atómica por doc `F1`): `996.310` docs (`55.294` criados, `941.016` alterados = `94,5%`, `2.323.363` não tocados); escrita `136,1 s` / total `277,0 s` (31 GiB) e escrita `296,7 s` / total `539,0 s` (8 GB) | `docs/fontes/FAOSTAT_history_updates.pdf` (`D3`), `resultados/15_ingestao_incremental.txt`, `23_carregar_faostat_trade*.txt`, `28_consultas_faostat_trade.txt` |
| Rastreabilidade e retoma (D11, D12) | Cada entrada em `years` guarda `load_id` (e opcionalmente `removed_in_load_id`); `loads` grava `started_at` no início e só escreve `finished_at` após o passo 6c (*soft delete*) e todas as verificações passarem. Após `SIGKILL` (T3.9): servidor regressou em `4 s`, `0` docs confirmados perdidos (`706.500 >= 705.000`), retoma `F1` idempotente, mas `estimatedDocumentCount()` ficou errado (`3.125.627` vs `3.264.379`) até `validate` | `DECISOES.md` (D11, D12), `resultados/23_carregar_t39_teste_servidor.txt` |
| Padrões de acesso (T3.1, T3.11, T3.13, T5.3) | **P1:** `flow:"Import"` + `item_code` (`$in`) + `reporter_code` (`130` painel) + `years` (`$elemMatch` 2016–2023) → `flow_item` (`42.587` exam. para cereais, `362 ms` vs `2.460 ms` `COLLSCAN`). **P2:** `flow:"Export"` global = `1.576.974` docs (`47,5%`), agregação `~23 s`; por produto (C4 azeite 2018–2023) = `6.074` exam., `16 ms` vs `2.280 ms` `COLLSCAN` (`147×`). **P3:** `partner_code:185, flow:"Import"` = `15.628` docs (`0,5%`), `chave_unica` (`151 ms` agreg., `40 ms` `distinct`). **Por país declarante (Portugal 174):** `33.860` docs, `declarante_flow` (`23 ms`). **Carga `F1`:** *upsert* sempre pelos 4 campos de `chave_unica` | `resultados/13_documentos_por_filtro.txt`, `26_indices_faostat_trade.txt`, `28_consultas_faostat_trade.txt`, `29_desempenho_faostat_trade.txt` |
| Enviesamento no Parquet por declarante (`02_por_declarante.csv`) | `195` declarantes (linhas do Parquet, **não** docs B2): máx. Países Baixos (`150`) `2.026.807` (`3,87%`), top-10 `27,84%`, top-20 `43,36%`, mediana `134.363`, mín. URSS (`228`) `2.434` (rácio `833×`). `220` parceiros; `558` produtos com dados; `2` sentidos (`flow`) | `resultados/02_perfil.txt`, `resultados/02_por_declarante.csv` |

---

## Bloco A — T4.1 (`#26`): Fechar D4 — Leituras durante cargas incrementais, mistura de releases e BASE

> **Objetivo:** fechar a decisão **D4** (`DECISOES.md`, atualmente *em aberto*), ligando a realidade medida das cargas incrementais (`23_carregar.py`) e da coleção derivada C (`mirror_flows`) às propriedades **BASE** e delimitando claramente a fronteira face ao **CAP**.

### Perguntas do tutor (`a1`–`a3`)

- **`a1` — Mistura de releases durante a carga incremental em `trade_flows`:**
  Durante os ~2 a 5 minutos em que o carregador aplica blocos de `5.000` documentos via `F1` (ou entre uma falha a meio e a retoma), um leitor em `trade_flows` pode ver parte dos documentos já com o novo `load_id`/ano e outra parte ainda no estado anterior (e `mirror_flows` ainda no estado anterior até à regeneração).
  1. Para o caso de estudo FAOSTAT TM (análise histórica anual), **é aceitável** permitir leituras durante essa janela sem bloqueios nem transações multi-documento? Porquê?
  2. Como é que os campos já desenhados em D11/D12 (`years.load_id`, `years.removed_in_load_id` e `loads.finished_at`) permitem a uma consulta **detetar** se há uma carga em curso ou **isolar** apenas dados de cargas já concluídas? *(Atenção: pensa também no caso de uma `revision` de anos antigos, não só na chegada de um ano novo!)*

- **`a2` — Mapeamento concreto para BASE (*Basically Available*, *Soft state*, *Eventually consistent*):**
  Como concretizas **cada uma das três propriedades BASE** com mecanismos **reais do nosso sistema** (evitando definições genéricas), separando explicitamente o que já existe na Fase 1 (`trade_flows` + `loads`) do que só entra na Fase 2 (`mirror_flows` + Change Streams + *replica set*)?

- **`a3` — Fronteira CAP vs BASE (pergunta de defesa oral):**
  Na T3.3 ficou registado: *"mistura durante cargas é BASE, não CAP"*. Como explicas em 2–3 frases claras a diferença entre a **consistência eventual (BASE)** observada durante uma carga/regeneração e o **C (Consistência)** do teorema CAP?

### Respostas de `mppc-dev` e acompanhamento do tutor (Bloco A)

#### Ronda 1 (`v1`, 2026-12-07)
- **`a1` (`mppc-dev`):** *"o ideal era permitir, nao sei."*
  - **Feedback do tutor:** Intuição certa quanto a permitir leituras, mas falta justificar **porquê** (1 carga anual vs risco/custo de bloquear `996.310` documentos numa transação multi-documento) e explicar **como** o nosso esquema (`loads.finished_at` e `years.load_id`) permite detetar uma carga em curso — incluindo a armadilha de uma `revision` (onde a F1 substitui o ano no sítio e filtrar `load_id` não recupera o valor antigo).
- **`a2` (`mppc-dev`):** *"Basicaly available tornar todo o sistema ativo com menor numero de quedas possivel, soft state para moder fazer metamorfose com o tempo e eventual consistency para guardar dados com o tempo."*
  - **Feedback do tutor:** Definições ainda genéricas (sem ligar a coleções/mecanismos reais do projeto) e imprecisão em *Eventually consistent*: não significa "guardar dados com o tempo", mas sim **convergir para o mesmo estado consistente** assim que as escritas/propagações terminam. Falta mapear cada uma das 3 letras a factos concretos da Fase 1 (`trade_flows`, `loads`, `23_carregar.py`) e da Fase 2 (`mirror_flows`, Change Streams, réplicas).
- **`a3` (`mppc-dev`):** *"o C do teorema CAP é consistencia no qual parte do principio que o sistema nao tem dados errados e inconcistentes e a consistencia eventual tem a haver com dados concistentes com base no tempo que passa, no qual é usado o unified log para tal"*
  - **Feedback do tutor (2 correções técnicas importantes):**
    1. **C no CAP ≠ "sem dados errados"** (isso é integridade/validação, como o nosso `$jsonSchema` ou o C de ACID). No teorema CAP, **C** significa que **todos os nós distribuídos devolvem a mesma leitura mais recente** (consistência/linearizabilidade entre réplicas face a uma partição de rede `P`).
    2. **`unified log`:** termo típico de arquiteturas de *streaming* (ex.: Kafka), não do MongoDB. No MongoDB, a replicação e os *Change Streams* (Fase 2) assentam no **`oplog`** (*operations log* do *replica set*); na Fase 1 a convergência em `trade_flows` dá-se ao terminar o `23_carregar.py` (`finished_at` em `loads`).

#### Proposta do tutor para fechar Bloco A (T4.1 / D4) — *a confirmar por `mppc-dev`*
- **`a1` (Leituras durante cargas e mistura de releases):** Permitir leituras durante cargas incrementais em `trade_flows` **sem bloqueios globais nem transações multi-documento**. *Porquê:* atualização anual (~1 ano de atraso na fonte `D3`), janela de escrita curta (`136,1 s` em 31 GiB / `296,7 s` em 8 GB para `996.310` docs em lotes de `5.000`), inviabilidade prática de envolver ~1 M documentos numa única transação multi-documento no MongoDB (limites de duração/memória/*oplog* — a referenciar no manual), e integridade preservada por documento pela atomicidade da `F1` (`G31`). *Controlo:* consultar `loads` (`{finished_at: {$exists: false}}`) deteta em 1 consulta se há carga em curso ou falhada; `years.load_id` garante rastreabilidade do release por entrada, mas **não** substitui `loads.finished_at` numa `revision` de anos antigos (porque a `F1` substitui o ano no sítio — filtrar `load_id` omitiria anos já revistos em vez de recuperar a versão anterior).
- **`a2` (BASE concreto):**
  - *Basically Available:* `trade_flows` continua legível durante a carga em lotes (Fase 1) e P1–P3 continuam servidas enquanto `mirror_flows` regenera (Fase 2).
  - *Soft state:* estado intermédio observável durante os blocos da carga e antes do passo 6c em `trade_flows` (Fase 1), e desfasamento temporário de `mirror_flows` face a `trade_flows` até à regeneração parcial (`718.345` docs de 2024 = `3,8%`) (Fase 2, já decidido em D5).
  - *Eventually consistent:* na Fase 1, convergência selada no fim do `23_carregar.py` (retoma idempotente `F1`, verificações 100% iguais ao Parquet e escrita de `loads.finished_at`); na Fase 2, convergência de `mirror_flows` via *Change Streams* sobre o `oplog` (com *resume tokens*, `G3`) e das réplicas do *replica set*.
- **`a3` (Fronteira CAP vs BASE):** O `C` do CAP é consistência/linearizabilidade entre **nós distribuídos** durante uma **partição de rede (`P`)**, não validação de dados (`$jsonSchema`). A mistura durante lotes e o atraso de `mirror_flows` acontecem mesmo sem partição (até num só nó): são propriedades **BASE** ao nível aplicacional, distintas do compromisso CAP da replicação (T4.2/T4.4).
- **Estado:** **confirmada por `mppc-dev`** (2026-12-07: *"acho bem, podes seguir ja entendi"* / *"escolhe as melhores possiveis"*) → **proposta do tutor, confirmada por `mppc-dev`** (a partir da ronda `v1` e correções técnicas; declarar na T6.2).

---

## Bloco B — T4.2 (`#27`): Proposta de *Replica Set* (n.º de nós, tolerância a falhas e papel dos secundários)

> **Objetivo:** definir e justificar a topologia de replicação do MongoDB (nova decisão **D14**), garantindo coerência com D2 (Change Streams na Fase 2), com o perfil *read-heavy* e com os limites de recursos do grupo.

### Perguntas do tutor (`b1`–`b3`)

- **`b1` — Número de nós e quórum de eleição:**
  Entre **3 nós com dados (`P-S-S`)**, **2 nós com dados + 1 *Arbiter* (`P-S-A`)** e **5 nós com dados**, qual propões como arquitetura-alvo?
  1. Pela regra da maioria ($\lfloor N/2 \rfloor + 1$), quantas falhas simultâneas tolera a tua escolha mantendo eleição automática de novo *Primary*?
  2. Porque é que **2 nós** (sem árbitro) ou **4 nós** são más escolhas em termos de tolerância a falhas vs custo?
  3. Que risco específico existe num **`P-S-A`** combinado com `w: "majority"` quando o único *Secondary* cai (ou fica inacessível)?

- **`b2` — Distribuição de leituras, escritas, *backups* e *Change Streams*:**
  1. Para onde vão **sempre** as escritas do `23_carregar.py` num *replica set* MongoDB?
  2. Faz sentido encaminhar consultas analíticas pesadas (ex.: P2 com `~23 s` de agregação ou `COLLSCAN` de `~2,5 s`), `mongodump` (T5.2) ou *Change Streams* (D2, Fase 2) para um **Secondary** (`readPreference: "secondaryPreferred"`)? Que compromisso (*replication lag* vs isolamento de carga do Primary) isso implica, e porque é aceitável (ou não) no FAOSTAT TM?

- **`b3` — Arquitetura-alvo vs viabilidade na Fase 2 (8 GB / 31 GiB / Atlas):**
  A base inteira ocupa `607,3 MiB` em disco (`zstd` + 4 índices) e `2.249,8 MiB` em BSON descomprimido. O que muda em consumo de disco/RAM (incluindo o *oplog*) quando passamos de 1 nó *standalone* para 3 nós na Fase 2 (Docker local vs MongoDB Atlas)? Como distinguimos claramente o que é **proposta arquitetural na Fase 1** do que será **implementado e medido na Fase 2**?

### Respostas de `mppc-dev` e acompanhamento do tutor (Bloco B)

- **Pedido de `mppc-dev` (2026-12-07):** *"escolhe as melhores opçoes para tudo"* → **propostas do tutor (explicadas), a confirmar por `mppc-dev`** (Regra 3 do enunciado).

#### Proposta do tutor para o Bloco B (T4.2 / D14) — *a confirmar por `mppc-dev`*
- **`b1` (Topologia e quórum):** **3 nós com dados — `P-S-S` (1 *Primary* + 2 *Secondaries*, todos votantes)** (`[A5]`, `[A6]`).
  - *Quórum:* $\lfloor 3/2 \rfloor + 1 = 2$ votos → tolera **1 falha simultânea** (mesmo do *Primary*), com eleição automática de novo *Primary* em segundos e mantendo cópia completa dos dados.
  - *Alternativas rejeitadas:*
    - **2 nós sem árbitro:** quórum 2/2 → tolera **0 falhas** (a queda de 1 nó impede escritas).
    - **4 nós:** quórum 3/4 → tolera só **1 falha** (igual a 3 nós) pagando +33% de recursos.
    - **5 nós com dados:** tolera 2 falhas (quórum 3/5), mas é excessivo em custo/RAM para uma base de `607,3 MiB` em disco com 1 carga anual.
    - **`P-S-A` (2 nós com dados + 1 *Arbiter*):** rejeitado como arquitetura-alvo porque só tem 2 nós com dados; com `w: "majority"`, a queda do único *Secondary* bloqueia/expira todas as escritas maioritárias e cria pressão na cache WiredTiger (`[A6]`, `[A10]`).
- **`b2` (Papel do *Primary* e dos *Secondaries*):**
  - *Escritas (`23_carregar.py`, CRUD):* sempre no **Primary** (arquitetura *single-primary* `[A5]`), replicadas via `oplog` (`[A7]`).
  - *Leituras analíticas (P1–P3), `mongodump` (T5.2) e *Change Streams* (D2, Fase 2):* preferencialmente em **Secondaries (`readPreference: "secondaryPreferred"`)** (`[A7]`) para isolar agregações pesadas (P2 `~23 s`, `COLLSCAN` `~2,5 s`) e *backups* do *Primary*. O risco de *replication lag* é aceitável num dataset anual com ~1 ano de atraso na fonte.
  - *Exceção obrigatória:* as **verificações pós-carga do `23_carregar.py`** (antes de gravar `loads.finished_at`) usam **`readPreference: "primary"`** + `readConcern: "majority"` para validar o estado exato acabado de carregar.
- **`b3` (Fase 1 vs Fase 2 e recursos):**
  - Fase 1 = proposta fundamentada (execução atual em *standalone*, onde um `SIGKILL` na T3.9 deixou o servidor indisponível `4 s` e invalidou `estimatedDocumentCount()`). Fase 2 = implementação de `P-S-S`, ensaios de *failover* e ativação de *Change Streams* (`G3`).
  - *`dedução:` consumo de recursos em `P-S-S`:* 3 réplicas triplicam os dados+índices em disco (`3 × 607,3 MiB ≈ 1,8 GiB`) mais o `oplog` de cada nó (omissão MongoDB 8.0: 5% do disco livre, mín. `990 MiB`, máx. `50 GiB` `[A7]`; ex.: `~1 GiB` por nó em ensaio local → `~4,8 GiB` totais). Em Docker na máquina de `8 GB`, obriga a limitar `--wiredTigerCacheSizeGB` (ex.: `0,5–1 GiB`/nó); na máquina de `31 GiB` ou em MongoDB Atlas corre com folga.
- **Estado:** **confirmada por `mppc-dev`** (2026-12-07: *"escolhe as melhores opçoes para tudo"* / *"escolhe as melhores possiveis"*) → **proposta do tutor, confirmada por `mppc-dev`** (declarar na T6.2).

---

## Bloco C — T4.3 (`#28`): Proposta de *Sharding* — Necessidade real e candidatas a *shard key*

> **Objetivo:** avaliar com rigor crítico quando o *sharding* se justifica, comparar candidatas a *shard key* à luz dos dados medidos e dos filtros P1–P3, e fechar a escolha (nova decisão **D15**).

### Perguntas do tutor (`c1`–`c4`)

- **`c1` — Honestidade crítica: precisamos de *sharding* hoje, e em que coleções?**
  Com `607,3 MiB` em disco+índices e `2.249,8 MiB` de BSON, `trade_flows` cabe confortavelmente num único nó (até na cache de `3.543 MiB` da máquina de 8 GB).
  1. O *sharding* é necessário para o volume atual (`1986–2024`), ou justifica-se como **arquitetura preparada para crescimento futuro** (além de requisito da Fase 2)? Que cenários concretos de escala fariam ultrapassar 1 nó?
  2. Que coleções devem ser *sharded* (`trade_flows`, e eventualmente `mirror_flows` na Fase 2) e quais ficam **não-*sharded*** (e porquê)?

- **`c2` — Comparação das candidatas a *shard key* em `trade_flows`:**
  *(Opcional antes de fechar `c2`: decidir se corremos um script só de leitura sobre `faostat_trade` para medir a distribuição exata de **documentos B2** e bytes por `reporter_code`, `partner_code`, `item_code` e `{partner_code, flow}`, em vez de inferir apenas das linhas do Parquet em `02_por_declarante.csv`.)*
  Avalia cada candidata nos 4 critérios do MongoDB — **cardinalidade**, **distribuição/enviesamento (*jumbo chunks* / *hotspots*)**, **monotonicidade na ingestão** e **isolamento de consultas (P1, P2, P3, CRUD por declarante, carga `F1` *upsert*) + compatibilidade com o índice único `{partner_code, flow, reporter_code, item_code}`**:
  1. `{_id: "hashed"}` (e `_id` em *range*)
  2. `{flow: 1}`
  3. `{reporter_code: 1}` vs `{reporter_code: "hashed"}`
  4. `{flow: 1, item_code: 1}` (ou `{item_code: 1}`)
  5. `{partner_code: 1, flow: 1}` (ou `{partner_code: "hashed"}`)
  6. Composta de alta cardinalidade / prefixo da chave única (ex.: `{partner_code: 1, flow: 1, reporter_code: 1}` ou `{partner_code: 1, flow: 1, reporter_code: 1, item_code: 1}` em *range* vs *hashed* composto)

- **`c3` — Escolha da *shard key* para `trade_flows` e compromissos aceites:**
  1. Qual é a tua escolha final de *shard key* para `trade_flows` e porquê?
  2. Quais operações ficam ***targeted*** (1 *shard* ou subconjunto) e quais ficam ***scatter-gather*** (todos os *shards* — e quando é que *scatter-gather* é aceitável ou até útil para paralelizar agregações globais como a P2)?
  3. A escolha preserva a unicidade global da `chave_unica` da D10/D11 sem alterar o esquema?

- **`c4` — *Sharding* da coleção derivada `mirror_flows` (modelo C, Fase 2):**
  Em `mirror_flows` (`18.740.781` docs, um documento por `exporter_code + importer_code + item_code + year`), porque seria uma **armadilha clássica** usar `{year: 1}` como *shard key* quando chega um ano novo (`2024` = `718.345` docs)? Que alternativa evita esse *write hotspot*?

### Respostas de `mppc-dev` e acompanhamento do tutor (Bloco C)

- **Pedido de `mppc-dev` (2026-12-07):** *"escolhe as melhores opçoes para tudo"* → **propostas do tutor (explicadas), a confirmar por `mppc-dev`**.
- **Evidência medida nova (script só de leitura sobre `tm_long.parquet`):** `analises/31_perfil_sharding.py` → `resultados/31_perfil_sharding.txt` (`20,3 s`, `DUCKDB_MEMORY_LIMIT=4GB`, todas as conferências iguais: `3.319.673` docs B2, `26.313.458` anos, `996.310` docs em 2024, Portugal `33.860`, Rússia `33.938`, P3 `15.628`, `18.740.781` docs C, `718.345` docs C em 2024).

#### Resumo das medições reais (`resultados/31_perfil_sharding.txt`) — `trade_flows` (B2)

| Candidata a *shard key* | Card. | Mediana | Máx. docs | Top-1% | Card. tocada 2024 | Prefixo `chave_unica`? |
|---|---:|---:|---:|---:|---:|---|
| `{flow}` | 2 | 1.659.837 | 1.742.699 | 52,50% | 2 | Não |
| `{reporter_code}` | 195 | 11.240 | 80.024 | 2,41% | 117 | Não |
| `{partner_code}` | 220 | 9.131 | 79.078 | 2,38% | 198 | Sim |
| `{item_code}` | 558 | 4.853 | 36.421 | 1,10% | 523 | Não |
| `{reporter_code, flow}` | 390 | 6.093 | 47.415 | 1,43% | 234 | Não |
| `{partner_code, flow}` | 439 | 4.816 | 49.244 | 1,48% | 396 | Sim |
| `{flow, item_code}` | 1.107 | 2.453 | 19.899 | 0,60% | 1.031 | Não |
| **`{partner_code, flow, reporter_code}`** | **58.215** | **17** | **458** | **0,01%** | **27.956** | **Sim** |
| `{partner_code, flow, reporter_code, item_code}` | 3.319.673 | 1 | 1 | 0,00% | 996.310 | Sim |

#### Proposta do tutor para o Bloco C (T4.3 / D15) — *a confirmar por `mppc-dev`*
- **`c1` (Necessidade real vs crescimento e coleções):**
  - *Honestidade crítica:* com **`607,3 MiB`** em disco+índices (`2.249,8 MiB` BSON descomprimido) e crescimento anual medido em 2024 de `+55.294` docs (`+1,7%`), `trade_flows` **não precisa de *sharding* hoje por volume** (cabe inteira até na cache de `3.543 MiB` da máquina de 8 GB). O *sharding* propõe-se (i) para a implementação experimental da Fase 2 (20%) e (ii) para **escalabilidade futura** (ex.: integrar outros domínios FAOSTAT ou comércio mensal UN Comtrade todos os capítulos, histórico multi-release sem sobrescrever revisões, escalar `mirror_flows` com `18,7 M` docs e paralelizar agregações pesadas como a P2 de `~23 s`).
  - *Coleções sharded vs não-sharded:* **`trade_flows`** (e, na Fase 2, **`mirror_flows`**) são *sharded*; **`countries` (`221`), `items` (`572`), `flags` (`4`) e `loads` (`2`)** ficam **não-*sharded*** (`< 0,2 MiB` no total; evitar custo de encaminhamento para `$lookup`).
- **`c2` e `c3` (Escolha da *shard key* para `trade_flows`):** **`{partner_code: 1, flow: 1, reporter_code: 1}`** (*ranged compound shard key*).
  - *Porquê vence nos 4 critérios do MongoDB (`[A8]`, `[A9]`):*
    1. **Cardinalidade e distribuição (zero *jumbo chunks*):** `58.215` chaves; máximo absoluto **`458` docs (`0,0138%`)** e `14.717` entradas de ano (`0,0559%`; `dedução:` ~1,2 MiB BSON, >100× abaixo do tamanho de *chunk* por omissão de `128 MB` `[A8]`).
    2. **Sem monotonicidade / sem *write hotspot*:** na carga de `2024`, as `996.310` operações distribuem-se por **`27.956` chaves distintas**.
    3. **Unicidade global e zero índice extra:** é **prefixo exato de `chave_unica`** (`{partner_code, flow, reporter_code, item_code}`), requisito obrigatório do MongoDB para garantir unicidade global numa coleção *sharded* (`[A9]`), reaproveitando o índice já existente.
    4. **Isolamento de consultas e compromissos:** ***targeted*** em **P3** (`partner_code: 185, flow: "Import"`, `15.628` docs), **CRUD R1** e em **100% dos *upserts* da carga anual `F1`**; ***scatter-gather*** em **P1**, **P2** e consultas só por `reporter_code` — compromisso aceite porque na **P2** (`47,5%` dos docs, `~23 s` em 1 nó) o *scatter-gather* paraleliza a agregação entre *shards* e na **P1** cada *shard* usa o seu índice local `flow_item`.
  - *Alternativas rejeitadas:* `{flow}` (card. 2, *jumbo chunks*); `{_id: 1}` (monotónica) e `{_id: "hashed"}` (quebra unicidade global e torna tudo *scatter-gather*); `{reporter_code}` (`181×` máx./mín. em docs B2; `833×` em linhas no `02_por_declarante.csv`), `{reporter_code, flow}`, `{item_code}` e `{flow, item_code}` (nenhuma é prefixo de `chave_unica` → impedem unicidade global em cluster *sharded* `[A9]`); `{partner_code}` (`220`) e `{partner_code, flow}` (`439`) (cardinalidade limitada, risco de *jumbo chunks* com crescimento futuro); *hashed* composto `{partner_code: 1, flow: 1, reporter_code: "hashed"}` (índices *hashed* não admitem restrição `unique` `[A9]`). A chave completa de 4 campos (`3.319.673` valores) também é válida, mas o prefixo de 3 campos já elimina *jumbo chunks* e preserva **localidade de todos os produtos de um mesmo par bilateral** no mesmo *chunk*.
- **`c4` (*Sharding* de `mirror_flows` / modelo C na Fase 2):**
  - **Rejeitada `{year: 1}`:** medido em `31_perfil_sharding.txt` — cardinalidade `39` e **`card.2024 = 1`** (`718.345` docs de `2024` vão 100% para um único valor monotónico num único *shard* → *write hotspot* clássico).
  - **Proposta:** **`{exporter_code: 1, importer_code: 1}`** (card. `34.495`, máx. `15.490` docs = `0,08%`, `19.295` chaves tocadas em `2024`; prefixo da chave única de C e mantém juntos todos os anos/produtos de cada par bilateral para a Veracidade; se crescer para granularidade mensal, refinar para `{exporter_code: 1, importer_code: 1, item_code: 1}`, card. `2.265.866`, máx. `39` docs).
- **Estado:** **confirmada por `mppc-dev`** (2026-12-07: *"escolhe as melhores opçoes para tudo"* / *"escolhe as melhores possiveis"*) → **proposta do tutor, confirmada por `mppc-dev`** (apoiada pelas medições de `resultados/31_perfil_sharding.txt`; declarar na T6.2).

---

## Bloco D — T4.4 (`#29`): *Read Concern*, *Write Concern* e Teorema CAP

> **Objetivo:** escolher `writeConcern` e `readConcern` por perfil de operação, fundamentando no Teorema **CAP** (e nuance PACELC) e fechando a síntese CAP + BASE (nova decisão **D16**).

### Perguntas do tutor (`d1`–`d4`)

- **`d1` — Posicionamento do MongoDB no Teorema CAP (e nuance de configuração):**
  1. Num *replica set* de 3 nós sujeito a uma partição de rede (`P`), onde se posiciona o MongoDB (**CP** vs **AP**) e porquê (eleição de Primary por maioria / proteção contra *split-brain*)?
  2. Porque é impreciso dizer que "o MongoDB é sempre CP independentemente das opções"? O que muda se o cliente usar `w: 1` + `readConcern: "local"` + `readPreference: "secondaryPreferred"` durante uma falha ou partição?
  3. *(Nuance PACELC)* Sem partição de rede (`E`), que compromisso entre **latência (`L`)** e **consistência (`C`)** escolhemos no nosso sistema?

- **`d2` — *Write Concern* por perfil de operação:**
  Que `writeConcern` (`w: "majority"`, `w: 1`, `j: true`, `wtimeout`) escolhes para:
  1. Registos de controlo em `loads` e coleções de referência (`countries`, `items`, `flags`);
  2. Lotes de `5.000` documentos da carga incremental (`23_carregar.py`) em `trade_flows`?
  Justifica face ao perfil anual das escritas (D2) e ao que aconteceria num *failover* logo após uma confirmação `w: 1` (e lembra a medição planeada `w: 1` vs `w: "majority"` na Fase 2!).

- **`d3` — *Read Concern* por perfil de leitura:**
  Que `readConcern` (`"local"`, `"majority"`, `"snapshot"`, `"linearizable"`) escolhes para:
  1. As verificações pós-carga do `23_carregar.py` (antes de gravar `finished_at` em `loads`);
  2. As consultas analíticas P1–P3 (e porque é que `"linearizable"` seria desproporcionado aqui, enquanto `"snapshot"` pode ser interessante numa consulta longa durante uma carga)?

- **`d4` — Síntese final CAP + BASE (pergunta integradora da defesa):**
  Como explicas de forma coerente e sem contradição que a nossa arquitetura combina **CP ao nível da replicação dos dados** (`replica set` + `w: "majority"` + `readConcern: "majority"`) com **BASE ao nível aplicacional** (cargas incrementais em lotes e coleção derivada `mirror_flows` atualizada de forma assíncrona via Change Streams)?

### Respostas de `mppc-dev` e acompanhamento do tutor (Bloco D)

- **Pedido de `mppc-dev` (2026-12-07):** *"escolhe as melhores opçoes para tudo"* → **propostas do tutor (explicadas), a confirmar por `mppc-dev`**.

#### Proposta do tutor para o Bloco D (T4.4 / D16) — *a confirmar por `mppc-dev`*
- **`d1` (Posicionamento CAP e nuance PACELC):**
  - *Sob partição de rede (`P`):* num *replica set* `P-S-S`, o MongoDB é **CP** (`[A1]`, `[A6]`, `[A12]`) — apenas a partição com maioria ($\ge 2$ de 3 nós) mantém ou elege um *Primary* e aceita escritas; o nó isolado desce a *Secondary* e recusa escritas (evita *split-brain*, sacrificando disponibilidade de escrita).
  - *Nuance de configuração:* dizer apenas "MongoDB é sempre CP" é impreciso; com `w: 1` + `readConcern: "local"` + `readPreference: "secondaryPreferred"`, o comportamento desloca-se para **AP** nas leituras (leituras potencialmente *stale* de um nó isolado) e admite *rollbacks* de escritas não replicadas para a maioria (`[A10]`, `[A11]`, `[A12]`).
  - *PACELC (`[A3]`):* em partição → **PC**; sem partição (**E**) → **EC** nas cargas anuais e verificações (`w: "majority"`, `readConcern: "majority"`), e **EL** (descarga do *Primary* / menor contenção) em leituras analíticas em *Secondaries* (`secondaryPreferred`), onde fora da janela anual de 2–5 min o atraso de replicação é nulo.
- **`d2` (*Write Concern*):**
  - **`{ w: "majority", j: true }` (com `wtimeout`, ex. `10.000 ms` — `dedução:` ajustável na Fase 2)** para **todas as escritas** (tanto `loads` e referências como os lotes de `5.000` da carga incremental `23_carregar.py` em `trade_flows`; `w: "majority"` já é a omissão no MongoDB 8.0 em `P-S-S` `[A10]`).
  - *Porquê:* com apenas 1–2 cargas anuais (~5–10 min face a ~1 ano de atraso da FAO), o custo extra de latência da replicação maioritária e *journaling* é desprezável face ao ganho de durabilidade — com `w: 1`, um *failover* do *Primary* logo após gravar um lote ou `loads.finished_at` poderia causar *rollback* de dados dados como carregados. (A Fase 2 mede o impacto real de `w: 1` vs `w: "majority"` no *replay* anual, D2.)
- **`d3` (*Read Concern*):**
  - *Verificações pós-carga do `23_carregar.py` (antes de `loads.finished_at`):* **`readConcern: "majority"`** + **`readPreference: "primary"`** (`[A11]`) → garante que só se sela `finished_at` sobre dados duravelmente replicados e imunes a *rollback*.
  - *Consultas analíticas P1–P3:* **`readConcern: "majority"`** + **`readPreference: "secondaryPreferred"`** (`[A7]`, `[A11]`) → lê do *majority-commit point* mantido em memória (sem *dirty reads* nem *rollbacks* e sem sobrecarregar o *Primary*).
  - *Alternativas rejeitadas / reservadas:* **`"linearizable"`** rejeitado (exige confirmação de quórum no *Primary* a cada leitura `[A11]`, latência injustificada para análise histórica anual); **`"local"`** preterido por permitir ler dados sujeitos a *rollback* durante uma carga; **`"snapshot"`** (`[A11]`) reservado como opção opcional caso se corra uma agregação longa (ex.: P2 `~23 s`) durante uma carga anual e se exija um retrato pontual sem mistura entre blocos.
- **`d4` (Síntese CAP + BASE sem contradição):**
  - As duas propriedades atuam em **camadas distintas**:
    1. **Camada de replicação/armazenamento (CAP → CP):** `P-S-S` + `w: "majority"` (`j: true`) + `readConcern: "majority"` + atomicidade por documento (`G31`) garantem durabilidade e ausência de *split-brain* sob partição.
    2. **Camada aplicacional e coleções derivadas (BASE):** durante a janela anual de carga em blocos (`trade_flows`) e a regeneração assíncrona de `mirror_flows` via *Change Streams* sobre o `oplog` (Fase 2), aceitamos *Basically Available*, *Soft state* e *Eventually consistent* (`loads.finished_at` sela a convergência), trocando frescura momentânea por disponibilidade e desempenho de leitura (D5).
- **Estado:** **confirmada por `mppc-dev`** (2026-12-07: *"escolhe as melhores opçoes para tudo"* / *"escolhe as melhores possiveis"*) → **proposta do tutor, confirmada por `mppc-dev`** (declarar na T6.2).

---

## Conclusão da ficha (Secção 4 — T4.1–T4.4)

Todas as 4 decisões foram fechadas em `DECISOES.md` (proposta individual de `mppc-dev`, a rever em PR por `AlexandreAlface`):
- **D4 fechada (T4.1, `#26`):** leituras permitidas durante cargas incrementais sem bloqueios nem transações multi-documento; controlo por `loads.finished_at` + rastreabilidade em `years.load_id`; BASE concretizado na Fase 1 e na Fase 2; fronteira clara face ao CAP.
- **D14 decidida (T4.2, `#27`):** *replica set* `P-S-S` de 3 nós com dados (tolera 1 falha; rejeitado `P-S-A`), escritas no *Primary*, leituras analíticas/`mongodump`/*Change Streams* com `secondaryPreferred`, verificações pós-carga sempre no *Primary*.
- **D15 decidida (T4.3, `#28`):** *sharding* preparado para crescimento e Fase 2 (`607,3 MiB` atuais cabem num nó); `trade_flows` com `{partner_code: 1, flow: 1, reporter_code: 1}` (`58.215` chaves, máx. `458` docs, prefixo de `chave_unica`, `27.956` chaves tocadas em 2024 — medido em `resultados/31_perfil_sharding.txt`); `mirror_flows` com `{exporter_code: 1, importer_code: 1}` (rejeitada `{year: 1}`); coleções de referência não-*sharded*.
- **D16 decidida (T4.4, `#29`):** `{ w: "majority", j: true }` em todas as escritas, `readConcern: "majority"` em verificações (`primary`) e P1–P3 (`secondaryPreferred`), posicionamento CP sob partição (PACELC: `PC / EC–EL`) e síntese em duas camadas (CP na replicação + BASE na camada aplicacional).
- **Rascunho do relatório:** `relatorio/04_arquitetura_distribuida.md`.
- **Fontes novas registadas (`a ler`, HTTP 200 validados):** `A1–A12` em `docs/fontes/REFERENCIAS.md` (obrigatório ler e marcar `verificada` antes da versão final do relatório).
