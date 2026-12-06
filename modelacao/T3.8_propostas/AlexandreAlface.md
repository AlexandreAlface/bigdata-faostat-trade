# T3.8 — Proposta de AlexandreAlface: protótipo do carregador com um subconjunto

Feita sem ver a proposta do outro membro (mppc-dev faz a mesma Issue em paralelo; depois o tutor compara).
Responder por palavras próprias; o tutor comenta. As perguntas marcadas com **★** mudam o código do carregador
(script 23); as outras mudam o que se mostra ou mede. Ler antes: `DECISOES.md` (D2, D11 e D12, com as "Revisões"),
`modelacao/T3.7_propostas/AlexandreAlface.md` (conclusão). Evidência: scripts 17, 18 (parte A), 20 (parte C) e 22.

**Já decidido (não se reabre aqui; se uma resposta o mudar, é uma revisão dessa decisão):**
- Esquema, tipos e validadores das 5 coleções (D11 revista; `modelacao/T3.5_propostas/AlexandreAlface_validadores.json`):
  `trade_flows` (B2), `countries`, `items`, `loads`, `flags`; `strict` + `error`; validador do B2 =
  `{$and: [b2.$jsonSchema, b2_expr]}` (ano máximo = ano atual). Índices: `_id` + único
  `{partner_code, flow, reporter_code, item_code}` + `{reporter_code, flow}`.
- D12: base `faostat_trade` para a carga completa e **o protótipo usa outra base** (ponto 1); endereço e base por
  `MONGO_URI`/`MONGO_DB`; dois scripts (preparação → Parquet intermédio → carregador; ponto 2); o carregador só omite
  os nulos e acrescenta `load_id` (ponto 3); carga inicial com `insert_many` numa coleção vazia (ponto 6); carga
  anual com F1 (`$filter` + `$concatArrays`, *upsert*; ponto 7); *soft delete* só num `full`, só nos anos trazidos,
  código e demonstração na T3.12 (ponto 8); `loads` escrita no início e completada no fim, "já carregado" e "não
  terminada" (ponto 9); verificações e "se falha, pára sem `finished_at`" (ponto 10).
- D2: demonstração por ano de referência — carregar 1986–2023 e fazer chegar 2024 (AlexandreAlface).
- Regra da máquina mais fraca (D12, revisão): cada passo pesado testa-se com 4 GB.
- Mapa: T3.8 protótipo → T3.9 carga completa com tempos, tamanhos e contagens → T3.11 índices e tamanho →
  T3.12 CRUD (inclui o *soft delete*) → T3.13 consultas.

**O que já existe:** `analises/22_preparar_b2.py` escreve em `dados/processados/preparado/<anos>[_r<declarante>]/`
os ficheiros `trade_flows.parquet`, `countries.parquet`, `items.parquet`, `flags.parquet` e o `manifesto.json`
(anos, declarante, sha256 do Parquet de origem, dos zips da FAO e dos ficheiros escritos, e as contagens
esperadas). O script 18 (parte A) tem o ciclo `insert_many` em lotes de 5.000 com `ordered=False` e a contagem dos
recusados; o script 20 (parte C) tem a F1, a função que conta anos repetidos (`$setUnion`) e a que compara com o
esperado.

---

## 1. Que subconjunto (pergunta a)

Factos:
- **Portugal (174) como declarante**, preparado com o script 22 (a de 2024 e a de 1986–2024 foram corridas nesta
  sessão — `resultados/22_preparar_b2_2024_r174.txt` e `…_1986-2024_r174.txt`):

  | Preparação | Linhas do Parquet | Documentos | Anos (documento + ano) |
  |---|---:|---:|---:|
  | `1986-2023_r174` | 574.473 | 32.971 | 288.401 |
  | `2024_r174` | 28.652 | 14.415 | 14.415 |
  | `1986-2024_r174` | 603.125 | 33.860 | 302.816 |

  Dedução (aritmética destes números): 2024 traz **889** documentos novos (33.860 − 32.971) e acrescenta um ano a
  **13.526** que já existem (93,8% dos 14.415); no B2 inteiro: 55.294 novos e 941.016 alterados (94,5%, script 15).
  Portugal ≈ 1,0% dos 3.264.379 documentos de 1986–2023 (script 22).
- No subconjunto de Portugal (1986–2023) há de tudo o que o esquema tem: `t` 283.548, `head` 2.493, `number` 31,
  `quantity: {}` 3.097; flags não A no valor 1.883, em `t` 3.392, nas cabeças 53, em `No` 0 (manifesto).
- **Amostra ~1% por *hash* da chave** (script 20, parte C): 32.524 documentos em 1986–2023, de todos os
  declarantes; 2024 traz 9.973 (535 novos). Já foi usada para medir a F1. O script 22 **não** tem essa opção (só
  `--anos` e `--declarante`): usá-la obrigava a mexer na preparação.
- **Um só ano** (dedução): cada documento teria um só elemento em `years`; a chegada de 2024 passaria a 2 elementos.
- O que cada pergunta precisa (D1, T3.1): P2 = exportações de **Portugal** (cabe inteira no subconjunto de Portugal);
  P1 = Import de todos os declarantes, cereais (CPC `011…`), 2016–2023; P3 = Rússia (185) como **parceiro**, Import,
  de todos os declarantes. O subconjunto de Portugal só tem as linhas em que Portugal declara (não as declarações dos
  outros países sobre Portugal).
- A carga do B2 inteiro demorou ~2 min nesta máquina (script 18, indicativo; 76 s dentro do `insert_many`). Na
  máquina de mppc-dev (8 GB) ainda não foi medida.

Perguntas:
1. Que subconjunto usam e porquê? O que tem de exercitar (todos os tipos de medida e de flag? documentos novos e
   alterados na chegada de 2024? as perguntas P1–P3?)
2. Para que serve o protótipo, se a carga inteira demora ~2 min: poupar tempo, corrigir erros antes de os ver em
   3,3 M documentos, testar na máquina de 8 GB, repetir cargas (correr duas vezes, interromper)?
3. ★ O subconjunto é escolhido na preparação (script 22, já feito) ou o carregador também tem de saber dele? (O
   carregador lê uma pasta `preparado/…`: basta dizer-lhe qual?)

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 1 | "Portugal, já está preparado e cobre a P2." | Escolha sustentada pelos factos e com duas razões a mais que a resposta não diz: (i) a chegada de 2024 exercita **os dois caminhos da F1** — 889 documentos criados pelo *upsert* e 13.526 alterados (secção 1) —, e (ii) tem todos os tipos de medida (`t`, `head`, `number`, `quantity: {}`) e flags não A no valor, em `t` e nas cabeças; só falta uma flag não A em `number` (0 em Portugal). Custo a assumir no relatório: P1 e P3 só ficam com as linhas de Portugal → as consultas de P1/P3 (T3.13) correm sobre a carga completa da T3.9, não sobre o protótipo. A amostra por *hash* cobria todos os declarantes, mas obrigava a mexer no script 22, que já está decidido e conferido. | ✔ AlexandreAlface, 2026-12-06 |
| 2 | "Para tudo seria bom." | Só em parte. Com ~1% dos dados, uma carga leva 1–2 s (script 20: 1,99 s para 32.524 documentos), por isso o protótipo serve para o que precisa de **muitas corridas curtas**: confirmar que está certo (contagens contra o manifesto), correr duas vezes, interromper e retomar, mostrar a chegada de 2024 (D2) e afinar o código antes de o correr em 3,3 M documentos. **Não serve** para medir desempenho nem memória: tempos de 1–2 s são sobretudo custo fixo (ligação, criar coleções e índices), e 2,2 MiB de Parquet não põem à prova os 8 GB da máquina de mppc-dev → isso fica para a T3.9, com o B2 inteiro (ver secção 5). No relatório: "o protótipo valida a correção e a idempotência; o desempenho mede-se na carga completa". | ✔ confirmado (AlexandreAlface, 2026-12-06), com a correção do tutor |
| 3 | "O melhor não, mas *bullet proof*." (pedido de uma forma à prova de erro) | **Proposta do tutor:** o carregador recebe **só a pasta** `preparado/<etiqueta>/` e o **manifesto é a única fonte** do subconjunto (`years`, `reporter_code`) — nada se repete na linha de comandos, logo nada pode contradizer o manifesto. Proteções: (i) **sem `manifesto.json` → recusa** (preparação que não terminou — script 22); (ii) **confere o sha256** de cada ficheiro contra o manifesto antes de carregar (ficheiro mudado ou cortado depois da preparação → recusa); (iii) **um subconjunto (`reporter_code` ≠ nulo) nunca entra na base `faostat_trade`** — recusa, a não ser que `MONGO_DB` aponte para outra base; assim um teste com Portugal não pode estragar a base da carga completa, onde o "já carregado" (sha256 dos zips + anos, D12 ponto 9) passaria a julgar carregado o mundo inteiro. Custo: ler os ficheiros uma vez para o sha256 (dedução: < 1 s para os 200 MiB do B2; medir no script 23). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

## 2. O carregador: base, coleções, validadores, índices, nulos, `load_id`, `insert_many` vs F1 (pergunta b)

Factos:
- Bases no MongoDB local hoje (2026-12-06): `admin`, `config`, `local`, `mestrado`. A `faostat_trade` ainda não
  existe. A ficha da T3.7 deu como exemplo `MONGO_DB=faostat_trade_proto` para o protótipo.
- O intermédio `trade_flows.parquet` tem os campos e os tipos da D11 — `years` é uma lista de
  `STRUCT(year INTEGER, quantity STRUCT(t DOUBLE, head BIGINT, number BIGINT), value_1000usd BIGINT, flag_value,
  flag_t, flag_head, flag_number VARCHAR)` — com **nulo** onde a medida ou a flag faltam, e **sem `load_id`**
  (script 22). O validador **recusa** `quantity.t`, `quantity.head` e `flag_value` a `null` (script 20, C4).
- Tipos na escrita (script 18, parte E): o pymongo grava um `int` do Python como int32 (int64 acima de
  2.147.483.647) e um `float` como double, mesmo `100.0`. Dedução: o DuckDB entrega `DOUBLE` como `float` e
  `INTEGER`/`BIGINT` como `int`, por isso o carregador não precisa de converter tipos (confirmar no protótipo).
- Validador: inserir a amostra de 34.870 documentos levou 0,30 s sem validador e 0,78 s com (2,6×; script 17,
  indicativo). O B2 inteiro passou com 0 recusados (script 18).
- Índices: o script 18 criou o índice único **antes** da carga; o 3.º índice `{reporter_code, flow}` custou +9,2% a
  inserir 300.000 documentos (script 18, parte C). **Nunca medimos** criar os índices depois da carga.
- A D12 (ponto 9) conta com o índice único para retomar uma carga inicial interrompida: na 2.ª corrida do
  `insert_many` (`ordered=False`), os 32.524 documentos já inseridos foram **todos recusados** com o código 11000
  (chave duplicada) e a coleção ficou com 32.524 (script 20, C1). O validador não vê os outros documentos.
- `insert_many` vs F1 numa coleção vazia: 1,76 s vs 5,05 s (2,9×; script 20, C5). F1 corrida duas vezes: 0
  modificados na 2.ª (C2). `insert_many` sobre documentos que já existem: todos recusados (C1).
- `countries`, `items` e `flags` saem iguais em todas as preparações (o mesmo sha256 em `1986-2023_r174` e
  `2024_r174`: `b49d9df5…`, `35ece007…`, `3d74386d…`); o script 22 escreve-os sempre completos (221, 572, 4),
  qualquer que seja o subconjunto.
- O `trade_flows.parquet` do B2 inteiro (1986–2023) tem 200,6 MiB em Parquet; em memória no Python, como lista de
  dicionários, não foi medido. O Python a agrupar o B2 inteiro chegou a 5,3 GiB de pico (script 21). Os scripts
  18 e 20 enviaram lotes de 5.000 documentos.
- Plano: a T3.11 é "criar os índices (de T3.1) e medir o tamanho".

Perguntas:
4. ★ Como se chama a base do protótipo? No fim fica (para a T3.12/T3.13 a usarem) ou é apagada, como as bases
   `t35_teste_*`/`t37_teste_*`? Se ficar, o que acontece quando o script corre outra vez?
5. ★ As 5 coleções criam-se já com o validador (`strict`/`error`) antes de carregar, ou carrega-se e aplica-se o
   validador depois (`collMod`)? Que custo e que risco tem cada uma?
6. ★ Índices: quais cria o carregador e quando (antes ou depois da carga)? Quais ficam para a T3.11? Pensem no que a
   D12 (ponto 9) precisa para retomar uma carga interrompida.
7. ★ Onde se omitem os nulos (ao ler cada documento do Parquet?) e como se confirma que nenhum chegou ao MongoDB?
   Onde entra o `load_id` (de onde vem o número)?
8. ★ Como escolhe o carregador entre `insert_many` e F1: coleção vazia? uma opção na linha de comandos? os anos já
   carregados na `loads`? O que deve acontecer se alguém carregar 2024 primeiro e 1986–2023 depois?
9. ★ `countries`, `items` e `flags`: carregam-se em cada carga ou só na primeira? Com `insert_many` ou com
   *upsert* por `_id`? (Na Fase 2, um release novo pode trazer um produto novo ou mudar um nome.)
10. ★ O carregador lê o Parquet de uma vez ou em blocos? De que tamanho são os lotes enviados ao MongoDB?
11. ★ O mesmo script serve o protótipo (T3.8) e a carga completa (T3.9), mudando só os argumentos e as variáveis de
    ambiente? O que não pode ser igual?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 4 | "`faostat_trade_proto`, fica no fim." | Nome coerente com a D12 (outra base, mesmo prefixo) e com o exemplo da T3.7; ficar permite que a T3.12/T3.13 a usem sem recarregar. **Buraco:** se fica, a 2.ª corrida do script encontra a carga na `loads` e, pela D12 (ponto 9), não carrega nada — bom para mostrar o "já carregado", mas então como se recomeça do zero (ex.: depois de mudar o código)? **Proposta do tutor:** opção `--recomecar` que apaga a base antes de carregar, **recusada se a base for `faostat_trade`** (a mesma proteção da resposta 3). | ✔ confirmado (AlexandreAlface, 2026-12-06), `--recomecar` proposta do tutor |
| 5 | "Se validar antes não preciso de validar tudo no fim, mas qual tem o menor custo?" | O raciocínio está certo: com o validador antes (`strict`/`error`), cada documento é conferido ao entrar e o que falha é recusado com o código 121 e contado; com o validador depois (`collMod`), os documentos já lá dentro **não** são conferidos (G18) — é preciso um `find({$nor: [{$jsonSchema: …}]})` a ler a coleção toda e, se aparecer um inválido, ele já está na base e tem de ser apagado à mão. Custo: **antes** = 2,6× no tempo de inserir (script 17, amostra); **depois** = uma leitura completa — **não medida**. Com Portugal os tempos são de 1–2 s (resposta 2), por isso a medição no protótipo é só indicativa. **Proposta do tutor:** o script 23 mede as duas com Portugal (antes; depois + `$nor`) numa base temporária, e a escolha fica para quando houver o número — inclinação: **antes**, porque a D11 já decidiu `strict`/`error` e porque um inválido recusado não chega a estar na base. **Medido (script 24, Portugal, mediana de 3, indicativo):** antes 1,69 s; depois 1,17 s a inserir + 0,60 s de `collMod` + `$nor` = 1,77 s → **sem diferença a este tamanho**. O carregador usa **antes** (D11); confirmar com o B2 inteiro na T3.9 (`24_variantes_carga.py --pasta …/1986-2023`). | medido com Portugal; o carregador usa "antes"; a confirmar com o B2 inteiro (T3.9) |
| 6 | "Testa-se depois para ver como fica." | Medir é bom (nunca medimos índices depois da carga). Mas há uma questão de **correção**, não só de tempo: a retoma da D12 (ponto 9) depende do índice único **já existir** — sem ele, a 2.ª corrida do `insert_many` volta a inserir os documentos que já tinham entrado (duplicados), e criar o índice único no fim **falha** por chave duplicada (dedução, a confirmar no script 23). Três variantes a medir com Portugal: (A) os 2 índices antes; (B) os 2 depois; (C) o único antes (precisa-se dele para retomar e para a F1) e o `{reporter_code, flow}` depois (só serve consultas). O script 23 também confirma o que acontece à variante B com uma carga interrompida. Quem cria os índices: o carregador (o único faz parte da correção da carga); a T3.11 mede o tamanho e o efeito nas consultas. **Medido (script 24, Portugal, mediana de 3):** (A) 1,72 s; (B) 1,53 + 0,11 = 1,63 s; (C) 1,70 + 0,04 = 1,75 s — diferenças do tamanho do ruído. **Correção:** na variante B, uma carga interrompida e retomada com `insert_many` deixou **15.000 chaves duplicadas** (47.971 documentos em vez de 32.971) e criar o índice único depois **falhou** (11000) → **B excluída**. A F1 em 1.000 documentos levou 0,09 s com o índice único e 0,26 s sem ele (com 33 mil documentos; dedução: cresce com o tamanho da coleção). O carregador usa **A** (os dois antes); A vs C a confirmar com o B2 inteiro. | B excluída (medido); o carregador usa A; A vs C a confirmar com o B2 inteiro (T3.9) |
| 7 | "Não sei." | **Proposta do tutor:** (i) **onde** — ao converter cada documento lido do Parquet (o pyarrow entrega cada ano como dicionário com `None` onde falta), uma função tira as chaves com `None` de cada ano e de `quantity`; `quantity` sem nada fica `{}` (D11, ponto 5); (ii) **`load_id`** — vem da `loads`: maior `_id` + 1 numa carga nova, ou o `_id` da carga não terminada que se retoma (D12, ponto 9); a mesma função põe-no em cada ano; (iii) **confirmar** — duas redes: o validador recusa um `null` (script 20, C4: código 121, contado como falha) e, no fim, uma contagem das entradas com algum campo do tipo `null` (`$type: "null"` — não `{campo: null}`, que no MongoDB também apanha os campos **ausentes**, que são a maioria das flags; a confirmar no script 23) e das entradas sem `load_id` ou com `load_id` diferente do desta carga. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 8 | "O mais *bullet proof*." (pedido de proposta) | **Proposta do tutor:** a forma decide-se pelo **estado da coleção no início da carga**, sem opção na linha de comandos (nada que a pessoa possa trocar): `trade_flows` **vazia → `insert_many`** (D12, ponto 6: 2,9× mais rápido); **com documentos → F1**, sempre. A F1 está certa em qualquer caso (cria os documentos que faltam, substitui os anos que já existem, acrescenta os novos; 0 alterações quando repetida — C2); o `insert_many` só está certo quando nenhum documento da carga existe ainda (C1: tudo recusado com 11000). Casos: 2024 antes de 1986–2023 → a 2.ª carga vê a coleção com documentos → F1 → resultado certo. **Retoma de uma carga inicial interrompida** → a coleção já tem documentos → **F1** (mais lenta, mas sem depender de erros 11000 "esperados"; assim qualquer recusado é uma falha — simplifica a pergunta 24). **Isto revê a D12 (ponto 9)**, que retomava com `insert_many` e `ordered: false`. Custo (dedução a partir de C5): retomar o B2 inteiro com F1 leva ~2,9× o tempo do `insert_many`; uma retoma é rara. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor; revisão da D12 (ponto 9) |
| 9 | "*Upsert*." | Certo: com `insert_many`, a 2.ª carga seria toda recusada (221 + 572 + 4 com 11000), e um *upsert* aplica um nome mudado ou um produto novo de um release futuro. Concretização (proposta do tutor): `ReplaceOne({_id}, documento, upsert=True)` — substitui o documento inteiro, por isso um campo que mude fica com o valor novo; **em todas as cargas** (797 documentos, custo desprezável — dedução). Um país ou produto que deixe de vir num release **fica** (os anos antigos continuam a apontar para ele, D8). Verificação: 221 / 572 / 4 no fim. | ✔ AlexandreAlface, 2026-12-06 |
| 10 | "Blocos." | Certo, e é o que a regra da máquina mais fraca pede: dedução — ler os 200,6 MiB do B2 inteiro para uma lista de dicionários do Python pode passar de alguns GiB (o agrupamento em Python chegou a 5,3 GiB, script 21). Concretização (proposta do tutor): `pyarrow.parquet.ParquetFile(...).iter_batches(batch_size=5000)` → converter (resposta 7) → enviar cada bloco num `insert_many`/`bulk_write` de 5.000 (o tamanho dos scripts 18 e 20); a memória fica limitada a um bloco (dedução). **Medir o pico** de memória do processo (como no script 21: `resource` em Linux; no Windows `psutil` — acrescentado ao `requirements.txt` (7.2.2) a pedido de AlexandreAlface); no protótipo é pequeno, o número que conta é o da T3.9. | ✔ AlexandreAlface, 2026-12-06 |
| 11 | "O mesmo script." | Certo — é o que a D12 (ponto 2) quer: a T3.9 mede **o mesmo código** que o protótipo validou. Só mudam a pasta (`preparado/1986-2023` em vez de `…_r174`) e a `MONGO_DB` (`faostat_trade`); a proteção da resposta 3 impede o engano inverso. O que **não** deve estar no carregador: as medições de variantes das respostas 5 e 6 (validador antes/depois; índices A/B/C) — a variante B está errada para retomar (dedução) e não pode ser um caminho do código de produção. **Proposta do tutor:** script 23 = carregador; script 24 = medições das variantes com Portugal em bases temporárias `t38_teste_*`, apagadas no fim (como os scripts 17–20 ao lado do 22). | ✔ confirmado (AlexandreAlface, 2026-12-06), script 24 proposta do tutor |

## 3. A coleção `loads` na prática (pergunta c)

Factos:
- Validador de `loads` (D11): obrigatórios `_id` (int), `release` (Date), `release_type` (`full`/`revision`/
  `partial`), `years_loaded` (lista de int, ≥ 1), `started_at` (Date); opcionais `finished_at`, `source_files`
  (lista de `{file, sha256}`), `rows_read`, `docs_created`, `docs_updated`, `entries_removed`;
  `additionalProperties: false` — **não há campo** para o declarante do subconjunto nem para o sha256 do
  intermédio separado dos zips.
- D12 (ponto 9): carga terminada com o **mesmo sha256 e os mesmos anos** → não carrega; carga não terminada →
  corre de novo com o mesmo `load_id`; `_id` = maior + 1.
- O release é o de 23/12/2025, `full` (D3). Na demonstração, as duas cargas (1986–2023 e 2024) vêm do **mesmo
  release e dos mesmos zips** → o mesmo sha256 dos zips; só os anos diferem.
- **Medido nesta sessão:** a mesma preparação (`--anos 2024 --declarante 174`) corrida duas vezes deu
  `trade_flows.parquet` com **sha256 diferente** (`1eeaa179…` e `4b9b6b4a…`; os anos não têm ordem fixa — D12, V3 —
  e as linhas também não) e `countries`/`items`/`flags` iguais. O `manifesto.json` muda sempre (tem `prepared_at` e
  os sha256 dos ficheiros). O sha256 dos zips (`source_files` do manifesto) só muda com um release novo.
- O manifesto não traz o nº de linhas do Parquet de origem (está só na saída do script 22: 574.473 para
  `1986-2023_r174`). `rows_read` não diz se são linhas do Parquet de origem ou documentos do intermédio.
- Contadores do pymongo: `insert_many` → `inserted_ids` (ou `nInserted` num `BulkWriteError`); `bulk_write` →
  `upserted_count` (criados) e `modified_count` (alterados). Na 2.ª corrida da F1: 0 criados e 0 modificados
  (script 20, C2).
- Dedução: dois carregadores ao mesmo tempo calculariam o mesmo "maior + 1"; o segundo a inserir na `loads` levaria
  o erro 11000 (o `_id` é único).

Perguntas:
12. ★ O que se guarda em `source_files`: os zips da FAO, os ficheiros intermédios, o manifesto, ou mais do que um?
    Qual destes sha256 decide o "já carregado", sabendo que o do intermédio muda a cada preparação?
13. ★ "Já carregado" compara o quê, exatamente (sha256, anos, release, tipo)? Se na mesma base se carregasse
    Portugal e depois o mundo inteiro dos mesmos anos, o que aconteceria? Isso pede uma revisão do validador de
    `loads` ou basta o protótipo ter a sua base?
14. ★ Carga não terminada (sem `finished_at`): como a encontra o carregador e o que faz — retoma com o mesmo
    `load_id` e com que forma (`insert_many` ou F1)? E se a não terminada for de outros anos que não os pedidos?
15. ★ Como se demonstra, no protótipo, uma carga interrompida (Ctrl+C a meio? uma opção que pára depois de N lotes?
    uma verificação que falha de propósito?) e o que se mostra depois?
16. ★ Que números vão para `rows_read`, `docs_created`, `docs_updated`? Na 2.ª corrida (retomada), os contadores
    são os dessa corrida ou o total da carga?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 12 | "O mais *bullet proof*." (pedido de proposta) | **Proposta do tutor:** `source_files` leva **tudo** o que a carga usou, com o caminho relativo: os 2 zips da FAO e o `tm_long.parquet` (do manifesto) e os 4 ficheiros intermédios (`preparado/<etiqueta>/trade_flows.parquet`… — o caminho mostra o subconjunto). O "já carregado" usa **só o sha256 dos zips**: identificam o release e não mudam; o do intermédio muda a cada preparação (medido) e faria recarregar os mesmos dados. **Buraco que isto revela:** o manifesto não traz a **data nem o tipo do release**, e o `loads` exige os dois; o tipo decide o *soft delete* (D12, ponto 8), por isso **não se adivinha**. Proposta: um ficheiro `docs/fontes/releases.json` (release 2025-12-23, `full`, sha256 dos 2 zips — fonte D3, verificada); o carregador procura lá os zips do manifesto e **recusa um release desconhecido** (um release novo regista-se de propósito, com data e tipo). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 13 | "O mais *bullet proof*." (pedido de proposta) | **Proposta do tutor:** "já carregado" = existe na `loads` uma carga **com `finished_at`** e com o mesmo release (sha256 dos zips), os mesmos `years_loaded` e o **mesmo subconjunto**. O subconjunto não tem campo na `loads` (`additionalProperties: false`) → **revisão do validador da D11**: `reporter_code` (int, opcional; ausente = todos os declarantes). Sem ele, carregar Portugal e depois o mundo inteiro dos mesmos anos na mesma base daria "já carregado" e o mundo não entrava. Regra a mais: **uma base, um subconjunto** — se a base já tem cargas de outro subconjunto, recusa (usar `--recomecar`); as verificações contra o manifesto só fazem sentido se a base tiver exatamente esse subconjunto. Quando é "já carregado", **não escreve nada mas corre as verificações do fim** contra o manifesto: se falham (alguém mexeu na base, ou a preparação mudou), termina com erro em vez de dizer "ok" sem conferir. O `release_type` não entra na comparação (dedução: o mesmo release tem sempre o mesmo tipo). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor; revisão da D11 (`loads.reporter_code`) |
| 14 | "O mais *bullet proof*." (pedido de proposta) | **Proposta do tutor:** no início, o carregador procura cargas sem `finished_at`. (i) **Nenhuma** → carga nova, `_id` = maior + 1. (ii) **Uma, com a mesma chave** da resposta 13 → **retoma** com o mesmo `load_id` e com F1 (resposta 8); mantém o `started_at` original. (iii) **Uma, de outra chave** → **recusa**: a base tem anos escritos por uma carga a meio e não se sabe o que falta; a mensagem diz que carga é e como retomá-la (ou `--recomecar` no protótipo). (iv) Mais de uma → recusa (não devia acontecer; sinal de erro). Duas pessoas ao mesmo tempo: a 2.ª carga nova falha ao inserir na `loads` com 11000 (dedução: o `_id` é único) e pára antes de escrever dados; um verdadeiro trinco fica para a Fase 2 (transações exigem replica set). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 15 | "O mais *bullet proof*." (pedido de proposta) | **Proposta do tutor:** uma opção `--falhar-depois-de N` (lotes) que **mata o processo** com `os._exit` depois do lote N — simula uma falha a sério (sem `finally`, sem escrever `finished_at`), é reprodutível (o Ctrl+C depende do instante em que se carrega) e corre-se dentro de um script. Só aceite numa base ≠ `faostat_trade`. Demonstração: (1) carga 1986–2023 com `--falhar-depois-de 3` → a `loads` fica sem `finished_at` e a coleção com parte dos documentos; (2) a mesma carga outra vez → retoma (mesmo `load_id`, F1) → verificações ok, `finished_at` escrito; (3) mais uma vez → "já carregado" + verificações ok. Opcional: apagar um documento à mão e correr outra vez → "já carregado" mas as verificações falham (mostra que a 13 não engole erros). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 16 | "O mais *bullet proof*." (pedido de proposta) | Os contadores do pymongo não aguentam uma falha: os da corrida que morreu perdem-se, e na retoma a F1 conta 0 nos documentos que já tinham entrado. **Proposta do tutor:** os números da `loads` **calculam-se na base, no fim**, não se somam durante a carga: `rows_read` = documentos lidos do intermédio (= "documentos" do manifesto); `docs_created` = documentos agora − **documentos antes da carga**; `docs_updated` = documentos com pelo menos um ano com este `load_id` − `docs_created`. Ficam certos depois de uma ou várias retomas e dizem o total da carga (não da última corrida). Precisa de guardar "documentos antes" no início → **revisão do validador da D11**: `docs_before` (int/long ≥ 0). Os contadores do pymongo continuam no `resultados/23_*.txt` e, numa carga sem retoma, têm de dar o mesmo (mais uma verificação). `entries_removed` fica **ausente** enquanto o *soft delete* não existir (T3.12): 0 diria "corri e marquei 0". Custo: uma leitura da coleção no fim (dedução: ~1 s no B2 inteiro, como o `COLLSCAN` do script 18). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor; revisão da D11 (`loads.docs_before`) |

## 4. Fazer chegar 2024 depois de 1986–2023 (pergunta d — demonstração da D2)

Factos:
- Preparações prontas: `1986-2023_r174`, `2024_r174`, `1986-2024_r174` (tabela da secção 1).
- Os anos somam-se: 288.401 + 14.415 = 302.816 (= `1986-2024_r174`). Os documentos **não**: 32.971 + 14.415 ≠
  33.860. O manifesto de 2024 sozinho não diz quantos documentos deve haver no fim; o de `1986-2024_r174` diz.
- F1 na amostra de ~1% (script 20, C2): 1.ª corrida 535 criados, 9.438 modificados, 0 anos repetidos, 0 diferentes
  do esperado; 2.ª corrida 0 criados, 0 modificados.
- D2: as duas cargas são `load_id` 1 (1986–2023) e 2 (2024), do mesmo release. *Soft delete* (D12, ponto 8): só
  nas entradas dos anos trazidos (2024) que a carga 2 não escreveu; dedução: antes da carga 2 não havia nenhuma
  entrada de 2024, logo seriam 0.

Perguntas:
17. ★ Contra que valores se confere o estado depois da chegada de 2024: o manifesto `1986-2024_r174`, a soma dos
    dois, ou outra coisa? E as entradas com `load_id` 1 e 2, quantas devem ser?
18. O que se mostra na demonstração: um documento antes e depois (qual?), criados/modificados, a 2.ª corrida com 0
    modificados, a `loads` com as duas cargas? O que serve para o relatório e para a apresentação?
19. ★ O *soft delete* fica fora do protótipo (D12: T3.12), ou o carregador já faz a marcação (que dá 0 aqui)?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 17 | "O mais *bullet proof* e o melhor possível; eu já não sei." (pedido de proposta) | **Proposta do tutor — duas camadas, automáticas:** (i) **por carga** — no fim de cada carga, as entradas com `years.load_id` = esta carga conferem-se com o **manifesto desta carga** (tudo o que o manifesto conta é por entrada, logo comparável: anos, cada medida, `quantity: {}`, flags, soma do valor; "documentos" = documentos com pelo menos um ano desta carga). Para 2024: 14.415 documentos e 14.415 entradas com `load_id` 2; e, pela resposta 16, 889 criados e 13.526 alterados. (ii) **da base inteira** — invariantes que valem sempre (secção 6). (iii) **Na demonstração**, uma opção só de leitura `--conferir-estado <pasta>` compara a base inteira com outro manifesto: depois das duas cargas, com `1986-2024_r174` (33.860 documentos, 302.816 entradas, preparado de uma vez a partir do Parquet — uma conferência independente das duas cargas). Esperado por `load_id`: 1 → 288.401 entradas; 2 → 14.415 (dedução: 2024 não toca nos anos 1986–2023). Limite: num "já carregado" de uma carga **mais antiga** que outra que lhe reescreveu anos (uma revisão futura), a camada (i) não se aplica e só correm as invariantes — o script diz isso em vez de falhar. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 18 | "O mais *bullet proof* e o melhor possível; eu já não sei." (pedido de proposta) | **Proposta do tutor** (tudo em `resultados/23_*.txt`, para o relatório e para os diapositivos): (1) a tabela da `loads` com as duas cargas (anos, início/fim, criados/alterados); (2) **um documento antes e depois** de 2024, escolhido por uma regra fixa (não à mão): o fluxo de Portugal com o maior valor em 2024 que já existia — mostra os últimos anos com `load_id` 1 e o 2024 com `load_id` 2; (3) um dos 889 documentos **criados** por 2024; (4) a mesma carga de 2024 outra vez → "já carregado" + verificações ok; (5) a interrupção e a retoma (resposta 15). Na apresentação bastam (1), (2) e (5): mostram a D2 (ano novo sem recarregar, sem duplicar, rastreável). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 19 | "O mais *bullet proof* e o melhor possível; eu já não sei." (pedido de proposta) | **Fora do protótipo**, como a D12 (ponto 8) decidiu: código e demonstração na T3.12, quando houver um caso. `entries_removed` fica ausente (resposta 16) e o carregador escreve no resultado "*soft delete* não aplicado (T3.12)" numa carga `full` — assim não parece feito. Nada se perde: a marcação usa só `load_id` e `years_loaded`, que já ficam gravados, e pode correr depois sobre cargas antigas (dedução). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

## 5. O que se mede no protótipo e o que fica para a T3.9 (pergunta e)

Factos:
- Já medido (indicativo, esta máquina): B2 inteiro ~2 min de carga, 76 s dentro do `insert_many` (script 18);
  488 MiB no disco + 95,2 MiB de índices (script 18); validador 2,6× na amostra (script 17); 3.º índice +9,2%
  (script 18); F1 2,9× mais lenta que o `insert_many` numa coleção vazia (script 20); preparação 21,3 s (script 22).
- Numa amostra deste tamanho as cargas demoram 1–2 s (script 20: 1,99 s para 32.524 documentos).
- Plano: T3.9 = carga completa com tempos, tamanhos e validação das contagens; T3.11 = índices e tamanho; T5.3 =
  consulta com e sem índice. D11 (ponto 3): o efeito dos nomes no disco "medir na T3.9".
- Regra da máquina mais fraca: 8 GB na máquina de mppc-dev; o pico de memória do carregador ainda não foi medido.

Perguntas:
20. O protótipo serve para medir tempos ou só para verificar que está certo? Que tempos fazem sentido com ~1% dos
    dados?
21. ★ O carregador mede e escreve o quê (tempo por fase, documentos por segundo, pico de memória do Python,
    tamanhos da `$collStats`)? Ficam em `resultados/23_*.txt`, na `loads`, nos dois?
22. O que fica explicitamente para a T3.9 (e para correr na máquina de mppc-dev)?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 20 | "O mais *bullet proof* e o melhor possível; eu já não sei." (pedido de proposta) | Já respondida na 2: o protótipo **verifica**; os tempos escrevem-se, mas marcados como **indicativos** (1–2 s são sobretudo custo fixo). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 21 | "O mais *bullet proof* e o melhor possível; eu já não sei." (pedido de proposta) | **Proposta do tutor:** o carregador mede sempre (é o mesmo código na T3.9, resposta 11): tempo de cada fase (conferir ficheiros/sha256, ler e converter, escrever, índices, verificações), documentos por segundo, **pico de memória** do processo (`resource`/`psutil`), e `$collStats` no fim (dados, disco, cada índice). Tudo em `resultados/23_<etiqueta>.txt`. Na `loads` só o que o validador já tem (`started_at`/`finished_at` dão a duração) — sem campos novos para tempos. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 22 | "O mais *bullet proof* e o melhor possível; eu já não sei." (pedido de proposta) | **Para a T3.9:** carga completa (1986–2023 e depois 2024) nas duas máquinas com `DUCKDB_MEMORY_LIMIT=4GB`: tempo, pico de memória, tamanhos no disco e o efeito dos nomes (D11, ponto 3); o custo das verificações com 26,3 M entradas (o `$unwind`); o script 24 (variantes de validador e índices) **também com o B2 inteiro**, porque com Portugal os números são de 1–2 s; e a retoma com o B2 inteiro (quanto custa a F1 depois de uma falha a meio). **Para a máquina de mppc-dev:** o pico de memória do carregador (regra da máquina mais fraca). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

## 6. Verificações no fim (pergunta f)

Factos:
- O manifesto traz 18 contagens esperadas: documentos; anos; `value_1000usd`, `quantity.t`, `quantity.head`,
  `quantity.number`; anos sem quantidade; flags não A por medida (4); soma de `value_1000usd`; anos repetidos;
  `countries` (221) e M49 com 3 dígitos; `items` (572) e CPC sem apóstrofo; `flags` (4).
- No MongoDB, as contagens das entradas pedem `$unwind` de `years` (288.401 em Portugal; 26.313.458 no B2 inteiro —
  o tempo no B2 inteiro não foi medido). A contagem de anos repetidos já existe no script 20
  (`$size` vs `$size` de `$setUnion`); nem o validador nem o índice único os veem (CONTEXTO).
- Recusados: num `BulkWriteError` vêm os `writeErrors` com o código — 121 = falhou a validação, 11000 = chave
  duplicada. Numa carga retomada, os 11000 são esperados (C1).
- O M49 e o CPC já são conferidos nos ficheiros (script 22) e o validador obriga o padrão (`^[0-9]{3}$`,
  `^[0-9A-Za-z.]{4,8}$`).
- D12 (ponto 10): se uma verificação falha, pára sem escrever `finished_at`; rejeitado `$nor` em cada carga.

Perguntas:
23. ★ Que contagens do manifesto se conferem no MongoDB, e que outras se acrescentam (ex.: entradas por `load_id`,
    documentos sem `load_id`, campos a `null`)?
24. ★ Um recusado 11000 numa carga retomada é uma falha? E um 121? O que conta para "0 recusados"?
25. ★ O resultado das verificações fica onde: só em `resultados/23_*.txt`, ou também na `loads` (não há campo —
    seria uma revisão do validador)?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 23 | "O mais *bullet proof* e o melhor possível; eu já não sei." (pedido de proposta) | **Proposta do tutor:** (a) **por carga** (resposta 17): as 13 contagens do manifesto que são do B2 (documentos, anos, 4 medidas, `quantity: {}`, 4 flags, soma do valor, anos repetidos); (b) **referências**: `countries` 221, `items` 572, `flags` 4, e **0 códigos órfãos** — todo o `reporter_code`/`partner_code` existe em `countries` e todo o `item_code` em `items` (o validador não vê outras coleções — D11; feito com `distinct`, sem `$lookup`); (c) **invariantes da base**: 0 anos repetidos; 0 campos `null` (`$type`); 0 entradas com `load_id` de uma carga que não existe; os 3 índices existem e o da chave é único; documentos = `docs_before` + `docs_created`; (d) **cruzada**: numa carga sem retoma, contadores do pymongo = números calculados na base. M49 e CPC não se repetem: o validador obriga o padrão. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 24 | "O mais *bullet proof* e o melhor possível; eu já não sei." (pedido de proposta) | **Sim: qualquer recusado é uma falha.** Com a resposta 8, o `insert_many` só corre com a coleção vazia → um 11000 só aparece com um duplicado no intermédio (o script 22 confere-o) ou com outra carga ao mesmo tempo; um 121 é um documento que o validador recusa. Proposta: acabar o lote, escrever no resultado o 1.º erro de cada código, e **parar sem `finished_at`** (D12, ponto 10). Retomar não resolve um 121 (o mesmo documento volta a falhar) → corrige-se a preparação e corre-se outra vez (o mesmo release e os mesmos anos → retoma com F1). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 25 | "O mais *bullet proof* e o melhor possível; eu já não sei." (pedido de proposta) | **Proposta do tutor:** `finished_at` **passa a querer dizer "terminou e as verificações bateram"** (a D12, ponto 10, já escreve `finished_at` só no fim e não o escreve se falhar) → não é preciso campo novo nem revisão. O pormenor de cada verificação vai para `resultados/23_<etiqueta>.txt`, e o script termina com código 1 quando falha (para um script ou um agendador o saberem). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

---

## Conclusão (2026-12-06)

Respostas de AlexandreAlface: 1, 2 (com a correção do tutor), 4, 9, 10, 11. Pedidas ao tutor ("o mais *bullet proof*")
e confirmadas por AlexandreAlface: 3, 7, 8, 12–25 (**propostas do tutor** — declarar na T6.2). Por confirmar com o B2
inteiro (T3.9): 5 e 6 (o carregador usa validador e índices antes da carga).

**Implementado:** `analises/23_carregar.py` (carregador, o mesmo para a T3.9) e `analises/24_variantes_carga.py`
(medições que não entram no carregador); `docs/fontes/releases.json`; validador da `loads` revisto (`reporter_code`,
`docs_before`); `psutil` no `requirements.txt`.

**Demonstração (base `faostat_trade_proto`, Portugal; `resultados/23_carregar_faostat_trade_proto.txt`):**

| Corrida | Resultado |
|---|---|
| 1986–2023 `--recomecar --falhar-depois-de 3` | falha simulada depois de 15.000 documentos; `loads` 1 sem `finished_at` (código 3) |
| 2024 | **recusada**: a carga 1 não terminou (código 2) |
| 1986–2023 | **retoma** da carga 1 com F1: 17.971 criados, 0 modificados; verificações ok; 32.971 criados no total |
| 1986–2023 | **já carregado**: nada escrito; verificações ok |
| 2024 `--conferir-estado 1986-2024_r174` | carga 2: **889 criados, 13.526 alterados** (= o previsto na secção 1); base inteira = manifesto `1986-2024_r174` (33.860 documentos, 302.816 anos) |
| 2024 | **já carregado**: verificações ok |

Teste à parte (não está no registo final): depois de apagar um documento à mão, o "já carregado" da carga 2 deu
5 verificações em FALHA e código 1 — a verificação não engole erros.

Exemplo para a apresentação (regra fixa: o de maior valor da carga 2): Portugal → Spain, *Olive oil* (261), Export —
39 anos, 2023 com `load_id` 1 e 2024 (819.843 mil USD, 128.105,7 t) com `load_id` 2.

**Para a D12:** revisão (retoma com F1; forma escolhida pelo estado da coleção; `loads` com subconjunto e
`docs_before`; "já carregado" verifica; `finished_at` = terminou e conferiu; releases conhecidos; proteções da base
`faostat_trade`). **Para a T3.9:** carga completa nas duas máquinas, script 24 com o B2 inteiro (5 e 6), custo das
verificações com 26,3 M entradas, retoma com o B2 inteiro.
