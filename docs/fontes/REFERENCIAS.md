# Referências e fontes consultadas

Todas as fontes usadas (ou consultadas) ao longo do projeto, para a bibliografia do relatório (regra 4 do enunciado).
Cada entrada: ID (para citar no `DECISOES.md`), referência, URL, data de acesso, para que serviu, estado.

Estados: **a ler** (encontrada, ainda não lida na íntegra) · **verificada** (lida pelo grupo; o conteúdo usado confere)
· **não usada** (consultada e posta de parte, com o motivo).

> Regra: uma fonte só entra no relatório com estado **verificada**. Resultados de pesquisa ou resumos de IA não contam como leitura.

## Dados

| ID | Referência | URL / local | Acesso | Para que serviu | Estado |
|---|---|---|---|---|---|
| D1 | FAO (2025). FAOSTAT — Detailed Trade Matrix (TM), release de 23/12/2025 (publicação, D3; ficheiros dos zips com data de 18/12/2025). | Bulk download FAOSTAT; ficheiros em `dados/brutos/zips-originais/` (sha256 em `sha256_zips_faostat.txt`) | 2026-11-21 (download) | Dataset do projeto | verificada |
| D2 | FAO (2015). Detailed Trade Matrix — notas metodológicas (TM_e.pdf, 1 página). | `docs/fontes/TM_e.pdf` | — | FOB/CIF (fator 12%, intervalo 10–35%), dados não reconciliados e motivos, arredondamento à tonelada | verificada |
| D3 | FAOSTAT — histórico de atualizações (*Update History — Detailed trade matrix*, 1 página, 2015–2025). | `docs/fontes/FAOSTAT_history_updates.pdf` | — | Releases / Velocidade (D2): `full` em dezembro todos os anos desde 2020 (dois em 2020 e 2023); `revision`/`partial` em alguns anos | verificada (AlexandreAlface, 2026-12-05) |

## Métodos e indicadores

| ID | Referência | URL | Acesso | Para que serviu | Estado |
|---|---|---|---|---|---|
| M1 | Balassa, B. (1965). Trade Liberalisation and "Revealed" Comparative Advantage. *The Manchester School*, 33(2), 99–123. | (obter via b-on / biblioteca) | — | Definição original do índice RCA (P2) | verificada (grupo, 2026-12-01) — confirmar volume/páginas na b-on |
| M2 | World Bank — WITS, *Trade Indicators* (fórmula do RCA). | https://wits.worldbank.org/wits/wits/witshelp/Content/Utilities/e1.trade_indicators.htm | 2026-12-01 | Fórmula RCA = (x_ij / X_it) / (x_wj / X_wt); RCA > 1 = vantagem revelada (P2) | verificada (grupo, 2026-12-01) |
| M3 | Wikipedia — *Revealed comparative advantage*. | https://en.wikipedia.org/wiki/Revealed_comparative_advantage | 2026-12-01 | Ponto de partida; variantes (ex.: RSCA simétrico). Não citar como fonte primária | verificada (grupo, 2026-12-01) |
| M4 | World Bank Blogs, The Trade Post — *Does your country export what it should?* | https://blogs.worldbank.org/en/trade/does-your-country-export-what-it-should | 2026-12-01 | Uso do RCA na prática | verificada (grupo, 2026-12-01) |
| M5 | UNCTADstat — RCA Radar. | https://unctadstat.unctad.org/EN/RcaRadar.html | 2026-12-01 | Exemplo institucional de RCA | verificada (grupo, 2026-12-01) |
| M6 | FAO, UNSD & ITC (2019). *Trade data processing and validation methodology — Part: UN Comtrade* (joint paper). | https://comtradeapi.un.org/files/v1/app/wiki/UNSD_Method_trade_data_processing_v6-17_Jun_2019.pdf | 2026-12-05 | Critério de valores extremos para os alertas de qualidade (D2, Fase 2): valor unitário (valor/quantidade) dos fluxos de cada declarante por produto e sentido **agregados ao parceiro Mundo**, comparado com um valor unitário padrão (SUV = mediana dos países declarantes no ano anterior, sem extremos), intervalo SUV ×100 / ÷100 (pp. 5–6); extremos: mediana de 0,099% (quantidades) entre conjuntos de dados, com grande dispersão (p. 5, fig. 1 p. 6) | a ler |

## MongoDB — modelação

| ID | Referência | URL | Acesso | Para que serviu | Estado |
|---|---|---|---|---|---|
| G1 | Coupal, D. & Alger, K. (2019). *Building with Patterns: The Extended Reference Pattern*. MongoDB Blog. | https://mongodb.com/blog/post/building-with-patterns-the-extended-reference-pattern | 2026-12-01 | Embeber vs referenciar nomes de países/produtos (D5, pergunta 5 da ficha) | verificada (grupo, 2026-12-01) |
| G2 | MongoDB University — *Schema Design Patterns and Antipatterns* (aplicar padrões). | https://learn.mongodb.com/learn/course/schema-design-patterns-and-antipatterns/schema-design-patterns-and-anti-patterns/apply-schema-design-patterns?page=7 | 2026-12-01 | Aplicar o padrão a dados existentes com aggregation pipeline | verificada (grupo, 2026-12-01) |
| G3 | MongoDB Manual — *Change Streams* (disponibilidade: só replica sets e sharded clusters). | https://www.mongodb.com/docs/manual/changeStreams/ | 2026-12-05 | Restrição da D2: implementação da Velocidade com Change Streams só na Fase 2 | verificada (AlexandreAlface, 2026-12-05) |
| G4 | MongoDB Manual — *Compound Indexes* (regra do prefixo / *Index Prefixes*). | https://www.mongodb.com/docs/manual/core/indexes/index-types/index-compound/ | 2026-12-05 | Ordem dos campos no índice composto `{partner_code, sentido}` (D10) | verificada (grupo, 2026-12-05) |
| G5 | MongoDB Manual — *Multikey Indexes* (índices sobre campos de lista / array). | https://www.mongodb.com/docs/manual/core/indexes/index-types/index-multikey/ | 2026-12-05 | Índice candidato sobre `anos.year` e custo em memória (D10) | verificada (grupo, 2026-12-05) |
| G6 | MongoDB Manual — *Documents* (secções *The _id Field*, *Field Names*, *Field Order in Queries*). | https://www.mongodb.com/docs/manual/core/document/ | 2026-12-05 | T3.5, `_id`: índice único criado por omissão; imutável; qualquer tipo exceto array, regex, undefined; na comparação de documentos a ordem dos campos conta (`{a: 1, b: 1}` ≠ `{b: 1, a: 1}`) | verificada (grupo, 2026-12-05) |
| G7 | MongoDB Manual — *BSON Types* (ObjectId, Date, tipos numéricos e aliases). | https://www.mongodb.com/docs/manual/reference/bson-types/ | 2026-12-05 | T3.5, tipos: ObjectId = 12 bytes com 4 bytes de data de criação (`getTimestamp()`); Date = inteiro de 64 bits, ms desde 1970 (UTC); aliases `int`, `long`, `double`, `decimal`; `number` (no `$type`) apanha os quatro | verificada (grupo, 2026-12-05) |
| G8 | MongoDB Manual — *$jsonSchema* (palavras-chave e omissões), *Specify Validation Level*, *Handle Invalid Documents*. | https://www.mongodb.com/docs/manual/reference/operator/query/jsonSchema/ · https://www.mongodb.com/docs/manual/core/schema-validation/specify-validation-level/ · https://www.mongodb.com/docs/manual/core/schema-validation/handle-invalid-documents/ | 2026-12-05 | T3.5, validação: palavras-chave (`bsonType`, `required`, `enum`, `minimum`, `additionalProperties` — por omissão `true` …); omissões (`$ref`, `format`, `default`, tipo `integer`); `validationLevel` `strict` (omissão) / `moderate`; `validationAction` `error` (omissão) / `warn` | verificada (grupo, 2026-12-05) |
| G9 | MongoDB Manual — *WiredTiger Storage Engine* (compressão e memória). | https://www.mongodb.com/docs/manual/core/wiredtiger/ | 2026-12-05 | T3.5, custo dos nomes dos campos: coleções comprimidas com snappy e índices com *prefix compression* em disco; na cache interna os dados da coleção estão **descomprimidos** | verificada (grupo, 2026-12-05) |
| G10 | MongoDB Manual — *db.collection.updateOne()* (opção `upsert`). | https://www.mongodb.com/docs/manual/reference/method/db.collection.updateOne/ | 2026-12-05 | T3.5/D2: `upsert: true` cria um documento novo a partir do filtro e da atualização quando nenhum coincide; *"To avoid multiple upserts, ensure that the `filter` field(s) are uniquely indexed."* (parâmetro `upsert`) | verificada (grupo, 2026-12-05) |
| G11 | MongoDB Manual — *Unique Indexes* (índice único composto). | https://www.mongodb.com/docs/manual/core/index-unique/ | 2026-12-05 | T3.5, chave única da D10: *"A unique compound index ensures that any given combination of the index key values appears at most once."* A página não diz se a ordem dos campos conta para a unicidade | verificada (grupo, 2026-12-05) |
| G12 | MongoDB Manual — *$sum (aggregation accumulator)* (valores não numéricos ou inexistentes). | https://www.mongodb.com/docs/manual/reference/operator/aggregation/sum/ | 2026-12-05 | T3.5, ano sem quantidade: *"`$sum` ignores the non-numeric values and returns the sum of the numeric values."* | verificada (grupo, 2026-12-05) |
| G13 | MongoDB Manual — *Indexes* (introdução). | https://www.mongodb.com/docs/manual/indexes/ | 2026-12-05 | T3.5/T3.11, custo de cada índice: *"adding an index has negative performance impact for write operations"*; *"each insert must also update any indexes"* | verificada (grupo, 2026-12-05) |
| G14 | MongoDB Manual — *Schema Validation* (visão geral) e *Specify Validation Level*. | https://www.mongodb.com/docs/manual/core/schema-validation/ · https://www.mongodb.com/docs/manual/core/schema-validation/specify-validation-level/ | 2026-12-05 | T3.5, quando validar: *"Schema validation is most useful for an established application with a defined data structure."*; com `strict` valida inserções e atualizações; *"MongoDB does not retroactively check that existing documents in the collection pass the validator."* | verificada (grupo, 2026-12-05) |
| G15 | MongoDB Manual — *Specify JSON Schema Validation* e *Tips for JSON Schema Validation*. | https://www.mongodb.com/docs/manual/core/schema-validation/specify-json-schema/ · https://www.mongodb.com/docs/manual/core/schema-validation/specify-json-schema/json-schema-tips/ | 2026-12-05 | T3.5, forma dos validadores: o MongoDB implementa o *draft 4* do JSON Schema com diferenças (sem `integer`, com `bsonType`); `title`/`description` para explicar regras; com `additionalProperties: false` *"you must include the `_id` field in your `properties` object"*; *"`null` field values are not the same as missing fields"* | verificada (grupo, 2026-12-05) |
| G16 | MongoDB Manual — *Bypass Schema Validation*. | https://www.mongodb.com/docs/manual/core/schema-validation/bypass-document-validation/ | 2026-12-05 | T3.5 (não usado) e T5.2: contornar a validação é por operação e exige a ação `bypassDocumentValidation` (papéis `dbAdmin` e `restore`) — relevante para `mongorestore` | verificada (grupo, 2026-12-05) |
| G17 | MongoDB Manual — *Modify Schema Validation*. | https://www.mongodb.com/docs/manual/core/schema-validation/update-schema-validation/ | 2026-12-05 | T3.5, mudar o validador (ex.: código de flag novo): *"use the collMod command"*; *"documents inserted before the validation change may no longer be valid"* — não são revalidados | verificada (grupo, 2026-12-05) |
| G18 | MongoDB Manual — *Query for and Modify Valid or Invalid Documents*. | https://www.mongodb.com/docs/manual/core/schema-validation/use-json-schema-query-conditions/ | 2026-12-05 | T3.5/T3.9, verificar a base depois de mudar o validador: `db.coll.find({ $nor: [ { $jsonSchema: … } ] })` encontra os documentos que não cumprem | verificada (grupo, 2026-12-05) |
| G19 | Alger, K. W. & Coupal, D. (2019). *Building with Patterns: The Schema Versioning Pattern*. MongoDB Blog. | https://www.mongodb.com/blog/post/building-with-patterns-the-schema-versioning-pattern | 2026-12-05 | T3.5, alternativa considerada e não proposta: campo de versão do esquema por documento, para conviver com formas diferentes (*"takes advantage of MongoDB's support for differently shaped documents"*) | verificada (grupo, 2026-12-05) |
| G20 | MongoDB Shell — *Data Types* (mongosh: Int32, Double, Long). | https://www.mongodb.com/docs/mongodb-shell/reference/data-types/ | 2026-12-05 | Revisão da T3.5, ponto 6: no mongosh um número sem parte decimal fica `Int32` (*"If field's value is a number that can be converted to a 32-bit integer, `mongosh` will store it as `Int32`. If not, `mongosh` defaults to storing the number as a `Double`"*); `Double()` força double — confirmado no script 18, parte E | a ler |
| G21 | MongoDB Manual — *Comparison/Sort Order*. | https://www.mongodb.com/docs/manual/reference/bson-type-comparison-order/ | 2026-12-05 | Revisão da T3.5, ponto 6: misturar int e double num campo não muda filtros nem ordenação (*"all numeric types are considered equivalent in comparisons"*) | a ler |
| G22 | MongoDB Manual — *Model Monetary Data*. | https://www.mongodb.com/docs/manual/tutorial/model-monetary-data/ | 2026-12-05 | Revisão da T3.5, ponto 6: o double aproxima frações decimais (*"unable to represent exact decimal fractions and requires some degree of approximation"*); alternativas: `decimal128` ou *scale factor* (inteiro × potência de 10) — o `value_1000usd` inteiro já é um *scale factor* | a ler |
| G23 | MongoDB Manual — *Schema Validation* (visão geral, "When to Use Schema Validation"). | https://www.mongodb.com/docs/manual/core/schema-validation/ | 2026-12-05 | Revisão da T3.5, ponto 6: um só tipo por campo (*"Consistent types prevent unexpected values in connecting applications."*; *"use schema validation to prevent unintended schema changes and data type errors"*) | a ler |
| G24 | MongoDB Manual — *Specify Validation With Query Operators*. | https://www.mongodb.com/docs/manual/core/schema-validation/specify-query-expression-rules/ | 2026-12-05 | Revisão da T3.5, ponto 6: juntar `$jsonSchema` e `$expr` no mesmo validador (*"You can combine query operator validation with JSON Schema validation."*); proibidos no validador: `$expr` com `$function`, `$near`, `$nearSphere`, `$text`, `$where` | a ler |
| G25 | MongoDB Manual — *Variables in Aggregation Expressions* (`$$NOW`). | https://www.mongodb.com/docs/manual/reference/aggregation-variables/ | 2026-12-05 | Revisão da T3.5, ponto 6: ano máximo dinâmico (*"A variable that returns the current datetime value."*) | a ler |
| G26 | Python Software Foundation — *Floating-Point Arithmetic: Issues and Limitations* (tutorial do Python 3). | https://docs.python.org/3/tutorial/floatingpoint.html | 2026-12-05 | Revisão da T3.5, ponto 6: as toneladas com 2 casas são aproximadas em binário (*"most decimal fractions cannot be represented exactly as binary fractions"*), mas `repr()` devolve o texto mais curto que dá o mesmo double (`eval(repr(x)) == x`) — explica a medição do script 16 (o double reproduz o texto nas 52,4 M linhas) | a ler |
| G27 | BSON Specification v1.1. | https://bsonspec.org/spec.html | 2026-12-05 | Revisão da T3.5, ponto 6: tamanhos — double 8 bytes (IEEE 754 binary64), int32 4, int64 8, decimal128 16 | a ler |

## Enunciado e regras

| ID | Referência | Local | Para que serviu | Estado |
|---|---|---|---|---|
| E1 | Brito, I. S. S. Enunciado do trabalho da UC de Big Data (IPBeja/ESTIG), 2026. | `docs/enunciado/ProjetoBigData2026.pdf` | Requisitos e critérios | verificada |
| E2 | Zagalo, N. (2026). Estudar com IA na UA: usar, verificar, assumir. | https://www.ua.pt/pt/inovacaopedagogica/comofazer (citado no enunciado) | Regras de uso de IA | a ler |

## Afirmações consultadas e não usadas

Texto colado na conversa de 2026-11-30 (origem: outra ferramenta, com citações truncadas — "gide", "epthinktank", "+2").
Nenhuma destas afirmações foi verificada; os casos foram postos de parte na D1.

| Afirmação | Motivo de não uso |
|---|---|
| Exportações agroalimentares da UE para a Rússia −43% (ago/2014–jun/2015), atribuída ao Parlamento Europeu | Fonte original não identificada; caso abandonado |
| Quota da Austrália nas importações chinesas de vinho: 27,46% (2020) → 0,14% (1.º sem. 2023) | Fonte original não identificada; caso abandonado |
| Índia: proibição de exportação de arroz branco não-basmati (20/07/2023), levantada em set/2024 com preço mínimo de 490 USD/t | Fonte original não identificada; caso abandonado |
| Importações chinesas de carne de porco projetadas em 3,7 Mt em 2020 (USDA) | Fonte original não identificada; caso abandonado |
