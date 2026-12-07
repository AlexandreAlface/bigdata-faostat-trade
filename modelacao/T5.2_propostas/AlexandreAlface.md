# T5.2 — Administração: backups, monitorização, ambiente reprodutível — nota de AlexandreAlface (Issue #36)

Modo leve: AlexandreAlface faz sozinho; mppc-dev só aceita o PR (não revê; a revisão foi feita pelo tutor — lista no PR).
Sem pergunta ★ — não há decisão de modelação nova; há três **propostas do tutor, confirmadas** no fim (espaço livre,
política de backup, rede do compose).

**Já decidido (não se reabre):** D10 revisão T3.11, ponto 4 (índices criados antes da carga; "o espaço recupera-se, se
preciso, na T5.2"); D12 revisão T3.9, ponto 2 (duas cargas deixam o disco ~45% maior; "causa não investigada → T5.2");
D11 (zstd na `trade_flows`, validador `$jsonSchema`); D12 (`MONGO_URI`/`MONGO_DB`; nota do Atlas).

**Evidência:** `analises/30_administracao.py` → `resultados/30_administracao_faostat_trade.txt` (MongoDB 8.0.38, esta
máquina, 31 GB, cache 15.380 MiB; uma corrida, 308 s, tempos indicativos). **28 conferências iguais.** A `faostat_trade` foi
**só lida** (`dbHash` igual no início e no fim: `d695363b…`); o contentor `mongodb` não foi tocado (as ferramentas correm
num contentor descartável da mesma imagem, ID `850d4854394a` conferido); tudo o que é `t52_*` foi apagado. Proteções
testadas: 9 recusas (origem `t52_*`, base inexistente, `--partes` inválido, pasta dos dumps fora de `dados/` ou sem nome
`t52*`, ferramentas ausentes, `MONGO_URI` remoto com contentor, restos de outra corrida) e uma interrupção (SIGINT) a
meio do restauro no contentor de teste → `down -v`, pasta apagada, nada sobrou. Fontes G55–G61 (a ler).

## 1. Backup e restauro (`mongodump` / `mongorestore` 100.20.1)

| | sem `--gzip` | com `--gzip` |
|---|---|---|
| `mongodump` da `faostat_trade` (5 coleções) | **8,9 s · 2.249,9 MiB** | **17,7 s · 287,7 MiB** (12,8%) |
| `mongorestore` | 94,1 s → base `t52_restauro` (mesmo servidor, `--nsFrom`/`--nsTo`) | 95,6 s → contentor novo do compose (porta 27018) |
| Conferido no restauro | contagens das 5 coleções, índices, opções (validador `strict`/`error`, zstd), `dbHash` por coleção, validador recusa um documento inválido (121), `validate` sem erros (64,3 s) | `dbHash` por coleção e índices |

- O dump sem gzip tem o tamanho do BSON (2.249,9 vs 2.249,8 MiB de dados), não o do disco (446,8): o zstd fica no
  servidor. O gzip deixa-o em 12,8%, menos do que o disco + índices da base (607,3 MiB).
- O dump leva **só as definições dos índices** (G55); o `mongorestore` reconstrói-os (G56) — daí os 113,7 MiB de índices na
  cópia (ponto 3).
- Sem `--oplog`: só funciona com oplog, isto é, num *replica set* (G55); o nosso servidor é isolado. Um dump feito
  **durante** uma carga não seria de um único instante — o script recusa bases com cargas por terminar (`loads` sem
  `finished_at`). Dedução: com cargas uma vez por ano, basta fazer o dump depois de cada carga terminada.
- Dois caminhos de recuperação, os dois medidos: restaurar o dump **~95 s**; recarregar do Parquet com o 23 **613,4 s**
  (336,47 + 276,95 s, `resultados/23_carregar_faostat_trade.txt`; mais a preparação do 22) — ~6,5× mais lento, mas não
  precisa de backup (os dados vêm da FAO e os scripts estão no Git).

## 2. Monitorização (o que cada comando mostra; medido durante o dump sem gzip)

| Comando | O que mostrou aqui |
|---|---|
| `serverStatus` (diferença antes/depois do dump) | `opcounters`: 0 escritas, 23 `query`, 144 `getmore`; rede +2.270,6 MiB enviados (≈ o dump); cache do WiredTiger 5.373,9 de 15.380 MiB, **+0,0 MiB lidos do disco** (dedução: a coleção inteira já estava na cache) |
| `$currentOp` (o comando `currentOp` está obsoleto desde a 6.2 — G61) | o dump em curso: `getmore` na `faostat_trade.trade_flows`, `appName=mongodump`, plano `COLLSCAN` |
| `dbStats` / `$collStats` | dados 2.249,8 MiB, disco 446,8, **livre para reuso 145,9** (G58; o `dbStats` só o dá com `freeStorage: 1`), índices 160,6 por índice; compressor de cada coleção |
| Profiler | desligado por omissão (nível 0, `slowms` 100 — medido e G59); ligado **só na cópia** para uma consulta: `system.profile` registou a C4 com `IXSCAN { flow: 1, item_code: 1 }`, 6.074 chaves/documentos, 19 ms (o mesmo que o `explain` do 29). Não fica ligado: *"can degrade MongoDB performance"* (G59) |
| `validate` | na cópia: `valid`, 3.319.673 registos, 4 índices, 64,3 s (G39/G40: é o que corrige as contagens depois de uma paragem brusca) |
| `dbHash` | impressão digital da base em ~5 s; prova o "só leitura" e o restauro igual (G60: bloqueia as escritas enquanto corre) |

## 3. Os +45% de disco (D12 revisão T3.9 → fechado) e o espaço dos índices (D10 revisão T3.11, ponto 4)

| `trade_flows` (depois de `fsync`) | disco | em uso | livre p/ reuso | índices | disco + índices |
|---|---|---|---|---|---|
| `faostat_trade` (carga 1 + carga 2, índices antes dos dados) | **446,8** | 300,9 | **145,9** | 160,6 (`chave_unica` 80,2) | 607,3 |
| cópia restaurada (inserção seguida, índices depois) | **308,0** | — | 0,5 | 113,7 (`chave_unica` 38,3) | 421,7 (−30,6%) |
| carga direta 1986–2024, zstd (script 25, `VF-z`) | 308,2 | — | — | — | — |

- **Medido:** 446,8 / 308,0 = **1,451×** — os mesmos +45% da D12, que foram medidos com snappy (802,4 / 554,8 = 1,446×). A
  diferença (138,8 MiB) é quase toda **espaço livre para reuso** dentro do ficheiro (145,9 MiB): em uso estão 300,9 MiB,
  menos do que a cópia. `compact` com `dryRun` (só estima — G57; testado primeiro na cópia: estimativa 0, disco igual):
  **132,0 MiB** recuperáveis na `faostat_trade`.
- **Dedução (mecanismo, não medido):** a carga 2 altera 941.016 documentos (cada um ganha um ano, fica maior); o WiredTiger
  escreve a nova versão noutro sítio e o espaço antigo fica livre para reuso, sem o ficheiro encolher (G57: o `compact`
  é que *"attempts to release unneeded disk space"*).
- **Índices:** 160,6 vs 113,7 MiB (1,412×); a `chave_unica` 80,2 vs 38,3 é exatamente o que a T3.11 mediu para índices
  criados antes vs depois dos dados (script 26). O dump/restore recupera esse espaço; a página do `compact` (G57) não
  diz se a estimativa do `dryRun` inclui os índices.

## 4. Ambiente reprodutível — `mongodb/docker-compose.yml`

Reproduz o contentor feito à mão: `mongo:8.0`, volume `mongodb-data` em `/data/db`, `127.0.0.1:27017`, sem autenticação
(+ um *healthcheck* com `mongosh`). Contentor, porta, volume e projeto são variáveis, com os valores atuais por omissão.
Testado com `MONGO_CONTAINER=t52_mongodb`, `MONGO_PORT=27018`, `MONGO_VOLUME=t52_mongodb_data`, `-p t52`: `up -d` 0,2 s,
responde 0,7 s depois; MongoDB 8.0.38 e a **mesma imagem (ID)** que o contentor atual; porta só em 127.0.0.1; o dump
`--gzip` restaurado lá dá o **mesmo `dbHash`** da `faostat_trade`; `down -v` apaga contentor e volume; o `mongodb` e o
`mongodb-data` continuam. Ou seja, backup + compose = a base reconstruída noutro servidor, conferida.

Diferenças que ficam (factos, `podman inspect`): o contentor à mão está na rede `mongo-net` (criada à mão, partilhada com o
`mongo-express`, parado); o compose usa a sua rede `<projeto>_default` — os scripts ligam-se por `127.0.0.1:27017` e não
mudam. Não se declara a `mongo-net` no compose (proposta C, no fim).
O compose acrescenta um *healthcheck* (o contentor à mão não tem; reinício `no` nos dois). A etiqueta `mongo:8.0`
acompanha as 8.0.x (hoje 8.0.38; mppc-dev tem 8.0.23 como serviço do Windows).

## O que vai para o relatório (T5.1)

1. **Tabela do backup** (ponto 1) com as conferências e os dois caminhos de recuperação (~95 s vs 613,4 s).
2. **Monitorização**: a tabela do ponto 2, encurtada (serverStatus/`$currentOp`/`$collStats`/profiler), com o porquê de
   não deixar o profiler ligado (G59).
3. **+45% explicados** (ponto 3): 300,9 em uso + 145,9 livres; a cópia restaurada = carga direta (308,0 ≈ 308,2).
4. **Compose**: o ficheiro (curto) e a frase "testado num contentor temporário, mesma imagem, mesmo `dbHash` depois do
   restauro".
5. Ressalvas abaixo.

## Propostas do tutor (**confirmadas** por AlexandreAlface, 2026-12-07: "sim, todas")

- **A. Não compactar a `faostat_trade` agora.** Porquê: 607,3 MiB num disco com ~880 GB livres; o espaço livre é
  reutilizado pelas escritas seguintes (G58, *"available for reuse"*; que a próxima carga anual o reutilize é dedução);
  o `compact` (132,0 MiB estimados) não bloqueia o CRUD na 8.0, mas faz *checkpoints* (G57). Se a base for para o
  Atlas, um `mongorestore` leva-a já compacta (421,7 MiB medidos na cópia; o plano do Atlas continua sem fonte, D12).
  Alternativa rejeitada: `compact` agora (ganho só no disco local, sem uso) ou trocar a base pela cópia restaurada.
- **B. Política de backup:** `mongodump --gzip` (287,7 MiB, ~18 s) depois de cada carga terminada, guardado **fora**
  desta máquina; manter também o release da FAO (zips + Parquet + manifesto do 22) como 2.º caminho (recarga ~10 min).
- **C. Não declarar a `mongo-net` no compose** (ponto 4): o projeto não depende da rede; declará-la obrigava-a a existir
  antes numa máquina nova. Alternativa rejeitada: `networks: default: name: mongo-net` (igual ao contentor à mão).

## Ressalvas

- Uma máquina, uma corrida, coleção inteira na cache (+0,0 MiB lidos do disco). Na máquina de 8 GB (mppc-dev) os tempos
  serão outros; o 30 corre lá com `--ferramentas local` (Database Tools no PATH) e `--partes backup,monitorizacao` — e só
  se a base dele tiver os 4 índices (o PR #50 mediu 3; o 30 recusa sem o `flow_item`).
- O compose foi testado só com Podman (através do `docker compose` ligado ao serviço do Podman); não com o Docker Engine
  (teria de descarregar a imagem, 955 MB) nem no Windows. O *healthcheck* não foi conferido (o teste espera pelo `ping`).
- Os dumps foram apagados no fim: hoje **não há backup guardado** (`--manter-dump` guarda-os em `dados/backups/t52/`).
- Sem autenticação e só em 127.0.0.1 (segurança é da Fase 2).
