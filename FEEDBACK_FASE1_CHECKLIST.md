# Checklist de Melhorias — Feedback da Docente (Fase 1 → Fase 2)

Documento de trabalho partilhado entre **mppc-dev** e **AlexandreAlface** para acompanhar, corrigir e validar todos os pontos levantados pela docente na revisão da Fase 1.

> **Feedback da docente (revisão da Fase 1):**
> *«O trabalho cumpre, de forma muito satisfatória, os objetivos propostos no enunciado e demonstra empenho e compreensão dos temas em que trabalhámos ao longo das aulas. Nota-se o esforço na aplicação dos conceitos e na tentativa de encontrar soluções adequadas para os data sets escolhidos. Como é natural em qualquer trabalho académico, há sempre aspetos que podem ser melhorados. A seguir, indico comentários e sugestões para vos ajudar a evoluir e a fazer ainda melhor na próxima fase:*
> 1. *Descrever a arquitetura de acordo com as abordadas na aula (Lambda, ...).*
> 2. *Apresentar um exemplo da estrutura/esquema do MongoDB usado, permitindo compreender as coleções, os documentos e quais são normalizados ou embedded.*
> 3. *Por último, verificar a relação entre os índices e a shard key.»*

---

## Painel de progresso (vista rápida)

| # | Ponto do feedback | Alvo principal | Responsável | Issue / Branch | Estado |
|---|---|---|---|---|---|
| **F1** | Arquitetura Big Data segundo os modelos da aula (Lambda, Kappa, ...) | Cap. 2 (§2.6, Fig. 1) / Relatório Fase 2 + `DECISOES.md` | `mppc-dev` | #69 · `f2-f1-arquitetura-mppc-dev` | 🟡 Em curso *(falta leitura humana `A13–A17` + revisão PR)* |
| **F2** | Estrutura/esquema do MongoDB (coleções, exemplos JSON, normalizado vs. *embedded*) | Cap. 4 (§4.2) / Relatório Fase 2 + `modelacao/esquema_final.md` | `mppc-dev` | #70 · `f2-f2-esquema-mongodb-mppc-dev` | 🟡 Em curso *(falta revisão PR + integração Fase 2)* |
| **F3** | Relação entre os índices e a *shard key* (`trade_flows` e `mirror_flows`) | Cap. 4 (§4.3) + Cap. 5 (§5.3) / Relatório Fase 2 + testes cluster | `mppc-dev` | #71 · `f2-f3-indices-shardkey-mppc-dev` | 🟡 Em curso *(auditoria feita; falta teste no cluster Fase 2 + revisão PR)* |
| **F4** | Sincronização de registos (`DECISOES.md`, `REFERENCIAS.md`, `ia/REGISTO_USO_IA.md`) | Repositório + revisão cruzada | Ambos | *—* | 🟡 Em curso |

*Legenda de estado:* 🔴 Por iniciar · 🟡 Em curso · 🟢 Concluído e revisto

---

## Regras de atualização (alinhado com `COLABORACAO.md`)

- **Nunca fazer commit direto na `main`:** trabalhar sempre numa branch própria (ex.: `f2-feedback-f1-arquitetura-mppc-dev`) e abrir PR para revisão do colega.
- **Como marcar concluído:** trocar `- [ ]` por `- [x]` e acrescentar no fim da linha `*(quem, AAAA-MM-DD — ficheiro/PR)*`.
- **Evitar conflitos de merge:** no fim deste ficheiro existe uma tabela **Registo de progresso** — acrescentar sempre novas linhas no fim, sem reordenar as anteriores.
- **Regras da UC:** decisões novas/revistas vão para `DECISOES.md`; novas fontes entram em `docs/fontes/REFERENCIAS.md` com estado `a ler` até leitura humana (Regra 4); só reportar números medidos em `resultados/` e marcar raciocínios não medidos como `Dedução:` (Regra 5).

---

## F1 — Descrever a arquitetura segundo as arquiteturas abordadas na aula (Lambda, ...)

### Diagnóstico do estado atual (Fase 1, `main` @ `9053277`)
- O Cap. 2 (§2.6, `relatorio/latex/capitulos/capitulo2-caracterizacao.tex`, linhas 126–172) apresenta cinco etapas operacionais (*aquisição → Parquet → DuckDB → MongoDB → consumo*) e refere numa frase que não é necessário *streaming*.
- O Cap. 5 (`capitulo5-arquitetura-distribuida.tex`) trata a arquitetura distribuída do MongoDB (*replica set*, *sharding*, *Change Streams*, CAP/BASE/PACELC).
- **O que faltou:** enquadrar formalmente a arquitetura nas **arquiteturas de referência de Big Data lecionadas na UC** (Lambda, Kappa, *Batch* pura / outras abordadas nas aulas), mapear explicitamente as nossas componentes a cada camada e justificar porque se adota ou dispensa cada camada.

### Checklist F1
- [x] **F1.1 — Levantar a lista exata de arquiteturas abordadas nas aulas da docente** *(mppc-dev, 2026-12-29 — extraído dos PDFs da UC: Lambda, Kappa, Microsoft Big Data, IoT, Emerging Change Feed, Emerging Medallion Bronze→Silver→Gold e NIST Reference Architecture, além de Análise Descritiva/Preditiva/Prescritiva)*.
- [ ] **F1.2 — Reunir e ler fontes bibliográficas formais** para as arquiteturas de referência e registá-las em `docs/fontes/REFERENCIAS.md` — *URLs HTTP 200 registados como `A13–A17` (`mppc-dev`, 2026-12-29, estado `a ler`); **falta leitura humana pelo grupo para passar a `verificada` (Regra 4)***.
- [x] **F1.3 — Decidir e documentar o enquadramento arquitetural do projeto em `DECISOES.md`** *(mppc-dev, 2026-12-29 — registada **D17**, Opção A: Lambda simplificada — Cold Path + Padrão Emergente Change Feed na Fase 2)*:
  - [x] Mapear explicitamente o nosso pipeline às camadas da **Arquitetura Lambda**:
    - *Batch Layer* (zips da FAO + `sha256` → `tm_long.parquet` → DuckDB 4 GB + carregador incremental `F1`);
    - *Serving Layer* (MongoDB `trade_flows` + referências + 4 índices + vista derivada `mirror_flows`);
    - *Speed Layer* (dispensada na ingestão por haver 1–2 releases/ano; **Change Streams** da Fase 2 enquadrados no **Padrão Emergente *Change Feed*** como camada reativa sobre `trade_flows` → `mirror_flows` / alertas).
  - [x] Justificar explicitamente porque a **Arquitetura Kappa** (tudo como *stream* imutável, ex.: Kafka) não é adequada ao caso FAOSTAT (releases anuais em lote, sem fluxo contínuo de eventos).
  - [x] Comparar com todas as restantes arquiteturas identificadas em **F1.1** (Microsoft, Medallion, IoT e NIST).
- [x] **F1.4 — Atualizar o diagrama de arquitetura** *(mppc-dev, 2026-12-29 — criado `relatorio/latex/figuras/gerar_fig_arquitetura_lambda.py` → `arquitetura_lambda_changefeed.pdf`, verificado visualmente)*.
- [ ] **F1.5 — Redigir a secção revista e submeter a revisão cruzada pelo colega** — *rascunho completo escrito em `relatorio/05_enquadramento_arquitetura_f1.md` (`mppc-dev`, 2026-12-29); **falta revisão de `AlexandreAlface` e integração no LaTeX da Fase 2***.

---

## F2 — Exemplo da estrutura/esquema do MongoDB (coleções, documentos, normalizado vs. *embedded*)

### Diagnóstico do estado atual (Fase 1, `main` @ `9053277`)
- O Cap. 4 (§4.2, `relatorio/latex/capitulos/capitulo4-implementacao.tex`, linhas 22–53) apresenta apenas um excerto JSON truncado (`...`) de `trade_flows` (sem mostrar `flag_*` não oficial, `removed_in_load_id`, nem `quantity.head`/`number`) e menciona as restantes coleções apenas em texto corrido.
- `modelacao/esquema_final.md` já contém as tabelas de campos de `trade_flows`, `countries`, `items`, `loads` e `flags`, mas essa visão integrada (e visual) não apareceu no relatório da Fase 1.
- **O que faltou:** um exemplo completo e legível da estrutura de **todas as coleções**, um **esquema visual das relações entre coleções**, e uma distinção explícita do que está **embutido (*embedded*)** versus **normalizado (*referenced*)**, com a respetiva justificação.

### Checklist F2
- [x] **F2.1 — Extrair exemplos JSON reais e completos da base `faostat_trade`** *(mppc-dev, 2026-12-29 — `analises/36_exemplos_esquema.py` → `resultados/36_exemplos_esquema.txt`, `26/26` verificações OK, 0 dados fabricados)*:
  - [x] `trade_flows` — exemplos reais cobrindo `years[]` (`1..39`), `quantity` com `t` + `head` juntos (Ovinos PT→FR), unidade `number` + zero explícito (Abelhas TR→QA), flag não oficial (`flag_t: "I"`, PT←IT), `load_id` `1` e `2`, e nota de `removed_in_load_id` (caso simulado D2).
  - [x] `countries` (Portugal `_id: 174`, Espanha `203`, França `68`).
  - [x] `items` (Azeite `261` `["t"]`, Ovinos `976` `["head", "t"]` CPC `"02122"`, Abelhas `1181` `["number"]`).
  - [x] `flags` (`A`, `E`, `I`, `X`).
  - [x] `loads` (`_id: 2`, com arrays embutidos `years_loaded[]` e `source_files[]` com `sha256`).
  - [x] `mirror_flows` (coleção derivada C da Fase 2 — esquema alvo alinhado com `D11`/`D15` proposto em **D18**, por implementar e confirmar com `AlexandreAlface` na T3.10 `#22`).
- [x] **F2.2 — Criar uma tabela-resumo explícita «Normalizado (*Referenced*) vs. Embutido (*Embedded*)»** *(mppc-dev, 2026-12-29 — em `relatorio/06_esquema_mongodb_f2.md` e `D18`)*:
  - [x] **Embutido (*embedded*):** `trade_flows.years[]`, `years.quantity`, `years.flag_*` (código opcional), `items.quantity_units[]`, `loads.source_files[]`/`years_loaded[]` e `mirror_flows.by_exporter`/`by_importer`.
  - [x] **Normalizado (*referenced*):** `countries` (221), `items` (572), `flags` (4) e `loads` (ligações por código, poupança de `2.467 MiB`, `< 0,2 MiB` no total, atualização única de `loads.finished_at`).
- [x] **F2.3 — Criar um diagrama visual do esquema de dados do MongoDB** *(mppc-dev, 2026-12-29 — `relatorio/latex/figuras/gerar_fig_esquema_mongodb.py` → `esquema_mongodb_colecoes.pdf`, verificado visualmente)*.
- [x] **F2.4 — Conferir alinhamento total** entre os exemplos JSON, o diagrama, `modelacao/esquema_final.md` e os validadores `$jsonSchema` reais *(verificado automaticamente pelo script `36`: `5/5` coleções `strict`/`error`, `zstd` na `trade_flows`, `20/20` chaves referenciais OK)*.
- [ ] **F2.5 — Integrar no relatório (e na apresentação da Fase 2) e submeter a revisão cruzada pelo colega** — *rascunho completo em `relatorio/06_esquema_mongodb_f2.md` (`mppc-dev`, 2026-12-29); **falta revisão de `AlexandreAlface` (incluindo confirmação do esquema alvo de `mirror_flows` para `#22`) e integração no LaTeX da Fase 2***.

---

## F3 — Verificar a relação entre os índices e a *shard key*

### Diagnóstico do estado atual (Fase 1, `main` @ `9053277`)
- No Cap. 4 (§4.3, Tabela 3), os quatro índices da `trade_flows` (`_id_`, `chave_unica`, `declarante_flow`, `flow_item`) são apresentados sem referência à *shard key* nem ao comportamento num cluster *sharded*.
- No Cap. 5 (§5.3, Tabela 6), a *shard key* escolhida para `trade_flows` é `{partner_code: 1, flow: 1, reporter_code: 1}` (prefixo de 3 campos de `chave_unica`) e para `mirror_flows` é `{exporter_code: 1, importer_code: 1}` — mas:
  1. Falta uma **verificação sistemática e tabela cruzada** de **todos** os índices de `trade_flows` face à *shard key* (suporte obrigatório à *shard key*, unicidade global vs. unicidade local de `_id_`, encaminhamento *targeted* vs. *scatter-gather* para `declarante_flow`, `flow_item` e `_id_`).
  2. Falta confirmar na documentação oficial do MongoDB 8.0 e **testar na prática** o comando `sh.shardCollection(...)` sobre `trade_flows` (em particular: confirmar que `chave_unica` — composto de 4 campos com `unique: true` — serve diretamente de índice de suporte à *shard key* de 3 campos **sem** passar `unique: true` no `shardCollection` e sem criar um 5.º índice redundante).
  3. Falta verificar **todas as operações de escrita** (`23_carregar.py`, `27_crud.py`, `b2_operacoes.py`) quanto às restrições de *sharding* do MongoDB 8.0 (obrigatoriedade da *shard key* completa em `updateOne`, `deleteOne` e `upsert`, comportamento de `updateMany` no *soft delete*).
  4. Falta definir e validar os **índices da coleção derivada `mirror_flows`** (Issue #22 / T3.10) e comprovar que a sua *shard key* `{exporter_code: 1, importer_code: 1}` é prefixo do seu índice único (marcado como «Sim» na Tabela 6, mas sem índice ainda especificado).

### Checklist F3
- [x] **F3.1 — Verificar as regras oficiais do MongoDB 8.0** *(mppc-dev, 2026-12-29 — conferidas contra `A8`, `A9`, `G11` e auditadas na `faostat_trade` pelo script `37`)*:
  - [x] Regra do *shard key index*: `chave_unica` contém `{partner_code, flow, reporter_code}` como prefixo exato, é não-*multikey* (`$jsonSchema` escalar), não-*sparse*, não-*partial* e não-*hashed* → `0` índices extra.
  - [x] Regra de índices `unique` em coleções *sharded*: `0` conflitos (só `chave_unica` é `unique` além de `_id_`, que fica com unicidade local por *shard*).
  - [x] Diferença entre `unique: true` no `createIndex` vs. `sh.shardCollection`: provado na base (`416` docs em PT→ES Export, máx. `458` em AT←DE, `58.215` triplos) que `sh.shardCollection` deve correr **sem** `unique: true`.
- [x] **F3.2 — Construir a matriz completa «Índice × Relação com a *Shard Key*» para `trade_flows`** *(mppc-dev, 2026-12-29 — `resultados/37_auditoria_indices_shardkey.txt` e `relatorio/07_indices_shard_key_f3.md`)*:
  - [x] `_id_` (`{_id}`): unicidade apenas local por *shard* (`ObjectId`); *scatter-gather* (nenhuma consulta nossa filtra só por `_id`).
  - [x] `chave_unica` (`{partner_code, flow, reporter_code, item_code}`, `unique: true`): suporta a *shard key*, unicidade global, *targeted* em `P3`/`R4`/`C7`/`C8`, `R1`/`C3` e `F1`.
  - [x] `declarante_flow` (`{reporter_code, flow}`): *scatter-gather* entre *shards* com `IXSCAN` local (`R2`, `C6`) — compromisso aceite e documentado.
  - [x] `flow_item` (`{flow, item_code}`): *scatter-gather* com `IXSCAN` local (`P1` cereais, `P2` azeite — paraleliza a `P2`).
- [x] **F3.3 — Definir e verificar a relação índices ↔ *shard key* da coleção `mirror_flows` (Fase 2, T3.10 / #22)** *(mppc-dev, 2026-12-29 — registado em **D19**)*:
  - [x] Especificado índice único `chave_unica_mirror`: `{exporter_code: 1, importer_code: 1, item_code: 1, year: 1}` (`unique: true`), tendo a *shard key* `{exporter_code: 1, importer_code: 1}` como prefixo exato (`0` índice extra; `P3` por Rússia exportador e escritas `$merge`/*Change Streams* ficam *targeted*).
  - [x] Índices secundários opcionais (ex.: `{year: 1, item_code: 1}`) adiados para medição de seletividade na Fase 2.
- [x] **F3.4 — Auditar as operações de escrita do código existente para compatibilidade com *sharding*** *(mppc-dev, 2026-12-29 — script `37`, `0` falhas)*:
  - [x] `op_f1` (`UpdateOne(..., upsert=True)` em `analises/b2_operacoes.py`): filtra por `chave(doc)` → *targeted* `1` *shard*.
  - [x] `mudar_valor`, `apagar_fluxo`, `apagar_ano` (Parte B de `analises/27_crud.py`): filtram pela chave completa `k` → *targeted* `1` *shard* *(registadas por rigor `3` chamadas `update_one` por `_id` apenas nos testes unitários descartáveis da Parte A)*.
  - [x] `marcar_removidos` (`update_many` em `analises/b2_operacoes.py`): *broadcast* controlado uma vez no fim de cada carga `full`.
- [ ] **F3.5 — Validação experimental no *sharded cluster* da Fase 2 (scripts em `analises/` → `resultados/`)** *(roteiro pronto em `relatorio/07_indices_shard_key_f3.md`; executar quando o sharded cluster da Fase 2 estiver operacional)*:
  - [ ] Executar `sh.shardCollection("faostat_trade.trade_flows", {partner_code: 1, flow: 1, reporter_code: 1})` com `chave_unica` já existente e confirmar via `getIndexes()` que **não** é criado nenhum índice extra e que o `sh.status()` reconhece a coleção como *sharded*.
  - [ ] Testar a inserção de um documento duplicado em `trade_flows` através do `mongos` e registar a recusa global (erro `11000`).
  - [ ] Executar `explain("executionStats")` via `mongos` para consultas representativas de cada índice (`chave_unica` → P3/R1 *targeted*; `declarante_flow` → R2/C6 *scatter-gather*; `flow_item` → C2/C4 *scatter-gather*) e guardar os resultados em `resultados/`.
  - [ ] Repetir a verificação de `sh.shardCollection`, índices e `explain` para `mirror_flows`.
- [ ] **F3.6 — Atualizar `DECISOES.md`, redigir a secção no relatório da Fase 2 e submeter a revisão cruzada pelo colega** — ***D19** registada e rascunho pronto em `relatorio/07_indices_shard_key_f3.md` (`mppc-dev`, 2026-12-29); **falta revisão de `AlexandreAlface` e integração dos resultados de `F3.5` no LaTeX da Fase 2***.

---

## F4 — Fecho e sincronização da equipa

- [x] Criar (ou associar) Issues no GitHub para **F1**, **F2** e **F3**, atribuindo responsável em cada uma (para visibilidade imediata conforme `COLABORACAO.md`) *(mppc-dev, 2026-12-29 — #69, #70, #71; #69 atribuída a `mppc-dev`, #70 e #71 livres para combinar com `AlexandreAlface`)*.
- [ ] Atualizar `DECISOES.md` com as decisões/revisões tomadas em F1–F3 (incluindo linha em *Versões intermédias*).
- [ ] Atualizar `docs/fontes/REFERENCIAS.md` com novas fontes (todas `verificada` antes de entrar no relatório).
- [ ] Atualizar `CONTEXTO.md` com quaisquer novos factos medidos no cluster *sharded*.
- [ ] Registar as sessões de IA em `ia/REGISTO_USO_IA.md` (com coluna *Quem*, dentro de `## Sessões`).
- [ ] Rever os PRs de forma cruzada (`mppc-dev` ↔ `AlexandreAlface`) antes do merge na `main`.

---

## Registo de progresso

*(Acrescentar sempre no fim da tabela para evitar conflitos de merge.)*

| Data | Quem | Item(s) | Resumo do que foi feito | Ficheiro / PR |
|---|---|---|---|---|
| 2026-12-29 | mppc-dev | Criação da checklist + F4 (Issues) | Diagnóstico dos 3 pontos do feedback da docente face à `main` (`9053277`), criação de `FEEDBACK_FASE1_CHECKLIST.md` e abertura das Issues #69 (F1, atribuída a `mppc-dev`), #70 (F2) e #71 (F3) | `FEEDBACK_FASE1_CHECKLIST.md` · #69, #70, #71 |
| 2026-12-29 | mppc-dev | F1.1, F1.2 (URLs), F1.3, F1.4, F1.5 (rascunho) | Inventário dos slides da UC, **D17** em `DECISOES.md` (Lambda simplificada *Cold Path* + *Change Feed* na Fase 2; Kappa/IoT rejeitadas), fontes `A13–A17` (`a ler`), diagrama vetorial `arquitetura_lambda_changefeed.pdf` e rascunho `relatorio/05_enquadramento_arquitetura_f1.md` | `DECISOES.md`, `REFERENCIAS.md`, `relatorio/05_enquadramento_arquitetura_f1.md`, `arquitetura_lambda_changefeed.pdf` · #69 |
| 2026-12-29 | mppc-dev | F2.1–F2.4, F2.5 (rascunho) | Extração real das 5 coleções (`analises/36_exemplos_esquema.py` → `resultados/36_exemplos_esquema.txt`, `26/26` OK), **D18** em `DECISOES.md`, tabela *Embedded* vs. *Normalizado*, diagrama vetorial `esquema_mongodb_colecoes.pdf` e rascunho `relatorio/06_esquema_mongodb_f2.md` | `analises/36_exemplos_esquema.py`, `resultados/36_exemplos_esquema.txt`, `relatorio/06_esquema_mongodb_f2.md`, `esquema_mongodb_colecoes.pdf` · #70 |
| 2026-12-29 | mppc-dev | F3.1–F3.4, F3.6 (D19 + rascunho) | Auditoria formal Índices ↔ *Shard Key* (`analises/37_auditoria_indices_shardkey.py` → `resultados/37_auditoria_indices_shardkey.txt`, `0` falhas), **D19** em `DECISOES.md` (incl. `chave_unica_mirror` para `mirror_flows`) e rascunho `relatorio/07_indices_shard_key_f3.md` com roteiro `F3.5` | `analises/37_auditoria_indices_shardkey.py`, `resultados/37_auditoria_indices_shardkey.txt`, `relatorio/07_indices_shard_key_f3.md` · #71 |
