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

## Verificação humana (a preencher pelo grupo)

- [x] Fontes M1–M5 de `REFERENCIAS.md` lidas e confirmadas (fórmula do RCA, interpretação RCA > 1) — 2026-12-01
- [x] Números citados no relatório conferidos contra `resultados/` e os scripts que os geraram
- [x] Interpretações da IA revistas (marcadas como "dedução" nas respostas)
