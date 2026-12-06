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
| 1 | | | |
| 2 | | | |
| 3 | | | |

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
| 4 | | | |
| 5 | | | |
| 6 | | | |
| 7 | | | |
| 8 | | | |
| 9 | | | |
| 10 | | | |
| 11 | | | |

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
| 12 | | | |
| 13 | | | |
| 14 | | | |
| 15 | | | |
| 16 | | | |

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
| 17 | | | |
| 18 | | | |
| 19 | | | |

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
| 20 | | | |
| 21 | | | |
| 22 | | | |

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
| 23 | | | |
| 24 | | | |
| 25 | | | |

---

## Conclusão

(por preencher depois das respostas: o que fica decidido, o que é proposta do tutor, o que vai para a D12)
