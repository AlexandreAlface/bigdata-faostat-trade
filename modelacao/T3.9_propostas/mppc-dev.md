# T3.9 — Proposta de `mppc-dev`: carga completa com tempos, tamanhos e validação (Issue #21)

Proposta individual feita em paralelo com `AlexandreAlface` (ficha original do tutor de `mppc-dev`, sem abrir a branch nem as perguntas do colega).
Responder por palavras próprias; o tutor analisa e comenta passo a passo. As perguntas marcadas com **★** implicam alterar código existente (`analises/23_carregar.py`, `analises/24_variantes_carga.py`) ou criar um script novo em `analises/`; as restantes definem o protocolo de medição, as verificações ou o que entra no relatório.

Referências lidas (ritual do `CLAUDE.md`): `CONTEXTO.md`, `DECISOES.md` (D2, D10, D11 e D12 com revisões da T3.8), `COLABORACAO.md`, `PLANO_FASE1.md`, `modelacao/T3.8_propostas/comparacao.md`, `modelacao/esquema_final.md`, `analises/22_preparar_b2.py`, `analises/23_carregar.py`, `analises/24_variantes_carga.py` e `docs/fontes/REFERENCIAS.md`.

**Já decidido (não se reabre aqui; se uma medição o contrariar, regista-se como revisão no `DECISOES.md`):**
- **Esquema e validadores (D11 revista):** coleções `trade_flows`, `countries`, `items`, `loads`, `flags` com validadores `strict` + `error` (`modelacao/T3.5_propostas/AlexandreAlface_validadores.json`, incluindo `$expr` dinâmico com `$$NOW` e `loads.reporter_code` / `loads.docs_before`).
- **Índices de `trade_flows` (D10/D11):** `_id` + único `chave_unica` (`{partner_code, flow, reporter_code, item_code}`) + `declarante_flow` (`{reporter_code, flow}`). A variante "sem índice único antes da carga" está **excluída por correção** (T3.8, script 24 parte C).
- **Carregador único (`analises/23_carregar.py`, D12 revista na T3.8):** lê pasta do script 22 com `manifesto.json` e sha256 verificados; release de `docs/fontes/releases.json`; `MONGO_URI`/`MONGO_DB` (omissão `faostat_trade`, que recusa subconjuntos, `--recomecar` e `--falhar-depois-de`); forma automática (vazia → `insert_many`; com documentos → F1); retoma automática com F1 (qualquer recusado é falha); "já carregado" por sha256 dos zips + anos + subconjunto (não escreve, mas verifica); verificações filtradas por `years.load_id`; `--lote` configurável (omissão `5.000`); pico de memória via `psutil` no Windows.
- **Regra da máquina mais fraca (D12):** testar e escolher pela máquina de 8 GB RAM (`mppc-dev`).
- **O que ficou explicitamente pendente para a T3.9:**
  1. D11, ponto 3: efeito dos nomes dos campos no disco (compressão snappy do WiredTiger).
  2. T3.8 (`comparacao.md`): correr o script 23 na máquina de 8 GB (Portugal `--lote 5000` e `1000`, e B2 inteiro na `faostat_trade`); correr o script 24 com o B2 inteiro (validador e 2.º índice antes/depois).

---

## Factos base do ambiente de `mppc-dev` (medidos em 2026-12-06)

- **Máquina de `mppc-dev` (mais fraca):** Windows, **7,92 GiB RAM** (`1,01 GiB` livre no arranque da sessão), 12 CPUs lógicas, `248,5 GiB` livres em disco, MongoDB **8.0.23** (serviço nativo, sem autenticação), cache máxima WiredTiger configurada em **3.543 MiB (~3,46 GiB)**, Python 3.12 (`.venv`), `psutil 7.2.2`, `pymongo 4.20.2`, `pyarrow 26.0.1`, `duckdb 2.0.1`.
- **Referência — máquina de `AlexandreAlface` (mais forte, `CONTEXTO.md` / `18_…`):** Linux + Podman (`mongo:8.0`), 31 GiB RAM, 20 CPUs, ~880 GB livres, MongoDB **8.0.38**, cache WiredTiger **15,0 GiB**.
- **Bases no MongoDB local de `mppc-dev` antes dos testes:** apenas `admin`, `config`, `local` (`faostat_trade` ainda não existe).
- **Pastas preparadas localmente em `dados/processados/preparado/`:** `todos`, `1986-2023_r174`, `2024_r174`, `1986-2024_r174`. Ainda **não existem** `1986-2023` nem `2024` (B2 inteiro), que têm de ser geradas com `analises/22_preparar_b2.py --anos 1986-2023` e `--anos 2024` (com `DUCKDB_MEMORY_LIMIT=4GB`; referência de tempo nesta máquina: `todos` levou `317,8 s`, `resultados/22_preparar_b2_todos_mppc-dev.txt`).

---

## Tema a) Carga completa na base `faostat_trade` (`1986–2023` e depois `2024`): tempos, tamanhos e verificações

### Factos medidos

1. **Pendente da T3.8 — Portugal (`faostat_trade_proto`) na máquina de 8 GB com `--lote 5000` vs `--lote 1000`** (`resultados/23_carregar_faostat_trade_proto_lote5000_mppc-dev.txt` e `…_lote1000_mppc-dev.txt`; todas as verificações `ok`, `0` falhas):

| Carga (`faostat_trade_proto`) | `--lote` | Forma | Docs lidos (criados / alt.) | `6a` ler/conv (s) | `6b` escrever (s) | Docs/s escrita | `7` verif. (s) | Total (s) | Pico Python `psutil` |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|
| 1 · `1986-2023_r174` | `5.000` | `insert_many` | 32.971 (32.971 / 0) | 1,48 | 3,15 | 10.477 | 2,29 | 10,82 | **193 MiB** |
| 1 · `1986-2023_r174` | `1.000` | `insert_many` | 32.971 (32.971 / 0) | 1,21 | 2,09 | 15.784 | 2,25 | 7,41 | **137 MiB** |
| 2 · `2024_r174` | `5.000` | `F1` | 14.415 (889 / 13.526) | 0,12 | 5,12 | 2.813 | 1,56 | 8,38 | **127 MiB** |
| 2 · `2024_r174` | `1.000` | `F1` | 14.415 (889 / 13.526) | 0,07 | 4,87 | 2.958 | 1,61 | 8,08 | **108 MiB** |

*(Nota: corrida única por lote — tempos indicativos; na 2.ª corrida com `--lote 1000` a cache do SO/MongoDB já estava aquecida. Em comparação, `AlexandreAlface` em 31 GiB mediu `5,55 s` / `277 MiB` na Carga 1 após retoma e `3,64 s` / `181 MiB` na Carga 2 com `--lote 5000`.)*

2. **Números esperados do B2 inteiro (manifestos de referência do script 22):**
   - `1986-2023`: **3.264.379** docs, **25.317.148** anos, `trade_flows.parquet` = `200,6 MiB`, soma `value_1000usd` = `62.558.009.697` (`resultados/22_preparar_b2_1986-2023.txt`).
   - `2024`: **996.310** docs (**55.294** novos + **941.016** alterados = 94,5%, script 15), **996.310** anos, `trade_flows.parquet` = `9,8 MiB`, soma `value_1000usd` = `3.734.925.964` (`resultados/22_preparar_b2_2024.txt`).
   - Estado acumulado (`todos`, `1986–2024`): **3.319.673** docs, **26.313.458** anos, soma `value_1000usd` = `66.292.935.661` (`resultados/22_preparar_b2_todos_mppc-dev.txt`).
3. **Referência prévia de tamanhos do B2 inteiro (script 18, 31 GiB, carga única `insert_many`):** dados BSON `2.249,8 MiB`, disco (`storageSize`, snappy) `488,0 MiB`, índices `95,2 MiB` (`_id_` `34,9` + `chave_unica` `45,0` + `declarante_flow` `15,3 MiB`).
4. **Anomalia medida no `$collStats` em Portugal:** logo após a Carga 1, `$collStats` reportou `dados 24,3 MiB`, mas **`disco 0,0 MiB`** e índices `0,0`–`0,1 MiB`; mesmo após a Carga 2, os índices continuavam `0,0`–`0,1 MiB` (embora `disco` já estivesse em `5,0 MiB`). **Dedução:** o WiredTiger escreve *checkpoints* periódicos para disco (omissão ~60 s); leituras de `storageSize`/`indexSizes` feitas antes de um *checkpoint* podem subestimar o tamanho real em disco.
5. **Proteção de ficheiros no Git:** os scripts 22 e 23 escrevem para nomes fixos (`resultados/22_preparar_b2_<etiqueta>.txt`, `resultados/23_carregar_<MONGO_DB>.txt`). Como alguns já existem no Git (do colega), cada saída de `mppc-dev` tem de ser guardada com o sufixo `_mppc-dev` sem sobrescrever os ficheiros do colega.

### Perguntas (Tema a)

1. Com base nos factos de Portugal em 8 GB (`--lote 5000` vs `--lote 1000`), que tamanho de lote escolhes para a carga inicial (`1986-2023`, `insert_many`) e para a carga incremental (`2024`, F1) na `faostat_trade`? Usas o mesmo `--lote` nas duas ou tamanhos diferentes? Porquê?
2. Que sequência exata de corridas e verificações vais executar na `faostat_trade`? Em particular:
   - Na carga de `2024`, vais passar `--conferir-estado dados/processados/preparado/todos` para provar que `1986–2023` + `2024` equivale a `todos` (`3.319.673` docs, `26.313.458` anos)?
   - Vais repetir a carga de `2024` uma segunda vez na `faostat_trade` para confirmar o caminho `"JÁ CARREGADO"` (e o tempo das verificações) à escala completa?
3. **★** Visto que o `$collStats` mostrou `0,0 MiB` em disco/índices antes do *checkpoint* do WiredTiger, basta ler `$collStats` no fim do script 23 (no B2 inteiro a carga demora mais de 60 s, mas as últimas escritas podem ainda não ter ido a disco), ou deve forçar-se/confirmar-se um `fsync` (checkpoint) antes de registar `storageSize` e `indexSizes`? E vale a pena comparar o `storageSize` da carga em 2 tempos (`1986–2023` + `2024`, onde 941k docs crescem com F1) com o de uma carga única (fragmentação/espaço reutilizável no WiredTiger)?
4. **★** Em 8 GB de RAM, o pico do processo **Python** ficou em `108–193 MiB` (streaming em blocos), enquanto o processo **`mongod`** tem cache WiredTiger até `3,46 GiB` (para `2,25 GiB` de BSON descomprimido + `95 MiB` de índices). Chega reportar o pico `psutil` do Python, ou o script 23 (ou o registo da T3.9) deve recolher também o consumo do `mongod` (`serverStatus().mem` e `wiredTiger.cache`) no fim da carga?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| a1 | | | pendente |
| a2 | | | pendente |
| a3 ★ | | | pendente |
| a4 ★ | | | pendente |

---

## Tema b) O script 24 com o B2 inteiro: validador e 2.º índice antes ou depois da carga

### Factos medidos e verificados no código

1. **Resultados anteriores em Portugal (`resultados/24_variantes_carga_1986-2023_r174.txt`, 31 GiB, mediana de 3):**
   - Validador antes (`1,69 s`) vs depois (`1,77 s` = `1,17 s` inserir + `0,60 s` `collMod` + `$nor`).
   - Índices: (A) ambos antes `1,72 s`; (B) ambos depois `1,63 s`; (C) único antes e `declarante_flow` depois `1,75 s`. Diferenças na casa de `0,1 s` (ruído no subconjunto de 1%).
   - Variante (B) já provada **incorreta** numa retoma (`15.000` duplicados e `create_index` falha com código `11000`).
2. **Referências parciais anteriores no B2 (31 GiB):** no script 18, o 3.º índice (`declarante_flow`) custou `+9,2%` a inserir `300.000` docs (`6,5 → 7,1 s`) e demorou `3,8 s` a criar no fim sobre os `3,3 M` docs; no script 17 (`34.870` docs), o validador custou `2,6×` (31 GiB) e `1,3×` na máquina de 8 GB (validador anterior).
3. **Problemas críticos detetados ao inspecionar `analises/24_variantes_carga.py` antes de o correr com o B2 inteiro (`1986-2023`) em 8 GB:**
   - **Memória (linha 74):** `DOCS = [documento(d) for d in pq.read_table(...).to_pylist()]` carrega todos os **3.264.379 documentos** (`25,3 M` anos) para RAM em Python de uma só vez (simultaneamente com a tabela PyArrow). **Dedução:** no script 21, listas Python do B2 inteiro atingiram `5,3 GiB` de pico; numa máquina de `7,92 GiB` com `mongod` ativo, esta linha vai provocar *swap* severo ou falhar por falta de memória.
   - **Cópia redundante (linha 98):** `copy.deepcopy(docs[k:k + LOTE])` duplica cada bloco em memória a cada `insert_many`.
   - **Volume de trabalho (`REP = 3`):** parte A (`2 × 3 = 6` cargas) + parte B (`3 × 3 = 9` cargas) + parte C (`~3,5` cargas) = **~18,5 cargas completas de 3,26 M documentos**.
   - **Parte C (linhas 191–198):** corre `1.000` atualizações F1 **sem índice único** sobre toda a coleção — com `3,26 M` docs são `1.000` `COLLSCAN`s completos (**dedução:** a ~1 s por varrimento, só esse ciclo levaria ~15–20 min, para provar algo já provado em Portugal e excluído pela D12).

### Perguntas (Tema b)

5. **★** Dado o que encontrámos no código de `analises/24_variantes_carga.py`, como devemos adaptar o script 24 (ou criar um script próprio da T3.9) para correr no B2 inteiro **respeitando a regra dos 8 GB**? Considera:
   - Ler o Parquet em *streaming* (`iter_batches(batch_size=LOTE)`, sem `DOCS` em RAM nem `deepcopy`);
   - Correr **só as variantes que ainda estão por decidir** (validador antes vs depois; `declarante_flow` antes vs depois), excluindo a variante (B) e as partes C/D/E já fechadas;
   - Número de repetições (`REP = 1` vs `3`) e `--lote` compatível com o escolhido no tema (a).
6. **★** Depois de medir no B2 inteiro, que **critério de decisão** vais aplicar para escolher entre manter o validador e `declarante_flow` **antes** da carga (como faz o script 23 hoje) ou passar algum deles para **depois**? Que poupança de tempo (absoluta ou %) justificaria assumir complexidade extra no carregador ou o risco de inserir dados sem validação até ao `$nor`?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| b5 ★ | | | pendente |
| b6 ★ | | | pendente |

---

## Tema c) O custo das verificações com 26,3 M entradas, e uma retoma a meio com o B2 inteiro

### Factos medidos e verificados no código (`analises/23_carregar.py`)

1. **Em Portugal (8 GB):** a fase `7. verificações` demorou `2,25–2,29 s` (Carga 1) e `1,56–1,61 s` (Carga 2) — cerca de **20–30% do tempo total** em Portugal (vs `0,98–1,15 s` em 31 GiB).
2. **Inventário dos varrimentos completos executados hoje pelo script 23 no fim de cada carga (linhas 220–349 e 469–498):**
   - `tf.count_documents({})` (linha 470) e `tf.count_documents({"years.load_id": load_id})` (linha 472 — **COLLSCAN #1**, sem índice em `years.load_id`);
   - `contar(load_id)` (linha 274): `$match` + `$unwind "$years"` + `$group` (**COLLSCAN #2**, percorre até `26,3 M` entradas) + segundo `tf.count_documents({"years.load_id": load_id})` (**COLLSCAN #3**, repete a linha 472);
   - `repetidos()` (linha 277): `$project` com `$setUnion` em todos os docs (**COLLSCAN #4**);
   - Invariantes (linhas 284–292): `distinct("reporter_code")` (pode usar `declarante_flow`), `distinct("partner_code")` (pode usar `chave_unica`), `distinct("item_code")` (**COLLSCAN #5**), `count_documents({"$or": [...]})` com 15 condições `$type: "null"` (**COLLSCAN #6**), `distinct("years.load_id")` (**COLLSCAN #7**);
   - Com `--conferir-estado`: `contar(None)` (**COLLSCAN #8** + `$unwind` `26,3 M`);
   - `exemplos(load_id)` (linha 498, **fora** de `fases["7. verificações"]`, entra só no `total`): duas agregações sobre `years.load_id` com `$filter`, `$max` e `$sort` (**COLLSCAN #9 e #10**).
   - **Dedução:** são **8 a 10 varrimentos completos** sobre `3,3 M` documentos (`2,25 GiB` BSON) no fim de cada carga; em 8 GB de RAM (cache WiredTiger de `3,46 GiB`), isto pode representar uma fatia substancial do tempo total.
3. **Retoma a meio com o B2 inteiro:**
   - Na base `faostat_trade`, `--falhar-depois-de` e `--recomecar` são recusados (linha 173). O ensaio de retoma tem de usar uma **base temporária** (ex.: `MONGO_DB=t39_teste_retoma`, apagada no fim).
   - Numa retoma da carga inicial, o script 23 usa automaticamente **F1** (`$filter` + `$concatArrays`, `upsert=True`) sobre **todos** os `3.264.379` documentos do ficheiro `1986-2023`. Em Portugal (8 GB), a F1 escreveu a `2.813–2.958 docs/s` (vs `10.477–15.784 docs/s` no `insert_many`). **Dedução:** retomar `3,26 M` docs com F1 em 8 GB pode demorar vários minutos (ou dezenas de minutos se os docs já existentes forem lentos — só medindo).

### Perguntas (Tema c)

7. **★** Devemos instrumentar o script 23 (ou medir num ensaio) o tempo **de cada verificação em separado** (incluindo `exemplos`, que hoje não aparece nas fases) com `26,3 M` entradas? E se esse tempo for alto, que otimizações (ex.: remover a contagem duplicada de `docs_tocados`, juntar vários varrimentos de `trade_flows` numa só passagem `$group`/`$facet`, ou separar `exemplos`) propões — mantendo **exatamente as mesmas garantias** da D12?
8. Como desenhas o teste de **retoma a meio com o B2 inteiro**?
   - Em que base corre e como garantes que não afeta `faostat_trade`?
   - Em que bloco interrompes (`--falhar-depois-de N`: ex. ~50% dos documentos, ou um ponto mais cedo/tarde tendo em conta o tempo da F1 em 8 GB)?
   - Que evidências recolhes para provar a correção da retoma à escala completa (`loads` sem `finished_at` após falha → bloqueio se tentares carregar `2024` antes de retomar → retoma com o mesmo `load_id` → `docs_created = 3.264.379`, `docs_updated = 0`, `0` duplicados, `0` falhas)?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| c7 ★ | | | pendente |
| c8 | | | pendente |

---

## Tema d) O efeito dos nomes dos campos no disco (D11, ponto 3)

### Factos medidos

1. **BSON sem compressão (`resultados/16_esquema_campos.txt`, parte G, 3.319.673 docs, 26.313.458 anos):**
   - `V1` (nomes descritivos base, sem flag nem `load_id`): `2.067,7 MiB` (`653,1 bytes/doc`).
   - `V8` (`V1` com nomes de 1 letra: `r, p, i, s, a, y, q{t, c, n}, v`): `1.339,8 MiB` (`423,2 bytes/doc`) → **−727,9 MiB (−35,2%)**.
   - `VF` (esquema final D11, nomes descritivos em inglês, inteiros, `quantity: {}`, flags não A, `load_id` int): `2.249,8 MiB` (`710,6 bytes/doc`).
2. **Compressão em disco vs memória (fonte G9, verificada):** no WiredTiger, as coleções são comprimidas em disco com **snappy** por omissão (`VF` = `488,0 MiB` em disco no script 18, compressão de ~4,6× face a `2.249,8 MiB`), mas **na cache interna em RAM os documentos ficam descomprimidos**.
3. **Ainda não medido:** quanto ocupa em disco (snappy) o esquema final **VF com nomes de 1 letra** vs **VF com nomes descritivos** — era a medição adiada na D11 (ponto 3).

### Perguntas (Tema d)

9. **★** Como desenhas a experiência (script dedicado em `analises/`, base temporária apagada no fim) para medir o efeito dos nomes dos campos no disco?
   - Quais são exatamente as variantes comparadas: `VF` descritivo vs `VF` com nomes de 1 letra (encurtando também `load_id` e `flag_*` para a comparação ser justa)?
   - Medes só com a compressão por omissão (**snappy**), ou comparas também **zstd** (que comprime mais em disco à custa de CPU) e/ou **sem compressão**?
   - Que métricas recolhes (após `fsync`/checkpoint): `size` (BSON / peso na cache descomprimida), `storageSize` (disco), rácio de compressão, tamanho de índices (se criados) e tempo de carga?
10. Tendo em conta a fonte G9 (em disco o snappy comprime nomes repetidos, mas na cache WiredTiger de `3,46 GiB` da máquina de 8 GB os documentos estão **descomprimidos**), que diferença medida te faria manter os nomes descritivos da D11 (legibilidade) vs rever a decisão para nomes curtos?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| d9 ★ | | | pendente |
| d10 | | | pendente |

---

## Tema e) O que vai para o relatório (tabelas, máquina mais fraca vs mais forte)

### Factos

1. **Âmbito do relatório da Fase 1 (`PLANO_FASE1.md`, T3.9, T5.1, T6.1):** limite de **20 páginas**; secção 3 (40%) cobre modelação/implementação MongoDB e secção 5 (`T5.1`) junta medições de T3.9, T3.11, T5.2 e T5.3.
2. **Duas máquinas no grupo:** `mppc-dev` (8 GB RAM, Windows, MongoDB 8.0.23, WiredTiger `3,46 GiB`, nativo) vs `AlexandreAlface` (31 GiB RAM, Linux, MongoDB 8.0.38, WiredTiger `15,0 GiB`, Podman). Na preparação (`22_preparar_b2.py`, B2 inteiro), já se mediu `317,8 s` vs `21,3 s` (~15×), com contagens idênticas (`18/18 ok`).
3. **Nota do Atlas (D12):** intenção do grupo para a fase final; os tamanhos medidos na T3.9 (`storageSize` + `indexSizes` das 5 coleções) respondem diretamente se o dataset inteiro cabe ou não num plano gratuito (ex.: M0 de 512 MB).
4. **Regras de evidência (`CLAUDE.md`):** só números saídos de scripts em `resultados/`; tempos sempre marcados como indicativos com hardware/versão; fontes usadas têm de passar a "verificada" em `REFERENCIAS.md` (atenção: `G20–G35` ainda estão "a ler").

### Perguntas (Tema e)

11. Tendo em conta o limite de 20 páginas, que **tabelas concretas** da T3.9 devem entrar no corpo do relatório (e com que colunas) vs o que fica só nos ficheiros de `resultados/` como evidência? (Pensa em: carga em 2 tempos + retoma; validação MongoDB vs Parquet; tamanhos BSON/disco/índices e implicação para o Atlas; variantes antes/depois e nomes no disco.)
12. Como apresentas no relatório a comparação **máquina mais fraca (8 GB) vs máquina mais forte (31 GiB)** de forma honesta (já que diferem em RAM, cache WiredTiger, CPU, disco, SO, contentor vs nativo e versão 8.0.23 vs 8.0.38)? Que conclusões são **invariantes** entre máquinas e que conclusões dependem do hardware (e porque justifica isto a regra da máquina mais fraca da D12)?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| e11 | | | pendente |
| e12 | | | pendente |

---

## Conclusão (`mppc-dev`, a preencher após respostas e medições no B2 inteiro)

*(A preencher depois de responder às perguntas a1–e12 e correr as medições completas na máquina de 8 GB.)*
