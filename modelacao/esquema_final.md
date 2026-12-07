# Esquema final (D11): tipo de cada campo e uso em P1, P2 e P3

Documento para revisão do grupo (pedido por AlexandreAlface, 2026-12-05; redigido pelo tutor, IA; atualizado no mesmo
dia com a revisão de mppc-dev — D11, "Revisão"). Junta num só
sítio o que cada campo é, de onde vem e para que serve em cada pergunta.
**Fontes de verdade:** decisões e porquês → `DECISOES.md`, D11 (e revisões da D2, D7 e D10); tipos exatos →
`modelacao/T3.5_propostas/AlexandreAlface_validadores.json`; números → `resultados/13_*`, `16_*`, `17_*`, `18_*` e `19_*`.
Se este documento e essas fontes divergirem, valem as fontes.
**Atualizado em 2026-12-06 (depois da T3.9):** campos `reporter_code` e `docs_before` da `loads` (T3.8), `source_files`
(zips + Parquet + intermédios, release em `docs/fontes/releases.json`), compressor zstd na `trade_flows` (T3.9) e
tamanhos da carga completa (`resultados/23_carregar_faostat_trade.txt`).

---

## 1. Coleção principal (B2): um documento por declarante + parceiro + produto + sentido

Exemplo com números reais (Afeganistão importa da Argentina bagaço de oleaginosas):

```json
{ "_id": ObjectId("…"),
  "reporter_code": 2, "partner_code": 9, "item_code": 341, "flow": "Import",
  "years": [ { "year": 2017, "quantity": { "t": 463.11 },  "value_1000usd": 85,  "load_id": 1 },
             { "year": 2019, "quantity": { "t": 1192.62 }, "value_1000usd": 217, "load_id": 1 } ] }
```

### 1.1 Tipo, origem e valores de cada campo

| Campo | Tipo BSON | Obrigatório | De onde vem (CSV da FAO) | Valores medidos (script 16, salvo indicação) |
|---|---|---|---|---|
| `_id` | objectId | sim | gerado pelo MongoDB | — |
| `reporter_code` | int (1–4999) | sim | *Reporter Country Code* | 195 países; máx. 299 |
| `partner_code` | int (1–4999) | sim | *Partner Country Code* | 220 países; máx. 299 |
| `item_code` | int (≥ 1) | sim | *Item Code* | 558 produtos com dados; máx. 1296 |
| `flow` | string: `"Import"` ou `"Export"` | sim | 1.ª palavra de *Element* | Import = declarado pelo importador (CIF); Export = pelo exportador (FOB) |
| `years` | array (≥ 1 elemento, sem ordem obrigatória) | sim | uma entrada por ano com dados | 1 a 39 anos por documento; média 7,93 |
| `years.year` | int (≥ 1986, ≤ ano atual — `$$NOW`, dinâmico) | sim | *Year* | 1986–2024; 2024 incompleto |
| `years.quantity` | object; `{}` quando não há quantidade | sim | — | 318.128 anos (1,2%) sem quantidade |
| `years.quantity.t` | **só** double (≥ 0) | não | *Value* com *Unit* = `t` | 39,6% não inteiros, no máximo 2 casas; máx. 2.579.549.000 |
| `years.quantity.head` | int ou long (≥ 0) | não | *Value* com *Unit* = `An`, ou `1000 An` × 1000 | todos inteiros; máx. 871.686.800 (40,6% do limite do int32 — script 19); 18 produtos (animais vivos) |
| `years.quantity.number` | int ou long (≥ 0) | não | *Value* com *Unit* = `No` | só *Bees* (1181): 6.366 anos; máx. 196.483.761 |
| `years.value_1000usd` | int ou long (≥ 0) | sim | *Value* com *Unit* = `1000 USD` | **todos** os 26,3 M anos têm valor; todos inteiros; máx. 40.954.090 |
| `years.flag_value` | string `E`/`I`/`X`; **ausente = A** | não | *Flag* da linha do valor | não A em 0,68% dos valores |
| `years.flag_t` | string `E`/`I`/`X`; ausente = A | não | *Flag* da linha das toneladas | não A em 1,84% das toneladas (I: 0,709%) |
| `years.flag_head` | string `E`/`I`/`X`; ausente = A | não | *Flag* da linha das cabeças | não A em 2,86% |
| `years.flag_number` | string `E`/`I`/`X`; ausente = A | não | *Flag* da linha `No` | não A em 0,80% |
| `years.load_id` | int (≥ 1) | sim | escrito pela carga (= `loads._id`) | — |
| `years.removed_in_load_id` | int (≥ 1); **ausente = valor em vigor** | não | escrito pela carga (*soft delete*; = `loads._id` da carga que deixou de trazer o valor) | hoje nenhum (só há um release: a regra marca 0 nas 4 cargas reais — script 27); demonstrado com uma carga simulada (T3.12) |

Regras que os tipos não mostram:
- **Zero ≠ ausência:** quantidade zero é `{"t": 0}`; sem quantidade é `{}`. Nunca gravar 0 nem NaN no lugar de uma
  falta (um NaN faz o `$sum` dar NaN — script 16, parte H).
- **Nunca somar unidades diferentes:** `t`, `head` e `number` somam-se cada um por si.
- **Um só tipo por campo:** `t` só double; os inteiros int ou long (o pymongo escolhe: long só acima de
  2.147.483.647 — hoje nenhum). **Na escrita:** Python `float()` em `t` e `int()` nos inteiros; mongosh `Double(100)`
  em `t` (o mongosh grava `100.0` como int) e `Long("…")` acima do limite (script 18, parte E).
- **Índices:** `_id` (automático) + único `{partner_code, flow, reporter_code, item_code}` + `{reporter_code, flow}`
  (D11 revista) + **`{flow, item_code}`** (T3.11, para a P1), criados pelo carregador antes da carga (confirmado com o
  B2 inteiro na T3.9). Rejeitados na T3.11: `{years.year}` e `{years.load_id}` (script 26; D10).
- **Entradas marcadas (*soft delete*) nas consultas** (T3.12, D11 revista): filtrar **por entrada** —
  `years: {$elemMatch: {…, removed_in_load_id: {$exists: false}}}`, ou `{"years.removed_in_load_id": {$exists: false}}` só
  **depois** de um `$unwind`. No documento, esse filtro exclui o fluxo inteiro quando um só ano está marcado (script 27:
  0 documentos em vez de 1). Um fluxo existe se tiver algum ano em vigor.
- **Janela de anos nas consultas:** sempre `years: {$elemMatch: {year: {$gte: a, $lte: b}}}` — sem `$elemMatch` cada
  limite pode ser cumprido por um ano diferente (P1 de cereais: +354 documentos errados; script 26, G44).
- **Compressor:** a `trade_flows` é criada com **zstd** (D11, revisão T3.9): 465,1 MiB no disco em vez de 802,4 com
  snappy; base `faostat_trade` com 604,7 MiB de disco + índices (T3.9); **607,3 MiB** com o 4.º índice `flow_item` (T3.11,
  `resultados/26_indices_faostat_trade_inventario.txt`).

### 1.2 O que cada pergunta faz com cada campo

Papéis: **filtro** (escolhe documentos ou anos), **agrupa** (o que varia no resultado), **soma** (o número
calculado), **fim** (só para mostrar o resultado), **—** (não usado).

| Campo | P1 · Pandemia | P2 · Nichos de Portugal | P3 · Rússia segundo os parceiros |
|---|---|---|---|
| `reporter_code` | filtro + agrupa: os 130 declarantes do painel constante 2016–2023 | agrupa: todos os exportadores (o top 5 compara países) | agrupa: quem compra à Rússia = destino |
| `partner_code` | — (somam-se todas as origens) | — (somam-se todos os destinos) | **filtro: 185** (Federação Russa) |
| `item_code` | filtro: lista de produtos alimentares (de `items.cpc`) | agrupa: top 5 e RCA produto a produto | agrupa ou não: por decidir (T3.2, Fase 2) |
| `flow` | filtro: `"Import"` | filtro: `"Export"` | filtro: `"Import"` |
| `years.year` | filtro: 2016–2023 (base 2016–2019); agrupa por ano | filtro: 2000–2023; agrupa em 4 blocos de 6 anos | filtro: 2017–2023; agrupa por ano |
| `quantity.t` | soma | soma → top 5 (produtos em toneladas) | soma |
| `quantity.head` | soma à parte, se o subconjunto tiver animais vivos | soma → top 5 dos animais vivos (D1 v7) | soma à parte |
| `quantity.number` | — ou soma à parte: depende do subconjunto alimentar (T3.2) | soma → top 5 de *Bees* (unidade própria; a D1 não o discute) | soma à parte |
| `value_1000usd` | soma (valor vs quantidade mostra o efeito dos preços) | soma → RCA e dimensão do mercado | soma |
| `flag_*` | — (não é filtro; A = 98,7%) | — | **agrupa/mostra:** oficial (ausente = A) vs estimado/imputado (E/I/X) — Veracidade |
| `load_id` | — | — | — |
| `removed_in_load_id` | **filtro: excluir** as entradas marcadas — **por entrada** (`$elemMatch` ou depois do `$unwind`; T3.12) | filtro: excluir (por entrada) | filtro: excluir (por entrada) |
| nomes (`countries`, `items`) | fim: `$lookup` (D8) | fim: `$lookup` | fim: `$lookup` |

Documentos B2 lidos (`resultados/13_documentos_por_filtro.txt`, de 3.319.673):

| Pergunta | Filtro ao nível do documento | Documentos | Com algum ano no intervalo |
|---|---|---:|---:|
| P1 | `flow: "Import"` (+ lista de produtos, por definir) | 1.742.699 (52,5%) | 1.124.305 (2016–2023) |
| P2 | `flow: "Export"` | 1.576.974 (47,5%) | 1.403.953 (2000–2023) |
| P3 | `partner_code: 185, flow: "Import"` | 15.628 (0,5%) | 10.792 (2017–2023) |

Medido com o B2 inteiro (script 18): a P3 usa o índice único pelo prefixo `{partner_code, flow}` — 15.628 documentos
examinados, 12 ms; P1 e P2 leem cerca de metade da coleção (`COLLSCAN`, ~1 s). Fora de P1–P3, uma consulta por país
declarante (ex.: Portugal, CRUD da T3.12) usa `{reporter_code, flow}`: 33.860 documentos, 23 ms (sem ele: 961 ms).
*T3.11 (script 26, numa cópia da `trade_flows`; na `faostat_trade` o `COLLSCAN` deu 2.500 ms):* a P1 de cereais (CPC
`011`) passa de `COLLSCAN` (3.319.673 examinados, 2.460 ms) para `{flow, item_code}` (42.587, 362 ms); a P2 continua a ler quase metade (~23 s a agregação inteira, com ou sem esse
índice). Tamanhos dos índices: `DECISOES.md`, D10 (revisão T3.11).

---

## 2. Coleções de referência e do sistema

| Coleção | Campo | Tipo BSON | Obrigatório | De onde vem | Uso |
|---|---|---|---|---|---|
| `countries` (221) | `_id` | int (1–4999) | sim | código FAO do país | junta com `reporter_code`/`partner_code` |
| | `name` | string | sim | nome nos dados | fim de P1, P2, P3 |
| | `m49` | string, 3 dígitos | sim | M49 sem o apóstrofo (25 começam por zero) | cruzar com outras fontes da ONU |
| `items` (572) | `_id` | int | sim | *Item Code* | junta com `item_code` |
| | `name` | string | sim | nome nos dados (da lista para os 14 sem dados) | fim de P1, P2, P3 |
| | `cpc` | string (4–8 caracteres) | sim | CPC sem o apóstrofo (246 começam por zero; 23 por `F`) | **P1: escolher os produtos alimentares por prefixo** |
| | `quantity_units` | array de `"t"`/`"head"`/`"number"` | sim | unidades usadas nos dados (`[]` se ainda não há) | **P2: em que unidade se faz o top 5 de cada produto** |
| `loads` | `_id` | int | sim | número da carga | = `years.load_id` e `years.removed_in_load_id` |
| | `release` | date (meia-noite UTC) | sim | data de publicação na FAO (ex.: 2025-12-23) | de que release veio cada valor |
| | `release_type` | string `full`/`revision`/`partial` | sim | fonte D3 | — |
| | `years_loaded` | array de int | sim | anos carregados | — |
| | `started_at` / `finished_at` | date com hora | sim / não | relógio da carga | duração (T3.9); `finished_at` = terminou **e as verificações bateram** (D12); sem ele = carga que não terminou |
| | `source_files` | array de `{file, sha256}` | não | zips da FAO + `tm_long.parquet` + os 4 intermédios (do manifesto do script 22) | prova de que release se carregou; o release (data, tipo) vem de `docs/fontes/releases.json` |
| | `reporter_code` | int | não | subconjunto da carga (ausente = todos os declarantes) | protótipo (T3.8); "já carregado" |
| | `docs_before` | int ou long | não | documentos do B2 antes da carga | contadores certos depois de uma retoma (T3.8) |
| | `rows_read`, `docs_created`, `docs_updated`, `entries_removed` | int ou long | não | contadas pela carga | validação da carga (T3.9) |
| `flags` (4) | `_id` | string (`"A"`, `"E"`, `"I"`, `"X"`) | sim | tabela de flags da FAO | junta com `flag_*` |
| | `description` | string | sim | idem | P3: mostrar o que é cada flag |

---

## 3. Para rever (o que este documento não fecha)

- **P1:** os prefixos CPC do subconjunto alimentar e a sua fonte (T3.2, Fase 2); se esse subconjunto tem animais
  vivos (cabeças) ou abelhas.
- **P2:** a unidade do top 5 das abelhas (`number`) — a D1 v7 fala só de animais vivos em cabeças.
- **P3:** agrupar ou não por produto (T3.2); como mostrar "ausente = A" nas tabelas (ex.: contar como `"A"` com
  `$ifNull`). *T3.13 (script 28, C8):* numa projeção, `{$ifNull: ["$$e.flag_t", "A"]}`; numa contagem, A = entrada com a
  medida e **sem** o campo `flag_*` — as 8 contagens de 2022 batem com o Parquet. A tabela da Fase 2 usa a mesma regra.
- **Todas:** o filtro de `removed_in_load_id` tem de estar em todas as consultas (T3.13), **por entrada** (regra acima; T3.12).
  *Feito nas 9 consultas da T3.13* (`EM_VIGOR` dentro de cada `$elemMatch`; `$type: "missing"` no `$filter` da projeção).
- ~~**Por decidir (T3.7/T3.8):** nome da base (não `mestrado`) e da coleção B2.~~ Decidido na D12 (2026-12-06): base `faostat_trade`, coleção B2 `trade_flows`.
