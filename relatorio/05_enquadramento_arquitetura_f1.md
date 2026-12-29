# Enquadramento da Arquitetura nas Arquiteturas de Referência de Big Data (F1, #69)

*Rascunho de secção para integração no relatório da Fase 2 (e revisão cruzada de `AlexandreAlface`), em resposta direta ao 1.º comentário do feedback da docente da Fase 1: «Descrever a arquitetura de acordo com as abordadas na aula (Lambda, ...)».*

*Decisão de referência:* **D17** em `DECISOES.md`. *Diagrama vetorial:* `relatorio/latex/figuras/arquitetura_lambda_changefeed.pdf` (gerado por `relatorio/latex/figuras/gerar_fig_arquitetura_lambda.py`). *Fontes novas:* **`A13–A17`** em `docs/fontes/REFERENCIAS.md` *(estado `a ler` — confirmar leitura humana antes de citar no PDF final da Fase 2, Regra 4)* e **`G3`** *(verificada)*.

---

## 1. Enquadramento principal: Arquitetura Lambda simplificada (*Cold Path*) + Padrão Emergente *Change Feed* (Fase 2)

Na Fase 1, o nosso pipeline foi descrito em cinco etapas operacionais (aquisição, armazenamento colunar, preparação, serviço e consumo). À luz das arquiteturas de referência de Big Data abordadas na unidade curricular (Lambda, Kappa, Microsoft Big Data Architecture, arquitetura IoT, padrões emergentes *Change Feed* e *Medallion*, e NIST Big Data Reference Architecture), a nossa solução enquadra-se como uma **Arquitetura Lambda simplificada** — implementando exclusivamente o ***Cold Path*** (*Batch Layer* e *Serving Layer*) e **dispensando de forma justificada a *Speed Layer* clássica na ingestão** `[A13]` — complementada, na Fase 2, pelo **Padrão Emergente *Change Feed*** `[A15]`, concretizado com **MongoDB *Change Streams*** `[G3]` como camada reativa interna.

A figura `arquitetura_lambda_changefeed.pdf` apresenta o mapeamento completo das componentes do projeto a estas camadas:

- **Fonte de dados (*Data Source*):** *FAOSTAT Detailed Trade Matrix* (`7,91 GiB` em CSV, `52.410.630` linhas), distribuída em lotes (*releases*) anuais com `sha256` verificado (1 a 2 publicações por ano, com cerca de 1 ano de atraso na fonte).
- ***Batch Layer* (*Cold Path* — *Master Data* e processamento em lote):**
  - *Master dataset* imutável: ficheiros ZIP originais da FAO e a sua conversão colunar em Parquet (`tm_long.parquet`, `404,0 MiB`, script `01`), que preservam integralmente os dados de origem e permitem auditoria e reprocessamento.
  - Processamento em lote: preparação em DuckDB com limite fixo de `4 GB` de RAM (script `22`, `21,3 s` na máquina de 32 GB e `317,8 s` na de 8 GB), produzindo ficheiros intermédios conferidos com manifesto `sha256`, seguida pelo carregador incremental idempotente `F1` (script `23`), que substitui ou acrescenta apenas os anos novos/revistos (`996.310` documentos em 2024) e verifica todas as contagens contra o Parquet antes de fechar a carga (`loads.finished_at`).
- ***Serving Layer* (*Cold Path* — *Batch Views* em MongoDB 8.0):**
  - Base `faostat_trade` otimizada para consulta: coleção principal `trade_flows` (`3.319.673` documentos, `4` índices, validador `$jsonSchema` e compressão `zstd`, totalizando `607,3 MiB` em disco + índices), quatro coleções de referência normalizadas (`countries`, `items`, `flags`, `loads`) e, na Fase 2, a coleção derivada `mirror_flows` (`18.740.781` documentos, vista materializada dos fluxos espelhados).
- ***Speed Layer* (*Hot Path* — dispensada na ingestão):**
  - Na Arquitetura Lambda completa `[A13]`, a *Speed Layer* compensa a latência do processamento em lote calculando *real-time views* sobre eventos contínuos (por exemplo, via Kafka/Event Hubs e Spark Streaming/Storm).
  - **Justificação da dispensa:** como a FAO publica apenas 1 a 2 releases anuais em lote e não existem eventos em tempo real na entrada, introduzir um *broker* de *streaming* e manter uma segunda base de código duplicada acrescentaria complexidade operacional sem qualquer ganho analítico. A carga incremental `F1` sobre o *Cold Path* responde diretamente ao problema de Velocidade com correção e idempotência.
- **Padrão Emergente *Change Feed* (Fase 2 — camada reativa interna):**
  - Em vez de um *Hot Path* à entrada, a Fase 2 adota o padrão emergente baseado no *Change Feed* de uma base NoSQL documental `[A15]`, implementado no MongoDB através de **Change Streams** sobre o `oplog` do *replica set* `P-S-S` `[G3]`.
  - Sempre que `trade_flows` recebe alterações (seja pela carga anual `F1` ou por operações CRUD), um consumidor reativo com *resume tokens* regenera de forma incremental apenas a fração afetada de `mirror_flows` (`718.345` documentos em 2024, `3,8%` do total) e permite acionar alertas de qualidade sobre valores unitários suspeitos (sem alterar os dados originais, preservando a Veracidade).
- ***Analytics Client* (Consumo — Análise Descritiva) e Operação:**
  - As operações CRUD (script `27`), as nove consultas de demonstração `C1–C9` (script `28`) e, na Fase 2, as *pipelines* de agregação para `P1–P3`, as visualizações ($\ge 3$) e o controlo de acesso RBAC constituem o consumidor analítico. De acordo com a taxonomia de analítica abordada na UC (*Descriptive / Predictive / Prescriptive*), o caso de estudo enquadra-se em **Análise Descritiva** (*«o que aconteceu?»*), coerente com a decisão de reportar factos medidos sem lhes atribuir causas.
  - A operação e administração (cópias de segurança com `mongodump --gzip` em `17,7 s` / `287,7 MiB`, restauro verificado por `dbHash` em `~95 s`, orquestração em Python e ambiente reproduzível em Docker Compose) suportam o ciclo de vida completo.

---

## 2. Comparação com as arquiteturas de referência abordadas nas aulas

A tabela seguinte sintetiza o posicionamento do projeto face às arquiteturas lecionadas na UC:

| Arquitetura (aulas UC) | Princípio central | Relação com o nosso projeto | Decisão / Papel |
|---|---|---|---|
| **Lambda** *(Batch + Speed + Serving)* `[A13]` | Dois caminhos paralelos: *Cold Path* (lote exato) + *Hot Path* (tempo real), fundidos na *Serving Layer*. | O nosso sistema implementa o ***Cold Path*** (*Batch Layer*: zips/Parquet/DuckDB; *Serving Layer*: MongoDB) e dispensa a *Speed Layer* de ingestão (1–2 releases/ano). | **Adotada (simplificada — *Cold Path*)** |
| **Padrão Emergente *Change Feed*** `[A15]`, `[G3]` | Base documental NoSQL gera um fluxo ordenado de alterações que dispara reativamente vistas derivadas e notificações. | Na Fase 2, os **MongoDB *Change Streams*** sobre `trade_flows` (`P-S-S`) regeneram `mirror_flows` (`3,8%` em 2024) e suportam alertas de qualidade sem *broker* externo. | **Adotada na Fase 2 (camada reativa)** |
| **Kappa** *(Streaming-only)* `[A13]`, `[A14]` | Elimina a *Batch Layer*; tudo entra e é reprocessado através de um log unificado de *streaming* (ex.: Kafka + motor de *streams*). | A FAO não produz eventos contínuos; forçar `52,4 M` linhas anuais por um *stream* de mensagens complica o sistema sem benefício face ao reprocessamento em Parquet/DuckDB. | **Rejeitada** |
| **Microsoft Big Data Architecture** `[A13]` | Arquitetura de referência por camadas (*Data Sources → Storage → Batch/Stream Processing → Analytical Store → Reporting + Orchestration*). | O nosso fluxo coincide estruturalmente com o ramo *batch* superior (com Python/Docker na *Orchestration*), dispensando o ramo de *real-time message ingestion*. | **Alinhamento estrutural (ramo *batch*)** |
| **Medallion** *(Bronze → Silver → Gold)* `[A16]` | Organização progressiva por níveis de qualidade de dados num *lakehouse*. | *Dedução:* fornece uma leitura complementar útil das nossas camadas de dados — **Bronze** (zips + Parquet), **Silver** (`trade_flows` limpa/validada por `$jsonSchema`), **Gold** (`mirror_flows` + agregações `P1–P3`). | **Visão complementar de qualidade** |
| **IoT Architecture** *(aulas UC)* | Dispositivos/sensores → *Field/Cloud Gateway* → *Stream Processing* → *Hot/Cold paths*. | O dataset da FAOSTAT resulta de estatísticas oficiais anuais submetidas por países, sem telemetria de sensores nem controlo de dispositivos. | **Rejeitada (não aplicável)** |
| **NIST Big Data Reference Architecture** `[A17]` | Modelo conceptual independente de tecnologia (5 papéis + *Security/Privacy* e *Management Fabrics*). | Enquadra papéis transversais: FAO (*Data Provider*), DuckDB/MongoDB (*Framework/Application Provider* em modo *Batch* + *Indexed Storage*), scripts/Docker (*Orchestrator*), RBAC na Fase 2 (*Security Fabric*). | **Enquadramento conceptual de papéis** |

---

## 3. Nota de rigor e verificação (Regras 4 e 5)

- **Números medidos:** todos os valores citados (`7,91 GiB`, `52.410.630` linhas, `404,0 MiB`, `21,3 s` / `317,8 s`, `996.310` docs, `3.319.673` docs, `607,3 MiB`, `18.740.781` docs, `718.345` docs / `3,8%`, `17,7 s` / `287,7 MiB` / `~95 s`) provêm diretamente dos scripts gravados em `resultados/` (Fase 1).
- **Fontes novas por verificar (`a ler`):** `A13` (Microsoft Azure Architecture Center), `A14` (Kreps, 2014 — O'Reilly Radar), `A15` (Mashford, 2018 + Microsoft Cosmos DB Change Feed Patterns), `A16` (Databricks Medallion) e `A17` (NIST SP 1500-6) foram verificadas em HTTP 200 em `2026-12-29` e registadas em `docs/fontes/REFERENCIAS.md` com estado **`a ler`**; só devem entrar no `.bib` e no PDF final da Fase 2 após confirmação de leitura pelo grupo.
