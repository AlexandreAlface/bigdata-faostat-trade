# Guião da Apresentação Oral — Fase 1 (T6.4, Issue #34)

- **Data de entrega e apresentação:** 10/12/2026
- **Duração obrigatória (Enunciado, Secção 1):** **15 minutos** de apresentação + **5 minutos** de discussão conduzida pelos colegas e pela docente (Prof.ª Isabel Sofia Sousa Brito).
- **Slides autónomos (16:9, prontos para projetor e exportação PDF):** `relatorio/apresentacao/slides_fase1.html`
  - Abrir em qualquer navegador (Edge/Chrome/Firefox): setas `←`/`→` ou Espaço navegam; tecla **`N`** mostra/esconde as notas de orador; tecla **`T`** inicia/pausa o cronómetro de 15 min; **`Ctrl+P` → Guardar como PDF** (paisagem, margens = Nenhuma, gráficos de fundo ativos) gera o PDF de 12 diapositivos 16:9.
- **Versão PowerPoint (AlexandreAlface com a IA, 2026-12-08):** `relatorio/apresentacao/apresentacao_fase1.pptx` — **revista no mesmo dia** (branch `t6.4-apresentacao-revista-AlexandreAlface`): 20 slides com princípio, meio e fim (agenda, o trabalho e o que está feito, os dados com os campos, as unidades e as flags, os documentos a que chegámos, CRUD, conclusões e um slide de dúvidas comuns já respondidas); capa e fecho no estilo escuro com o logótipo da ESTIG (`relatorio/Imagens/estig_branco-01.png`); tempos e oradores na tabela 1 abaixo; notas de orador em cada slide (o que dizer e quanto tempo). A tabela e as notas da secção 2 são da versão HTML de 12 slides.
- **Estado:** proposta elaborada por `mppc-dev` na branch `t6.4-apresentacao-mppc-dev`, para revisão e ajuste final com `AlexandreAlface` (incluindo confirmação da divisão de oradores e dos nomes completos na capa).

---

## 1. Tempos e oradores do PowerPoint (20 slides, 2026-12-08)

Proposta da IA para AlexandreAlface confirmar com mppc-dev: quatro blocos (Alexandre 1–4 · Miguel 5–7 · Alexandre 8–13 ·
Miguel 14–20), 7:10 + 7:00. O slide 18 (o que está feito) é de apoio: só se mostra se houver dúvidas (AlexandreAlface, 2026-12-08). As notas de cada slide têm ~2.170 palavras (≈ 14,5 min a 150 palavras por minuto).

| # | Slide | Parte | Orador | Duração | Acumulado |
|---:|---|---|---|---:|---:|
| 1 | Capa | 1 Contexto e dados | Alexandre | 0:15 | 0:15 |
| 2 | O que vamos apresentar | 1 Contexto e dados | Alexandre | 0:20 | 0:35 |
| 3 | Os dados: o que diz cada linha da FAO | 1 Contexto e dados | Alexandre | 0:55 | 1:30 |
| 4 | Unidades e flags: como ler cada número | 1 Contexto e dados | Alexandre | 0:40 | 2:10 |
| 5 | As três perguntas que guiam o trabalho | 1 Contexto e dados | Miguel | 0:45 | 2:55 |
| 6 | Os 5 Vs, medidos nos nossos dados | 1 Contexto e dados | Miguel | 1:05 | 4:00 |
| 7 | Porque escolhemos uma base de documentos | 2 Modelo e implementação | Miguel | 1:00 | 5:00 |
| 8 | Das linhas da FAO aos documentos | 2 Modelo e implementação | Alexandre | 0:50 | 5:50 |
| 9 | Os documentos: o que guarda cada campo | 2 Modelo e implementação | Alexandre | 0:50 | 6:40 |
| 10 | A medida para a Velocidade: carga anual incremental | 2 Modelo e implementação | Alexandre | 1:05 | 7:45 |
| 11 | CRUD: criar, ler, atualizar e apagar | 2 Modelo e implementação | Alexandre | 0:50 | 8:35 |
| 12 | Índices: quando ajudam e quando atrapalham | 2 Modelo e implementação | Alexandre | 0:55 | 9:30 |
| 13 | Cópias de segurança e o portátil de 8 GB de RAM | 2 Modelo e implementação | Alexandre | 0:30 | 10:00 |
| 14 | Ler durante a carga: BASE e replica set | 3 Arquitetura distribuída | Miguel | 1:05 | 11:05 |
| 15 | Sharding: escolher a chave com dados medidos | 3 Arquitetura distribuída | Miguel | 1:05 | 12:10 |
| 16 | CAP e BASE não se contradizem | 3 Arquitetura distribuída | Miguel | 0:50 | 13:00 |
| 17 | Conclusões | 4 Conclusões | Miguel | 0:45 | 13:45 |
| 18 | O trabalho: o que a Fase 1 pede e o que está feito (**apoio**: só se houver dúvidas) | 4 Conclusões | Alexandre | 0:00 | 13:45 |
| 19 | Dúvidas comuns, já respondidas (não se lê: aponta-se; volta-se a ele na discussão) | 4 Conclusões | Miguel | 0:20 | 14:05 |
| 20 | Obrigado. Perguntas? (fica no ecrã na discussão) | 4 Conclusões | Miguel | 0:05 | **14:10** |

## 1A. Versão HTML (12 slides): alinhamento de tempos e divisão sugerida (15 min = 7,5 min + 7,5 min)

| # | Diapositivo | Critério / Peso | Orador sugerido | Duração | Acumulado |
|---:|---|---|---|---:|---:|
| 1 | Capa e enquadramento | Organização | AlexandreAlface | 0:30 | 0:30 |
| 2 | Problema, Dataset e 3 Perguntas (P1–P3) | 5 Vs / Valor (30%) | AlexandreAlface | 1:15 | 1:45 |
| 3 | Os 5 Vs, Condição de Velocidade (D2) e Arquitetura Big Data | 5 Vs + Arq. (30%) | AlexandreAlface | 1:45 | 3:30 |
| 4 | Seleção do Modelo NoSQL (Documento/MongoDB vs Alternativas) | Modelo NoSQL (15%) | **mppc-dev** | 1:45 | 5:15 |
| 5 | Modelação Documental (B2 + C), Esquema e `$jsonSchema` | Modelação/Impl. (40%) | AlexandreAlface | 1:30 | 6:45 |
| 6 | Preparação (`4 GB`), Carga Incremental, Retomas e CRUD | Modelação/Impl. (40%) | AlexandreAlface | 1:30 | 8:15 |
| 7 | Índices, Consultas (`71/71`) e Desempenho Com/Sem Índice | Impl. + Desemp. | AlexandreAlface | 1:30 | 9:45 |
| 8 | Arquitetura Distribuída: BASE (D4) e *Replica Set* `P-S-S` (D14) | CAP / BASE (15%) | **mppc-dev** | 1:30 | 11:15 |
| 9 | *Sharding* e *Shard Key* com Evidência Medida (D15) | CAP / BASE (15%) | **mppc-dev** | 1:30 | 12:45 |
| 10 | *Write/Read Concern*, CAP / PACELC e Síntese em 2 Camadas (D16) | CAP / BASE (15%) | **mppc-dev** | 1:15 | 14:00 |
| 11 | Administração (`mongodump`, `+45%`, Compose) e Portabilidade 8 GB | Admin. / Escalab. | AlexandreAlface | 0:30 | 14:30 |
| 12 | Conclusões, Uso Transparente de IA e Roteiro da Fase 2 | Fecho / Regras IA | **mppc-dev** | 0:30 | **15:00** |

> **Dica de ritmo:** se precisarem de 30 s extra no Slide 11 (`AlexandreAlface`), basta manter o Slide 1 em 20 s e o Slide 12 em 40 s. Nunca ultrapassar os 15:00 para preservar a nota de apresentação (10%).

---

## 2. Notas de orador diapositivo a diapositivo (versão HTML de 12 slides; as do PowerPoint estão no próprio ficheiro)

- **Slide 1 (Capa — 0:30):** Apresentar o tema (comércio agrícola bilateral mundial FAOSTAT Detailed Trade Matrix em MongoDB), os autores, a UC e sublinhar que todo o trabalho assenta em **dados reais** (zero dados sintéticos) e em **evidências medidas reproduzíveis** no repositório GitHub.
- **Slide 2 (Problema e P1–P3 — 1:15):** Explicar que o dataset (`52,4 M` linhas, 1986–2024, release 23/12/2025) foi escolhido pela riqueza de Veracidade. Apresentar P1 (pandemia, Import, painel constante de 130 declarantes), P2 (nichos de Portugal: top 5 em unidade própria + RCA de Balassa em 4 blocos de 6 anos) e P3 (exportações russas pós-2022 via declarações espelhadas dos parceiros + flags). Reforçar D6: *constatamos factos medidos, não atribuímos causas*.
- **Slide 3 (5 Vs + Velocidade D2 + Arquitetura — 1:45):** Percorrer rapidamente os 5 Vs com números medidos (destacando **Volume relativo** em 8 GB, **Veracidade** com 40,2% bilaterais e 2024 incompleto com 117 vs 152 declarantes). Dar especial destaque à **condição da professora (Velocidade)**: distinguimos atraso da fonte (~1 ano, imutável) de atraso de ingestão; desenhámos e implementámos carga incremental idempotente (`F1`), coleção `loads`, *soft delete* e deixámos *Change Streams* preparados para a Fase 2 (exigem *replica set*). Mostrar o diagrama ponta-a-ponta.
- **Slide 4 (Seleção NoSQL — 1:45, `mppc-dev`):** Sublinhar que a escolha saiu dos **padrões de acesso**, não de preferência prévia. Explicar em 1 frase cada modelo preterido: K-V puro (valor opaco, sem índices/agregações), *Wide-Column* (Cassandra proíbe *joins*, obriga a duplicar tabelas e complica *soft delete* — distinto do Parquet/DuckDB OLAP que usamos na preparação), Grafo (P1/P2 têm 0 saltos, P3 tem 1 salto; multigrafo denso de 221 países). Ser **100% honesto sobre PostgreSQL**: assumimos Variedade neutra e pontos fortes do SQL (`FOREIGN KEY`, `ON CONFLICT`), justificando MongoDB pelo modelo orientado a agregados (poupa ~577 MiB em cabeçalhos de tuplo — dedução), distribuição nativa para a Fase 2 e **persistência poliglota** (Parquet/DuckDB + MongoDB).
- **Slide 5 (Modelação B2 + C e Validação — 1:30):** Mostrar porque passámos de `52,4 M` linhas (A) para **`3.319.673` docs B2 (`trade_flows`)** (quantidade + valor + flags não-A no mesmo documento; máx. `4.344 B` longe dos `16 MiB`), mantendo `countries`/`items`/`flags` em referência (`~15 KB` vs `2,4 GiB` repetidos) e `mirror_flows` (C, `18,7 M` docs) como coleção derivada (Fase 2, *soft state*). Destacar `$jsonSchema` + `$expr` `$$NOW`: `0` rejeitados em `3,32 M`, `27/27` erros detetados, `zstd` reduz disco `−44,5%` (`607,3 MiB` total).
- **Slide 6 (Preparação, Carga e CRUD — 1:30):** Regra da máquina mais fraca (8 GB / `DUCKDB_MEMORY_LIMIT=4GB`, V3 sem `ORDER BY` dentro da lista). Carga 1 (`insert_many`, 1986–2023) + Carga 2 (`F1`, 2024: `94,5%` atualizações). Mostrar as provas de robustez: retoma automática após falha cliente e `SIGKILL` (`0` docs confirmados perdidos), conferência direta MongoDB = Parquet (`52.410.630` medidas, 0 falhas) e CRUD + *soft delete* demonstrado com filtragem **por entrada** (`$elemMatch`, corrigindo armadilha medida).
- **Slide 7 (Índices, Consultas e Desempenho — 1:30):** 4 índices (`160,6 MiB`); mostrar porque rejeitámos `{years.year}` (`3,3×` mais lento na P1!) e `{years.load_id}`. 9 consultas C1–C9 com `71/71` conferências. Destacar o gráfico de **desempenho com/sem índice nas duas máquinas**: **C4 azeite** ganha **`147,0×`** em 31 GiB e **`168,8×`** em 8 GB (`23` vs `3.891 ms`), enquanto **C1** é um **contra-exemplo real** onde usar o prefixo pouco seletivo `flow` (`52,5%`) fica `1,75×` / `1,60×` mais lento do que `COLLSCAN` (`0` planos rejeitados!).
- **Slide 8 (BASE + *Replica Set* `P-S-S` — 1:30, `mppc-dev`):** Explicar **D4**: permitimos leituras durante os 2–5 min de carga anual sem transação multi-documento (limite 60 s), controlando com `loads.finished_at` (e explicar a armadilha de `years.load_id` numa `revision`). Concretizar BA / S / E na Fase 1 e Fase 2. Apresentar **`P-S-S` (3 nós com dados, quórum `2/3`, tolera 1 falha)** e porque rejeitámos `P-S-A` (queda do único Secondary bloqueia `w: "majority"`). Escritas no Primary, P1–P3/`mongodump`/Change Streams em `secondaryPreferred`, verificações pós-carga sempre no Primary.
- **Slide 9 (*Sharding* e *Shard Key* — 1:30, `mppc-dev`):** Começar pela honestidade crítica: `607,3 MiB` cabem num só nó hoje; *sharding* prepara crescimento futuro e Fase 2, deixando coleções auxiliares (`< 0,2 MiB`) não-*sharded*. Apresentar os números reais do script `31_perfil_sharding.py`: **`{partner_code, flow, reporter_code}`** (`58.215` chaves, máx. `458` docs = `0,01%`, `27.956` chaves em 2024) vence porque é **prefixo de `chave_unica`** (obrigatório para unicidade global no MongoDB *sharded*, com `0` índice extra), isola P3/R1/F1 e paraleliza P2 em *scatter-gather*. Em `mirror_flows`: `{exporter_code, importer_code}` evita o *write hotspot* monotónico de `{year}` (`card.2024 = 1`).
- **Slide 10 (CAP, PACELC e Síntese — 1:15, `mppc-dev`):** Justificar `{ w: "majority", j: true }` + `readConcern: "majority"` face à periodicidade anual (rejeitando `w: 1` por *rollback* e `"linearizable"` por latência excessiva). Fechar com a mensagem de ouro para a defesa: **não há contradição entre CP e BASE porque atuam em camadas distintas** — CP na replicação (`P-S-S` + `majority`) e BASE na camada aplicacional/derivada (lotes `F1` + `mirror_flows` via Change Streams).
- **Slide 11 (Administração e 8 GB — 0:30):** `mongodump --gzip` (`287,7 MiB`, `17,7 s`) restaura em `~95 s` (`dbHash` igual) vs `613,4 s` de recarga; mistério dos `+45%` de disco resolvido (`145,9 MiB` livres para reuso); `docker-compose.yml` testado; validação completa nas duas máquinas (31 GiB e 8 GB).
- **Slide 12 (Conclusões, IA e Fase 2 — 0:30, `mppc-dev`):** Sintetizar entregas validadas da Fase 1, transparência total de uso de IA (papel de tutor, registo em `DECISOES.md`, `ia/REGISTO_USO_IA.md` e conversas no repositório) e plano concreto da Fase 2 (`P-S-S` *failover*, *sharding*, `w: 1` vs `w: "majority"`, Change Streams + `mirror_flows`, agregações P1–P3, RBAC e ≥ 3 visualizações).

---

## 3. Banco de 12 Perguntas Difíceis da Defesa Oral (5 min)

| # | Pergunta provável da docente / turma | Resposta curta, rigorosa e defensável (2–3 frases) |
|---:|---|---|
| 1 | **Se os dados são um CSV tabular uniforme, porque não usaram PostgreSQL?** | Assumimos honestamente que a Variedade é neutra e que o PostgreSQL tem `FOREIGN KEY` e SQL maduros. Escolhemos MongoDB dentro do âmbito NoSQL da UC pelo modelo orientado a agregados (séries 1–39 anos num só documento, evitando ~577 MiB em cabeçalhos de tuplo — dedução), distribuição nativa para a Fase 2 e **persistência poliglota** (já usamos Parquet/DuckDB na preparação das 52,4 M linhas). |
| 2 | **Como cumpriram a minha condição de mitigar a Velocidade anual do dataset?** | Separámos o atraso da fonte (~1 ano na FAO, imutável) do atraso de ingestão: implementámos carga incremental idempotente por documento (`F1`: 94,5% atualizações em 2024), rastreabilidade via `loads` + `years.load_id` e *soft delete* (`removed_in_load_id`). Na Fase 2 ligamos *Change Streams* (que exigem *replica set*) para regenerar automaticamente só os 3,8% alterados de `mirror_flows`. |
| 3 | **Afinal o vosso sistema é CP ou BASE? Não é uma contradição?** | Não há contradição porque atuam em camadas diferentes. Na **camada de replicação** (`P-S-S` + `w: "majority"` + `readConcern: "majority"`), o MongoDB é **CP** (impede *split-brain* e *rollbacks* sob partição); na **camada aplicacional** (lotes de 5.000 durante a carga anual e regeneração assíncrona de `mirror_flows`), adotamos **BASE** (*soft state* e consistência eventual selada por `loads.finished_at`). |
| 4 | **Qual é a diferença entre o "C" do CAP e a validação `$jsonSchema` / mistura em cargas?** | O **C** do CAP é linearizabilidade/consistência entre **nós distribuídos** face a uma **partição de rede (`P`)** — todos os nós devolverem a última escrita confirmada. Já o `$jsonSchema` garante integridade de domínio/tipos (mais próximo do C de ACID) e a mistura entre lotes durante uma carga acontece até num único nó sem partição → é **BASE**, não CAP. |
| 5 | **Se `years.load_id` identifica o release, não chega para evitar mistura durante uma carga?** | Só chega quando a carga acrescenta um ano novo (ex.: 2024). Numa `revision` de anos antigos, a pipeline `F1` substitui o ano no sítio sem guardar a versão anterior, pelo que filtrar `load_id != carga_em_curso` omitiria anos revistos em vez de recuperar os antigos; por isso o controlo fiável é verificar `loads.finished_at`. |
| 6 | **Para poupar recursos em 8 GB, porque não propuseram `P-S-A` (com *Arbiter*)?** | Porque num `P-S-A` só existem 2 nós com dados: se o único *Secondary* cair, a maioria de nós com dados (2 em 2) deixa de existir e todas as escritas com `w: "majority"` bloqueiam ou expiram, gerando pressão na cache WiredTiger. Com `P-S-S` (3 nós com dados) toleramos a queda de 1 nó mantendo escritas maioritárias e redundância. |
| 7 | **A base tem só 607 MiB — porque propõem *sharding*?** | Reconhecemos abertamente que os `607,3 MiB` atuais cabem num único servidor (e até na cache de `3.543 MiB` em 8 GB). Propomos o *sharding* como arquitetura preparada para crescimento futuro (outros domínios FAOSTAT/UN Comtrade mensal, `mirror_flows` com 18,7 M docs, paralelização da P2 de ~23 s) e como desenho da implementação experimental da Fase 2. |
| 8 | **Porque escolheram `{partner_code, flow, reporter_code}` e não `{flow, item_code}` ou `{_id: "hashed"}`?** | No MongoDB *sharded*, um índice único só garante unicidade global se a *shard key* for seu prefixo e não for *hashed*. `{partner_code, flow, reporter_code}` é prefixo exato da nossa `chave_unica` (unicidade global com zero índice extra), tem 58.215 chaves (máx. 458 docs = 0,01%, zero *jumbo chunks*), espalha 2024 por 27.956 chaves e isola P3/R1/F1; `{flow, item_code}` e `{_id: "hashed"}` quebrariam a unicidade global. |
| 9 | **Porque é que `{years.year}` e o prefixo `flow` na C1 deixaram consultas mais lentas?** | Por baixa seletividade: `{years.year}` é um índice *multikey* enorme (127,4 MiB) que examinou 2,14 M documentos na P1 (ficando 3,3× mais lento que `COLLSCAN`). Na C1 (`Import 2019`), `flow_item` só pode usar o prefixo `flow` (52,5% da coleção): o planeador 8.0 escolheu-o sem comparar com `COLLSCAN` (`0` planos rejeitados), ficando 1,60×–1,75× mais lento. |
| 10 | **Como explicaram os +45% de espaço em disco após a carga incremental de 2024?** | Medimos na T5.2 com `$collStats`/`freeStorageSize`: dos `446,8 MiB` em disco de `trade_flows`, `300,9 MiB` estão em uso e **`145,9 MiB` estão livres para reuso** deixados pela atualização de 941.016 documentos que cresceram; uma cópia restaurada por `mongorestore` ocupa `308,0 MiB` (`1,451×`, igual à carga direta de `308,2 MiB`). |
| 11 | **Porque não incluíram as respostas completas de P1–P3 já na Fase 1?** | Pela decisão **D9**: o enunciado atribui 25% da Fase 2 a *Aggregation/MapReduce* e 25% a visualizações e avaliação experimental. Na Fase 1 validámos a base, o CRUD e 9 consultas de demonstração (`71/71` conferências) usando apenas linguagem de consulta (`find`/`distinct`/`countDocuments`), sem *pipelines* analíticas nossas. |
| 12 | **Como garantiram as regras de IA (Regras 1–6) e o rigor das fontes?** | Usámos a IA em papel de tutor (perguntas passo a passo, fichas em `modelacao/`), registámos todas as decisões e propostas do tutor confirmadas pelo grupo em `DECISOES.md` e `ia/REGISTO_USO_IA.md`, exportámos todas as conversas em `ia/conversas/` e todos os números saem de scripts reproduzíveis em `analises/`→`resultados/`; no relatório final só entram fontes com estado `verificada` em `docs/fontes/REFERENCIAS.md`. |
