# Checklist de Melhorias — Feedback da Docente (Fase 1 → Fase 2)

Documento de trabalho partilhado entre **mppc-dev** e **AlexandreAlface** para acompanhar, corrigir e validar os três pontos a melhorar indicados pela docente na revisão da Fase 1.

> **Três pontos a melhorar indicados pela docente (Fase 1 → Fase 2):**
> 1. **FB1:** Descrever a arquitetura de acordo com as abordadas na aula (Lambda, ...).
> 2. **FB2:** Apresentar um exemplo da estrutura/esquema do MongoDB usado, permitindo compreender as coleções, os documentos e quais são normalizados ou *embedded*.
> 3. **FB3:** Verificar a relação entre os índices e a *shard key*.

*(Nota de nomenclatura: usa-se `FB1`–`FB3` para os pontos do feedback para não confundir com `F1`, a operação de carga incremental do script `23`.)*

---

## Painel de progresso (vista rápida)

| # | Ponto do feedback | Alvo principal | Responsável | Issue / Branch | Estado |
|---|---|---|---|---|---|
| **FB1** | Arquitetura Big Data segundo os modelos da aula (Lambda, Kappa, ...) | Cap. 2 (§2.6, Fig. 1) / Relatório Fase 2 + `DECISOES.md` | `mppc-dev` | #69 · `f2-f1-arquitetura-mppc-dev` | 🟡 Em curso *(revisão #73 aplicada; falta leitura humana `A13–A17`)* |
| **FB2** | Estrutura/esquema do MongoDB (coleções, exemplos JSON, normalizado vs. *embedded*) | Cap. 4 (§4.2) / Relatório Fase 2 + `modelacao/esquema_final.md` | `mppc-dev` | #70 · `f2-f2-esquema-mongodb-mppc-dev` | 🟡 Em curso *(revisão #74 aplicada; falta merge + integração Fase 2)* |
| **FB3** | Relação entre os índices e a *shard key* (`trade_flows` e `mirror_flows`) | Cap. 4 (§4.3) + Cap. 5 (§5.3) / Relatório Fase 2 + testes cluster | `mppc-dev` | #71 · `f2-f3-indices-shardkey-mppc-dev` | 🟡 Em curso *(revisão #75 aplicada; falta leitura humana `A18–A19` + teste `FB3.5`)* |
| **FB4** | Sincronização de registos (`DECISOES.md`, `REFERENCIAS.md`, `ia/REGISTO_USO_IA.md`) | Repositório + revisão cruzada | Ambos | *—* | 🟡 Em curso |

*Legenda de estado:* 🔴 Por iniciar · 🟡 Em curso · 🟢 Concluído e revisto

---

## Regras de atualização (alinhado com `COLABORACAO.md`)

- **Nunca fazer commit direto na `main`:** trabalhar sempre numa branch própria e abrir PR para revisão do colega.
- **Como marcar concluído:** trocar `- [ ]` por `- [x]` e acrescentar no fim da linha `*(quem, AAAA-MM-DD — ficheiro/PR)*`.
- **Evitar conflitos de merge:** no fim deste ficheiro existe uma tabela **Registo de progresso** — acrescentar sempre novas linhas no fim, sem reordenar as anteriores.
- **Regras da UC:** decisões novas/revistas vão para `DECISOES.md`; novas fontes entram em `docs/fontes/REFERENCIAS.md` com estado `a ler` até leitura humana (Regra 4); só reportar números medidos em `resultados/` e marcar raciocínios não medidos como `Dedução:` (Regra 5).

---

## FB1 — Descrever a arquitetura segundo as arquiteturas abordadas na aula (Lambda, ...)

### Diagnóstico do estado atual (Fase 1, `main` @ `9053277`)
- O Cap. 2 (§2.6, `relatorio/latex/capitulos/capitulo2-caracterizacao.tex`, linhas 126–172) apresenta cinco etapas operacionais (*aquisição → Parquet → DuckDB → MongoDB → consumo*) e refere numa frase que não é necessário *streaming*.
- O Cap. 5 (`capitulo5-arquitetura-distribuida.tex`) trata a arquitetura distribuída do MongoDB (*replica set*, *sharding*, *Change Streams*, CAP/BASE/PACELC).
- **O que faltou:** enquadrar formalmente a arquitetura nas **arquiteturas de referência de Big Data lecionadas na UC** (Lambda, Kappa, *Batch* pura / outras abordadas nas aulas), mapear explicitamente as nossas componentes a cada camada e justificar porque se adota ou dispensa cada camada.

### Checklist FB1
- [x] **FB1.1 — Levantar a lista exata de arquiteturas abordadas nas aulas da docente** *(mppc-dev, 2026-12-29 — extraído dos PDFs da UC: Lambda, Kappa, Microsoft Big Data, IoT, Emerging Change Feed, Emerging Medallion Bronze→Silver→Gold e NIST Reference Architecture, além de Análise Descritiva/Preditiva/Prescritiva)*.
- [ ] **FB1.2 — Reunir e ler fontes bibliográficas formais** para as arquiteturas de referência e registá-las em `docs/fontes/REFERENCIAS.md` — *URLs HTTP 200 registados como `A13–A17` (corrigidos `A15` e `A17` na revisão #73; estado `a ler`); **falta leitura humana pelo grupo para passar a `verificada` (Regra 4)***.
- [x] **FB1.3 — Decidir e documentar o enquadramento arquitetural do projeto em `DECISOES.md`** *(mppc-dev, 2026-12-29 — **D17**, confirmada por `AlexandreAlface` na revisão #73: Lambda simplificada — Cold Path + parte reativa do Change Feed na Fase 2)*:
  - [x] Mapear explicitamente o nosso pipeline às camadas da **Arquitetura Lambda**:
    - *Batch Layer* (releases guardados da FAO com `sha256` imutável → `tm_long.parquet` → DuckDB 4 GB + 1.ª carga `insert_many` / seguintes `F1`);
    - *Serving Layer* (MongoDB `trade_flows` + referências + 4 índices + vista derivada `mirror_flows` criada por `$merge`);
    - *Speed Layer* (dispensada na ingestão por haver 1 a 2 releases completos por ano, mais revisões pontuais; na Fase 2, **Change Streams** usam apenas a parte reativa do padrão *Change Feed* sobre `trade_flows` → `mirror_flows` / alertas, com justificação da `D2`).
  - [x] Justificar explicitamente porque a **Arquitetura Kappa** (tudo como *stream* imutável, ex.: Kafka) não é adequada ao caso FAOSTAT.
  - [x] Comparar com todas as restantes arquiteturas identificadas em **FB1.1** (Microsoft, Medallion, IoT e NIST com os 5 papéis).
- [x] **FB1.4 — Atualizar o diagrama de arquitetura** *(mppc-dev, 2026-12-29 — `relatorio/latex/figuras/gerar_fig_arquitetura_lambda.py` → `arquitetura_lambda_changefeed.pdf`, redesenhado a 15 cm com todas as correções da revisão #73 e verificado visualmente)*.
- [ ] **FB1.5 — Redigir a secção revista e submeter a revisão cruzada pelo colega** — *rascunho atualizado em `relatorio/05_enquadramento_arquitetura_fb1.md` com todos os pontos da revisão #73 (`mppc-dev`, 2026-12-29); **falta merge do PR #73 e integração no LaTeX da Fase 2***.

---

## FB2 — Exemplo da estrutura/esquema do MongoDB (coleções, documentos, normalizado vs. *embedded*)

### Diagnóstico do estado atual (Fase 1, `main` @ `9053277`)
- O Cap. 4 (§4.2, `relatorio/latex/capitulos/capitulo4-implementacao.tex`, linhas 22–53) apresenta apenas um excerto JSON truncado (`...`) de `trade_flows` (sem mostrar `flag_*` não oficial, `removed_in_load_id`, nem `quantity.head`/`number`) e menciona as restantes coleções apenas em texto corrido.
- `modelacao/esquema_final.md` já contém as tabelas de campos de `trade_flows`, `countries`, `items`, `loads` e `flags`, mas essa visão integrada (e visual) não apareceu no relatório da Fase 1.
- **O que faltou:** um exemplo completo e legível da estrutura de **todas as coleções**, um **esquema visual das relações entre coleções**, e uma distinção explícita do que está **embutido (*embedded*)** versus **normalizado (*referenced*)**, com a respetiva justificação.

### Checklist FB2
- [x] **FB2.1 — Extrair exemplos JSON reais e determinísticos da base `faostat_trade`** *(mppc-dev, 2026-12-29 — `analises/36_exemplos_esquema.py` → `resultados/36_exemplos_esquema.txt`, `23/23` verificações OK, 0 dados fabricados, chaves fixas em todos os exemplos)*:
  - [x] `trade_flows` — exemplos reais determinísticos cobrindo `years[]` (`1..39`), `quantity` com `t` + `head` juntos (Ovinos PT→FR `174/68/976`), unidade `number` + zero explícito (Abelhas TR→QA `223/179/1181`), flag não oficial (`flag_t: "I"`, PT←IT `174/106/831`), `load_id` `1` e `2`, e nota de `removed_in_load_id` (caso simulado D2).
  - [x] `countries` (Portugal `_id: 174`, Espanha `203`, França `68`).
  - [x] `items` (Azeite `261` `["t"]`, Ovinos `976` `["head", "t"]` CPC `"02122"`, Abelhas `1181` `["number"]`).
  - [x] `flags` (`A`, `E`, `I`, `X`).
  - [x] `loads` (`_id: 2`, com arrays embutidos `years_loaded[]` e `source_files[]` com `sha256`).
  - [x] `mirror_flows` (coleção derivada C da Fase 2 — esquema alvo alinhado com `D11`/`D15` em **D18**, **confirmado por `AlexandreAlface`** na revisão do PR #74 para implementação na T3.10 `#22`, com nota de exclusão dos `30.365` registos de auto-comércio).
- [x] **FB2.2 — Criar uma tabela-resumo explícita «Normalizado (*Referenced*) vs. Embutido (*Embedded*)»** *(mppc-dev, 2026-12-29 — em `relatorio/06_esquema_mongodb_fb2.md` e `D18`)*:
  - [x] **Embutido (*embedded*):** `trade_flows.years[]`, `years.quantity`, `years.flag_*` (código opcional), `items.quantity_units[]`, `loads.source_files[]`/`years_loaded[]` e `mirror_flows.by_exporter`/`by_importer`.
  - [x] **Normalizado (*referenced*):** `countries` (221), `items` (572), `flags` (4) e `loads` (ligações por código; evitam repetir `151,4 MiB` de nomes em `trade_flows` — `6,7%` do BSON, script `36`, vs. `2.467 MiB` no CSV, script `11` — ocupando `0,21 MiB` com índices no conjunto e permitindo atualização única de `loads.finished_at`).
- [x] **FB2.3 — Criar um diagrama visual do esquema de dados do MongoDB** *(mppc-dev, 2026-12-29 — `relatorio/latex/figuras/gerar_fig_esquema_mongodb.py` → `esquema_mongodb_colecoes.pdf`, redesenhado a 15 cm com todas as correções da revisão #74 e verificado visualmente)*.
- [x] **FB2.4 — Conferir alinhamento total** entre os exemplos JSON, o diagrama, `modelacao/esquema_final.md` e os validadores `$jsonSchema` reais *(verificado automaticamente pelo script `36`: `5/5` validadores da base idênticos ao ficheiro `AlexandreAlface_validadores.json`, `zstd` verificado na `trade_flows` e `0` códigos órfãos confirmados em toda a `trade_flows`; diagrama vetorial conferido manualmente/visualmente contra a base e os validadores)*.
- [ ] **FB2.5 — Integrar no relatório (e na apresentação da Fase 2) e submeter a revisão cruzada pelo colega** — *rascunho atualizado em `relatorio/06_esquema_mongodb_fb2.md` com todos os pontos da revisão #74 (`mppc-dev`, 2026-12-29); **falta merge do PR #74 e integração no LaTeX da Fase 2***.

---

## FB3 — Verificar a relação entre os índices e a *shard key*

### Diagnóstico do estado atual (Fase 1, `main` @ `9053277`)
- No Cap. 4 (§4.3, Tabela 3), os quatro índices da `trade_flows` (`_id_`, `chave_unica`, `declarante_flow`, `flow_item`) são apresentados sem referência à *shard key* nem ao comportamento num cluster *sharded*.
- No Cap. 5 (§5.3, Tabela 6), a *shard key* escolhida para `trade_flows` é `{partner_code: 1, flow: 1, reporter_code: 1}` (prefixo de 3 campos de `chave_unica`) e para `mirror_flows` é `{exporter_code: 1, importer_code: 1}` — mas:
  1. Falta uma **verificação sistemática e tabela cruzada** de **todos** os índices de `trade_flows` face à *shard key* (suporte obrigatório à *shard key*, unicidade global vs. unicidade local de `_id_`, encaminhamento *targeted* vs. *scatter-gather* para `declarante_flow`, `flow_item` e `_id_`).
  2. Falta confirmar na documentação oficial do MongoDB 8.0 e **testar na prática** o comando `sh.shardCollection(...)` sobre `trade_flows`.
  3. Falta verificar **todas as operações de escrita** (`23_carregar.py`, `27_crud.py`, `b2_operacoes.py`) quanto às restrições de *sharding* do MongoDB 8.0.
  4. Falta definir e validar os **índices da coleção derivada `mirror_flows`** (Issue #22 / T3.10) e comprovar que a sua *shard key* `{exporter_code: 1, importer_code: 1}` é prefixo do seu índice único (e compatível com `$merge`).

### Checklist FB3
- [x] **FB3.1 — Verificar as regras oficiais do MongoDB 8.0** *(mppc-dev, 2026-12-29 — conferidas contra `A8`, `A9`, `G11`, `A18` e `A19` e auditadas na `faostat_trade` pelo script `37`; `A18` e `A19` registadas como `a ler` até leitura humana)*:
  - [x] Regra do *shard key index*: `chave_unica` contém `{partner_code, flow, reporter_code}` como prefixo exato, é ascendente, não-parcial, não-geoespacial, não-*multikey* (`$jsonSchema` escalar), não-texto, não-*wildcard* (`[A19]`, sem *sparse*) e não-*hashed* → `0` índices extra.
  - [x] Regra de índices `unique` em coleções *sharded*: `0` conflitos (só `chave_unica` é `unique` além de `_id_`, que fica com unicidade local por *shard*).
  - [x] Diferença entre `unique: true` no `createIndex` vs. `sh.shardCollection`: provado na base (`416` docs em PT→ES Export, máx. `458` em AT←DE, `58.215` triplos) que `sh.shardCollection` deve correr **sem** `unique: true`.
- [x] **FB3.2 — Construir a matriz completa «Índice × Relação com a *Shard Key*» para `trade_flows`** *(mppc-dev, 2026-12-29 — `resultados/37_auditoria_indices_shardkey.txt` e `relatorio/07_indices_shard_key_fb3.md`; encaminhamento `mongos` marcado como `Dedução:` até medição em `FB3.5`)*:
  - [x] `_id_` (`{_id}`): unicidade apenas local por *shard* (`ObjectId`); *Dedução:* *scatter-gather* (nenhuma consulta nossa filtra só por `_id`).
  - [x] `chave_unica` (`{partner_code, flow, reporter_code, item_code}`, `unique: true`): suporta a *shard key*, unicidade global, *Dedução:* *targeted* em `P3`/`R4`/`C7`/`C8`, `R1`/`C3` e `F1`.
  - [x] `declarante_flow` (`{reporter_code, flow}`): *Dedução:* *scatter-gather* entre *shards* com `IXSCAN` local (`R2`, `C6`) — compromisso aceite e documentado.
  - [x] `flow_item` (`{flow, item_code}`): *Dedução:* *scatter-gather* com `IXSCAN` local (`P1` cereais, `P2` azeite — paraleliza a `P2`).
- [x] **FB3.3 — Definir e verificar a relação índices ↔ *shard key* ↔ `$merge` da coleção `mirror_flows` (Fase 2, T3.10 / #22)** *(mppc-dev, 2026-12-29 — registado em **D19**, confirmado por `AlexandreAlface` no PR #75)*:
  - [x] Especificado índice único `chave_unica_mirror`: `{exporter_code: 1, importer_code: 1, item_code: 1, year: 1}` (`unique: true`), criado **antes do primeiro `$merge`** (`on: ["exporter_code", "importer_code", "item_code", "year"]` contendo a *shard key* `{exporter_code: 1, importer_code: 1}` como prefixo exato, `[A18]`, `0` índice extra; *Dedução:* `P3` por Rússia exportador e escritas `$merge`/*Change Streams* ficam *targeted*).
  - [x] Índices secundários opcionais (ex.: `{year: 1, item_code: 1}`) adiados para medição de seletividade na Fase 2.
- [x] **FB3.4 — Auditar as operações de escrita do código existente para compatibilidade com *sharding*** *(mppc-dev, 2026-12-29 — script `37`, `0` falhas)*:
  - [x] `23_carregar.py` (auditado por AST no script `37`): únicas escritas diretas em `trade_flows` são `tf.insert_many` (L528) e `tf.bulk_write([op_f1(...)])` (L530), além de `marcar_removidos(tf, ...)`.
  - [x] `op_f1` (`UpdateOne(..., upsert=True)` em `analises/b2_operacoes.py`): filtra por `chave(doc)` → *Dedução:* *targeted* `1` *shard*.
  - [x] `mudar_valor`, `apagar_fluxo`, `apagar_ano` (Parte B de `analises/27_crud.py`): filtram pela chave completa `k` → *Dedução:* *targeted* `1` *shard* *(registadas por rigor `3` chamadas `update_one` por `_id` apenas nos testes unitários descartáveis da Parte A)*.
  - [x] `marcar_removidos` (`update_many` em `analises/b2_operacoes.py`): *Dedução:* *broadcast* controlado uma vez no fim de cada carga `full`.
- [ ] **FB3.5 — Validação experimental no *sharded cluster* da Fase 2 (scripts em `analises/` → `resultados/`)** *(roteiro pronto em `relatorio/07_indices_shard_key_fb3.md`; executar quando o sharded cluster da Fase 2 estiver operacional)*:
  - [ ] Executar `sh.shardCollection("faostat_trade.trade_flows", {partner_code: 1, flow: 1, reporter_code: 1})` com `chave_unica` já existente e confirmar via `getIndexes()` que **não** é criado nenhum índice extra e que o `sh.status()` reconhece a coleção como *sharded*.
  - [ ] Testar a inserção de um documento duplicado em `trade_flows` através do `mongos` e registar a recusa global (erro `11000`).
  - [ ] Executar `explain("executionStats")` via `mongos` para consultas representativas de cada índice e guardar os resultados em `resultados/`.
  - [ ] Repetir a verificação de `sh.shardCollection`, índices, `$merge` e `explain` para `mirror_flows`.
- [ ] **FB3.6 — Atualizar `DECISOES.md`, redigir a secção no relatório da Fase 2 e submeter a revisão cruzada pelo colega** — ***D19** confirmada por `AlexandreAlface` e rascunho atualizado em `relatorio/07_indices_shard_key_fb3.md` com todos os pontos da revisão #75 (`mppc-dev`, 2026-12-29); **falta merge do PR #75, leitura humana de `A18–A19` e integração dos resultados de `FB3.5` no LaTeX da Fase 2***.

---

## FB4 — Fecho e sincronização da equipa

- [x] Criar (ou associar) Issues no GitHub para **FB1**, **FB2** e **FB3**, atribuindo responsável em cada uma (para visibilidade imediata conforme `COLABORACAO.md`) *(mppc-dev, 2026-12-29 — #69, #70, #71; #69 atribuída a `mppc-dev`, #70 e #71 livres para combinar com `AlexandreAlface`)*.
- [ ] Atualizar `DECISOES.md` com as decisões/revisões tomadas em FB1–FB3 (incluindo linha em *Versões intermédias*).
- [ ] Atualizar `docs/fontes/REFERENCIAS.md` com novas fontes (todas `verificada` antes de entrar no relatório).
- [ ] Atualizar `CONTEXTO.md` com quaisquer novos factos medidos.
- [ ] Registar as sessões de IA em `ia/REGISTO_USO_IA.md` (com coluna *Quem*, dentro de `## Sessões`).
- [ ] Rever os PRs de forma cruzada (`mppc-dev` ↔ `AlexandreAlface`) antes do merge na `main`.

---

## Registo de progresso

*(Acrescentar sempre no fim da tabela para evitar conflitos de merge.)*

| Data | Quem | Item(s) | Resumo do que foi feito | Ficheiro / PR |
|---|---|---|---|---|
| 2026-12-29 | mppc-dev | Criação da checklist + FB4 (Issues) | Diagnóstico dos 3 pontos do feedback da docente face à `main` (`9053277`), criação de `FEEDBACK_FASE1_CHECKLIST.md` e abertura das Issues #69 (FB1, atribuída a `mppc-dev`), #70 (FB2) e #71 (FB3) | `FEEDBACK_FASE1_CHECKLIST.md` · #69, #70, #71 |
| 2026-12-29 | mppc-dev | Revisão PR #72 (`AlexandreAlface`) | Retirado o comentário pessoal completo da docente (mantidos só os 3 pontos a melhorar) e renomeados `F1`–`F4` para `FB1`–`FB4` para não colidir com a operação de carga `F1` | `FEEDBACK_FASE1_CHECKLIST.md` · PR #72 |
| 2026-12-29 | mppc-dev | FB1.1, FB1.2 (URLs), FB1.3, FB1.4, FB1.5 (revisão PR #73) | Inventário dos slides da UC, **D17** confirmada por `AlexandreAlface`, correções de revisão no texto (`relatorio/05_enquadramento_arquitetura_fb1.md`), fontes `A13–A17` (`A15`/`A17` corrigidas, `a ler`) e diagrama vetorial redesenhado a 15 cm (`arquitetura_lambda_changefeed.pdf`) | `DECISOES.md`, `REFERENCIAS.md`, `relatorio/05_enquadramento_arquitetura_fb1.md`, `arquitetura_lambda_changefeed.pdf` · #69, PR #73 |
| 2026-12-29 | mppc-dev | FB2.1–FB2.4, FB2.5 (revisão PR #74) | **D18** e esquema alvo `mirror_flows` confirmados por `AlexandreAlface`; script `36` atualizado (`23/23` OK: comparação exata dos 5 validadores, `zstd`, `0` órfãos em toda a `trade_flows`, `151,4 MiB` de nomes repetidos em `trade_flows`, `0,21 MiB` das 4 referências, `30.365` auto-comércio e 4 exemplos determinísticos), correções de revisão em `relatorio/06_esquema_mongodb_fb2.md` e `CONTEXTO.md` (`21` recusados + `6` aceites), diagrama redesenhado a 15 cm (`esquema_mongodb_colecoes.pdf`) | `analises/36_exemplos_esquema.py`, `resultados/36_exemplos_esquema.txt`, `relatorio/06_esquema_mongodb_fb2.md`, `esquema_mongodb_colecoes.pdf`, `CONTEXTO.md`, `DECISOES.md` · #70, PR #74 |
| 2026-12-29 | mppc-dev | FB3.1–FB3.4, FB3.6 (revisão PR #75) | **D19** confirmada por `AlexandreAlface`; script `37` atualizado (`0` falhas: auditoria AST real de `23_carregar.py`, tipos proibidos oficiais `[A19]` sem *sparse*, encaminhamento marcado como `Dedução:` até `FB3.5` e validação `$merge` + `chave_unica_mirror` `[A18]`), fontes `A18` e `A19` registadas (`a ler`) e texto atualizado em `relatorio/07_indices_shard_key_fb3.md` | `analises/37_auditoria_indices_shardkey.py`, `resultados/37_auditoria_indices_shardkey.txt`, `relatorio/07_indices_shard_key_fb3.md`, `REFERENCIAS.md`, `DECISOES.md` · #71, PR #75 |
