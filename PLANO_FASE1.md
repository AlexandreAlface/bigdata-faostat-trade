# Plano da Fase 1 — mapa das tarefas

Tarefas organizadas pelos critérios de avaliação da Fase 1 (enunciado, secção 5). **Âmbito (D9):** só o que o
enunciado pede para a Fase 1; o que é da Fase 2 está no fim deste ficheiro e nas Issues com a etiqueta `fase-2`. Cada tarefa tem um ID para se
abrir **um chat por tarefa** (ver `CLAUDE.md`) e uma **Issue no GitHub** (#n) para saber quem a está a fazer
(ver `COLABORACAO.md`).

**O estado de cada tarefa (por fazer / em curso / feita, e quem a tem) vive só na Issue** — este ficheiro é o
mapa: o que há a fazer, por critério de avaliação, e por que ordem. Os ✔ são o histórico do que ficou feito
antes de existirem Issues.

Fotografia de 2026-12-06 (tutor): desenho e carga completos (T3.1–T3.9 fechadas; base `faostat_trade` carregada e
conferida); falta o resto da implementação (T3.11–T3.13, T5.2, T5.3), a arquitetura distribuída (T4.1–T4.4), os textos
dos 5 Vs e do modelo NoSQL (T1.x, T2.1) e o relatório/apresentação.

Fotografia de 2026-12-01 (estimativa do tutor): raciocínio e decisões avançados; **implementação por começar**;
comparação de modelos NoSQL e arquitetura distribuída por começar.

**Entrega e apresentação da Fase 1: 10/12/2026** (indicado por AlexandreAlface, 2026-12-06).

---

## 0. Organização e registo (transversal)

- ✔ Estrutura de pastas, README, Git/GitHub privado com o colega — 2026-11-30
- ✔ `DECISOES.md`, `docs/fontes/REFERENCIAS.md`, `ia/REGISTO_USO_IA.md` — 2026-12-01
- ✔ Dicionário de dados (`resultados/10_dicionario_dados.md`) — 2026-12-01
- **T0.1** (#1) Comunicar à professora as perguntas alteradas (D1: P1 pandemia, P2 nichos de Portugal, P3 Rússia)
- **T0.2** (#2) Confirmar D0 (manter o dataset) no `DECISOES.md`
- ~~**T0.3** (#3)~~ fechada em 2026-12-05: é uma regra de cada sessão, já na checklist do `COLABORACAO.md`

## 1. Caracterização segundo os 5 Vs + arquitetura Big Data — 30%

Evidências já medidas: scripts 00–12 (ver `CONTEXTO.md`, secção "Factos medidos").

- **T1.1 Volume** (#4) — texto com números (52,4 M linhas, 8,5 GB CSV / 404 MB Parquet, crescimento por ano)
- **T1.2 Variedade** (#5) — texto (esquema uniforme; mas várias unidades, códigos FAO/M49/CPC, dados espelhados)
- **T1.3 Velocidade** (#6) — texto + **proposta de mitigação (condição da professora)** → depende de **D2**
- **T1.4 Veracidade** (#7) — texto (flags, 40,2% dos fluxos com os dois lados, quantidades não inteiras vs TM_e.pdf,
      Rússia 2022–2024, zeros vs ausência)
- **T1.5 Valor** (#8) — texto (P1, P2, P3 e o que respondem)
- **T1.6** (#9) Justificar a adoção de uma arquitetura Big Data (a partir dos 5 Vs)
- **T1.8** (#35) Diagrama da arquitetura Big Data (FAOSTAT → Parquet → preparação → MongoDB → consultas), com o
      sítio da ingestão incremental (D2)

## 2. Seleção e justificação do modelo NoSQL — 15%

- **T2.1** (#11) Comparar documento, chave-valor, coluna, grafo (e relacional como referência) **a partir dos
      padrões de acesso de P1–P3**; justificar documento/MongoDB; usar o ponto fraco da Variedade; fontes em
      `REFERENCIAS.md` (inclui a antiga T2.2, #12, fechada em 2026-12-05)

## 3. Modelação e implementação MongoDB, CRUD e consultas — 40%

Desenho decidido: **D5** (B2 principal + C derivada), **D7** (quantidade t/cabeças), **D8** (nomes em referência).

- **T3.1** (#13) Fichas "fixo / varia" de P1, P2, P3 e Parte 6 em `modelacao/padroes_de_acesso.md`
      → justifica a D5 e define os **índices**
- **T3.3 D2** (#15) — proposta de Velocidade (**desenho**: ingestão incremental; ano de referência vs atraso).
      A implementação com Change Streams é da Fase 2 (exigem replica set ou sharded cluster — fonte G3)
- **T3.5** (#17) Esquema final: nomes dos campos, tipos, `_id`, onde fica a `flag`, campo de release (D3 — inclui a
      antiga T3.4, #16, fechada em 2026-12-05), coleções `paises` e `produtos`, validação `$jsonSchema`
- **T3.6** (#18) Instalar MongoDB (Docker) e verificar `pymongo` na `.venv`
- **T3.7** (#19) Script de preparação (tirar apóstrofos, converter `1000 An`, agrupar em B2) — descrever no relatório
- **T3.8** (#20) Protótipo com um subconjunto (ex.: Portugal ou um ano) antes da carga completa
- **T3.9** (#21) Carga completa com medição de tempos e tamanhos + validação das contagens (MongoDB vs Parquet)
- **T3.11** (#23) Criar os índices (de T3.1) e medir o tamanho
- **T3.12** (#24) Código CRUD (Create, Read, Update, Delete) com casos que façam sentido no domínio
- **T3.13** (#25) Consultas de demonstração (Read) com os filtros de P1, P2 e P3, que usem os índices da T3.11

## 4. Arquitetura distribuída, CAP e BASE — 15%

- ✔ Exemplo real de *soft state*: C derivada de B2 (D5) — 2026-12-01
- **T4.1 D4** (#26) — fechar: leituras durante cargas incrementais; mistura de releases
- **T4.2** (#27) Proposta de replica set (nº de nós, tolerância a falhas)
- **T4.3** (#28) Proposta de sharding: candidatas a chave (usar `resultados/02_por_declarante.csv` e os filtros de T3.1)
- **T4.4** (#29) Read concern / write concern justificados com CAP

## 5. Administração, desempenho e escalabilidade

- **T5.1** (#30) Secção do relatório: administração, desempenho e escalabilidade (medições de T3.9, T3.11, T5.2,
      T5.3; escalabilidade → T4.3)
- **T5.2** (#36) Administração: backups (`mongodump`), monitorização, ambiente reprodutível (`docker-compose` em `mongodb/`)
- **T5.3** (#37) Desempenho: a mesma consulta com e sem índice (`explain("executionStats")`)

## 6. Relatório e apresentação (10% + 15% originalidade em cada fase)

- **T6.1** (#31) Estrutura do relatório (capa, índices, introdução, desenvolvimento, conclusões, bibliografia; máx. 20 págs.)
- **T6.2** (#32) Declaração de Uso de IA (a partir de `ia/REGISTO_USO_IA.md`)
- **T6.3** (#33) Bibliografia (só fontes "verificada" em `REFERENCIAS.md`)
- **T6.4** (#34) Apresentação (15 min + 5 min de discussão)

---

## Ordem de trabalho

Vive só na **Issue #39** (fixada no topo das Issues): 5 etapas — arranque, desenho, implementação, texto, fecho.
Todas as Issues da Fase 1 têm a etiqueta `fase-1`.

---

## Passa para a Fase 2 (D9, 2026-12-05) — Issues abertas com a etiqueta `fase-2`

- **T1.7** (#10) Comparação quantitativa das declarações espelhadas (rácio import/export em valor)
- **T3.2** (#14) Definições pendentes da P1 e da P3 (só são precisas para responder às perguntas)
- **T3.10** (#22) Gerar a coleção C a partir de B2 (`$merge`) — na Fase 1 a C é só descrita (D5)
- **F2** (#38) Respostas completas a P1, P2 (top 5 + RCA, sensibilidade) e P3 — antes estavam na T3.13
