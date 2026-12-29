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
| **FB1** | Arquitetura Big Data segundo os modelos da aula (Lambda, Kappa, ...) | Cap. 2 (§2.6, Fig. 1) / Relatório Fase 2 + `DECISOES.md` | `mppc-dev` | #69 | 🟡 Em curso |
| **FB2** | Estrutura/esquema do MongoDB (coleções, exemplos JSON, normalizado vs. *embedded*) | Cap. 4 (§4.2) / Relatório Fase 2 + `modelacao/esquema_final.md` | *a definir* | #70 | 🔴 Por iniciar |
| **FB3** | Relação entre os índices e a *shard key* (`trade_flows` e `mirror_flows`) | Cap. 4 (§4.3) + Cap. 5 (§5.3) / Relatório Fase 2 + testes cluster | *a definir* | #71 | 🔴 Por iniciar |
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
- [ ] **FB1.1 — Levantar a lista exata de arquiteturas abordadas nas aulas da docente** *(ex.: Batch, Lambda, Kappa, Medallion/Lakehouse, etc.)* a partir dos slides/apontamentos da UC, para não omitir nenhum modelo relevante.
- [ ] **FB1.2 — Reunir e ler fontes bibliográficas formais** para as arquiteturas de referência e registá-las em `docs/fontes/REFERENCIAS.md` (estado `a ler` → `verificada` após leitura).
- [ ] **FB1.3 — Decidir e documentar o enquadramento arquitetural do projeto em `DECISOES.md`** (decisão em grupo):
  - [ ] Mapear explicitamente o nosso pipeline às camadas da **Arquitetura Lambda**:
    - *Batch Layer* (ficheiros imutáveis de cada release guardado da FAO + `sha256` → Parquet → preparação DuckDB);
    - *Serving Layer* (MongoDB `trade_flows` + coleções de referência + coleção derivada `mirror_flows` + índices);
    - *Speed Layer* (justificar a ausência de *streaming* contínuo na ingestão devido à periodicidade da FAO — 1 a 2 releases completos por ano, mais revisões pontuais — e clarificar o papel reativo dos **Change Streams** na Fase 2).
  - [ ] Justificar explicitamente porque a **Arquitetura Kappa** (tudo como *stream* imutável, ex.: Kafka) não é adequada ao caso FAOSTAT.
  - [ ] Comparar com quaisquer outras arquiteturas identificadas em **FB1.1**.
- [ ] **FB1.4 — Atualizar o diagrama de arquitetura** rotulando claramente as camadas segundo a taxonomia da aula (*Batch Layer*, *Serving Layer*, ausência justificada de *Speed Layer* / papel dos *Change Streams*).
- [ ] **FB1.5 — Redigir a secção revista** (para o relatório da Fase 2) e submeter a revisão cruzada pelo colega.

---

## FB2 — Exemplo da estrutura/esquema do MongoDB (coleções, documentos, normalizado vs. *embedded*)

### Diagnóstico do estado atual (Fase 1, `main` @ `9053277`)
- O Cap. 4 (§4.2, `relatorio/latex/capitulos/capitulo4-implementacao.tex`, linhas 22–53) apresenta apenas um excerto JSON truncado (`...`) de `trade_flows` (sem mostrar `flag_*` não oficial, `removed_in_load_id`, nem `quantity.head`/`number`) e menciona as restantes coleções apenas em texto corrido.
- `modelacao/esquema_final.md` já contém as tabelas de campos de `trade_flows`, `countries`, `items`, `loads` e `flags`, mas essa visão integrada (e visual) não apareceu no relatório da Fase 1.
- **O que faltou:** um exemplo completo e legível da estrutura de **todas as coleções**, um **esquema visual das relações entre coleções**, e uma distinção explícita do que está **embutido (*embedded*)** versus **normalizado (*referenced*)**, com a respetiva justificação.

### Checklist FB2
- [ ] **FB2.1 — Extrair exemplos JSON reais e completos da base `faostat_trade`** (via script em `analises/` → `resultados/`, Regra 5 — zero dados fabricados) para todas as coleções:
  - [ ] `trade_flows` — exemplos representativos ilustrando `years[]`, `quantity` (`t`, `head`, `number`), `flag_*` não oficial, `load_id` e `removed_in_load_id` (caso simulado de *soft delete*).
  - [ ] `countries` (ex.: Portugal, `_id: 174`, `name`, `m49`).
  - [ ] `items` (ex.: azeite, ovinos e abelhas, `_id`, `name`, `cpc`, `quantity_units`).
  - [ ] `flags` (`A`, `E`, `I`, `X`).
  - [ ] `loads` (`_id: 2`, `release`, `release_type`, `years_loaded`, `started_at`, `finished_at`, `source_files[]`, contadores).
  - [ ] `mirror_flows` (coleção derivada C da Fase 2 — definir/confirmar o esquema JSON na tarefa T3.10 / Issue #22).
- [ ] **FB2.2 — Criar uma tabela-resumo explícita «Normalizado (*Referenced*) vs. Embutido (*Embedded*)»**:
  - [ ] **Embutido (*embedded*):** `trade_flows.years[]` (1–39 entradas, máx. `4.344 B ≪ 16 MiB`), `years.quantity`, `years.flag_*` (código opcional), `items.quantity_units[]`, `loads.source_files[]` / `years_loaded[]` e `mirror_flows.by_exporter` / `by_importer`.
  - [ ] **Normalizado (*referenced*):** `countries` (221), `items` (572), `flags` (4) e `loads` — explicando as chaves de ligação e a poupança medida de nomes repetidos.
- [ ] **FB2.3 — Criar um diagrama visual do esquema de dados do MongoDB** mostrando todas as coleções, os campos principais, o que está *embedded* (caixas aninhadas) e as setas de referência entre coleções normalizadas, com cardinalidades.
- [ ] **FB2.4 — Conferir alinhamento total** entre os exemplos JSON, o diagrama, `modelacao/esquema_final.md` e os validadores `$jsonSchema` reais em `modelacao/T3.5_propostas/AlexandreAlface_validadores.json` / `analises/23_carregar.py`.
- [ ] **FB2.5 — Integrar no relatório (e na apresentação da Fase 2)** e submeter a revisão cruzada pelo colega.

---

## FB3 — Verificar a relação entre os índices e a *shard key*

### Diagnóstico do estado atual (Fase 1, `main` @ `9053277`)
- No Cap. 4 (§4.3, Tabela 3), os quatro índices da `trade_flows` (`_id_`, `chave_unica`, `declarante_flow`, `flow_item`) são apresentados sem referência à *shard key* nem ao comportamento num cluster *sharded*.
- No Cap. 5 (§5.3, Tabela 6), a *shard key* escolhida para `trade_flows` é `{partner_code: 1, flow: 1, reporter_code: 1}` (prefixo de 3 campos de `chave_unica`) e para `mirror_flows` é `{exporter_code: 1, importer_code: 1}` — mas:
  1. Falta uma **verificação sistemática e tabela cruzada** de **todos** os índices de `trade_flows` face à *shard key* (suporte obrigatório à *shard key*, unicidade global vs. unicidade local de `_id_`, encaminhamento *targeted* vs. *scatter-gather* para `declarante_flow`, `flow_item` e `_id_`).
  2. Falta confirmar na documentação oficial do MongoDB 8.0 e **testar na prática** o comando `sh.shardCollection(...)` sobre `trade_flows` (em particular: confirmar que `chave_unica` — composto de 4 campos com `unique: true` — serve diretamente de índice de suporte à *shard key* de 3 campos **sem** passar `unique: true` no `shardCollection` e sem criar um 5.º índice redundante).
  3. Falta verificar **todas as operações de escrita** (`23_carregar.py`, `27_crud.py`, `b2_operacoes.py`) quanto às restrições de *sharding* do MongoDB 8.0.
  4. Falta definir e validar os **índices da coleção derivada `mirror_flows`** (Issue #22 / T3.10) e comprovar que a sua *shard key* `{exporter_code: 1, importer_code: 1}` é prefixo do seu índice único (e compatível com `$merge`).

### Checklist FB3
- [ ] **FB3.1 — Verificar as regras oficiais do MongoDB 8.0** (fontes `A8`, `A9`, `G11` e limites oficiais em `docs/fontes/REFERENCIAS.md`):
  - [ ] Regra do *shard key index*: índice exato ou composto onde a *shard key* é prefixo (sem formatos proibidos nos limites do MongoDB).
  - [ ] Regra de índices `unique` em coleções *sharded*: só são permitidos no `_id` (unicidade apenas por *shard*), na própria *shard key*, ou num índice composto cujo prefixo é a *shard key* (nunca em índices *hashed*).
  - [ ] Diferença entre `unique: true` no `createIndex` (em `chave_unica`, 4 campos) vs. `unique: true` no `sh.shardCollection`.
- [ ] **FB3.2 — Construir a matriz completa «Índice × Relação com a *Shard Key*» para `trade_flows`**:
  - [ ] `_id_` (`{_id}`): unicidade apenas local por *shard* (`ObjectId`); *scatter-gather*.
  - [ ] `chave_unica` (`{partner_code, flow, reporter_code, item_code}`, `unique: true`): índice de suporte à *shard key*, unicidade global sem índice extra, consultas/escritas *targeted*.
  - [ ] `declarante_flow` (`{reporter_code, flow}`): *scatter-gather* com `IXSCAN` local.
  - [ ] `flow_item` (`{flow, item_code}`): *scatter-gather* com `IXSCAN` local (paraleliza `P2`; reduz docs em cada *shard* na `P1`).
- [ ] **FB3.3 — Definir e verificar a relação índices ↔ *shard key* da coleção `mirror_flows` (Fase 2, T3.10 / #22)**:
  - [ ] Especificar o índice único de `mirror_flows` (`{exporter_code: 1, importer_code: 1, item_code: 1, year: 1}`) confirmando que `{exporter_code: 1, importer_code: 1}` é seu prefixo exato e compatível com `$merge`.
  - [ ] Especificar eventuais índices secundários de `mirror_flows` e classificar o encaminhamento.
- [ ] **FB3.4 — Auditar as operações de escrita do código existente para compatibilidade com *sharding*** (`b2_operacoes.py`, `23_carregar.py`, `27_crud.py`).
- [ ] **FB3.5 — Validação experimental no *sharded cluster* da Fase 2 (scripts em `analises/` → `resultados/`)**:
  - [ ] Executar `sh.shardCollection("faostat_trade.trade_flows", {partner_code: 1, flow: 1, reporter_code: 1})` com `chave_unica` já existente e confirmar via `getIndexes()` que **não** é criado nenhum índice extra e que o `sh.status()` reconhece a coleção como *sharded*.
  - [ ] Testar a inserção de um documento duplicado em `trade_flows` através do `mongos` e registar a recusa global (erro `11000`).
  - [ ] Executar `explain("executionStats")` via `mongos` para consultas representativas de cada índice e guardar os resultados em `resultados/`.
  - [ ] Repetir a verificação de `sh.shardCollection`, índices e `explain` para `mirror_flows`.
- [ ] **FB3.6 — Atualizar `DECISOES.md`, redigir a secção no relatório da Fase 2 e submeter a revisão cruzada pelo colega**.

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
