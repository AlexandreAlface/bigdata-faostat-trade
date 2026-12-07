# 4. Arquitetura Distribuída, Teorema CAP e Propriedades BASE

> **Nota de revisão (rascunho da Fase 1 — T4.1–T4.4, `#26`–`#29`):**
> - Proposta redigida na branch `t4-arquitetura-distribuida-mppc-dev` (`mppc-dev`), a rever por `AlexandreAlface` no PR antes da integração na `main` e da montagem final do relatório (T6.1).
> - Decisões de suporte: **D2**, **D4** (fechada na T4.1), **D5**, **D10**, **D11**, **D12**, **D14** (T4.2), **D15** (T4.3) e **D16** (T4.4) em `DECISOES.md`.
> - **Aviso de rigor (Regra 4 do enunciado):** as fontes `[A1]`–`[A12]` registadas em `docs/fontes/REFERENCIAS.md` (URLs validados em HTTP 200) encontram-se no estado **`a ler`** e **têm de ser lidas pelo grupo e passadas a `verificada`** antes da submissão final do relatório. Todas as inferências sem medição direta estão explicitamente assinaladas como **`dedução:`**.

---

## 4.1 Perfil de carga medido e fronteira entre Fase 1 e Fase 2

O desenho de uma arquitetura distribuída só é defensável quando parte da carga de trabalho real do sistema e não de receitas genéricas. No caso de estudo **FAOSTAT Detailed Trade Matrix** (release de 23/12/2025, `52.410.630` linhas no formato longo `[D1]`), as medições da Fase 1 sobre a base `faostat_trade` em MongoDB 8.0 (`zstd`, 4 índices) definem um sistema **predominantemente de leitura analítica (*read-heavy*)**, com escritas raras e concentradas em janelas anuais previsíveis:

- **Dimensão atual da base (`resultados/12_tamanho_modelos.txt`, `16_esquema_campos.txt`, `26_indices_faostat_trade_inventario.txt`):** a coleção principal `trade_flows` (modelo B2, D5/D11) contém `3.319.673` documentos (`26.313.458` entradas de ano; média de `7,93` e máximo de `39` anos por documento), perfazendo `2.249,8 MiB` em BSON descomprimido (`711 bytes/doc`, maior documento `4.344 bytes`). Em disco, com compressão `zstd`, ocupa **`446,8 MiB`** de dados e **`160,6 MiB`** de índices (`_id_` `35,5 MiB`, `chave_unica` `80,2 MiB`, `declarante_flow` `23,7 MiB`, `flow_item` `21,2 MiB`), totalizando **`607,3 MiB`** na máquina de 31 GiB (e `505,9 MiB` com 3 índices na máquina de 8 GB, onde a cache WiredTiger atingiu `2.734` de `3.543 MiB` — `resultados/23_carregar_faostat_trade_mppc-dev.txt`). As 4 coleções auxiliares (`countries` `221`, `items` `572`, `flags` `4`, `loads` `2`) ocupam menos de `0,2 MiB` no total.
- **Padrão de escritas (D2, D12; `resultados/15_ingestao_incremental.txt`, `23_carregar_faostat_trade*.txt`):** a FAO publica um release `full` anual em dezembro (dois em 2020 e 2023) e `revision`/`partial` ocasionais que também alteram anos antigos (`[D3]`), com ~1 ano de atraso na fonte (`2024` chega incompleto: `117` declarantes face a `152` em `2023` — `resultados/28_consultas_faostat_trade.txt`). A carga incremental de `2024` via `analises/23_carregar.py` (blocos de `5.000` documentos com pipeline atómica por documento `F1`) toca `996.310` documentos (`55.294` criados, `941.016` alterados = `94,5%`, `2.323.363` não tocados), com escrita de `136,1 s` (`277,0 s` com verificações) na máquina de 31 GiB e `296,7 s` (`539,0 s` com verificações) na máquina de 8 GB.
- **Padrão de leituras (D10; `resultados/13_documentos_por_filtro.txt`, `26_indices_faostat_trade.txt`, `28_consultas_faostat_trade.txt`, `29_desempenho_faostat_trade.txt`):** coexistem consultas seletivas de baixa latência — **P3** (`partner_code: 185, flow: "Import"`, `15.628` docs = `0,5%`, `151 ms` em agregação / `40 ms` em `distinct` pelo prefixo de `chave_unica`), **P1** sobre subconjunto de produtos (cereais CPC `011`, `42.587` docs examinados, `362 ms` via `flow_item`), **P2 por produto** (C4 azeite, `6.074` docs, `16 ms` vs `2.280 ms` em `COLLSCAN`, ganho de `147×`) e consultas por país declarante (Portugal `174`, `33.860` docs, `23 ms` via `declarante_flow`) — com varrimentos analíticos largos como a **P2 global** (`flow: "Export"`, `1.576.974` docs = `47,5%`, agregação global `~23 s`).
- **Coleção derivada para Veracidade (Fase 2, D5/D2):** `mirror_flows` (modelo C) soma `18.740.781` documentos (`40,2%` com ambos os lados declarados), dos quais a chegada de `2024` regenera `718.345` documentos (`3,8%` — `resultados/15_ingestao_incremental.txt`).

**Fronteira de implementação:** em conformidade com o enunciado (Secção 3, D9), na **Fase 1** a base corre em instância local *standalone* e esta secção **fundamenta e especifica** a arquitetura distribuída-alvo; na **Fase 2** (40% da nota repartidos por replicação/falhas e *sharding*) essa arquitetura é **implementada, configurada com *Change Streams* (`[G3]`) e validada experimentalmente**.

---

## 4.2 Leituras durante cargas incrementais, mistura de releases e BASE (T4.1 / D4)

### 4.2.1 Política de leituras durante a janela de ingestão incremental

O carregador `analises/23_carregar.py` (D12) executa cada carga anual em quatro etapas: (1) regista um novo documento em `loads` **sem `finished_at`**; (2) aplica os blocos de `5.000` documentos em `trade_flows` através da pipeline `F1` (`$filter` + `$concatArrays`, atómica ao nível de cada documento `[G31]`); (3) num release `full`, marca entradas ausentes no passo 6c (*soft delete*, `removed_in_load_id`); e (4) executa as verificações `(a)`–`(e)` contra o manifesto e o `tm_long.parquet`, escrevendo `finished_at` apenas quando todas passam.

Durante os ~2 a 5 minutos de escrita dos blocos (ou entre uma paragem brusca e a retoma automática), uma consulta em `trade_flows` pode observar documentos já atualizados com o novo `load_id` ao lado de documentos ainda no estado anterior. A decisão fechada em **D4** é **permitir leituras durante a carga sem bloqueios globais nem transações multi-documento**:

1. **Inviabilidade de transação multi-documento global:** envolver `996.310` documentos numa única transação colide com o limite por omissão de tempo de vida das transações no MongoDB (`transactionLifetimeLimitSeconds = 60 s`), gera forte pressão na cache WiredTiger ao reter *snapshots* antigos e pressiona o tamanho do `oplog` (`[A4]`).
2. **Desproporção do bloqueio de leituras:** num dataset histórico atualizado anualmente (~1 ano de atraso na fonte `[D3]`), interromper o serviço analítico para evitar uma janela de mistura de poucos minutos uma vez por ano sacrificaria disponibilidade sem benefício real para a maioria das consultas exploratórias.
3. **Integridade por documento preservada:** graças à atomicidade ao nível de um único documento (`[G31]`) e à pipeline `F1`, nenhum documento individual é visto num estado corrompido ou com anos duplicados.

**Controlo e rastreabilidade para consultas que exijam um retrato fechado:**
- **Deteção imediata de carga em curso ou interrompida:** uma consulta simples a `loads` (`db.loads.findOne({finished_at: {$exists: false}})`) devolve instantaneamente se existe alguma carga inacabada; análises finais ou reprodutíveis podem aguardar que `finished_at` esteja presente.
- **Papel exato (e limitação) de `years.load_id`:** cada entrada anual em `years` guarda `load_id` (D11), permitindo rastrear de que release provém cada número e identificar eventuais misturas. Contudo, é importante sublinhar uma limitação técnica do nosso esquema: quando uma carga apenas acrescenta um **ano novo** (como a carga 2 de `2024`), filtrar `year <= 2023` ou excluir o `load_id` em curso devolve o estado anterior intacto; porém, numa **`revision` de anos antigos**, a `F1` substitui o ano **no sítio** (sem manter histórico de versões anteriores dentro de `years`), pelo que filtrar `load_id != carga_em_curso` omitiria os anos já revistos em vez de recuperar a versão anterior. Logo, o mecanismo fiável para garantir ausência de mistura numa análise definitiva é **verificar `loads.finished_at`** (e, na Fase 2, recorrer opcionalmente a `readConcern: "snapshot"` em leituras longas caso coincidam com uma carga — Secção 4.5).

### 4.2.2 Concretização das propriedades BASE no sistema

As propriedades **BASE** (*Basically Available*, *Soft state*, *Eventually consistent* `[A2]`) não aparecem neste projeto como um conceito abstrato, mas como comportamentos reais já implementados ou desenhados no sistema:

| Propriedade BASE | Comportamento concreto na Fase 1 (implementado) | Comportamento concreto na Fase 2 (desenhado em D2/D5) |
|---|---|---|
| **Basically Available (BA)** | `trade_flows` continua a responder a consultas de leitura durante os 2–5 min de carga incremental em blocos de `5.000`, sem bloqueios globais. | P1–P3 continuam totalmente disponíveis sobre `trade_flows` (e em *Secondaries*) enquanto `mirror_flows` é regenerada em segundo plano. |
| **Soft state (S)** | Entre `loads.started_at` e `loads.finished_at`, o estado observado de `trade_flows` evolui bloco a bloco (e antes do passo 6c de *soft delete*) sem novas escritas dos utilizadores analíticos. | Entre o fim de uma carga em `trade_flows` e a conclusão da regeneração parcial de `mirror_flows` (`718.345` docs de `2024`, `3,8%`), `mirror_flows` permanece temporariamente desatualizada — exemplo real de *soft state* decidido em **D5** (troca frescura por velocidade de leitura). |
| **Eventually consistent (E)** | Terminados os blocos (incluindo após retoma idempotente `F1` em caso de falha do cliente ou `SIGKILL` — T3.9), o passo 6c e as verificações `(a)`–`(e)` confirmam 100% de igualdade com o Parquet (`52.410.630` medidas) e `loads.finished_at` sela o estado convergido. | Um consumidor de **Change Streams** (`[G3]`), lendo o `oplog` do *replica set* com *resume tokens*, propaga incrementalmente as alterações de `trade_flows` até `mirror_flows` convergir para a mesma carga; em paralelo, os *Secondaries* convergem replicando o `oplog` do *Primary*. |

### 4.2.3 Fronteira conceptual: porque esta mistura é BASE e não CAP

Na revisão metodológica do projeto (T3.3/T4.1) separaram-se rigorosamente dois conceitos frequentemente confundidos:
- O **C** do teorema **CAP** (`[A1]`) refere-se à **consistência/linearizabilidade entre nós distribuídos** perante uma **partição de rede (`P`)** — garantir que qualquer réplica devolve a escrita confirmada mais recente (ou erro) — e **não** à validação de integridade de domínio (garantida pelos validadores `$jsonSchema`, D11).
- A mistura temporária de releases entre blocos da carga em `trade_flows` e o desfasamento da coleção derivada `mirror_flows` ocorrem **mesmo num único nó, sem qualquer partição de rede**: são escolhas de consistência eventual ao nível aplicacional (**BASE** `[A2]`), complementares às garantias CAP ao nível da replicação tratadas nas secções seguintes.

---

## 4.3 Arquitetura de replicação: *Replica Set* `P-S-S` (T4.2 / D14)

### 4.3.1 Topologia escolhida, quórum e tolerância a falhas

Na Fase 1, o teste de paragem brusca (`SIGKILL` na T3.9, `resultados/23_carregar_t39_teste_servidor.txt`) mostrou os limites de uma instância *standalone*: embora o servidor tenha reiniciado em `4 s` sem perder documentos confirmados, o serviço ficou indisponível durante o reinício e `estimatedDocumentCount()` ficou incorreto (`3.125.627` vs `3.264.379`) até `validate` (`[G39]`). Além disso, os **Change Streams** exigidos pela proposta de Velocidade (D2) **não funcionam em *standalone*** (`[G3]`).

Em **D14**, propõe-se como arquitetura-alvo um ***Replica Set* de 3 nós com dados (`P-S-S`: 1 *Primary* + 2 *Secondaries*, todos votantes)** (`[A5]`, `[A6]`):

```mermaid
flowchart LR
    C1["Carregador 23_carregar.py / CRUD"] -->|"Escritas w:majority, j:true + Verificações primary"| P["Primary (dados + oplog)"]
    C2["Consultas P1–P3 / mongodump / Change Streams (Fase 2)"] -->|"readPreference: secondaryPreferred + readConcern: majority"| S1["Secondary 1 (dados + oplog)"]
    C2 -.->|"Fallback ou balanceamento"| S2["Secondary 2 (dados + oplog)"]
    P -->|"Replicação assíncrona via oplog"| S1
    P -->|"Replicação assíncrona via oplog"| S2
```

A eleição automática de um novo *Primary* no MongoDB exige um **quórum de maioria estrita** dos membros votantes ($\lfloor N/2 \rfloor + 1$ `[A6]`). A tabela seguinte compara as topologias analisadas:

| Topologia | Nós votantes ($N$) | Quórum ($\lfloor N/2 \rfloor + 1$) | Nós com dados | Falhas toleradas (com escrita) | Avaliação para `faostat_trade` |
|---|---:|---:|---:|---:|---|
| **3 nós (`P-S-S`) — escolhida** | **3** | **2** | **3** | **1** | **Melhor equilíbrio custo/resiliência:** tolera falha de 1 nó (inclusive *Primary*), mantém 2 cópias íntegras durante a falha e suporta `w: "majority"` sem bloqueios (`[A5]`, `[A6]`). |
| 2 nós (`P-S`) | 2 | 2 | 2 | **0** | **Rejeitada:** a queda de qualquer nó retira maioria ao sobrevivente, que desce a *Secondary* e bloqueia todas as escritas. |
| 4 nós (`P-S-S-S`) | 4 | 3 | 4 | 1 | **Rejeitada:** exige +33% de infraestrutura face a `P-S-S` para obter exatamente a mesma tolerância a falhas (1 nó). |
| 5 nós (`P-S-S-S-S`) | 5 | 3 | 5 | 2 | **Rejeitada:** tolera 2 falhas simultâneas, mas é desproporcionada em custo/RAM para `607,3 MiB` em disco e 1 carga anual. |
| 2 dados + 1 *Arbiter* (`P-S-A`) | 3 | 2 | 2 | 1 (eleição) / **0 com `w:"majority"`** | **Rejeitada como arquitetura-alvo:** o *Arbiter* não guarda dados; se o único *Secondary* cair, a maioria de nós com dados (2 em 2) deixa de existir, fazendo **bloquear/expirar escritas `w: "majority"`** e causando acumulação na cache WiredTiger (`[A6]`, `[A10]`). |

### 4.3.2 Encaminhamento de escritas, leituras analíticas, *backups* e *Change Streams*

- **Escritas (`23_carregar.py` e CRUD):** encaminhadas **sempre para o *Primary*** (modelo *single-primary* `[A5]`), que grava as operações idempotentes no seu `oplog` (`local.oplog.rs` `[A7]`) para replicação nos *Secondaries*.
- **Leituras analíticas (P1–P3), `mongodump` (T5.2) e *Change Streams* (D2, Fase 2):** configuradas com **`readPreference: "secondaryPreferred"`** (`[A7]`). Como a P2 global executa agregações de `~23 s` e vários `COLLSCAN` rondam `2,3–2,6 s` (`resultados/26_indices_faostat_trade.txt`, `29_desempenho_faostat_trade.txt`), isolar estas cargas e os *backups* nos *Secondaries* evita contenção no *Primary*. O risco de *replication lag* (ver dados ligeiramente desatualizados durante os 2–5 min de carga anual) é totalmente aceitável num dataset anual com ~1 ano de atraso na fonte — e, caso ambos os *Secondaries* estejam indisponíveis, `secondaryPreferred` recua automaticamente para o *Primary* (`[A7]`).
- **Exceção obrigatória (verificações pós-carga):** as verificações `(a)`–`(e)` do `23_carregar.py`, que decidem a escrita de `loads.finished_at`, correm obrigatoriamente com **`readPreference: "primary"`** (combinado com `readConcern: "majority"`, D16) para nunca validarem um *Secondary* com atraso de replicação.

### 4.3.3 Estimativa de recursos e viabilidade na Fase 2 (`dedução:`)

Num *replica set* `P-S-S`, cada nó armazena uma cópia completa dos dados e índices mais o seu próprio `oplog` (por omissão no MongoDB 8.0 com WiredTiger: `5%` do espaço livre em disco, entre `990 MiB` e `50 GiB` `[A7]`).
- **`dedução:`** partindo dos `607,3 MiB` medidos em disco+índices (`26_indices_faostat_trade_inventario.txt`), 3 réplicas requerem `~1,8 GiB` de armazenamento para dados+índices, mais o `oplog` de cada nó (ex.: `~3 × 1 GiB` se configurado em `1 GiB` para ensaios locais → `~4,8 GiB` totais em disco).
- **`dedução:`** em memória RAM, correr 3 contentores `mongod` em simultâneo na máquina mais fraca do grupo (`8 GB` de RAM) obrigará a limitar explicitamente `--wiredTigerCacheSizeGB` (ex.: `0,5`–`1 GiB` por nó) durante os ensaios da Fase 2; na máquina de `31 GiB` ou num cluster gerido (MongoDB Atlas, intenção do grupo na D12), a topologia `P-S-S` acomoda-se com ampla margem.

---

## 4.4 Particionamento horizontal (*Sharding*) e escolha da *Shard Key* (T4.3 / D15)

### 4.4.1 Honestidade crítica: necessidade atual vs cenários de escala

Com `3.319.673` documentos, **`607,3 MiB`** em disco+índices e **`2.249,8 MiB`** de BSON descomprimido, a base `faostat_trade` **não necessita de *sharding* hoje por limitações de volume** — cabe integralmente na cache WiredTiger quer da máquina de `31 GiB` (`15.380 MiB`) quer da máquina de `8 GB` (`3.543 MiB`). O crescimento medido pela chegada de `2024` é moderado: `+55.294` documentos novos (`+1,7%`) e `+996.310` entradas de ano (`+3,9%` sobre `25,3 M`).

Contudo, desenhar a estratégia de *sharding* na Fase 1 justifica-se por duas razões: (i) é um requisito do enunciado e base direta da implementação experimental da **Fase 2** (20% da classificação); e (ii) prepara a arquitetura para **cenários realistas de escala futura**, nomeadamente:
1. Alargar o repositório a outros domínios FAOSTAT ou ao comércio mensal completo do UN Comtrade (todos os capítulos de mercadorias, não apenas agroalimentares);
2. Preservar histórico completo multi-release sem sobrescrever revisões no sítio;
3. Escalar a coleção derivada `mirror_flows` (`18.740.781` documentos, `5,6×` mais documentos do que `trade_flows`) e paralelizar agregações globais pesadas como a P2 (`~23 s` num único nó).

**Separação de coleções:** apenas **`trade_flows`** (e, na Fase 2, **`mirror_flows`**) devem ser *sharded*. As coleções de referência e controlo (**`countries`** `221`, **`items`** `572`, **`flags`** `4`, **`loads`** `2`, total `< 0,2 MiB`) mantêm-se **não-*sharded*** no *primary shard*, evitando sobrecusto de encaminhamento distribuído nas junções `$lookup` finais (D8).

### 4.4.2 Avaliação empírica das candidatas a *shard key* em `trade_flows`

Para evitar extrapolações baseadas apenas em linhas do Parquet (`resultados/02_por_declarante.csv`, onde o rácio máx./mín. entre declarantes é `833×`, de `2.026.807` nos Países Baixos para `2.434` na URSS), executou-se o script só de leitura `analises/31_perfil_sharding.py` (`DUCKDB_MEMORY_LIMIT=4GB`, `20,3 s`; todas as conferências iguais a `12_*`, `13_*`, `15_*`, `18_*`, `23_*`, `26_*`, `28_*`) → **`resultados/31_perfil_sharding.txt`**.

A tabela seguinte sintetiza os 4 critérios do MongoDB (`[A8]`, `[A9]`) sobre os `3.319.673` documentos B2 reais: **cardinalidade**, **frequência/enviesamento** (risco de *jumbo chunks* face ao *chunk* por omissão de `128 MB`), **monotonicidade na carga de `2024`** (`card. 2024` = chaves distintas tocadas nos `996.310` documentos) e **compatibilidade com o índice único `chave_unica`** (`{partner_code, flow, reporter_code, item_code}` — obrigatório ser prefixo para unicidade global em coleções *sharded* `[A9]`):

| Candidata (`trade_flows`) | Card. | Mediana | Máx. docs | Top-1% | Máx. anos | Card. 2024 | Prefixo `chave_unica`? | Decisão |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `{flow}` | 2 | 1.659.837 | 1.742.699 | 52,50% | 13.255.349 | 2 | Não | **Rejeitada** (máx. 2 *chunks*, *jumbo chunks* inevitáveis) |
| `{_id: 1}` / `{_id: "hashed"}` | 3.319.673 | 1 | 1 | 0,00% | 39 | 996.310 | Não | **Rejeitada** (`_id` em *range* é monotónica; *hashed* quebra unicidade global e torna P1–P3 e F1 *scatter-gather*) |
| `{reporter_code}` | 195 | 11.240 | 80.024 | 2,41% | 1.014.268 | 117 | Não | **Rejeitada** (quebra unicidade global; rácio `181×` em docs B2; `833×` em linhas no Parquet) |
| `{partner_code}` | 220 | 9.131 | 79.078 | 2,38% | 935.089 | 198 | Sim | **Preterida** (cardinalidade baixa; EUA = `3,55%` dos anos → risco de *jumbo chunk* ao crescer) |
| `{item_code}` | 558 | 4.853 | 36.421 | 1,10% | 472.012 | 523 | Não | **Rejeitada** (quebra unicidade global `[A9]`) |
| `{reporter_code, flow}` | 390 | 6.093 | 47.415 | 1,43% | 655.900 | 234 | Não | **Rejeitada** (quebra unicidade global `[A9]`) |
| `{partner_code, flow}` | 439 | 4.816 | 49.244 | 1,48% | 619.805 | 396 | Sim | **Preterida** (cardinalidade moderada; `(231, Import)` = `2,36%` dos anos → risco de *jumbo chunk* sob crescimento) |
| `{flow, item_code}` | 1.107 | 2.453 | 19.899 | 0,60% | 236.791 | 1.031 | Não | **Rejeitada** (aceleraria P1/C4, mas quebra unicidade global em `chave_unica` `[A9]`) |
| **`{partner_code, flow, reporter_code}`** | **58.215** | **17** | **458** | **0,01%** | **14.717** | **27.956** | **Sim** | **Escolhida (D15)** |
| `{partner_code, flow, reporter_code, item_code}` | 3.319.673 | 1 | 1 | 0,00% | 39 | 996.310 | Sim | **Alternativa válida**, preterida por perder localidade bilateral por par de países |

### 4.4.3 Justificação da escolha (`{partner_code: 1, flow: 1, reporter_code: 1}`) e compromissos

Em **D15**, escolhe-se a chave composta em intervalo (*ranged*) **`{partner_code: 1, flow: 1, reporter_code: 1}`** para `trade_flows`:

1. **Cardinalidade elevada e eliminação de *jumbo chunks*:** com **`58.215`** valores distintos, o maior grupo — `(79, Import, 11)`, Alemanha ← Áustria — tem apenas **`458` documentos (`0,0138%` da coleção)** e `14.717` entradas de ano (`0,0559%` do total; `dedução:` ~1,2 MiB de BSON proporcionalmente às entradas de ano, mais de `100×` abaixo do limite de *chunk* de `128 MB` `[A8]`).
2. **Sem monotonicidade nem *write hotspot* na ingestão anual:** a carga incremental de `2024` (`996.310` documentos) distribui-se por **`27.956` valores distintos** da *shard key*, espalhando as escritas por todos os *shards*.
3. **Unicidade global garantida com zero índice adicional:** no MongoDB *sharded*, um índice único só é aplicável globalmente se a *shard key* for seu prefixo e não contiver campos *hashed* (`[A9]`). Como `{partner_code, flow, reporter_code}` é **prefixo exato** do índice `chave_unica` já existente (D10/D11), preserva a idempotência dos *upserts* da D2 sem adicionar qualquer custo de espaço ou escrita — razão pela qual também se exclui uma variante *hashed* composta (`{partner_code: 1, flow: 1, reporter_code: "hashed"}`), pois índices *hashed* não suportam restrição `unique` (`[A9]`).
4. **Isolamento de consultas (*targeted* vs *scatter-gather*):**
   - ***Targeted* (encaminhadas a 1 *shard* ou subconjunto):** **P3** (`partner_code: 185, flow: "Import"`, `15.628` docs = `0,5%`, usa o prefixo `{partner_code, flow}`), leituras **CRUD R1** pela chave natural (`1` doc) e **100% dos `996.310` *upserts* da carga anual `F1`** (que filtram sempre pelos 4 campos de `chave_unica`).
   - ***Scatter-gather* (compromisso explicitamente aceite):** **P1** (`flow`, `item_code`, `reporter_code`), **P2** (`flow: "Export"`) e consultas só por `reporter_code` (CRUD R2, C6) chegam a todos os *shards*. Este compromisso é favorável no nosso domínio porque: na **P2** (`47,5%` da coleção, `~23 s` num nó), o *scatter-gather* **paraleliza o varrimento e a agregação parcial pelos vários *shards*** antes da fusão no `mongos`; e na **P1** (cereais = `1,28%`), cada *shard* utiliza localmente o seu índice `flow_item` (`{flow, item_code}`) sobre uma fração dos `42.587` documentos.
5. **Localidade de dados face à chave de 4 campos:** embora a chave completa de 4 campos (`3.319.673` valores) seja igualmente válida, o prefixo de 3 campos já elimina qualquer risco de *jumbo chunk* enquanto mantém co-localizados no mesmo *chunk* todos os produtos trocados entre o mesmo par `(parceiro, sentido, declarante)`.

### 4.4.4 *Sharding* da coleção derivada `mirror_flows` (modelo C, Fase 2)

Na coleção derivada `mirror_flows` (`18.740.781` documentos, `resultados/31_perfil_sharding.txt`), usar **`{year: 1}`** como *shard key* constitui uma armadilha clássica de **monotonicidade**: tem apenas **`39`** valores distintos e, na chegada de um ano novo (`2024` = `718.345` documentos), **`card. 2024 = 1`** — **100% das escritas anuais convergem para o último *chunk* de um único *shard*** (*write hotspot*).

Em alternativa (**D15**), propõe-se **`{exporter_code: 1, importer_code: 1}`** (medido: **`34.495`** valores distintos, máximo de `15.490` documentos = `0,08%`, com `2024` espalhado por **`19.295` chaves**), que é prefixo da chave única natural de `mirror_flows` (`{exporter_code, importer_code, item_code, year}`) e co-localiza toda a série histórica bilateral para comparações de Veracidade. Caso o dataset evolua para granularidade mensal, a chave refina-se naturalmente para `{exporter_code: 1, importer_code: 1, item_code: 1}` (`2.265.866` valores, máx. `39` docs, `718.345` chaves tocadas em `2024`).

```mermaid
flowchart TD
    APP["Clientes / Scripts Python (23_carregar.py, P1–P3)"] --> M["Router mongos"]
    M <--> CFG["Config Servers (Replica Set 3 nós: metadados de chunks)"]
    M -->|"Targeted: P3, R1, upserts F1 | Scatter-gather: P1, P2"| SH1["Shard 1 (Replica Set P-S-S) + chunks trade_flows + coleções aux. no primary shard"]
    M -->|"Targeted / Scatter-gather"| SH2["Shard 2 (Replica Set P-S-S) + chunks trade_flows"]
    M -->|"Escalável para N shards"| SHN["Shard N (Replica Set P-S-S)"]
```

---

## 4.5 *Write Concern*, *Read Concern* e Posicionamento CAP / PACELC (T4.4 / D16)

### 4.5.1 Posicionamento no teorema CAP e nuance PACELC

De acordo com o teorema **CAP** (`[A1]`), perante uma **partição de rede (`P`)**, um sistema distribuído tem de optar entre **Consistência (`C`)** e **Disponibilidade (`A`)**. Num *replica set* MongoDB `P-S-S` de 3 nós, a arquitetura é **CP** por desenho nas operações de escrita (`[A6]`, `[A12]`):
- Se ocorrer uma partição que isole 1 nó dos outros 2, apenas a partição maioritária ($\ge 2$ votos) mantém ou elege um **Primary** e continua a aceitar escritas. O nó isolado na minoria desce a *Secondary* e **recusa escritas**, sacrificando disponibilidade de escrita desse lado para impedir *split-brain* e preservar consistência.

Contudo, afirmar simplistamente que "o MongoDB é sempre CP" seria impreciso: o comportamento efetivo depende das garantias configuradas pelo cliente (`[A10]`, `[A11]`, `[A12]`). Se um cliente escrever com `w: 1` e ler com `readConcern: "local"` + `readPreference: "secondaryPreferred"`, pode ler dados desatualizados (*stale*) de um *Secondary* isolado (comportamento próximo de **AP** para leituras) e expor-se a *rollbacks* de escritas confirmadas apenas num *Primary* antigo que perca a eleição.

Para capturar também a operação normal (**sem partição**), recorremos ao modelo **PACELC** (`[A3]`):
- **Em partição (`P`):** escolhemos **C** (`PC`), protegendo contra *split-brain* nas cargas anuais.
- **Sem partição (`E` — *else*):** diferenciamos por perfil — **EC** (consistência e durabilidade) nas cargas anuais e verificações pós-carga (`w: "majority"`, `readConcern: "majority"`), e **EL** (menor contenção / descarga do *Primary*) nas leituras analíticas encaminhadas para *Secondaries* (`secondaryPreferred`), onde fora da curta janela anual de 2–5 min o atraso de replicação é nulo.

### 4.5.2 Matriz de *Write Concern*, *Read Concern* e *Read Preference* (D16)

| Perfil de operação | `writeConcern` | `readConcern` | `readPreference` | Justificação (CAP / domínio FAOSTAT) |
|---|---|---|---|---|
| **Metadados `loads` e referências (`countries`, `items`, `flags`)** | **`{ w: "majority", j: true }`** (`wtimeout`) | — | `primary` | Crítico para rastreabilidade e estado de conclusão (`finished_at`); evita perder o registo da carga ou sofrer *rollback* num *failover* (`[A10]`). |
| **Carga incremental `trade_flows` (`23_carregar.py`, lotes de `5.000`)** | **`{ w: "majority", j: true }`** (`wtimeout`) | — | `primary` | Com 1–2 cargas anuais (~5–10 min face a ~1 ano de atraso da FAO), o custo extra de latência é desprezável; `w: 1` arriscaria *rollback* de lotes já confirmados após *failover*. (Fase 2 mede `w: 1` vs `w: "majority"` — D2.) |
| **Verificações pós-carga (`23_carregar.py`, antes de `finished_at`)** | — | **`"majority"`** | **`"primary"`** | Garante que as contagens conferidas contra o Parquet já pertencem ao *majority-commit point* durável e não serão revertidas (`[A11]`). |
| **Consultas analíticas P1, P2, P3 e `mongodump`** | — | **`"majority"`** | **`"secondaryPreferred"`** | Lê do *majority-commit point* mantido em memória (imune a *dirty reads*/*rollbacks* `[A11]`) sem sobrecarregar o *Primary*. |
| **Agregação longa durante carga *(opcional)*** | — | **`"snapshot"`** | `"secondaryPreferred"` / `"primary"` | Reservado se uma consulta longa (ex.: P2 `~23 s`) precisar de correr *durante* a carga anual sem mistura entre blocos (`[A11]`); fora dessa janela basta confirmar `loads.finished_at`. |

**Alternativas rejeitadas e porquê:**
- **`w: 1`:** rejeitado para as cargas anuais porque uma queda do *Primary* antes de replicar o `oplog` provocaria *rollback* de lotes (ou do próprio `loads.finished_at`) dados como concluídos (`[A10]`, `[A12]`).
- **`readConcern: "linearizable"`:** rejeitado porque obriga o *Primary* a consultar uma maioria de nós em cada leitura e restringe-se a `readPreference: "primary"` (`[A11]`), acrescentando latência severa sem qualquer ganho em análise estatística anual.
- **`readConcern: "local"`:** preterido face a `"majority"` porque permite ler alterações ainda não replicadas para a maioria e sujeitas a *rollback* durante uma carga (`[A11]`), enquanto `"majority"` tem sobrecusto mínimo sobre o *majority-commit point* já mantido em memória.

### 4.5.3 Síntese integradora: CP no armazenamento + BASE na camada aplicacional

À primeira vista, classificar a arquitetura simultaneamente como **CP** e como **BASE** poderia parecer contraditório. Na realidade, os dois paradigmas atuam em **camadas distintas e complementares**:

1. **Camada de replicação e armazenamento (CAP → CP):** o *replica set* `P-S-S` com `{ w: "majority", j: true }`, `readConcern: "majority"` e atomicidade por documento (`[G31]`) garante que cada documento confirmado de `trade_flows` e cada registo em `loads` são duráveis, imunes a *rollback* e protegidos contra *split-brain* sob partições de rede.
2. **Camada aplicacional e coleções derivadas (BASE):** ao nível de **conjuntos de documentos** durante a carga anual em lotes de `5.000` (Fase 1) e na sincronização assíncrona entre `trade_flows` e `mirror_flows` via *Change Streams* sobre o `oplog` (Fase 2), o sistema adota deliberadamente **Basically Available**, **Soft state** e **Eventually consistent** — trocando consistência imediata multi-coleção por simplicidade operacional, disponibilidade contínua de leitura e velocidade analítica (D4, D5), com convergência objetivamente verificada por `loads.finished_at`.

---

## 4.6 Compromissos assumidos e plano de validação experimental (Fase 2)

| Compromisso aceite na Fase 1 | Mitigação prevista e validação experimental na Fase 2 |
|---|---|
| *Sharding* sobredimensionado para os `607,3 MiB` atuais | Implementação em cluster de ensaio (2 *shards* `P-S-S` + *config server* + `mongos`) na Fase 2 (20%) para validar distribuição de *chunks* de `{partner_code, flow, reporter_code}` e paralelização da P2. |
| P1 e P2 em *scatter-gather* com a *shard key* escolhida | Medir na Fase 2 o tempo de execução distribuído da P2 (ganho de paralelismo) e da P1 (uso local de `flow_item` em cada *shard*) vs *targeted* na P3 e nos *upserts* `F1`. |
| Eventual sobrecusto de escrita de `w: "majority", j: true` | Medir experimentalmente no *replay* ano a ano (1986→2024, D2) o débito e a latência de `w: 1` vs `w: "majority"`, bem como a recuperação automática (*failover*) com paragem forçada do *Primary*. |
| Atraso temporário (*soft state*) entre `trade_flows` e `mirror_flows` | Implementar o consumidor de *Change Streams* (`[G3]`) com *resume tokens* sobre o `oplog`, medindo a latência ponta-a-ponta `trade_flows → mirror_flows` na chegada de `2024` (`718.345` docs). |
| *Replication lag* em leituras `secondaryPreferred` | Medir o atraso de replicação durante cargas intensivas e confirmar que as verificações pós-carga em `readPreference: "primary"` + `readConcern: "majority"` mantêm 0 falsas falhas. |
