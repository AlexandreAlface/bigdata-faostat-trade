# Plano da Fase 2 — mapa das tarefas

Tarefas organizadas pelos critérios de avaliação da **Fase 2** (enunciado `docs/enunciado/ProjetoBigData2026.pdf`, secções 3 e 5 — **60% da classificação final**), integrando também o fecho dos 3 pontos do feedback da docente da Fase 1 (`FEEDBACK_FASE1_CHECKLIST.md`: `FB1–FB3`) e as 4 tarefas que transitaram da Fase 1 pela **D9** (`#10`, `#14`, `#22`, `#38`).

Cada tarefa tem um ID para se abrir **um chat por tarefa** (ver `CLAUDE.md`) e uma **Issue no GitHub** (`#n`) para coordenação entre **mppc-dev** e **AlexandreAlface** (ver `COLABORACAO.md`). **O estado de cada tarefa (por fazer / em curso / feita e quem a tem) vive só na Issue** — este ficheiro é apenas o mapa estrutural.

**Prazo indicativo da Fase 2:** **30 dias** *(indicado por `mppc-dev`, 2026-12-30)*.
**Decisões de infraestrutura e ferramentas (D20, em `DECISOES.md`):** clusters em **Docker/Podman local** (100% reprodutível para a docente, permitindo *replica set*, *sharding*, `keyFile`, `--auth` e *failover* manual dentro da RAM do portátil de 8 GB) e visualizações em **Python** (scripts em `analises/` → gráficos vetoriais/PNG prontos para LaTeX e apresentação).

---

## 0. Organização, ambiente e feedback da Fase 1 (transversal)

- ✔ Sincronização da `main` pós-feedback Fase 1 (`14e27d5`: PRs `#72–#75`, D17–D19, scripts `36` e `37`, diagramas a 15 cm) — 2026-12-29 / 2026-12-30
- ✔ Issue `#39` (ordem de trabalho da Fase 1) fechada; acompanhada agora na **Issue `#95`** — 2026-12-30
- **F2-0.1** (`#76`) — Ler e passar a `verificada` as 7 fontes `A13–A19` em `docs/fontes/REFERENCIAS.md` (Regra 4; desbloqueia `FB1.2` e referências de `FB3`)
- **F2-0.2** (`#77`) — Definir ambiente Docker/Podman local para clusters da Fase 2 (limites de RAM/cache WiredTiger para o portátil de 8 GB vs. 32 GB, redes, portas e scripts de arranque/limpeza; D12/D20)
- **FB1** (`#69`) — Enquadrar arquitetura nos modelos da aula (`D17` + diagrama na `main`; fecha após `F2-0.1` e integração no LaTeX da Fase 2)
- **FB2** (`#70`) — Exemplo completo do esquema MongoDB (`D18` + script `36` + diagrama na `main`; fecha após integração no LaTeX da Fase 2)
- **FB3** (`#71`) — Relação Índices ↔ *Shard Key* ↔ `$merge` (`D19` + script `37` na `main`; fecha após `F2-0.1`, validação experimental `F2-2.3`/`FB3.5` e integração no LaTeX)

---

## 1. Replicação e análise de falhas — 20% *(enunciado §3a)*

Desenho decidido na Fase 1: **D2** (*Change Streams*), **D14** (*replica set* `P-S-S` de 3 nós com dados), **D16** (`w: "majority"` + `j: true`, `readConcern: "majority"`, CAP/PACELC). Etiqueta: `f2-1-replicacao`.

- **F2-1.1** (`#78`) — Implementar *replica set* `P-S-S` (3 nós com dados) em Docker/Podman (`mongodb/docker-compose-rs.yml`) e carregar/restaurar `faostat_trade` (conferindo contagens, índices, validadores, `zstd` e `dbHash`)
- **F2-1.2** (`#79`) — Ensaios experimentais de *failover* (parar *Primary* → medir eleição automática) e partição de rede (confirmar comportamento **CP** na prática: maioria 2/3 aceita escritas, nó isolado 1/3 recusa)
- **F2-1.3** (`#80`) — Comparação experimental de *write concern* (`w: 1` vs. `{w: "majority", j: true}`) e *read concern* / `readPreference` (`primary` vs. `secondaryPreferred`) num *replay* da carga anual de 2024
- **F2-1.4** (`#81`) — Implementar **Change Streams** (`G3`, D2/D17) sobre `trade_flows` no *replica set* para atualização reativa de `mirror_flows` (*soft state* / BASE) e demonstração de alertas de qualidade

---

## 2. Sharding e justificação da arquitetura — 20% *(enunciado §3a)*

Desenho decidido na Fase 1 e feedback: **D15** (*shard keys* de `trade_flows` e `mirror_flows`), **D17** (Lambda *Cold Path* + parte reativa do *Change Feed*), **D19** (Índices ↔ *Shard Key* ↔ `$merge`). Etiqueta: `f2-2-sharding`.

- **F2-2.1** (`#82`) — Implementar *sharded cluster* em Docker/Podman (`mongodb/docker-compose-sharded.yml`: `configsvr` + `mongos` + ≥ 2 *shards* em *replica set*)
- **F2-2.2** (`#83`) — Ativar *sharding* em `trade_flows` (`{partner_code: 1, flow: 1, reporter_code: 1}`, sem `unique: true`) e `mirror_flows` (`{exporter_code: 1, importer_code: 1}`, com `chave_unica_mirror` criada antes do `$merge`), mantendo referências não-*sharded*, e medir distribuição de *chunks*
- **F2-2.3** (`#84`) — Validação experimental Índices ↔ *Shard Key* via `mongos` (**`FB3.5`** da `#71`): confirmar `0` índices extra, erro global `11000` em duplicados, e `explain("executionStats")` provando *targeted* (`SINGLE_SHARD`) vs. *scatter-gather* (`SHARD_MERGE` + `IXSCAN` local), substituindo as `Dedução:` por medições reais
- **F2-2.4** (`#85`) — Síntese da arquitetura distribuída final (Lambda *Cold Path* + *Change Feed* `#69`, CAP/BASE/PACELC e justificação experimental do *sharding*)

---

## 3. Aggregation Pipeline e MapReduce — 25% *(enunciado §3c)*

Bases herdadas da Fase 1: filtros conferidos em `analises/28_consultas.py`, esquema alvo de `mirror_flows` confirmado em **D18**, `chave_unica_mirror` + `$merge` em **D19**. Etiqueta: `f2-3-agregacao`.

- **T3.2** (`#14`, aberta) — Fechar definições pendentes: prefixos CPC + fonte e definição de «recuperação» na P1; períodos/parceiros que deixam de declarar na P3; decisão sobre **auto-comércio** (`63.949` linhas) e unidade das **abelhas** (`number`) na P2
- **T3.10** (`#22`, aberta) — Criar `chave_unica_mirror` e gerar a coleção derivada `mirror_flows` a partir de `trade_flows` via **`$merge`** (`on: ["exporter_code", "importer_code", "item_code", "year"]`), medindo tempo, espaço e conferindo contagens (`18.740.781` sem auto-comércio)
- **F2-3.1** (`#38`, aberta) — *Aggregation Pipelines* completas respondendo a **P1** (pandemia/CPC/painel 130), **P2** (nichos de Portugal: top 5 + RCA + sensibilidade `0/10/50/100 M USD` nos 4 blocos de 6 anos) e **P3** (exportações da Rússia via dados espelhados + veracidade por flags), cada uma com objetivo, código, resultado, interpretação e conferência contra o Parquet
- **T1.7** (`#10`, aberta, opcional) — Comparação quantitativa das declarações espelhadas (rácio Import CIF / Export FOB em valor sobre `mirror_flows`)
- **F2-3.2** (`#86`) — **MapReduce vs. Aggregation Pipeline:** demonstração prática sobre o domínio FAOSTAT comparando `mapReduce` (legado no MongoDB 8.0) com a *pipeline* equivalente (`$group`/`$merge`), com resultados idênticos, tempos medidos e justificação técnica

---

## 4. Segurança e controlo de acesso — 10% *(enunciado §3b)*

Etiqueta: `f2-4-seguranca`.

- **F2-4.1** (`#87`) — Enquadramento teórico com fontes verificadas: principais desafios de segurança em sistemas NoSQL, mecanismos de autenticação (SCRAM-SHA-256, `keyFile`, x.509) e autorização no MongoDB 8.0, e suporte a modelos de controlo de acesso (**RBAC** nativo vs. DAC/MAC/ABAC)
- **F2-4.2** (`#88`) — Implementação prática de segurança no cluster (`--auth`, `keyFile`, utilizadores e *roles* de menor privilégio + *custom role* por coleção) e script de validação automatizada comprovando operações permitidas e recusas (`Unauthorized`, código `13`)

---

## 5. Avaliação experimental e visualização — 25% *(enunciado §3d)*

Etiqueta: `f2-5-visualizacao`.

- **F2-5.1** (`#89`) — Desenvolver **≥ 3 visualizações gráficas em Python** (D20) sobre os resultados reais das *Aggregation Pipelines* (P1, P2, P3 e/ou espelhamento `mirror_flows`), acompanhadas de interpretação rigorosa e discussão do **Valor** da informação para o domínio
- **F2-5.2** (`#90`) — Avaliação experimental integrada (*standalone* vs. *replica set* `P-S-S` vs. *sharded cluster*: tempos de carga/agregação, impacto de `w: "majority"` vs. `w: 1`, *failover*, *targeted* vs. *scatter-gather* e comparação 8 GB vs. 32 GB de RAM)

---

## 6. Relatório e apresentação da Fase 2 *(10% + 15% originalidade)*

Etiqueta: `6-relatorio`.

- **F2-6.1** (`#91`) — Estrutura e redação do relatório da Fase 2 em LaTeX (máx. **20 páginas** de corpo, integrando `FB1–FB3` e blocos 1–5)
- **F2-6.2** (`#92`) — Declaração de Uso de IA e Apêndice de decisões/tarefas atualizados a partir de `ia/REGISTO_USO_IA.md` e `DECISOES.md`
- **F2-6.3** (`#93`) — Bibliografia final da Fase 2 (auditoria Regra 4: **0 fontes `a ler`** citadas, compilação `biber` sem avisos)
- **F2-6.4** (`#94`) — Apresentação oral da Fase 2 (15 min + 5 min de discussão + demonstração ao vivo)

---

## Ordem de trabalho (ritmo para 30 dias)

A lista de progresso por etapas (Etapas 1 a 6, organizadas pelas dependências técnicas e pelo horizonte de 30 dias) vive na **Issue `#95`** (*Fase 2 — ordem de trabalho*). Todas as Issues da Fase 2 têm a etiqueta `fase-2` e a respetiva etiqueta de critério (`f2-1-replicacao`, `f2-2-sharding`, `f2-3-agregacao`, `f2-4-seguranca`, `f2-5-visualizacao`, `0-organizacao` ou `6-relatorio`).

**Como dividir o trabalho:** as novas Issues (`#76`–`#94`) foram abertas **sem responsável atribuído** para que `mppc-dev` e `AlexandreAlface` combinem a divisão (atribuindo a Issue a si próprios antes de criar a branch — ver `COLABORACAO.md`). As Etapas 2 (*Agregações/MapReduce*) e 3 (*Replicação/Change Streams*) podem avançar em paralelo logo após a Etapa 1.
