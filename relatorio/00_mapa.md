# Mapa do relatório da Fase 1 (T6.1, #31)

**Não é texto do relatório.** Para cada secção diz o que entra, de onde vem (decisões, notas, `resultados/`), quanto
espaço tem e quem a escreve. Orçamento e estrutura: proposta do tutor (IA); **confirmado por AlexandreAlface (2026-12-07)**: o que não conta para as 20
páginas, escrever em LaTeX, pasta `relatorio/latex/`.

## Formato: modelo LaTeX do IPBeja (`relatorio/latex/`)

Lido do modelo (`_LEIA-ME.txt`, `01-main-document.tex`, `ipbeja-format.cls`, versão 2.01 de 10/06/2025):
- Compila **só com LuaLaTeX** (+ `biber`); classe `memoir`, 12 pt, A4, margens 4/3/3,5/2,5 cm (texto ~15 × 22,7 cm);
  bibliografia `biblatex` estilo **APA** a partir de `03-bibliography.bib`; código com `listings`.
- Estrutura do modelo: capa → folha de rosto → **resumo** (100–200 palavras + 5–10 palavras-chave) → **abstract** →
  índice geral → índices de figuras, tabelas e listagens (o modelo diz "remover se houver menos de 5"; **o enunciado pede
  os de figuras e de tabelas** — mantêm-se) → capítulos → bibliografia → apêndices → anexos.
- Cada `\chapter` começa numa página nova com um título de 25 pt: cada capítulo gasta espaço no início (dedução: ~1/3
  de página; medir quando compilar).
- **Atualização (secção 1, 2026-12-07): compila aqui** com os pacotes instalados e uma linha da classe corrigida para o
  TeX Live 2026 (`\pt-en`; ver `CONTEXTO.md`, Ambiente). O modelo vazio tem 18 páginas; cada capítulo começa numa página
  nova e o título ocupa ~metade dela (medido no cap. 2: ~220 palavras na 1.ª página, ~420–480 nas outras).
- *Antes:* **Compilar aqui (2026-12-07): falha** — faltam `ebgaramond`, `chngcntr`, `datetime2`/`datetime2-calc`, `biblatex-apa`
  (`kpsewhich`). No Fedora: `sudo dnf install texlive-ebgaramond texlive-chngcntr texlive-datetime2
  texlive-datetime2-portuges texlive-tracklang texlive-biblatex-apa`. O LEIA-ME avisa que o Overleaf gratuito pode não
  compilar. Depois de instalado: compilar o modelo tal como está, medir as páginas da parte inicial e as palavras por
  página, e acertar o orçamento abaixo.
- A preencher em `02-info-to-fill-PT.tex`: escola (ESTIG? — confirmar), curso (Mestrado em Eng. Informática e IoT), título, **os dois
  nomes** (o modelo tem um só campo `\NOMEALUNO`), declaração (adaptar: "Relatório da Fase 1 do projeto da UC de Big
  Data"), docente (Isabel Sofia Sousa Brito) em vez de orientação, local/mês/ano. Manter a nota final com a autoria do
  modelo (o LEIA-ME pede que se mantenham as referências à autoria).
- **Escreve-se direto em LaTeX** (AlexandreAlface: "em LaTeX, como é óbvio"): um ficheiro por capítulo em
  `relatorio/latex/capitulos/` (esqueletos criados, com o orçamento e o autor no cabeçalho); código completo no apêndice A
  (`apendices/apendiceA-codigo.tex`); sem anexos. O rascunho em Markdown do cap. 3 (PR #53) converte-se uma vez. Os
  capítulos de exemplo do modelo ficam em `exemplos/` (referência de formatação, não incluídos).

## Orçamento (20 páginas)

**Contam para as 20 páginas só os capítulos, da Introdução às Conclusões** (AlexandreAlface, 2026-12-07: capa, rosto,
resumo/abstract, índices, bibliografia e apêndices **não contam**). Vale a coluna B; a coluna A fica como histórico.

| Capítulo (ficheiro em `capitulos/`) | Peso | A: tudo conta (descartado) | **B: só Introdução → Conclusões (vale)** | Quem | Estado (2026-12-07) |
|---|---|---|---|---|---|
| Capa, rosto, resumo, abstract, índices | — | ~6 (estimativa; medir) | — | AlexandreAlface (fecho) | modelo por preencher |
| 1. Introdução (`capitulo1-introducao.tex`) | — | 0,75 | 1 | AlexandreAlface (fecho) | **escrito** (2026-12-07): 1 pág. medida (pág. 10), com o parágrafo de convenções |
| 2. Caracterização: 5 Vs + arquitetura Big Data | 30% | **3** | 4,5 | AlexandreAlface | **escrito** (#4–#9, #35): 4,5 págs. medidas (págs. 10–13 + meia 14); tabela de factos no **Apêndice B** |
| 3. Modelo NoSQL | 15% | **1,5** | 2,5 | mppc-dev | rascunho no PR #53 — **3.590 palavras (~7 págs.): cortar** · *medido 2026-12-07 no LaTeX: págs. 16–20 (~4,6 págs.)* |
| 4. Modelação e implementação MongoDB | 40% | **4** | 6,5 | AlexandreAlface | **escrito** (2026-12-07, #31): **6,5 págs. medidas** (págs. 21–26 + meia 27); tabela C1–C9 e validador no **Apêndice A** |
| 5. Arquitetura distribuída, CAP/BASE | 15% | **1,5** | 2,5 | mppc-dev | por fazer (#26–#29) · *medido 2026-12-07 no LaTeX: págs. 28–32 (~4,9 págs.)* |
| 6. Administração, desempenho, escalabilidade | — | 1 | 1,5 | AlexandreAlface (T5.1, #30) | **escrito** (2026-12-07): **1,6 págs. medidas** (págs. 33–34) |
| 7. Conclusões | — | 0,5 | 1 | AlexandreAlface (fecho) | **escrito** (2026-12-07): 1 pág. medida (pág. 35) |
| Uso de IA (regra 6) | — | 0,25 | 0,5 | AlexandreAlface (T6.2) | **escrito** (#32): `capitulos/declaracao-uso-ia.tex`, capítulo sem número antes da bibliografia; **medido 1,35 págs.** (orçamento 0,5: cortar ou decidir que não conta) |
| Bibliografia | — | 1,5 | — | AlexandreAlface (T6.3) | por fazer |
| **Total** | | **20** | **20** | | **medido 2026-12-07: 26 págs. físicas (10–35) + declaração 1,35 → acima das 20** |

**Excesso medido (2026-12-07, depois dos caps. 1, 4, 6 e 7):** da Introdução às Conclusões vão 26 páginas físicas
(págs. 10–35) e a declaração de uso de IA mais 1,35. Os caps. 1, 2, 4, 6 e 7 estão no orçamento (1 + 4,5 + 6,5 + 1,6 + 1);
o excesso vem dos caps. 3 e 5 (~4,6 e ~4,9 págs. para 2,5 cada: −4,5), das meias páginas no fim de cada capítulo (cada
capítulo começa numa página nova, como no modelo do IPBeja) e da declaração (1,35 para 0,5). Por decidir pelo grupo:
cortar os caps. 3 e 5; e se a declaração conta para as 20.

**Medido de novo (2026-12-07, noite, depois do PR #66, da auditoria de fontes e da Lista de Abreviaturas e Siglas):**
da Introdução às Conclusões vão **21 páginas físicas** (págs. 12–32; a lista de siglas, que não conta, ocupa as págs.
10–11): cap. 1 = 1 (12), cap. 2 = 5 (13–17), cap. 3 = 2 (18–19), cap. 4 = 7 (20–26), cap. 5 = 3 (27–29), cap. 6 = 2
(30–31), cap. 7 = 1 (32). Falta **1 página**: a última do cap. 4 (pág. 26) tem 17 linhas de texto e a última do cap. 5
(pág. 29) tem 15 (contagem do `pdftotext`; uma página cheia tem ~37). *Dedução:* cortar ~17 linhas ao cap. 4, ou ~15 ao
cap. 5, põe o corpo nas 20 páginas. Itálicos (AlexandreAlface, 2026-12-07): os termos em inglês (`\ing{}`) ficam em texto
direito (`\renewcommand{\ing}` no `01-main-document.tex`) e as siglas vão na lista (`parte-inicial/abreviaturas.tex`).

**Cortado (2026-12-07, noite; AlexandreAlface escolheu o cap. 4):** o corpo tem agora **20 páginas físicas** (págs.
12–31): cap. 4 = 6 (20–25), cap. 5 = 3 (26–28), cap. 6 = 2 (29–30), cap. 7 = 1 (31). Cortes no cap. 4, sem tirar números:
o parágrafo de abertura (a convenção "script NN" já está no cap. 1), frases repetidas (impressão digital do protótipo,
entradas marcadas do D2, conferência com o Parquet da C2, 2.ª corrida da carga de 2024), as interrupções e a dedução
final mais curtas, e as listagens 1 e 3 sem linhas partidas. A última página do cap. 4 (pág. 25) tem 34 linhas: sobram
~3 linhas antes de passar outra vez para 21.

**Linguagem simples (2026-12-08, AlexandreAlface):** os sete capítulos foram reescritos em português corrente, com os
mesmos números (conferidos com um script que compara os números antes e depois). Corpo: **20 páginas** (págs. 12–31):
cap. 1 = 12, cap. 2 = 13–17, cap. 3 = 18–19, cap. 4 = 20–25, cap. 5 = 26–28, cap. 6 = 29–30, cap. 7 = 31. Para caber, a
listagem das consultas C2/C4/C8 foi para o Apêndice A e a dedução sobre a C1/C9 ficou só no cap. 6. Folga medida na
última página: cap. 4 ~9 linhas, cap. 6 ~8, cap. 5 ~3; os caps. 1, 2, 3 e 7 estão cheios (uma linha a mais passa para 21).

**Revisão do PDF (2026-12-08, AlexandreAlface):** RAM dita em cada menção a uma máquina; Apêndice D novo (as duas máquinas);
Tabela 1 fixa depois do parágrafo "Porque não os outros modelos". Corpo continua em **20 páginas** (12–31; mesmas páginas por
capítulo), mas a última página do cap. 4 (pág. 25) ficou **cheia**: dois cortes de palavras para a última linha não passar
para a pág. 26.

Apêndice D (não conta; AlexandreAlface 2026-12-08): as duas máquinas usadas nas medições, com processador, threads, RAM,
cache do WiredTiger, SO e versões (`apendices/apendiceD-maquinas.tex`; script 34).
Apêndice C (não conta; T6.2, AlexandreAlface 2026-12-07): tabelas das decisões D0–D16 e das tarefas Tx.y com a Issue, quem
e o estado (`apendices/apendiceC-decisoes-tarefas.tex`); o cap. 1 tem um parágrafo de convenções (Dn, Tx.y, #n, script NN)
que remete para ele. Estado das tarefas a 2026-12-07: atualizar antes da entrega.
Apêndice B (não conta; decisão de AlexandreAlface, 2026-12-07, para o cap. 2 caber nas 4,5 págs.): tabela dos factos
medidos do cap. 2, cada número com o seu ficheiro de `resultados/` (`apendices/apendiceB-factos-5vs.tex`).
Apêndice A (não conta): código completo de CRUD e consultas, tabela C1–C9, documento B2 completo, validador. No texto só
os excertos que se discutem. Palavras por página: ~450–500 com este formato (estimativa — medir depois de compilar).

## O que entra em cada secção e de onde vem

### Cap. 1 — Introdução
- Problema e dataset: FAOSTAT Detailed Trade Matrix, release de 23/12/2025 (D0, D3); a professora aprovou o dataset com a
  condição de propor medidas para a **Velocidade** (`CONTEXTO.md`, Projeto).
- As três perguntas finais P1–P3 (D1, versão final) e a regra "só factos, sem causas" (D6).
- Âmbito: o que é da Fase 1 e o que fica para a Fase 2 (D9).

### Cap. 2 — Caracterização segundo os 5 Vs + arquitetura Big Data (30%) — AlexandreAlface
Todos os números estão medidos; tabela "Factos medidos" do `CONTEXTO.md` (cada linha diz o ficheiro).

| Tarefa | Entra | Fontes |
|---|---|---|
| T1.1 Volume (#4) | 52.410.630 linhas; CSV 8,5 GB → Parquet 404 MB; linhas por ano (crescimento); B2 3.319.673 documentos, 2.249,8 MiB BSON, 446,8 MiB no disco (zstd) + 160,6 de índices; volume **relativo**: a preparação do B2 leva 21,3 s aqui e 317,8 s na máquina de 8 GB; o DuckDB passa com 3 GB e falha com 2 GB (`22_margem_memoria.txt`) | `00`, `01`, `02_por_ano.csv`, `12`, `16`, `22_*`, `23_*`, `30`; nota `T3.7_propostas/nota_b2_vs_b3_8gb.md` |
| T1.2 Variedade (#5) | esquema tabular uniforme **mas**: duas unidades de quantidade (t e cabeças, `1000 An`), combinações de medidas por ano, códigos M49/CPC (zeros iniciais, `F…`), nomes que diferem na pontuação, dados espelhados (40,2% dos fluxos com os dois lados) | `02_elementos_unidades.csv`, `09`, `10_dicionario_dados.md`, `11`, `12`, `16`, `17`; D7, D8 |
| T1.3 Velocidade (#6) — **condição da professora** | releases anuais (`full` em dezembro, ~1 ano de atraso, revisões de anos antigos); **a medida proposta e implementada:** carga incremental idempotente por release, F1, `loads`, *soft delete*; números: 2024 altera 941.016 documentos (94,5%), carga 2 em 277,0 s, retomas depois de falhas; Change Streams só com *replica set* (Fase 2) | D2, D3, D12; `15`, `23_*`, `27`; `T3.3_propostas/comparacao.md`; fonte D3, G3 |
| T1.4 Veracidade (#7) | flags (A 98,74%; E/I/X; flags diferentes entre medidas do mesmo ano), quantidades não inteiras vs a nota da FAO, zeros vs ausência de linha, Rússia sem declarar 2022–2024, quantidades suspeitas, 2024 incompleto (117 vs 152 declarantes), dados espelhados que não batem (Import CIF ≠ Export FOB) | `02_perfil.txt`, `03`, `05`, `06`, `14`, `16`; armadilhas do `CONTEXTO.md` |
| T1.5 Valor (#8) | o que P1, P2 e P3 permitem responder (e o que não: causas — D6); painel constante de 130 declarantes; respostas completas só na Fase 2 (#38) | D1, D6, D9; `06`, `07`, `08`, `13`, `14`, `28` |
| T1.6 Arquitetura Big Data (#9) | porque é preciso uma arquitetura Big Data a partir dos 5 Vs (Volume relativo à máquina mais fraca, Velocidade das releases, Veracidade nas flags) | os 5 Vs acima; D12 (regra "máquina mais fraca") |
| T1.8 Diagrama (#35) — **1 figura** | FAOSTAT (zips, sha256) → `01` Parquet → `22` preparação (DuckDB, intermédio + manifesto) → `23` carga (`loads`, verificações) → MongoDB `faostat_trade` (B2 + referências) → `27`/`28` CRUD e consultas; onde entra a ingestão incremental (D2) e o backup (T5.2) | README "Ordem de execução", D12, `mongodb/docker-compose.yml` (PR #56) |

### Cap. 3 — Seleção e justificação do modelo NoSQL (15%) — mppc-dev
- Rascunho `relatorio/02_modelo_nosql.md` (PR #53): tabela de 7 critérios × modelos, análise dos preteridos, justificação
  do documento/MongoDB, compromissos aceites; D13 (PR #53); fontes N1–N7 (PR #53).
- **Cortar para 2,5 páginas (~1.100–1.200 palavras):** fica a tabela (encurtada) + um parágrafo por modelo preterido + a justificação; a "síntese
  para a defesa oral" vai para a apresentação, não para o relatório.
- Ligações: padrões de acesso (`modelacao/padroes_de_acesso.md`, D5, D10).

### Cap. 4 — Modelação e implementação MongoDB, CRUD e consultas (40%) — AlexandreAlface

| Subsecção | Entra | Fontes |
|---|---|---|
| 4.1 Do padrão de acesso ao documento | modelos A/B1/B2/C, porque B2 (+ C derivada, *soft state*); documentos lidos por filtro | D5, D10; `12`, `13`; `T3.1_propostas/comparacao.md` |
| 4.2 Esquema e validação | um documento B2 de exemplo (listagem); tipos (int/long/double); referências `countries`/`items`/`flags`/`loads`; `$jsonSchema` (0 rejeitados, 27/27 erros), ano máximo com `$$NOW` | D7, D8, D11; `modelacao/esquema_final.md`; `16`, `17`, `18`, `19` |
| 4.3 Índices | os 4 índices e porquê; tabela de tamanhos (proposta C da T3.11); rejeitados numa frase cada (`years.year` 3,3× mais lento; `load_id` +15% na F1) | D10; `26`; `T3.11_propostas/AlexandreAlface.md` |
| 4.4 Preparação e carga | dois scripts + intermédio; carga 1 (`insert_many`) e carga 2 (F1); tempos nas duas máquinas; verificações (medidas = linhas do Parquet); retomas depois de falhas do cliente e do servidor | D12; `22_*`, `23_*`; `T3.9_propostas/AlexandreAlface.md` §5 e `mppc-dev.md` tema e |
| 4.5 CRUD | C, R, U, D com **objetivo, código, resultado, interpretação**; *soft delete* e carga 3 simulada | D11 (ponto 8), D12 (T3.12); `27`; `T3.12_propostas/AlexandreAlface.md` |
| 4.6 Consultas | C2, C4, C8 com o formato completo (uma por pergunta); as outras numa tabela; regras (`$elemMatch`, por entrada, sem somas de unidades) | D12 (T3.13); `28`; `T3.13_propostas/AlexandreAlface.md` (proposta F) |

### Cap. 5 — Arquitetura distribuída, CAP e BASE (15%) — mppc-dev
- T4.1 (#26) D4: leituras durante cargas incrementais, mistura de releases; T4.2 (#27) *replica set*; T4.3 (#28)
  **proposta** de sharding (candidatas a chave; implementar é da Fase 2); T4.4 (#29) read/write concern com CAP.
- Material já existente: D4, D5 (C derivada = *soft state*), D2 (Change Streams exigem *replica set*); T3.9 (SIGKILL ao
  servidor: escritas confirmadas sobreviveram, `T3.9_propostas/AlexandreAlface.md`); T5.2 (sem `--oplog` num servidor
  isolado, G55); `02_por_declarante.csv` e filtros da T3.1 (para a chave de sharding).

### Cap. 6 — Administração, desempenho e escalabilidade — AlexandreAlface (T5.1, #30)
- Tamanhos: uma tabela (BSON, disco zstd, índices antes/depois, as duas máquinas) — proposta C da T3.11; os +45% de disco
  explicados (T5.2, ponto 3).
- Desempenho: C4 com/sem índice (147×), P1a (6,8×), contra-exemplo C1 (1,75× mais lenta) — `T5.3_propostas`, "O que vai
  para o relatório".
- Administração: tabela do backup e os dois caminhos de recuperação; monitorização encurtada; o compose — nota T5.2
  (PR #56), "O que vai para o relatório".
- Escalabilidade: a máquina de 8 GB (tempos, cache 3.543 MiB) e **uma frase a remeter para o cap. 5** (T4.3).

### Cap. 7 — Conclusões
- O que a Fase 1 entrega (base carregada e conferida, CRUD, consultas, medida de Velocidade implementada) e o que fica
  para a Fase 2 (#38 respostas P1–P3, *replica set*/sharding, agregações, segurança, visualizações — D9).

### Bibliografia e declaração de uso de IA
- **Bibliografia (T6.3, #33):** passar para `03-bibliography.bib` (APA, `\cite` no texto — regra 4) só as fontes "verificada" em `docs/fontes/REFERENCIAS.md` — hoje 63 na `main` (+ G55–G61
  e N1–N7 nos PRs #56/#53, "a ler"); só as citadas no texto.
- **Fontes "a ler" citadas (verificado 2026-12-07, T6.2):** os caps. 3 e 5 citam 19 fontes ainda "a ler" em
  `REFERENCIAS.md` (N1–N7, A1–A12). Antes da entrega: o grupo lê-as (→ "verificada") ou tira as citações; depois
  disso, a declaração de uso de IA pode dizer "só as verificadas são citadas" (comentário no ficheiro).
- **Declaração de uso de IA (T6.2, #32):** a partir de `ia/REGISTO_USO_IA.md`; as decisões marcadas "declarar na T6.2" no
  `DECISOES.md` (propostas do tutor confirmadas pelo grupo); as exceções à regra de revisão; o **link do repositório**
  (regra 6).

## Fora do relatório (para não gastar páginas)
- Fichas de perguntas, comparações e revisões de PR (ficam no repositório, que o link da regra 6 aponta).
- Candidatos rejeitados e alternativas: uma frase cada, com o número — o detalhe fica no `DECISOES.md`.
- Tudo o que é da Fase 2 (D9): só uma frase nas conclusões.
- O resumo e o abstract (100–200 palavras cada) escrevem-se no fim, a partir das conclusões.

## Figuras e tabelas candidatas (para os índices)
Figuras: diagrama da arquitetura (T1.8); `explain` da C4 com e sem índice (cap. 6). O enunciado pede índice de figuras: se
houver poucas, fica curto (o modelo sugere removê-lo com menos de 5 — prevalece o enunciado).
Listagens (`listings`): documento B2 de exemplo (cap. 4), validador, um caso CRUD, uma consulta — índice de listagens só
se houver 5 ou mais.
Tabelas: factos dos 5 Vs (cap. 2); comparação dos modelos (cap. 3); índices e tamanhos (4.3/cap. 6); tempos da carga nas
duas máquinas (4.4); CRUD (4.5); consultas C1–C9 (4.6); backup (cap. 6).
