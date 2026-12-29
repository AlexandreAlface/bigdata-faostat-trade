# Estrutura e Esquema Documental do MongoDB (`faostat_trade`) — Normalizado vs. *Embedded* (FB2, #70)

*Rascunho de secção para integração no relatório da Fase 2 (revisto e confirmado por `AlexandreAlface` no PR #74), em resposta direta ao 2.º comentário do feedback da docente da Fase 1: «Apresentar um exemplo da estrutura/esquema do MongoDB usado, permitindo compreender as coleções, os documentos e quais são normalizados ou embedded».*

*Fontes e evidências:* esquema técnico `modelacao/esquema_final.md`, validadores `modelacao/T3.5_propostas/AlexandreAlface_validadores.json`, extração só de leitura e verificação integral `analises/36_exemplos_esquema.py` → `resultados/36_exemplos_esquema.txt` (`23/23` verificações OK, `0` falhas — validadores das 5 coleções idênticos ao JSON, `zstd` verificado, `0` códigos órfãos em toda a `trade_flows`, medições DuckDB no Parquet e 4 documentos determinísticos), decisões `D5`, `D7`, `D8`, `D11`, `D15` e `D18` em `DECISOES.md`. *Diagrama vetorial:* `relatorio/latex/figuras/esquema_mongodb_colecoes.pdf` (`gerar_fig_esquema_mongodb.py`, dimensionado a `15 cm`).

---

## 1. Visão geral das coleções da base `faostat_trade`

A base de dados `faostat_trade` (MongoDB 8.0) combina deliberadamente **modelação embutida (*embedded*)** — para os dados acedidos sempre em conjunto numa relação *1-para-poucos* limitada — com **modelação normalizada (*referenced*)** — para tabelas de referência pequenas e metadados de carga, evitando repetir `151,4 MiB` de texto de nomes nos `3.319.673` documentos de `trade_flows` (`6,7%` dos `2.249,8 MiB` de BSON — script `36`; nas `52,4 M` linhas do CSV esses nomes repetidos ocupavam `2.467 MiB`, script `11`). Separar os nomes ocupa apenas `~15 KB` em texto (script `11`) — `0,21 MiB` em disco com índices para o conjunto das quatro coleções de referência (script `36`) — e estes só se juntam na apresentação final via `$lookup` (D8). Todas as cinco coleções em produção aplicam validação estrita na escrita (`$jsonSchema`, `validationLevel: "strict"`, `validationAction: "error"`). Na Fase 2 (Issue `#22`), junta-se a coleção derivada `mirror_flows` (*soft state*).

O diagrama `esquema_mongodb_colecoes.pdf` sintetiza todas as coleções, os subdocumentos aninhados (*embedded*) e as referências normalizadas com respetivas cardinalidades.

---

## 2. Exemplos reais de documentos de todas as coleções (script `36`)

Todos os excertos seguintes foram extraídos diretamente da base `faostat_trade` (`resultados/36_exemplos_esquema.txt`, `0` dados sintéticos).

### 2.1 Coleção principal: `trade_flows` (`3.319.673` documentos; `zstd`, `446,8 MiB` disco + `160,6 MiB` índices)

Cada documento representa um fluxo único `(partner_code, flow, reporter_code, item_code)` e **embute** no array `years[]` de 1 a 39 anos (média `7,93`, documento máximo `4.344 bytes`).

**Exemplo A — Duas unidades em simultâneo (`t` e `head`) e duas cargas (`load_id` `1` e `2`)** *(Ovinos, Portugal `174` → França `68`, `Export`; 2 dos 29 anos)*:

```json
{
  "_id": ObjectId("6b15c1f8df77cf1734e432e6"),
  "reporter_code": 174,
  "partner_code": 68,
  "item_code": 976,
  "flow": "Export",
  "years": [
    {
      "year": 2023,
      "quantity": { "t": 1323.66, "head": 32238 },
      "value_1000usd": 5236,
      "load_id": 1
    },
    {
      "year": 2024,
      "quantity": { "t": 100.44, "head": 2540 },
      "value_1000usd": 354,
      "load_id": 2
    }
  ]
}
```

**Exemplo B — Flag opcional apenas quando não oficial (`flag_t: "I"`)** *(Portugal `174` importa de Itália `106`, produto `831`; contraste entre 2021 oficial — sem campo `flag_*` — e 2022 imputado nas toneladas)*:

```json
{
  "_id": ObjectId("6b15c1ecdf77cf1734e273d6"),
  "reporter_code": 174,
  "partner_code": 106,
  "item_code": 831,
  "flow": "Import",
  "years": [
    { "year": 2021, "quantity": { "t": 1286.85 }, "value_1000usd": 77110, "load_id": 1 },
    { "year": 2022, "quantity": { "t": 1.42 },    "value_1000usd": 81, "flag_t": "I", "load_id": 1 }
  ]
}
```

*(Nota de esquema: para abelhas — `item_code: 1181`, ex. Türkiye `223` → Qatar `179` — o objeto `quantity` guarda `{"number": 0}`, distinguindo zero explícito de ausência `{}`; e quando um release futuro deixar de trazer um ano, essa entrada recebe o campo opcional `"removed_in_load_id": <int>` sem ser apagada, demonstrado por simulação no caso CRUD `D2`, script `27`.)*

### 2.2 Coleções normalizadas (*referenced*) — cerca de `0,2 MiB` no conjunto (`0,21 MiB` com índices)

**`countries` (`221` documentos — `195` declarantes, `220` parceiros; `_id` = código FAO):**
```json
{ "_id": 174, "name": "Portugal", "m49": "620" }
{ "_id": 68,  "name": "France",   "m49": "250" }
```

**`items` (`572` documentos — `558` com dados; embute `quantity_units[]`):**
```json
{ "_id": 261,  "name": "Olive oil", "cpc": "2167",  "quantity_units": ["t"] }
{ "_id": 976,  "name": "Sheep",     "cpc": "02122", "quantity_units": ["head", "t"] }
{ "_id": 1181, "name": "Bees",      "cpc": "02196", "quantity_units": ["number"] }
```

**`flags` (`4` documentos — códigos de qualidade da FAO):**
```json
{ "_id": "A", "description": "Official figure" }
{ "_id": "E", "description": "Estimated value" }
{ "_id": "I", "description": "Value imputed by a receiving agency" }
{ "_id": "X", "description": "Figure from external organization" }
```

**`loads` (`2` documentos — auditoria de cargas; embute `years_loaded[]` e `source_files[]`):**
```json
{
  "_id": 2,
  "release": ISODate("2025-12-23T00:00:00Z"),
  "release_type": "full",
  "years_loaded": [2024],
  "started_at": ISODate("2026-12-06T20:23:56.589Z"),
  "finished_at": ISODate("2026-12-06T20:32:17.753Z"),
  "source_files": [
    { "file": "Trade_DetailedTradeMatrix_E_All_Data_(Normalized).zip", "sha256": "75b7ff8d..." },
    { "file": "dados/processados/tm_long.parquet",                     "sha256": "3e5b2c74..." },
    { "file": "dados/processados/preparado/2024/trade_flows.parquet",  "sha256": "1420b154..." }
  ],
  "docs_before": 3264379,
  "rows_read": 996310,
  "docs_created": 55294,
  "docs_updated": 941016
}
```
*(No documento real existem 7 entradas em `source_files[]` — os 2 zips da FAO, o Parquet base e os 4 Parquet intermédios — gravados na íntegra em `resultados/36_exemplos_esquema.txt`.)*

### 2.3 Coleção derivada prevista para a Fase 2: `mirror_flows` (`18.740.781` documentos sem auto-comércio, *soft state*, Issue `#22`)

*(Esquema alvo para a Fase 2, alinhado com `D11` e `D15` — nomes em inglês, só códigos referenciados e unidades separadas — confirmado pelo grupo na revisão do PR #74 para implementação via `$merge` / *Change Streams* na T3.10 `#22`.)*

```json
{
  "_id": ObjectId("..."),
  "exporter_code": 174,
  "importer_code": 203,
  "item_code": 564,
  "year": 2023,
  "by_exporter": { "quantity": { "t": 10254.58 }, "value_1000usd": 22785, "load_id": 1 },
  "by_importer": { "quantity": { "t": 6591.28 },  "value_1000usd": 18967, "load_id": 1 }
}
```
*(Os valores de 2023 para o vinho Portugal `174` → Espanha `203` são reais do dataset — ver `modelacao/padroes_de_acesso.md` — apresentados aqui com a convenção de campos da `D11`/`D15`. Quando apenas um país declara — `59,8%` dos fluxos bilaterais, script `12` — o subdocumento em falta é omitido. **Nota sobre auto-comércio:** o total de `18.740.781` documentos exclui `30.365` registos em que `exporter_code == importer_code` — medido no script `36`, coerente com o script `12` — porque `mirror_flows` compara declarações de dois países distintos e no auto-comércio existe apenas um país; se o `$merge` da T3.10 `#22` não filtrar `reporter_code != partner_code`, o total será `18.771.146` documentos.)*

---

## 3. Síntese: o que está *Embedded* vs. o que está *Normalizado (Referenced)*

| Estrutura / Coleção | Estratégia | Onde vive / Chave de ligação | Cardinalidade | Justificação técnica (factos medidos) |
|---|---|---|---|---|
| `trade_flows.years[]` | **Embedded** | Array dentro de `trade_flows` | `1..39` (média `7,93`) | Relação *1-para-poucos* limitada (maior doc `4.344 B ≪ 16 MiB`, script `16`); P1–P3 leem toda a série do fluxo numa só operação, sem `$lookup`, e a `F1` atualiza cada fluxo atomicamente. |
| `years[].quantity` | **Embedded** | Subobjeto `{t?, head?, number?}` em cada ano | `1:1` por ano | Mantém as três unidades em campos separados no mesmo ano (`101.842` fluxos-ano têm `t` e `head` juntos), impedindo somas erradas entre unidades. |
| `years[].flag_*` | **Embedded** *(código)* + **Ref.** *(descrição)* | Campos opcionais em cada ano → `flags._id` | `0..1` por medida | Guarda apenas 1 letra quando a medida não é oficial (`A` omitida em `98,74%`), preservando flags distintas entre valor e quantidade (`309.328` anos). |
| `items.quantity_units[]` | **Embedded** | Array de strings em `items` | `0..2` por produto | Lista curta e fixa das unidades de cada produto, usada diretamente na P2. |
| `loads.years_loaded[]` e `loads.source_files[]` | **Embedded** | Arrays dentro de `loads` | `1..39` anos; `7` ficheiros | Metadados de auditoria exclusivos daquela carga (`sha256`), sempre lidos em conjunto com o registo da carga. |
| `mirror_flows.by_exporter` / `by_importer` *(Fase 2)* | **Embedded** | Subobjetos opcionais em `mirror_flows` | `0..1` cada | Junta os dois lados do mesmo fluxo (FOB vs. CIF) num único documento para comparação direta sem auto-*join*. |
| `countries` (`221`) | **Normalizada (*Referenced*)** | Coleção própria ← `reporter_code`, `partner_code` (e `exporter_code`/`importer_code`) | `N:1` (2 referências) | Evita repetir nomes de países e produtos em `trade_flows` (`151,4 MiB` de texto nos `3,32 M` documentos, `6,7%` do BSON — script `36`; `2.467 MiB` nas `52,4 M` linhas do CSV, script `11`), ocupando `~15 KB` em texto (`0,21 MiB` com índices para as 4 coleções de referência), e centraliza códigos M49 com zeros à esquerda (`25` países). |
| `items` (`572`) | **Normalizada (*Referenced*)** | Coleção própria ← `item_code` | `N:1` | Evita duplicação de descrições longas de produtos e centraliza códigos hierárquicos CPC (ex.: prefixo `011` para cereais na P1). |
| `flags` (`4`) | **Normalizada (*Referenced*)** | Coleção própria ← `flag_*` | `N:1` | Tabela de domínio com apenas 4 descrições oficiais da FAO; juntada via `$lookup` apenas na apresentação final. |
| `loads` (`2` atual) | **Normalizada (*Referenced*)** | Coleção própria ← `years.load_id`, `years.removed_in_load_id` | `N:1` | Evita copiar `release`, datas e `7` hashes `sha256` para os documentos escritos em cada carga (`3.264.379` na carga inicial `1986–2023` e `996.310` na carga anual de `2024`, poupando `~602 MiB` de BSON face a repetir datas por ano — script `16`) e permite marcar `finished_at` atomicamente num único documento. |

**Garantia de integridade sem chaves estrangeiras nativas:** como o MongoDB não impõe `FOREIGN KEY` entre coleções normalizadas, a integridade é assegurada em duas camadas — na escrita pelo validador `$jsonSchema` (`strict`/`error`, `0` recusas reais e `27 de 27` testes com o resultado esperado no script `17`: `21` recusados e `6` aceites) e no fecho de cada carga pelas verificações pós-carga do script `23` (`0` códigos órfãos em `countries`, `items`, `flags` e `loads`, confirmado novamente sobre a coleção `trade_flows` inteira pelo script `36`: `195` declarantes, `220` parceiros, `558` produtos, cargas `1` e `2` e flags `E`, `I` e `X`).
