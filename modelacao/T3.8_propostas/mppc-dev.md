# T3.8 — Proposta de `mppc-dev`: protótipo de carregamento com um subconjunto (Issue #20)

Proposta individual feita em paralelo com `AlexandreAlface` (ficha original do tutor de `mppc-dev`, sem ver a branch nem o modelo de perguntas do colega).
Referências lidas: `CONTEXTO.md`, `DECISOES.md` (D2, D11 e D12 com revisões), `PLANO_FASE1.md`, `analises/22_preparar_b2.py`, `analises/18_revisao_indices_tipos.py` (parte A) e `modelacao/T3.7_propostas/comparacao.md`.

**Já decidido (não se reabre aqui; se mudar, é revisão):**
- **Esquema e validadores (D11 revista):** coleções `trade_flows`, `countries`, `items`, `loads`, `flags` com validadores `strict` + `error` (`modelacao/T3.5_propostas/AlexandreAlface_validadores.json`, incluindo `$expr` do ano máximo dinâmico `$$NOW`).
- **Índices de `trade_flows` (D10/D11):** `_id` + único `{partner_code, flow, reporter_code, item_code}` + `{reporter_code, flow}`.
- **Preparação → Carregador (D12):** dois scripts; o carregador lê `dados/processados/preparado/<etiqueta>/` + `manifesto.json` (sem manifesto = não carrega), omite campos `null` e acrescenta `load_id`.
- **Nomes e configuração (D12):** base principal `faostat_trade` via `MONGO_URI` / `MONGO_DB`; o protótipo usa outra base.
- **Carga inicial vs anual (D12):** `insert_many` (`ordered=False`) numa coleção vazia; pipeline **F1** (`$filter` + `$concatArrays`, `upsert=True`) na chegada de um ano novo.
- **Regra da máquina mais fraca (D12):** testar na máquina de 8 GB RAM (`mppc-dev`), medindo tempo e memória do carregador.

---

## Factos medidos na máquina de `mppc-dev` para Portugal (`reporter_code = 174`, `DUCKDB_MEMORY_LIMIT=4GB`)

Preparados com `analises/22_preparar_b2.py` (`resultados/22_preparar_b2_*_r174*.txt`):

| Preparação | Docs `trade_flows` | Anos | Soma `value_1000usd` | Sem qtd (`{}`) | `head` / `number` | Flags não A (val / t / head / No) | Tamanho / tempo |
|---|---:|---:|---:|---:|---:|---|---:|
| `1986-2023_r174` | `32.971` | `288.401` | `391.840.122` | `3.097` | `2.493` / `31` | `1.883` / `3.392` / `53` / `0` | `2,2 MiB` / `11,2 s` |
| `2024_r174` | `14.415` | `14.415` | `26.350.849` | `261` | `83` / `3` | `101` / `110` / `1` / `0` | `0,1 MiB` / `13,9 s` |
| `1986-2024_r174` | `33.860` | `302.816` | `418.190.971` | `3.358` | `2.576` / `34` | `1.984` / `3.502` / `54` / `0` | `2,3 MiB` / `13,6 s` |

- Na chegada de `2024_r174` sobre `1986-2023_r174`: `33.860 - 32.971 = 889` documentos novos (`6,2%`) e `14.415 - 889 = 13.526` documentos existentes alterados (`93,8%`) — proporção muito próxima do dataset inteiro (`94,5%` alterados / `5,5%` criados, script 15).
- As 3 coleções de referência (`countries` = 221, `items` = 572, `flags` = 4) são sempre preparadas completas.

---

## Tema a) Subconjunto do protótipo e porquê

1. **Escolha do subconjunto:** usar **Portugal (`reporter_code = 174`)**, **um único ano** (ex.: só `2024` de todos os países), ou uma amostra por hash (~1%)? Porquê?
2. **O que o subconjunto escolhido cobre e o que *não* cobre:** repara na tabela de Portugal acima — cobre quase todos os casos de canto da D11 (toneladas, cabeças, abelhas `number`, anos sem quantidade `{}`, flags `E/I/X`, 39 anos, 93,8% atualizações em 2024), **mas** tem `0` flags não A em `No` (abelhas) e só 1 declarante (não testa o volume de P1/P2 nem a P3 global). Achas que basta para validar o carregador antes da T3.9, ou precisas de algum complemento?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| a1 | Portugal (`reporter_code = 174`), por ser rápido (~1% do dataset), já suportado por `22_preparar_b2.py --declarante 174` e permitir testar os 39 anos (`1986–2024`) + a chegada de 2024 (D2), o que "só 1 ano" não permitiria. | Proposta do tutor (explicada), confirmada por `mppc-dev` (após dúvida inicial "depende da pergunta": na T3.8 o objetivo não é responder a P1–P3, mas validar o carregador antes da T3.9). | ✔ proposta do tutor, confirmada |
| a2 | Suficiente para validar o carregador, assumindo honestamente o que fica de fora (`0` flags não A em `No` e volume global / P3 multi-declarante, testados na T3.9). | Portugal tem 33.860 docs, 93,8% atualizações em 2024 (vs 94,5% global) e cobre toneladas, cabeças, `number`, `quantity: {}`, flags E/I/X e zeros. | ✔ proposta do tutor, confirmada |

---

## Tema b) O carregador (base, validadores, índices, nulos, `load_id`, `insert_many` vs F1, lotes)

3. **Base do protótipo:** que nome dás à base do protótipo (ex.: `faostat_trade_proto` via `MONGO_DB`), e o script do carregador deve ser **o mesmo** script parametrizável para a T3.8 e a T3.9 (mudando só `MONGO_DB` e a pasta de entrada), ou um script separado só para o protótipo?
4. **Ordem de criação (validadores e índices antes ou depois da carga):**
   - Os **validadores** (`strict` + `error`) criam-se **antes** da carga (para travar logo qualquer erro).
   - E os **índices** (`chave_unica` e `{reporter_code, flow}`): criam-se **antes** da carga inicial, ou **só a chave única antes** e `{reporter_code, flow}` depois (ou ambos depois, na T3.11)? Lembra-te que: (i) sem índice único antes, `insert_many` repetido criaria duplicados e o *upsert* F1 faria `COLLSCAN`; (ii) no script 18, ter o 3.º índice custou `+9,2%` a inserir 300k docs, mas a T3.11 no plano pede para criar/medir os índices. O que propões?
5. **Transformação no carregador (omitir nulos + `load_id` + lotes):** o DuckDB grava campos ausentes como `null` no Parquet (`quantity.t`, `head`, `number`, `flag_*`), que o validador rejeita. O carregador lê em streaming por blocos (`to_arrow_reader`), omite `null` (deixando `quantity: {}` quando faltam as 3 medidas), garante `float()`/`int()` e junta `load_id`. Que **tamanho de lote** (`LOTE`) propões testar na tua máquina de 8 GB (ex.: `5.000` como no script 18, ou menor como `1.000`/`2.000` para controlar RAM), e como o carregador decide entre **`insert_many`** (carga inicial) e **F1** (carga anual) — automaticamente (vendo se `trade_flows` está vazia) ou por flag explícita (`--modo inicial|incremental`)?
6. **Coleções de referência (`countries`, `items`, `flags`):** na carga 1 inserem-se (`221`, `572`, `4`). E na carga 2 (`2024_r174`), que também traz `countries.parquet`, `items.parquet` e `flags.parquet` na pasta preparada: o carregador faz `upsert` por `_id` (para apanhar países/produtos novos num release futuro, como o Vietname na D3), ignora se já existirem, ou só carrega na carga inicial?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| b3 | Base **`faostat_trade_proto`** (via `MONGO_DB`), usando o **mesmo script** carregador (`mongodb/carregar_b2.py`) parametrizável para T3.8 e T3.9. | Garante que o código validado no protótipo é exatamente o que corre na carga completa (`faostat_trade`). | ✔ proposta do tutor, confirmada |
| b4 | Validadores (`strict` + `error`) e **`chave_unica`** (`{partner_code, flow, reporter_code, item_code}`) sempre **antes** da carga; o 3.º índice (`{reporter_code, flow}`) também criado antes por omissão no protótipo, com opção `--sem-indices-secundarios` para a T3.11/T5.3 poderem medir criação/consultas sem ele. | Intuição inicial de `mppc-dev` ("antes da carga"), refinada com o trade-off da T3.11/T5.3 e G10 (sem índice único antes, `insert_many` repetido duplica e F1 faz `COLLSCAN`). | ✔ escolha de `mppc-dev` + detalhe do tutor |
| b5 | Lotes configuráveis (ex.: `--lote`, `5.000` em `insert_many` e `1.000`–`2.000` no pipeline **F1** para controlar RAM em 8 GB). Seleção automática de modo: `trade_flows` vazia → `insert_many` (`ordered=False`); já com documentos → **F1** (`$filter` + `$concatArrays`, `upsert=True`), com flag opcional `--modo` para forçar. | O protótipo (tema e) pode testar dois tamanhos de lote em 8 GB para escolher o ideal antes da T3.9. | ✔ proposta do tutor, confirmada |
| b6 | **`upsert` por `_id`** (`ReplaceOne({"_id": ...}, doc, upsert=True)`) em `countries` (221), `items` (572) e `flags` (4) em todas as cargas. | Escolha direta de `mppc-dev`: idempotente e pronto para países/produtos novos em releases futuros (como o Vietname na D3). | ✔ escolha de `mppc-dev` |

---

## Tema c) A coleção `loads` (início/fim, `sha256`, "já carregado", carga não terminada)

7. **Ciclo de vida de um documento em `loads`:** o carregador verifica primeiro se existe `manifesto.json` na pasta (se não existir → pára). Depois:
   - Como verifica **"já carregado"**? (Comparar `source_files` + `years_loaded` — e atenção: no protótipo de Portugal também há `reporter_code: 174` no `manifesto.json`! Se só comparasse `sha256` dos zips e `years_loaded`, o que aconteceria se a mesma base recebesse Portugal e depois o mundo? Embora usem bases separadas, convém verificar `files.trade_flows.sha256` ou `source_files`?)
   - Se encontrar uma carga **não terminada** (sem `finished_at`) para os mesmos ficheiros/anos: retoma automaticamente com o mesmo `load_id`, ou exige uma flag (ex.: `--retomar`)?
   - Que campos grava **no início** (`_id`, `release`, `release_type`, `years_loaded`, `started_at`, `source_files`) e que campos atualiza **no fim** (`finished_at`, `rows_read`, `docs_created`, `docs_updated`, `entries_removed`) — e só depois de passarem as verificações do tema f)?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| c7 | Exigir `manifesto.json` (sem ele → pára). "Já carregado": documento em `loads` com `finished_at` preenchido, mesmos `source_files` (`sha256`) e mesmos `years_loaded` → recusa recarregar. Carga não terminada (sem `finished_at`): retoma com o **mesmo `load_id`** mediante flag explícita `--retomar`. Escrita em 2 tempos: insere em `loads` no início (`_id = max + 1`, sem `finished_at`) e atualiza `finished_at` + contagens só no fim, depois das verificações (tema f). | Coerente com D12 (ponto 9); como o protótipo usa base própria (`faostat_trade_proto`), não colide com `faostat_trade`. | ✔ proposta do tutor, confirmada |

---

## Tema d) Fazer chegar `2024` depois de `1986–2023` (demonstração D2 no protótipo)

8. **Sequência de testes no protótipo:**
   1. Carga 1: `1986-2023_r174` (`load_id = 1`, `insert_many`) → verificar contagens contra `manifesto.json`.
   2. Carga 2: `2024_r174` (`load_id = 2`, pipeline **F1**) → verificar que `889` docs foram criados e `13.526` alterados, perfazendo `33.860` docs e `302.816` anos.
   3. **Teste de idempotência:** tentar correr a carga 2 uma **segunda vez** — o que deve acontecer (recusar logo por "já carregado" em `loads`, e num teste forçado/simulação de retoma com o mesmo `load_id = 2` dar `0` modificados e `0` anos repetidos)?
   4. **Prova de equivalência:** comparar o estado final no MongoDB (`carga 1 + carga 2`) contra as contagens do `manifesto.json` de `1986-2024_r174` (`33.860` docs, `302.816` anos, soma `418.190.971`).
   Concordas com esta sequência de 4 passos para o protótipo, ou mudavas/acrescentavas algum teste (ex.: simular uma carga interrompida a meio sem `finished_at`)?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| d8 | Adotar a sequência base de 4 passos (1: `1986-2023_r174`, `load_id=1`; 2: `2024_r174`, `load_id=2`, F1 → `889` criados / `13.526` alterados; 3: repetir carga 2 para provar bloqueio "já carregado" + retoma idempotente com `0` modificados; 4: comparar estado final com o manifesto de `1986-2024_r174`), deixando nota para considerar/comparar também outras sequências (ex.: simular falha a meio sem `finished_at` + `--retomar`, ou carga direta `1986-2024_r174` para comparar tempos). | `mppc-dev` levantou a necessidade de comparar outras sequências além da mínima — ponto relevante a discutir na comparação com `AlexandreAlface`. | ✔ proposta do tutor + nota de `mppc-dev` |

---

## Tema e) O que se mede no protótipo (T3.8) vs o que fica para a carga completa (T3.9)

9. **Fronteira T3.8 vs T3.9 (e foco nos 8 GB de RAM):**
   - O que faz sentido medir **já na T3.8** (tempos de carga inicial e incremental de Portugal, memória real do carregador Python — ex.: `tracemalloc` ou RSS do processo Python dentro do próprio script —, tamanho em disco/WiredTiger do subconjunto, `0` recusados)?
   - O que fica **só para a T3.9** (carga completa dos 3,3 M docs, tamanho em disco e RAM do dataset completo, comparação com e sem validador na carga completa, medição de todos os índices na T3.11)?
   - Para medir o **pico de memória real** do carregador no Windows (lembra-te que na Parte A o launcher `.venv\Scripts\python.exe` escondeu o processo filho!), usar medição dentro do próprio script Python (ex.: `psutil` ou API Win32 `GetProcessMemoryInfo` / `resource` em Linux) — faz sentido incluir isso no carregador?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| e9 | Na **T3.8** (8 GB RAM): medir tempos da carga 1 e carga 2 (testando tamanho de lote para escolher o ideal), **pico de memória real dentro do próprio processo Python** (`GetProcessMemoryInfo` via `ctypes` no Windows / `resource` em Linux, evitando a limitação do launcher `.venv`), tamanho em disco do subconjunto e `0` recusados. Na **T3.9**: medições no dataset completo (3,3 M docs) e comparação com/sem validador em escala real. | `mppc-dev` sublinhou a importância dos tempos de carga para afinar a configuração ideal antes da T3.9. | ✔ proposta do tutor, confirmada |

---

## Tema f) Verificações no fim da carga

10. **O que o carregador confere no fim (antes de escrever `finished_at` em `loads`):**
    - Contra `manifesto.json` (para o subconjunto/anos carregados ou para o total acumulado? **Atenção:** na carga 2 de `2024_r174`, `trade_flows` já tem os anos `1986–2023` lá dentro — o `manifesto.json` de `2024_r174` só tem as contagens de **2024**! Como deve o verificador filtrar no MongoDB para comparar contra `expected` do manifesto da carga atual? Ex.: filtrar `$match: {"years.year": {$in: manifesto["years"]}}` ou `years.load_id == load_id`?).
    - Além das contagens (docs, anos, medidas, flags não A, soma `value_1000usd`), confirmar **`0` anos repetidos** dentro de `years` e **`0` documentos recusados**.
    - E se alguma verificação falhar: **pára com código de erro sem escrever `finished_at`** (como decidido na D12 ponto 10), deixando a carga marcada como não terminada?

| # | Resposta (`mppc-dev`) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| f10 | Conferir contra `expected` do `manifesto.json` **filtrando no MongoDB pelos anos da carga atual** (`years.year` em `manifesto["years"]`, para funcionar também quando `2024` entra sobre `1986–2023`), confirmar **`0` anos repetidos** em `years` e **`0` recusados**; se qualquer verificação falhar, **pára com erro sem escrever `finished_at`** (D12). | Evita o falso erro na carga incremental de 2024 (onde a coleção já tem `1986–2023` mas o manifesto de 2024 só traz contagens de 2024). | ✔ confirmada por `mppc-dev` |

---

## Conclusão (`mppc-dev`, 2026-12-06)

- **Subconjunto:** **Portugal (`reporter_code = 174`)** — `1986-2023_r174` (`32.971` docs, `288.401` anos) + `2024_r174` (`14.415` docs: `889` novos / `13.526` alterados, `93,8%`) comparados contra `1986-2024_r174` (`33.860` docs, `302.816` anos, soma `418.190.971`). Assume-se o limite honesto de `0` flags não A em `No` e 1 só declarante (cobertos na T3.9).
- **Carregador único (`mongodb/carregar_b2.py`):** parametrizável por `MONGO_URI` e `MONGO_DB` (`faostat_trade_proto` na T3.8, `faostat_trade` na T3.9); cria validadores D11 + `chave_unica` antes da carga (3.º índice `{reporter_code, flow}` também antes por omissão, desativável para testes T3.11/T5.3); leitura streaming do Parquet intermédio omitindo `null`, garantindo tipos (`float`/`int`) e juntando `load_id`; lotes configuráveis (`5.000` em `insert_many` / `1.000`–`2.000` em F1); modo automático (`insert_many` se `trade_flows` vazia, pipeline **F1** caso contrário); `upsert` por `_id` em `countries`, `items` e `flags`.
- **Controlo em `loads`:** exige `manifesto.json`; recusa recarregar se já existe registo com `finished_at`, mesmos `source_files` (`sha256`) e `years_loaded`; retoma carga sem `finished_at` com o mesmo `load_id` via `--retomar`; insere no início e só escreve `finished_at` + contagens depois das verificações.
- **Sequência de testes (tema d) e medições (tema e):** sequência de 4 passos (`1986–2023` → `2024` → repetição/idempotência → comparação vs `1986–2024`), com nota de `mppc-dev` para considerar comparar também outras sequências (ex.: falha simulada + `--retomar`, ou carga direta `1986–2024`). Na T3.8 mede-se tempos de carga (para escolher o lote ideal nos 8 GB), pico de RAM dentro do próprio processo Python (`GetProcessMemoryInfo` / `resource`), tamanho em disco do subconjunto e `0` recusados; o dataset completo fica para a T3.9.
- **Verificações (tema f):** contagens no MongoDB filtradas pelos anos da carga atual (`years.year` em `manifesto["years"]`) contra `expected`, mais `0` anos repetidos e `0` recusados; em falha, pára sem escrever `finished_at`.

*Nota de transparência (Regra 1):* escolhas diretas de `mppc-dev` em `b4` (índices antes), `b6` (`upsert` por `_id` nas referências), `d8` (comparar outras sequências) e `e9` (foco nos tempos de carga para escolher o lote ideal); restantes pontos são **propostas do tutor, confirmadas por `mppc-dev`**.
