# Conversa exportada — Secção 4: Arquitetura distribuída, CAP e BASE (T4.1–T4.4)

- **Data:** 2026-12-07
- **Utilizador GitHub:** `mppc-dev`
- **Ferramenta / Modelo:** Google Antigravity (`Gemini 4 Neon`), papel de tutor
- **Issues:** `#26` (T4.1), `#27` (T4.2), `#28` (T4.3), `#29` (T4.4)
- **Branch:** `t4-arquitetura-distribuida-mppc-dev`

---

## Turno 1 — `mppc-dev`

Sou o `mppc-dev` (grupo com `AlexandreAlface`) no projeto da UC de Big Data (IPBeja, entrega e apresentação da Fase 1 a 10/12/2026), repositório em `bigdata-faostat-trade/`.
Analisa a minha proposta de solução e acompanha o meu trabalho passo a passo. **Não me dês a solução; quero que sejas o meu tutor** (só proponhas soluções explicadas quando eu pedir explicitamente, registando-as como "proposta do tutor, confirmada por `mppc-dev`"). Responde sempre em português de Portugal.

Pedido da sessão: executar o ritual inicial do `CLAUDE.md` (ler documentos-base, mudar para `main`, `git pull`, verificar PR #53, confirmar identidade `mppc-dev` e listar Issues abertas da Fase 1), confirmar organização de branch/PR, ler factos e resultados relevantes do projeto, preparar a ficha de tutor em `modelacao/` e avançar com a **Secção 4 — Arquitetura distribuída, CAP e BASE (T4.1 a T4.4 em sequência)**, atualizando os registos obrigatórios e correndo a checklist do `COLABORACAO.md` sem fazer commit/push/PR até pedido explícito.

---

## Turno 1 — Tutor (IA)

Ritual inicial e leitura de contexto concluídos:
- **Identidade:** `mppc-dev` (`gh api user --jq .login`), `git config user.name`: `miguelcoutinho`.
- **Branch e sincronização:** mudado de `t2.1-modelos-nosql-mppc-dev` para `main`; `git pull` → `Already up to date` (visível `origin/t5.2-administracao-AlexandreAlface`). Ficheiro não seguido `modelacao/T3.3_propostas/revisao_PR44_mppc-dev.md` mantido intocado.
- **PR #53 (T2.1, `#11`):** continua `OPEN` (revisão pedida a `AlexandreAlface`), pelo que a branch local `t2.1-modelos-nosql-mppc-dev` não foi apagada.
- **Issues abertas da Fase 1:** 19 no total; `#26` (T4.1), `#27` (T4.2), `#28` (T4.3) e `#29` (T4.4) abertas e sem *assignee*. `#36` (T5.2) não tocada.
- **Documentos e resultados lidos:** `CLAUDE.md`, `CONTEXTO.md`, `DECISOES.md`, `COLABORACAO.md`, `PLANO_FASE1.md`, `REFERENCIAS.md`, `ProjetoBigData2026.pdf`, `modelacao/padroes_de_acesso.md`, `modelacao/esquema_final.md`, `resultados/02_por_declarante.csv`, `13_documentos_por_filtro.txt`, `15_ingestao_incremental.txt`, `26_indices_faostat_trade.txt`, `28_consultas_faostat_trade.txt` e `29_desempenho_faostat_trade.txt`.
- **Nota de higiene entre branches paralelas:** reservar `D13` para o PR #53 (usar `D4` fechada + `D14–D16`) e prefixo `A1…` em `REFERENCIAS.md` (evitando colisões com `N1–N7` e `G55+`).

Perguntas de confirmação antes de atribuir Issues e criar a branch:
1. Uma única branch/PR para a Secção 4 (`t4-arquitetura-distribuida-mppc-dev`, `Closes #26 #27 #28 #29`) ou uma branch/PR por Issue?
2. Usar só resultados existentes na T4.1/T4.2/T4.4 e, na T4.3, decidir se corremos um script só de leitura para medir a distribuição real de documentos B2 por *shard key* candidata, ou não criar scripts novos?

---

## Turno 2 — `mppc-dev`

- Escolha 1: **(Recommended)** Uma única branch e PR para toda a Secção 4 (`t4-arquitetura-distribuida-mppc-dev`, `Closes #26 #27 #28 #29`).
- Escolha 2: **(Recommended)** Usar só os resultados já medidos na T4.1/T4.2/T4.4 e, na T4.3, decidir se corremos um script só de leitura para medir a distribuição real de documentos B2 por chave candidata de *sharding*.

---

## Turno 2 — Tutor (IA)

Issues `#26`, `#27`, `#28` e `#29` atribuídas a `mppc-dev`, branch `t4-arquitetura-distribuida-mppc-dev` criada a partir da `main` e ficha de tutor criada em `modelacao/T4_propostas/mppc-dev.md` (secção 0 com factos medidos + Blocos A–D).

Início pelo **Bloco A — T4.1 (`#26`: fechar D4)** com 3 perguntas orientadoras:
- `a1`: Permitir leituras durante cargas incrementais (`996.310` docs em lotes de `5.000`, `136,1 s` / `296,7 s`) ou bloquear/transação multi-documento? Como usar `years.load_id`, `years.removed_in_load_id` e `loads.finished_at` (incluindo o caso de `revision` de anos antigos)?
- `a2`: Mapear *Basically Available*, *Soft state* e *Eventually consistent* a mecanismos concretos do sistema (Fase 1 vs Fase 2).
- `a3`: Explicar em 2–3 frases a diferença entre consistência eventual (BASE) durante uma carga e o "C" do teorema CAP.

---

## Turno 3 — `mppc-dev`

`a1`: o ideal era permitir, nao sei.
`a2`: Basicaly available tornar todo o sistema ativo com menor numero de quedas possivel, soft state para moder fazer metamorfose com o tempo e eventual consistency para guardar dados com o tempo.
`a3`: o C do teorema CAP é consistencia no qual parte do principio que o sistema nao tem dados errados e inconcistentes e a consistencia eventual tem a haver com dados concistentes com base no tempo que passa, no qual é usado o unified log para tal.

---

## Turno 3 — Tutor (IA)

Feedback sobre a ronda `v1` (registada na ficha `modelacao/T4_propostas/mppc-dev.md`):
- **Sobre `a1`:** intuição certa em permitir leituras, mas falta justificar face à periodicidade anual e inviabilidade de transação multi-documento sobre ~1 M documentos, e mostrar como `loads.finished_at` deteta carga em curso enquanto `years.load_id` tem limitação numa `revision` (a `F1` substitui o ano no sítio).
- **Sobre `a2`:** definições ainda genéricas; *Eventually consistent* significa convergência para um estado consistente após pararem alterações (não "guardar dados com o tempo"); faltava concretizar com `trade_flows`, `loads`, `mirror_flows` e *Change Streams*.
- **Sobre `a3` (2 correções técnicas):**
  1. No teorema CAP, **C** não é validação de dados sem erros (isso é do `$jsonSchema` / ACID), mas sim consistência/linearizabilidade entre **nós distribuídos** face a uma **partição de rede (`P`)**.
  2. **`unified log`** não é terminologia do MongoDB (vem de *streaming* como Kafka); no MongoDB a replicação e os *Change Streams* assentam no **`oplog`** (*operations log*).

Pedido de `v2` ou indicação explícita para o tutor propor uma formulação explicada.

---

## Turno 4 — `mppc-dev`

acho bem, podes seguir ja entendi

---

## Turno 4 — Tutor (IA)

Registada em `modelacao/T4_propostas/mppc-dev.md` a **proposta explicada do tutor para fechar a T4.1 (D4)** (`a1`–`a3`), pendente de confirmação explícita, e lançadas as 3 perguntas (`b1`–`b3`) do **Bloco B — T4.2 (`#27`: Proposta de *Replica Set*)**:
- `b1`: `P-S-S` vs `P-S-A` vs 5 nós, quórum ($\lfloor N/2 \rfloor + 1$), porque evitar 2/4 nós e o risco de `P-S-A` com `w: "majority"`.
- `b2`: Encaminhamento de escritas (`Primary`) vs leituras analíticas/`mongodump`/*Change Streams* (`secondaryPreferred`) e *replication lag*.
- `b3`: Fronteira Fase 1 vs Fase 2 e recursos (3 cópias + `oplog` em 8 GB vs 31 GiB vs Atlas).

---

## Turno 5 — `mppc-dev`

escolhe as melhores opçoes para tudo

---

## Turno 5 — Tutor (IA)

Atendendo ao pedido explícito de `mppc-dev`:
1. Verificado que a branch `origin/t5.2-administracao-AlexandreAlface` já ocupa `analises/30_administracao.py`; criado e executado o script só de leitura **`analises/31_perfil_sharding.py`** (DuckDB `4GB`, `20,3 s`, `dados/processados/tm_long.parquet`) → **`resultados/31_perfil_sharding.txt`**, medindo cardinalidade, mediana, p95, máximo, quota top-1/top-5 e dispersão em `2024` para 9 candidatas em `trade_flows` (`3.319.673` docs) e 7 em `mirror_flows` (`18.740.781` docs), com todas as conferências `ok`.
2. Validados em **HTTP 200** os URLs das referências `A1–A12` (artigos CAP/BASE/PACELC via PDFs públicos e Crossref + páginas oficiais do Manual do MongoDB 8.0).
3. Registadas em `modelacao/T4_propostas/mppc-dev.md` e apresentadas com explicação completa para defesa oral as 4 propostas:
   - **T4.1 / D4 fechada:** leituras permitidas sem bloqueios nem transações multi-documento; controlo por `loads.finished_at` + rastreabilidade `years.load_id`; BASE concretizado na Fase 1 e Fase 2; fronteira CAP vs BASE.
   - **T4.2 / D14:** *replica set* `P-S-S` de 3 nós com dados (tolera 1 falha; rejeitado `P-S-A` pelo bloqueio com `w: "majority"`); escritas no *Primary*, P1–P3/`mongodump`/*Change Streams* em `secondaryPreferred`, verificações pós-carga sempre no *Primary*.
   - **T4.3 / D15:** honestidade crítica (`607,3 MiB` atuais cabem num nó); `countries`, `items`, `flags`, `loads` não-*sharded*; `trade_flows` com `{partner_code: 1, flow: 1, reporter_code: 1}` (`58.215` chaves, máx. `458` docs = `0,0138%`, `27.956` chaves em `2024`, prefixo de `chave_unica` preservando unicidade global com zero índice extra; *targeted* em P3/R1/F1, *scatter-gather* aceite em P1/P2); `mirror_flows` com `{exporter_code: 1, importer_code: 1}` (rejeitada `{year: 1}` por `card.2024 = 1`).
   - **T4.4 / D16:** `{ w: "majority", j: true }` em todas as escritas; `readConcern: "majority"` em verificações (`primary`) e P1–P3 (`secondaryPreferred`); posicionamento CP sob partição (PACELC `PC / EC–EL`); síntese em duas camadas (CP no armazenamento + BASE na camada aplicacional).

Pedido de confirmação explícita antes de redigir os documentos finais.

---

## Turno 6 — `mppc-dev`

escolhe as melhores possiveis

---

## Turno 6 — Tutor (IA)

Confirmadas as 4 propostas explicadas como **"proposta do tutor, confirmada por `mppc-dev`"** (a declarar na T6.2 e a rever por `AlexandreAlface` no PR). Atualizados todos os ficheiros obrigatórios na branch `t4-arquitetura-distribuida-mppc-dev`:
- `modelacao/T4_propostas/mppc-dev.md` (estados confirmados + conclusão);
- `analises/31_perfil_sharding.py` + `resultados/31_perfil_sharding.txt`;
- `DECISOES.md` (`D4` fechada, `D14`, `D15`, `D16` e entrada em *Versões intermédias*; `D13` reservada para o PR #53);
- `docs/fontes/REFERENCIAS.md` (`A1–A12`, URLs HTTP 200 validados, estado `a ler`);
- `CONTEXTO.md` (factos medidos do script 31);
- `README.md` (passo 31 na *Ordem de execução*);
- `relatorio/04_arquitetura_distribuida.md` (rascunho completo da Secção 4 com tabelas, diagramas Mermaid e plano de validação na Fase 2);
- `ia/REGISTO_USO_IA.md` (`Quem = mppc-dev`);
- `ia/conversas/2026-12-07_T4_mppc-dev_arquitetura-distribuida.md` (esta exportação limpa);
- Execução da checklist do `COLABORACAO.md` (`git fetch`, `git merge origin/main`, `git status`), ficando a aguardar ordem explícita de `mppc-dev` para commit, push e criação do PR.
