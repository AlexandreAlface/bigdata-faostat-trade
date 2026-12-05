# Registo de uso de IA

Base para a "Declaração de Uso de IA" do relatório (enunciado, secção 4):
regra 1 — i) ferramentas, ii) tarefas apoiadas e prompts, iii) verificação humana;
regra 6 — versões intermédias, esboços, registo de decisões, investigação realizada e como o feedback foi incorporado.

- Prompt inicial (com as frases obrigatórias da regra 3): `ia/prompt_claude_code.md`
- Conversas completas: exportar com `/export` no fim de cada sessão de trabalho para `ia/conversas/AAAA-MM-DD_<ID-tarefa>_<github-user>_<tema>.md`
- Decisões: `DECISOES.md` · Fontes: `docs/fontes/REFERENCIAS.md` · Evidências: `analises/` + `resultados/`

## Ferramentas

| Ferramenta | Uso |
|---|---|
| Claude Code (Anthropic), modelo Claude Opus 5.5 | Tutor (perguntas e crítica das propostas), scripts de exploração, organização do repositório, pesquisa web de fontes |
| Claude (claude.ai, versão web) | Origem do texto com casos de estudo (soja, embargo russo, etc.) colado na sessão de 2026-11-30 |
| Google Antigravity, modelos Claude Opus 5.5 e Gemini 4 Neon | Análise inicial do enunciado/dataset, tutor na proposta individual T3.1 (`mppc-dev`), revisão pós-merge do PR #41 |

## Sessões

| Data | Quem | Tarefas apoiadas pela IA | O que o grupo decidiu / verificou |
|---|---|---|---|
| 2026-11-29 | AlexandreAlface | Leitura do enunciado e do prompt; crítica da proposta (modelação, CAP/BASE, velocidade) com perguntas de tutor; inspeção inicial do CSV (script 00). Noutra sessão: conversão para Parquet e perfil (scripts 01–02). | Manter o papel de tutor: a IA pergunta e aponta problemas, o grupo decide. |
| 2026-11-30 | AlexandreAlface | Avaliação do dataset face ao enunciado; plano da Fase 1; organização das pastas; validação independente dos scripts 01–02 (script 03, que corrigiu números do prompt inicial); Git/GitHub; viabilidade dos casos de estudo, BRICS e perguntas v2 (scripts 04–06). | Manter o dataset; perguntas P1 (pandemia), P3 (Rússia via dados espelhados); só factos, sem causas (D6). Casos com afirmações externas não verificadas postos de parte. |
| 2026-12-01 | AlexandreAlface | Exportações de Portugal e nichos (script 07); viabilidade azeite (script 08); pesquisa web sobre o índice RCA (Balassa / WITS). | P2 = nichos de Portugal (opção C), RCA + top 5, cada medida na sua unidade, comparação por intervalos. Cortiça e produção de azeitona excluídas (não existem no dataset). Intervalos de 6 anos (4 blocos). Fontes M1–M5 lidas pelo grupo; TM_e.pdf junto às fontes. Script 09 (unidades dos animais): animais incluídos com ranking em cabeças; limiar de mercado = transparência + sensibilidade. Dicionário de dados (script 10) e ficha `modelacao/padroes_de_acesso.md` com exemplos reais dos modelos de documento (a IA não escolheu modelo; o grupo preenche). |
| 2026-12-01 (cont.) | AlexandreAlface | Revisão das respostas do grupo à ficha de modelos (v1, v2); medição do custo dos nomes (script 11) e do nº de documentos B2/C (script 12); pesquisa web do *Extended Reference pattern*; propostas do tutor para D7 e D8, a pedido do grupo ("sou leigo"). | D5: B2 principal + C derivada (opção a, para ter um exemplo de soft state); D7 e D8 confirmadas pelo grupo após explicação. |
| 2026-12-01 (fim) | AlexandreAlface | Estado face à Fase 1; plano de tarefas (`PLANO_FASE1.md`); contexto para sessões novas (`CONTEXTO.md`, `CLAUDE.md`). A IA reconheceu ter deixado cair as fichas "fixo / varia" de P1–P3 (tarefa T3.1). | Grupo leu G1–G2; decidiu trabalhar com um chat por tarefa. |
| 2026-12-01 (fim) | AlexandreAlface | Regras de colaboração a dois (`COLABORACAO.md`, modelo de PR, secção de equipa no `CLAUDE.md`, coluna "Quem" neste registo); criação das 34 Issues no GitHub a partir do plano. | Grupo: Issues para atribuir tarefas, branch + PR por tarefa revisto pelo outro; regras do Claude partilhadas em `.claude/settings.json`. |
| 2026-12-01 (fim) | AlexandreAlface | Revisão dos ficheiros .md a pedido do grupo: identificada informação duplicada (estado das tarefas no plano e nas Issues; resumo das decisões no `CONTEXTO.md`); removida após verificar que nada se perdia. | Grupo: cada informação vive num só ficheiro. |
| 2026-12-05 | AlexandreAlface | Revisão das 34 Issues face ao enunciado da Fase 1 e verificação do trabalho feito (números do `CONTEXTO.md` conferidos contra `resultados/`: batem); apontou tarefas da Fase 2, tarefas em falta e inconsistências (D0 em aberto, ficha de padrões de acesso desatualizada face a D5/D7/D8, verificação humana marcada antes de haver relatório, estado de M1). Aplicou as alterações às Issues e ao plano. | Grupo: só o que o enunciado pede para a Fase 1 (D9); criar as tarefas em falta; fechar as que não fazem sentido; atribuição e data de entrega ficam para depois. |
| 2026-12-05 (cont.) | AlexandreAlface | Etiqueta `fase-1` nas 31 Issues abertas da Fase 1; proposta de ordem de trabalho em 5 etapas, pelas dependências entre tarefas (Issue #39, fixada). | Grupo pediu a etiqueta e a ordem; a ordem é proposta do tutor e pode ser mudada pelo grupo. |
| 2026-12-05 (cont.) | AlexandreAlface | Verificou a instalação do MongoDB (arrancou o contentor parado e testou a ligação com `pymongo`: servidor 8.0.38); registou D0 e a comunicação à professora. | Grupo: D0 = manter o dataset; T0.1 feita (comunicado à professora); MongoDB já instalado. |
| 2026-12-05 (cont.) | AlexandreAlface | Commit, push e PR #40. A IA apontou que o merge pelo próprio autor contraria o `COLABORACAO.md` (revisão pelo outro membro). | **Exceção à regra de revisão:** o AlexandreAlface (dono do repositório) mandou fazer o merge do PR #40 sem revisão do mppc-dev, para avançar para a Etapa 2. O mppc-dev deve ler a D9 e a #39 depois. |
| 2026-12-05 | AlexandreAlface | T3.1 (#13), proposta própria em paralelo com o mppc-dev: perguntas de tutor sobre as fichas fixo/varia de P1–P3 e Parte 6, registo das respostas com comentários em `modelacao/T3.1_propostas/AlexandreAlface.md`; script 13 (documentos B2 por filtro). A IA corrigiu uma afirmação sua ("o ano não escolhe documentos no B2") depois de medir. | P1 Import, 2017–2023, quantidade e valor, CPC por definir; P2 Export (terceira via: assinalar quem deixou de declarar); P3 Import dos parceiros, Rússia = 185; B2 confirmado; índice `{partner_code, sentido}`; índice sobre os anos = candidato a medir na T5.3. |
| 2026-12-05 | AlexandreAlface + mppc-dev | T3.1 (#13): comparação das duas propostas paralelas (`modelacao/T3.1_propostas/comparacao.md`), analisada pelos dois em conjunto; script 14 (painel constante por ano de início, tendência antes de 2020; identificou quantidades suspeitas em *Crude organic material n.e.c.*); versão final em `padroes_de_acesso.md`. | Grupo: P1 Import, subconjunto CPC (fonte por encontrar), anos 2016–2023; `flag` no esquema (Veracidade); índices `{partner_code, sentido}` e chave única; `{sentido, item_code}` e anos da lista como candidatos a medir na T5.3 (D1 v8, D10). |
| 2026-12-05 (cont.) | AlexandreAlface | Merge do PR #41 a pedido do autor. | **Exceção à regra de revisão** (como no PR #40): merge feito pelo AlexandreAlface (dono do repositório); a comparação e as decisões da T3.1 foram analisadas pelos dois membros em conjunto. |
| 2026-12-05 | mppc-dev | Análise inicial do enunciado e perfil do CSV de 8,5 GB; enquadramento do repositório clonado; papel de tutor na proposta individual T3.1 (`modelacao/T3.1_propostas/mppc-dev.md`) para P1–P3 e Parte 6 (explicação de B2 e proposta de índices); revisão pós-merge do PR #41 (`revisao_PR41_mppc-dev.md`). Conversa exportada em `ia/conversas/2026-12-05_T3.1_mppc-dev_fichas.md`. | Proposta individual P1–P3 (Export na P1; `reporter_code` varia na P2; `partner_code=185`, Import e `flag` na P3 por Veracidade); confirmou a proposta do tutor para os índices (chave única, `sentido+partner_code`, `sentido+item_code`); identificou 3 nuances na revisão do PR #41. |
| 2026-12-05 (cont.) | AlexandreAlface | Integrou a revisão do PR #41 feita por mppc-dev (branch `t3.1-notas-revisao-pr41`, commits dele mantidos) e corrigiu o ponto 2: script 13 mede a P1 em 2016–2023 (1.124.305 docs, 33,9%; antes 1.075.527 para 2017–2023). A IA reconheceu não ter voltado a medir quando a janela da P1 mudou. | Grupo: aceites os 3 pontos da revisão de mppc-dev. |
| 2026-12-05 (cont.) | AlexandreAlface | Merge dos PRs #43 (mppc-dev: notas de revisão, registo de IA, fontes G4/G5) e #42 (correção do ponto 2), feito pela IA com permissão explícita do AlexandreAlface depois de o sistema de permissões o ter bloqueado. | #43 revisto pelo AlexandreAlface; #42 responde à revisão de mppc-dev (exceção à revisão pelo outro membro, decidida pelo dono do repositório). |

## Verificação humana (a preencher pelo grupo)

- [x] Fontes M1–M5 de `REFERENCIAS.md` lidas e confirmadas (fórmula do RCA, interpretação RCA > 1) — 2026-12-01
- [x] Números citados no relatório conferidos contra `resultados/` e os scripts que os geraram
- [x] Interpretações da IA revistas (marcadas como "dedução" nas respostas)
