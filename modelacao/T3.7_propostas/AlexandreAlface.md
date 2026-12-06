# T3.7 — Proposta de AlexandreAlface: script de preparação (e o que fica pronto da carga)

Feita sem ver a proposta do outro membro (mppc-dev faz a mesma Issue em paralelo; depois o tutor compara).
Responder por palavras próprias; o tutor comenta. Ler antes: `DECISOES.md` (D2, D7, D8, D11 com a "Revisão"),
`modelacao/esquema_final.md`. Evidência nova: `analises/20_factos_preparacao.py` →
`resultados/20_factos_preparacao.txt`. Fontes novas G28–G35 em `docs/fontes/REFERENCIAS.md`: **a ler**.

**Já decidido (não se reabre aqui; se uma resposta o mudar, é uma revisão dessa decisão):**
- Esquema das 5 coleções, tipos e validadores (D11 revista; `modelacao/T3.5_propostas/AlexandreAlface_validadores.json`):
  `t` só double; inteiros int/long; `quantity: {}` sem quantidade; flag por medida só quando não é A; `load_id` em
  cada ano; *soft delete* = `removed_in_load_id`; coleções `countries`, `items`, `loads`, `flags`.
- Índices: `_id` + único `{partner_code, flow, reporter_code, item_code}` + `{reporter_code, flow}` (D10/D11).
- Carga (D2): *upsert* sobre a chave única; cada ano **substituído se existir, acrescentado se não**; valores que
  deixam de vir ficam marcados (*soft delete*); coleção `loads`. Demonstração da Fase 1: carregar 1986–2023 e fazer
  chegar 2024.
- `1000 An` × 1000 → `quantity.head` (D7); nomes, M49 e CPC só em `countries` e `items` (D8).
- Mapa das tarefas (`PLANO_FASE1.md`): T3.7 preparação → T3.8 protótipo com um subconjunto → T3.9 carga completa,
  tempos, tamanhos e contagens → T3.11 índices e tamanho.

O que já existe e se pode aproveitar: `analises/17_validacao_jsonschema.py` (documentos de `countries`, `items`,
`flags` e uma carga de teste em `loads`), `analises/18_revisao_indices_tipos.py`, parte A (Parquet → documentos B2
→ `insert_many` em lotes de 5.000, com o validador e o índice único criados antes).

---

## 1. Nome da base e da coleção B2 (pendentes da D11)

Factos:
- Bases que já existem no MongoDB local: `admin`, `config`, `local`, `mestrado` (script 20, parte D). A `mestrado`
  não é deste projeto (`CONTEXTO.md`). Os scripts de teste usam bases temporárias `t35_teste_*` e `t37_teste_*`,
  apagadas no fim.
- Nomes já decididos, em inglês: `countries`, `items` (como `item_code`), `loads` (como `load_id`), `flags`. Na
  Fase 2 a coleção C (D5: um documento por fluxo exportador + importador + produto + ano) também vai precisar de nome.
- Repositório: `bigdata-faostat-trade`; dados: FAOSTAT *Detailed Trade Matrix* (comércio agrícola bilateral).
- G28 (*Naming Restrictions*): *"Do not rely on case to distinguish between databases."* · Em Linux os nomes de
  base não podem ter `/\. "$`; em Windows também `*<>:|?` · *"Database names cannot be empty and must be less than
  64 bytes."* · *"Collection names should begin with an underscore or a letter character"* e não podem ter `$` nem
  começar por `system.`.

Perguntas:
1. Que nome dão à **base**? Porquê? (O que deve dizer: o projeto, os dados, as duas coisas?)
2. Que nome dão à **coleção B2**? Que regra seguem para que fique coerente com `countries`/`items`/`loads`/`flags`
   e se distinga da futura coleção C?
3. O nome da base fica escrito no script ou pode mudar sem mexer no código (ex.: uma variável de ambiente, como o
   `DUCKDB_MEMORY_LIMIT`)? Pensem na T3.8 (protótipo com um subconjunto) e na T3.9 (carga completa): usam a mesma base?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 1 | "Nome que faça mais sentido, FAOST talvez." | *FAOSTAT* é a base inteira da FAO (produção, preços, comércio…); nós só temos a *Detailed Trade Matrix*. Um nome só `faostat` promete mais do que tem. G28: não distinguir bases por maiúsculas/minúsculas → tudo em minúsculas. **Proposta do tutor:** `faostat_trade` — diz a fonte e o domínio, coincide com o repositório (`bigdata-faostat-trade`; `_` em vez de `-`, como nos nomes dos campos). Alternativa: `faostat_tm` (mais curta, menos clara para quem não conhece a sigla). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 2 | "Não pode ficar B2; o que faça sentido." | Cada documento é **um fluxo de comércio declarado** (declarante, parceiro, produto, sentido) ao longo dos anos. **Proposta do tutor:** `trade_flows`; a C da Fase 2 (as duas declarações do mesmo fluxo, "dados espelhados") seria `mirror_flows`. Regra: plural, inglês, `snake_case`, nome do conteúdo — como `countries`/`items`/`loads`/`flags`. Custo: a coleção `trade_flows` tem um campo `flow` (Import/Export) — lê-se "o sentido do fluxo", aceitável. Alternativa: `declarations` (sublinha que é a versão de um país, útil na Veracidade, mas menos óbvio para quem lê uma consulta). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 3 | "O que a literatura oferecer de melhor e que faça sentido com o que está a ser desenvolvido." | G33 (*The Twelve-Factor App*): *"An app's config is everything that is likely to vary between deploys"* e *"The twelve-factor app stores config in environment variables"*. O nome da base e o endereço do MongoDB variam (a tua máquina, a do mppc-dev, protótipo vs carga completa) → **variáveis de ambiente**, com valores por omissão — o mesmo que já fazemos com `DUCKDB_MEMORY_LIMIT`. **Proposta do tutor:** `MONGO_URI` (omissão `mongodb://127.0.0.1:27017`) e `MONGO_DB` (omissão `faostat_trade`); o protótipo da T3.8 corre com outra base (ex.: `MONGO_DB=faostat_trade_proto`) para não misturar com a carga completa. Ganho para a Fase 2: quando houver autenticação, a palavra-passe vai no `MONGO_URI` e não fica no código (o teste do G33: o código pode ser público *"without compromising any credentials"*). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

## 2. Um script ou dois

Factos:
- O plano separa T3.7 (preparação), T3.8 (protótipo) e T3.9 (carga completa **com medição** de tempos e tamanhos
  e validação das contagens).
- Tempos medidos no B2 inteiro (indicativos, uma corrida, máquina de AlexandreAlface):

  | Passo | Tempo | Fonte |
  |---|---:|---|
  | DuckDB: 52,4 M linhas → 26.313.458 linhas "documento + ano" (unidades lado a lado) | 2,4 s | script 20, B1 |
  | Python: agrupar essas linhas em 3.319.673 documentos (como os scripts 17 e 18) | 52,3 s | script 20, B2 |
  | Alternativa: DuckDB agrupa em listas (9,2 s) + Python só tira nulos e converte tipos (28,1 s) | 37,3 s | script 20, B3 |
  | Carga do B2 inteiro (preparação + inserção), dos quais dentro de `insert_many` | 117 s / 76 s | script 18, A |

- Um ficheiro intermédio em Parquet (fora do Git, em `dados/`) ocupa 261,7 MiB (linhas "documento + ano") ou
  202,6 MiB (documentos já agrupados); o Parquet de origem tem 404,0 MiB (script 20, B4).
- A máquina de mppc-dev tem 8 GB de RAM (Windows; `DUCKDB_MEMORY_LIMIT=4GB`) — reportado por ele.

*Acrescentado depois das respostas (2026-12-06, script 20, B5):* tipos que o Python recebe ao ler um Parquet
intermédio — sem conversão: valor `float`, `t` `float`; convertidos no DuckDB antes de escrever: valor `int`, `t`
`float` (mesmo `1.0`). JSON do Python: `{"t": 100.0, "v": 85}` volta igual; G34 (Extended JSON): o JSON simples só
representa parte dos tipos BSON. G35 (*Bulk Write Operations*): *"By default, operations are ordered and stop on the
first error."*

Perguntas:
4. **Um script** (prepara e carrega de seguida) **ou dois** (prepara → ficheiro intermédio; outro carrega e mede)?
   O que ganham e o que perdem em cada caso? Pensem em: o que a T3.9 quer medir (só a carga, ou preparação + carga);
   repetir a carga sem preparar de novo; o protótipo da T3.8; o colega a correr no Windows.
5. Se escolherem dois: o que fica no ficheiro intermédio (as linhas "documento + ano" ou os documentos já agrupados)
   e em que formato? O que tem de sobreviver à passagem pelo ficheiro (lembrem-se dos tipos: `85.0` vs `85`)?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 4 | **Dois scripts.** "Ficaria mais pesado, mas tínhamos um controlo maior dos dados, I guess." | Escolha defensável; o "controlo" concretiza-se assim: (i) a T3.9 mede **só a carga** sem misturar a preparação (no script 18 foi preciso cronometrar o `insert_many` à parte: 76 de 117 s); (ii) o ficheiro intermédio pode ser **inspecionado e conferido contra o Parquet antes** de tocar no MongoDB; (iii) repetir a carga não repete a preparação. "Mais pesado" quase não é: escrever o intermédio leva 1,8–9,2 s e ocupa 200–260 MiB em `dados/` (fora do Git). Custo real: **um passo a mais** e o risco de carregar um intermédio desatualizado (feito de outro Parquet) → o carregador deve saber de que ficheiro veio (sha256 — liga à pergunta 12). | ✔ dois scripts |
| 5 | "Não sei; meteria o correto da literatura." | Factos (script 20, B5): um Parquet **guarda o tipo de cada coluna**; sem conversão, o valor chega ao Python como `float` (vem double do Parquet de origem); **convertido no DuckDB antes de escrever** (`BIGINT`/`DOUBLE`), chega `int` no valor e `float` em `t`, mesmo quando `t` = 1.0. JSON: G34 — *"JSON can only directly represent a subset of the types supported by BSON"*; o modo *relaxed* *"can lose type information"* (só o *canonical*, com `{"$numberInt": …}`, guarda os tipos); e o mongosh lê `100.0` como int (script 18). **Proposta do tutor:** Parquet com os **documentos já agrupados e os tipos já convertidos** (202,6 MiB): a preparação decide todos os valores (apóstrofos, × 1000, tipos, flag A → nula); o carregador só faz uma coisa mecânica — **omitir os campos nulos** (um struct do Parquet tem sempre os mesmos campos; o validador recusa `null` — C4). Rejeitados: JSON (perde tipos, a não ser no modo canónico, ilegível); um ficheiro BSON com os documentos exatos (sem passo no carregador, mas ~2,2 GiB, 11× maior — dedução a partir do tamanho BSON do script 16). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

## 3. O que a preparação faz e onde (DuckDB ou Python)

Factos (script 20, parte A, salvo indicação):
- **Apóstrofos:** todas as 52.410.630 linhas têm o M49 (declarante e parceiro) e o CPC com apóstrofo à frente
  (ex.: Portugal `'620`, *Wheat* `'0111`). Estes campos não vão para o B2 (D8): só para `countries.m49` e
  `items.cpc` (221 e 572 documentos). O script 17 já os tira (`lstrip("'")`).
- **Limpo à partida:** 0 valores nulos, 0 flags nulas, 0 linhas com falha de conversão no script 01, 0 valores não
  inteiros fora das toneladas.
- **Unidades e flags** (linhas do Parquet):

  | Unidade | Linhas | A | E | I | X | Vai para |
  |---|---:|---:|---:|---:|---:|---|
  | `1000 USD` | 26.313.458 | 26.134.228 | 166.460 | 380 | 12.390 | `value_1000usd` |
  | `t` | 25.792.582 | 25.318.102 | 169.545 | 182.894 | 122.041 | `quantity.t` |
  | `An` | 200.590 | 195.105 | 82 | 1.729 | 3.674 | `quantity.head` |
  | `1000 An` | 97.634 | 94.600 | 43 | 976 | 2.015 | `quantity.head` (× 1000) |
  | `No` | 6.366 | 6.315 | 6 | 15 | 30 | `quantity.number` |

  `1000 An` × 1000 dá sempre um inteiro (0 casos não inteiros em 97.634); `An` e `1000 An` nunca aparecem no mesmo
  ano do mesmo documento (script 16).
- **Tipos:** o Parquet dá todos os valores como double; o validador `int` rejeita `85.0`; um NaN estraga o `$sum`
  (`CONTEXTO.md`, armadilhas).
- **Nulos:** um struct do DuckDB tem sempre os mesmos campos; quando falta uma medida, o campo vem a `null`. O
  validador da D11 **rejeita** `quantity.t: null`, `quantity.head: null` e `flag_value: null` (script 20, C4).
- **Onde corre hoje:** nos scripts 17 e 18, o DuckDB faz a passagem para "documento + ano" (unidades lado a lado,
  `1000 An` × 1000) e o Python faz o resto (tipos, `quantity` sem os que faltam, flags só quando não são A, agrupar).
  Tempos de cada lado: secção 2.

Perguntas:
6. Para cada passo — tirar os apóstrofos; `1000 An` → cabeças; flag só quando não é A; `float()`/`int()`;
   `quantity` sem as medidas que faltam; agrupar em documentos B2; preparar `countries`, `items`, `flags` — onde o
   fazem: no **DuckDB** (SQL) ou em **Python**? Porquê? Há algum que só possa ser feito num dos lados?
7. Hoje há 0 nulos, 0 flags novas, 0 unidades novas, 0 casos de `An` e `1000 An` no mesmo ano. Num release futuro
   pode aparecer um deles. O que deve o script fazer: **parar** com uma mensagem, **ignorar** a linha, ou deixar o
   **validador recusar** o documento? Vale o mesmo para todos?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 6 | "Em Python é melhor." | Atenção a um ponto: "tudo em Python" obriga a passar as **52,4 M linhas** do Parquet por um ciclo em Python. Não medido; dedução: muito mais lento que os 2,4 s do DuckDB e mais memória (a máquina do mppc-dev tem 8 GB). Medido: agrupar em Python 52,3 s; agrupar no DuckDB 9,2 s (+ 28,1 s de Python para tirar nulos). Os scripts 17/18 já dividem: **DuckDB** para o que é sobre colunas inteiras (apóstrofos, `1000 An` × 1000, tipos, flag A → nula, pôr as unidades lado a lado, agrupar), **Python** para o que o SQL não faz: **omitir campos nulos** (só há em Python — C4) e falar com o MongoDB. Com a proposta da 5, a preparação é quase toda SQL e o Python orquestra. **Pergunta de volta:** quando dizes Python, é "Python a orquestrar e o DuckDB a fazer o trabalho pesado" (como nos scripts 17/18) ou mesmo tudo em Python? E o porquê, nas tuas palavras, para a apresentação. | ✔ Python a orquestrar, DuckDB faz o trabalho pesado (AlexandreAlface, 2026-12-06) |
| 7 | "Deixa o validador recusar e segue caminho." | Só funciona para **um** dos casos. Lendo o código dos scripts 17/18/20 (dedução, não corrido com dados falsos — os dados sintéticos são proibidos): **flag nova** → o validador recusa (`enum`, G17) ✔; **valor nulo** → o Python falha em `int(None)` **antes** de chegar ao validador (o script pára); **unidade nova** → o SQL só apanha as unidades que conhece (`FILTER (WHERE unit = …)`): a linha **desaparece sem erro**, ninguém a recusa; **`An` e `1000 An` no mesmo ano** → o `coalesce` fica com `An` e esquece o outro **sem erro**. Ou seja, 2 dos 4 casos perdem-se em silêncio. E "segue caminho" com documentos recusados quer dizer dados em falta — só se vê se as contagens (pergunta 15) o apanharem. **Proposta do tutor:** a preparação verifica à partida o que o validador não vê (unidades conhecidas, 0 nulos, 0 `An` + `1000 An` no mesmo ano) e **pára** com uma mensagem; as flags novas ficam para o validador. Custo: 1 consulta ao Parquet (dedução: segundos, como as contagens da parte A). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

## 4. Carga inicial vs carga anual (D2): o que fica pronto já na T3.7

Factos:
- Medido com o B2 inteiro (script 15): a chegada de 2024 altera 941.016 documentos (94,5%) e cria 55.294.
- G29/G30: uma atualização pode ser um *aggregation pipeline* (estágios `$set`, `$unset`, `$replaceWith`…); com
  `upsert: true`, se nada coincide com o filtro, *"creates a new document based on the `filter` criteria and
  `update` modifications."* G31: *"write operations are atomic on the single-document level, even if modifying
  multiple values."*
- Medido numa amostra (~1% do B2 por hash da chave; MongoDB 8.0.38 com o validador e o índice único da D11;
  script 20, C2): 1986–2023 carregados com `load_id` 1 (32.524 documentos); depois 2024 com `load_id` 2
  (9.973 documentos: 9.438 já existem, 535 novos), com três formas de escrever a atualização, **cada uma corrida
  duas vezes**. Esperado no fim: 33.059 documentos, 262.871 anos.

  | Forma | 1.ª corrida | 2.ª corrida (o mesmo 2024 outra vez) |
  |---|---|---|
  | F0 `$push` com *upsert* (rejeitada na D2) | igual ao esperado; 1,0 s | **9.973 documentos com 2024 repetido**; nada recusado |
  | F1 uma atualização com pipeline: `years` = anos sem 2024 (`$filter`) + entrada nova (`$concatArrays`), *upsert* | igual ao esperado; 1,4 s | igual ao esperado; 0 modificados; 0,7 s |
  | F2 duas operações: `$pull` do ano e depois `$push` com *upsert* | igual ao esperado; 1,5 s | **535 recusados** e **535 documentos com 2024 repetido** |

  Na F2, os recusados são os 535 documentos que só têm 2024: o `$pull` deixaria `years: []` e o validador exige
  pelo menos 1 elemento; o `$push` a seguir corre na mesma (exemplo no `resultados/20_…`).
- **Carga inicial com `insert_many` corrida duas vezes** (script 20, C1): na 2.ª, os 32.524 documentos são recusados
  pelo índice único (código 11000) e a coleção fica igual. G32: com `ordered: false`, *"If `ordered` is set to `false`
  and an insert fails, the server continues inserting records."*
- **Soft delete** (script 20, C3, estado da F1): depois da carga 2 (só 2024), 252.898 das 262.871 entradas não foram
  escritas pela carga 2 (`load_id` ≠ 2) — são todas de 1986–2023; 0 são de 2024. A D2 diz: valores que deixam de vir
  são "encontrados pelas entradas que a última carga completa não tocou".
- Não medido: a carga inicial do B2 inteiro feita com a forma da carga anual (só com `insert_many`, script 18).
- *Acrescentado depois das respostas (script 20, C5):* carga inicial da amostra (32.524 documentos) numa coleção
  vazia, 3 repetições — `insert_many` 1,76 s (mediana); F1 5,05 s.

Perguntas:
8. A **carga inicial** (base vazia, 1986–2023): `insert_many` ou a mesma operação da carga anual (um só caminho no
   código)? O que ganham e o que perdem?
9. Que forma escolhem para "substituir o ano se existir, acrescentar se não" (F1, F2, outra)? Porquê?
10. O *soft delete*: que entradas pode uma carga marcar como removidas (`removed_in_load_id`)? Depende do tipo de
    release (`full`/`revision`/`partial`, D3) e dos anos que a carga traz (`years_loaded`)?
11. O que fica pronto **já na T3.7** e o que fica para depois: só a carga inicial; também a chegada de 2024; também
    o *soft delete* (que hoje não tem nenhum caso real — só há um release)? Se fica para depois, em que tarefa?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 8 | "O que a literatura disser que for melhor para o nosso caso." | Medido (script 20, C5; amostra de 32.524 documentos, coleção vazia, 3 repetições): `insert_many` **1,76 s**; a forma da carga anual (F1, *upsert* com pipeline) **5,05 s** — 2,9× mais lenta (cada *upsert* procura primeiro o documento pelo índice único — G10). B2 inteiro com `insert_many`: 76 s dentro do insert (script 18); com F1: não medido. Repetir o `insert_many` é seguro: o índice único recusa tudo (C1; G32: com `ordered: false` continua). **Proposta do tutor:** `insert_many` quando a coleção está vazia (carga inicial), F1 nas outras cargas. Custo: dois caminhos no código, e a T3.9 tem de dizer qual mediu. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 9 | "O que a literatura disser que for melhor para substituir." | **Proposta do tutor: F1** (uma atualização com pipeline: `$filter` tira o ano, `$concatArrays` acrescenta o novo, *upsert*). Porquê, em três factos: (1) **única das três que dá o resultado certo quando corre duas vezes** (2.ª corrida: 0 modificados; F0 duplica 9.973 anos, F2 duplica 535 — C2); (2) **uma só operação por documento**, logo atómica (G31: *"atomic on the single-document level"*) — na F2 há um momento em que o documento está sem o ano, e quando é o único ano o validador recusa o `$pull` (`minItems`); (3) é a forma documentada de mudar um array a partir do seu valor atual (G29, exemplo com `$concatArrays`; G30: o `update` pode ser um pipeline, também com `upsert`). Frase para a apresentação: *"Cada ano é substituído numa só operação atómica, por isso repetir uma carga não duplica nada."* | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 10 | "Depende dos dois, penso eu." | Certo, e o C3 mostra porquê: depois da carga de 2024, **252.898** entradas (todas as de 1986–2023) não foram escritas por ela; uma regra "não tocada pela última carga" sem limite de anos marcava-as todas como removidas. Regra completa (proposta do tutor): uma carga só marca entradas **dos anos que traz** (`years_loaded`) **que ela não escreveu**, e **só se o release for `full`** (um `full` traz tudo desses anos; um `partial` ou `revision` pode trazer só uma parte — D3 — e a ausência não quer dizer remoção). **Pergunta de volta:** concordas que `revision` não marca? | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 11 | "O que tínhamos planeado? Só o essencial." | Planeado: T3.7 = **script de preparação** ("tirar apóstrofos, converter `1000 An`, agrupar em B2" — Issue #19); T3.8 protótipo com um subconjunto; T3.9 carga completa com medição; D2: a demonstração da Fase 1 é carregar 1986–2023 e fazer chegar 2024. Com dois scripts (4), o essencial da T3.7 é: **o script de preparação** (B2 + `countries`/`items`/`flags`), com opções para escolher os anos (1986–2023 / 2024) e um subconjunto (T3.8), e as verificações do intermédio contra o Parquet (15). O carregador (`insert_many` + F1 + `loads`) → T3.8/T3.9. O *soft delete* não tem nenhum caso real (só há um release): fica a regra (10) e a demonstração pode ser o **"D" do CRUD (T3.12)** — proposta do tutor. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

## 5. Correr duas vezes (idempotência) e o registo em `loads`

Factos:
- Segundas corridas medidas: secção 4 (C1, F0, F1, F2).
- Na F1, a 2.ª corrida deu **0 documentos modificados** porque os valores escritos eram iguais, incluindo o
  `load_id` (2 nas duas corridas). Dedução (não medido): se a 2.ª corrida usasse outro `load_id`, todas as entradas
  de 2024 mudariam.
- Campos da `loads` (D11): `_id` int (= `years.load_id`), `release` (Date), `release_type`, `years_loaded`,
  `started_at`, `finished_at` (sem ele = carga que não terminou), `source_files` (`file`, `sha256`), `rows_read`,
  `docs_created`, `docs_updated`, `entries_removed`. Os sha256 dos zips já estão em `docs/fontes/sha256_zips_faostat.txt`.
- G31: cada escrita é atómica num documento, não no conjunto. Dedução: uma carga que pára a meio deixa uns
  documentos com o ano novo e outros sem ele.

Perguntas:
12. Se o script corre **duas vezes com o mesmo release e os mesmos anos**, o que deve acontecer: recusar ("já
    carregado"), repetir com um `load_id` novo, ou repetir com o mesmo `load_id`? Como sabe o script que já correu?
13. Se a carga **parar a meio** (ex.: falta de memória no Windows): como se sabe depois, e como se retoma?
14. Quando se escreve o documento em `loads` (no início, no fim, nos dois) e de onde vem o seu `_id`?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 12 | "Deveríamos verificar se é o mesmo, para não gastar recursos a meter o que já estava lá." | Bom critério. Como se sabe que "é o mesmo": a `loads` já guarda `source_files` (`file`, `sha256`) e `years_loaded` (D11). Regra (proposta do tutor): se já existe uma carga **terminada** (com `finished_at`) com o mesmo sha256 e os mesmos anos → o script pára com "já carregado (load_id N)". Nota: mesmo sem esta verificação a F1 não estragava nada (2.ª corrida: 0 modificados — C2); a verificação poupa tempo e evita um `load_id` novo sem dados novos. | ✔ confirmado (AlexandreAlface, 2026-12-06) |
| 13 | "Guardar o modelo que estávamos a carregar com um campo que nunca varia." | Interpretação do tutor: guardar na `loads` **o que se estava a carregar** com um identificador que não muda para o mesmo ficheiro — o **sha256** (já previsto). Junta-se com a D11: uma carga com `started_at` e **sem `finished_at`** é uma carga que parou. Retomar = **correr de novo com o mesmo `load_id`**: a F1 é idempotente (C2) e o `insert_many` com `ordered: false` recusa os que já entraram e continua com os outros (C1, G32). Pergunta de volta: era isto que querias dizer? | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 14 | "Não sei." | **Proposta do tutor:** escrever **no início** (`_id`, `release`, `release_type`, `years_loaded`, `source_files`, `started_at`; sem `finished_at`) e completar **no fim** (`finished_at` + contagens). Só assim a 13 funciona: uma carga que parou deixa o rasto. `_id` = maior `_id` + 1; se houver uma carga **não terminada** com o mesmo sha256, reutiliza o `_id` dela (retoma). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

## 6. Verificações no fim

Factos — números de referência do Parquet (scripts 12, 16 e 20):
- 3.319.673 documentos; 26.313.458 anos (todos com `value_1000usd`); `quantity.t` em 25.792.582; `quantity.head`
  em 298.224 (200.590 `An` + 97.634 `1000 An`); `quantity.number` em 6.366.
- Flags não A por medida: valor 179.230; t 474.480; cabeças 8.519; `No` 51 (soma das colunas E, I, X da secção 3).
- Com `validationLevel: "strict"` e `validationAction: "error"`, um documento inválido não entra; `{$nor:
  [<validador>]}` encontra os que não cumprem (G18) — por exemplo, os que já lá estavam antes de um `collMod`.
- O índice único impede um segundo documento com a mesma chave (C1). **Nem o validador nem o índice impedem um ano
  repetido dentro de `years`** (F0 e F2 da secção 4 — aceites); a D11 já o dizia ("→ verificações da carga").
- Script 18: B2 inteiro carregado com 0 rejeitados pelo validador e pelo índice único.

Perguntas:
15. Que verificações faz o script no fim (contagens contra o Parquet — quais; anos repetidos; `$nor`; índice único;
    outras)? Quais são da T3.7 e quais ficam para a T3.9?
16. Se uma verificação falha, o que faz o script: pára com erro, regista em `loads`, as duas?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 15 | "Verificações que sejam mesmo necessárias para evitar problemas!" | Proposta do tutor — só as que apanham um problema real, cada uma com o seu: (a) **nº de documentos e de anos** vs Parquet (3.319.673 / 26.313.458) → documentos perdidos ou recusados; (b) **nº de cada medida e de flags não A por medida** → uma medida ou flag perdida na preparação passaria por A (a D11, revisão ponto 1, exige-o); (c) **0 anos repetidos** → o validador e o índice não o veem (C2); (d) **0 recusados** pelo validador/índice → já vem no resultado do `insert_many`/`bulk_write`. Na T3.7 (preparação): (a) e (b) no ficheiro intermédio. Na T3.9 (carga): (a)–(d) no MongoDB. Rejeitado: `$nor` em todas as cargas — com `strict` + `error` um inválido não entra; só serve depois de um `collMod` (G18). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 16 | **As duas.** | De acordo: parar evita continuar com dados errados; registar deixa prova. Problema: a `loads` não tem campo para isso — o validador da D11 tem `additionalProperties: false` e os campos são `_id`, `release`, `release_type`, `years_loaded`, `started_at`, `finished_at`, `source_files`, `rows_read`, `docs_created`, `docs_updated`, `entries_removed`. Registar falhas obriga a um campo novo (ex.: `checks: [{name, expected, found}]`) → **revisão da D11** (validador). Alternativa sem revisão: parar **sem** escrever `finished_at` (a carga fica "não terminada") e mostrar a falha no ecrã/log. | ✔ **só parar sem `finished_at`** (AlexandreAlface, 2026-12-06): sem revisão da D11 |

---

## Conclusão (2026-12-06)

*Revisão depois da comparação (`comparacao.md`):* o intermédio passa a ser a **V3** — documentos agrupados no DuckDB
**sem ordenar os anos** dentro de cada documento (com `ORDER BY` falha por falta de memória com 4 GB, achado de
mppc-dev; script 21). D12 decidida pelo grupo.

Confirmado por AlexandreAlface (as propostas do tutor ficam marcadas como tal; declarar na T6.2). **Falta comparar com
a proposta paralela de mppc-dev** antes de ser decisão do grupo (D12, "em análise").

- **Nomes:** base `faostat_trade`, coleção B2 `trade_flows` (C na Fase 2: `mirror_flows`); `MONGO_URI` e `MONGO_DB`
  em variáveis de ambiente (G33); o protótipo usa outra base.
- **Dois scripts:** preparação (T3.7) → Parquet intermédio com os documentos agrupados e os tipos convertidos
  (flag A → nula); carregador (T3.8/T3.9) só omite os campos nulos e escreve.
- **Onde:** DuckDB faz o trabalho pesado (apóstrofos, `1000 An` × 1000, tipos, flags, agrupar); Python orquestra,
  omite nulos e fala com o MongoDB.
- **Dados inesperados:** a preparação pára se houver unidade desconhecida, valor nulo ou `An` + `1000 An` no mesmo
  ano; flags novas ficam para o validador.
- **Carga:** `insert_many` com a coleção vazia; senão F1 (pipeline `$filter` + `$concatArrays`, *upsert*).
- **Soft delete:** só um release `full`, só nos anos que traz, só nas entradas que não escreveu; código e demonstração
  na T3.12 (o "D" do CRUD).
- **`loads`:** escreve-se no início e completa-se no fim; carga terminada com o mesmo sha256 e anos → não carrega;
  carga não terminada → corre de novo com o mesmo `load_id` (idempotente).
- **Verificações:** contagens de documentos e anos, de cada medida e das flags não A (intermédio na T3.7, MongoDB na
  T3.9); 0 anos repetidos; 0 recusados. Se falhar: pára sem escrever `finished_at` (a carga fica "não terminada"; sem revisão da D11) (16).
