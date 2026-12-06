# T3.5 — Proposta de AlexandreAlface: esquema final (B2, `paises`, `produtos`, `cargas`, `$jsonSchema`)

Feita sem ver a proposta do outro membro. Responder por palavras próprias; o tutor comenta.
Ler antes: `DECISOES.md` (D2, D3, D5, D7, D8, D9, D10). Evidência nova: `analises/16_esquema_campos.py` →
`resultados/16_esquema_campos.txt`. Fontes do manual do MongoDB novas (G6–G10 em `docs/fontes/REFERENCIAS.md`):
**a ler** — confirmar antes de citar no relatório.

**Já decidido (não se reabre aqui; se uma resposta o mudar, é uma revisão dessa decisão):**
- B2 = um documento por declarante + parceiro + produto + sentido, com a lista `anos` (D5).
- Em cada ano, `quantidade: { t, cabecas }` e `valor_1000usd`; `1000 An` × 1000 → cabeças; abelhas (`No`) num
  campo próprio (D7).
- Só códigos nos documentos de dados; nomes, M49 e CPC em `paises` e `produtos` (D8).
- Chave única `{reporter_code, partner_code, item_code, sentido}`; índice `{partner_code, sentido}` (P3);
  `flag` guardada (D10). Se a chave passa a ser o `_id`: esta tarefa.
- `release` e data de carga em cada ano da lista `anos`; coleção `cargas`; valores que deixam de vir ficam marcados
  (*soft delete*) (D2, D3).

---

## 1. O documento B2 — `_id` (decisão a)

Factos:
- G6: *"By default, MongoDB creates a unique index on the `_id` field during the creation of a collection."*
  O `_id` é **imutável** e pode ter qualquer tipo BSON exceto array, regex e undefined.
- G6: *"When comparing documents, field ordering is significant"* — `{a: 1, b: 1}` não é igual a `{b: 1, a: 1}`.
- G7: um ObjectId tem 12 bytes, dos quais 4 são a **data de criação** (lê-se com `getTimestamp()`).
- G10: com `upsert: true`, se nenhum documento coincide com o filtro, cria-se um a partir do filtro e da atualização.
- D10: a chave única serve a carga (*upsert*, D2) e impede duplicados; a P3 usa o índice `{partner_code, sentido}`.
- Medido (script 16, parte G) — **tamanho BSON do B2 inteiro, sem compressão**, em variantes que diferem da V1 num
  só ponto (não é o tamanho em disco, que o WiredTiger comprime — G9 — nem inclui índices). **V1** (ObjectId + os
  4 campos no topo, nomes da D7/D10, números como double, sem flag nem campos da D2): **2.067,7 MiB**, 653 bytes por
  documento, maior documento 3.180 bytes (limite: 16 MiB). **V2** (a chave como `_id`, sem repetir os 4 campos no
  topo): 2.045,6 MiB (**−22,2 MiB, −1,1%**).
- Não medido: tamanho dos **índices** (só se mede com os dados no MongoDB — T3.8/T3.11).
- *Acrescentado depois das respostas (2026-12-05):* G11 — *"A unique compound index ensures that any given
  combination of the index key values appears at most once."* G4 — *"Compound indexes support queries on all fields
  included in the index prefix"*; sem o primeiro campo o índice não serve. G13 — *"adding an index has negative
  performance impact for write operations"*. G10 — *"To avoid multiple upserts, ensure that the `filter` field(s)
  are uniquely indexed."*
- *Medido no MongoDB 8.0.38 local (script 16, parte H, base temporária):* com `_id` composto, procurar
  `{partner_code: 9, reporter_code: 2}` não encontra o documento guardado como `{reporter_code: 2, partner_code: 9}`,
  e um *upsert* com essa ordem **criou um segundo documento** (2 em vez de 1). Com os campos no topo e índice
  único, dois *upserts* com os campos em ordens diferentes deixaram **1** documento.

Perguntas:
1. Que `_id` escolhem para o B2: **(A)** a chave da D10 como `_id` (subdocumento
   `{reporter_code, partner_code, item_code, sentido}`); **(B)** ObjectId + os 4 campos no topo + índice único;
   ou outra (ex.: texto `"2-9-341-Import"`)? Porquê?
2. Com a vossa escolha: (a) que índices a coleção precisa para a **unicidade** e para a **P3** (D10), e como se
   escrevem; (b) qual é o **filtro do *upsert*** na carga (D2)?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 1 | **(B)** ObjectId + os 4 campos no topo + índice único. | Escolha defensável, com uma medição a favor: com o `_id` composto, um *upsert* com os campos noutra ordem **criou um duplicado**; com os campos no topo e índice único, não (parte H; G6). Outras vantagens: os índices da D10 escrevem-se como estão; o ObjectId guarda a data de criação do documento (G7). Custos: +22,2 MiB de BSON face a (A) (1,1%) e **um índice a mais** — o `_id` tem sempre o seu (G6) e a unicidade precisa de outro; cada índice pesa nas escritas (G13). Tamanho dos índices: medir na T3.11. Falta o porquê nas tuas palavras (para a apresentação). | ✔ B; porquê por escrever |
| 1+ | Porquê (B): "porque já tinha sido escolhido noutra Issue, acho eu." | Não foi: a D10 deixou o `_id` em aberto ("Se passa a ser o `_id`: T3.5"); a (B) escolhe-se agora. O porquê a defender é o medido. Frase proposta pelo tutor: *"Escolhemos ObjectId com os campos da chave no topo e um índice único porque, com a chave no `_id`, um* upsert *com os campos noutra ordem cria um duplicado (medido); com os campos no topo isso não acontece, e os índices escrevem-se sobre campos simples."* | ✔ frase confirmada (AlexandreAlface, 2026-12-05) |
| 2a | "Não sei; seria uma mistura desses campos todos. O que oferece a literatura?" | Literatura: o índice único composto garante que **cada combinação** dos valores aparece no máximo uma vez (G11) — é a "mistura" dos 4 campos. Um índice composto serve consultas pelos seus **primeiros campos** (prefixo) e não serve sem o primeiro (G4). Cada índice custa nas escritas (G13). Com (B), a D10 dá **3 índices**: `_id` (automático), único `{reporter_code, partner_code, item_code, sentido}` e `{partner_code, sentido}` (P3). Pergunta de volta: a unicidade depende da ordem dos 4 campos no índice? (O G11 não o diz.) E, pela regra do prefixo, haveria uma ordem em que o índice único servisse também a P3? | pergunta de volta → ver 2a+ |
| 2a+ | "Eu penso que a P3 não necessite, pois é muito única, certo?" | Ao contrário: por ser **seletiva** (lê 15.628 documentos, 0,5% — script 13) é a P3 que mais ganha com um índice; P1 (52,5%) e P2 (47,5%) leem metade da coleção e um índice ajuda pouco (D10: "a única seletiva"). Medido agora no MongoDB local (parte H): um índice único **`{partner_code, sentido, reporter_code, item_code}`** recusa a mesma chave escrita noutra ordem (`DuplicateKeyError`) e é usado pela consulta da P3 (`{partner_code: 185, sentido: "Import"}` → `IXSCAN`) e por `{partner_code: 185}`; `{sentido: "Import"}` sozinho não o usa (`COLLSCAN` — G4). Logo **um só índice** serve a unicidade, o *upsert* e a P3: 2 índices (`_id` + este) em vez de 3. Seria uma **revisão da D10** (junta os índices 1 e 2; mantém `partner_code` à frente, como a D10 escolheu). | ✔ juntar os índices (AlexandreAlface, 2026-12-05) — **revisão da D10**, a registar na `t3.5-final` |
| 2b | "Não estava já escolhido?" | Em parte, sim: a D2 decidiu o *upsert* sobre a chave da D10. Faltava a forma com (B): filtro = os 4 campos de topo. É o que o manual pede (G10: *"ensure that the filter field(s) are uniquely indexed"*) — o índice único da 2a é o que torna o *upsert* seguro. Medido: a ordem dos campos no filtro não importa (parte H). O passo "substituir o ano se existir, acrescentar se não" (D2) escreve-se na T3.7. | ✔ |

## 2. Campos e tipos do B2 (decisão b)

Factos (script 16, partes A, C, E), sobre as **26.313.458 entradas de ano** (documento B2 + ano):

| Medidas na entrada | Entradas | % |
|---|---:|---:|
| valor + t | 25.690.740 | 97,633 |
| só valor (sem quantidade) | 318.128 | 1,209 |
| valor + An | 133.814 | 0,509 |
| valor + t + An | 66.776 | 0,254 |
| valor + 1000 An | 62.568 | 0,238 |
| valor + t + 1000 An | 35.066 | 0,133 |
| valor + No (abelhas) | 6.366 | 0,024 |

- **Nenhuma entrada sem valor.** `An` e `1000 An` **nunca** aparecem no mesmo ano → a conversão para cabeças (D7)
  nunca junta dois números.

| Medida | Não inteiros | Zeros | Máximo | Acima do int32 (2.147.483.647) |
|---|---:|---:|---:|---:|
| valor (1000 USD) | 0 | 3.254.882 | 40.954.090 | 0 |
| t | 10.214.144 (39,6%), no máximo **2 casas decimais** | 3.162.738 | 2.579.549.000 | **1** |
| cabeças (de An) | 0 | 19.973 | 871.686.800 | 0 |
| cabeças (de 1000 An × 1000) | 0 | 19.062 | 827.558.000 | 0 |
| abelhas (No) | 0 | 5.103 de 6.366 | 196.483.761 | 0 |

- O Parquet guarda todos os valores como double; o double reproduz o texto original (6 casas) em
  **52.410.630 de 52.410.630** linhas.
- Medido aqui (`pymongo` 4.20.2): `85` → int32; `85.0` → double; `2579549000` → int64 (long); `463.11` → double.
- Abelhas: só o produto *Bees* (1181) usa `No`, e não tem toneladas. Unidades de quantidade por produto: 538 só t;
  10 An + t; 6 1000 An + t; 1 só An; 1 An + 1000 An + t (*Other rodents*, em anos diferentes); 1 só No (*Bees*);
  1 sem quantidade (*Other live animals non food, n.e.c.*).
- Nomes atuais (D7/D10): inglês herdado do Parquet (`reporter_code`, `partner_code`, `item_code`, `year`) e
  português (`sentido`, `anos`, `quantidade`, `cabecas`, `valor_1000usd`).
- G9: em disco a coleção é comprimida (snappy); *"Collection data in the WiredTiger internal cache is
  uncompressed."* Medido (parte G, BSON sem compressão; V1 = 2.067,7 MiB): **V3** — `valor_1000usd` como int32
  (os 26,3 M valores são todos inteiros): **−100,4 MiB (−4,9%)**; **V8** — os mesmos campos com nomes de 1 letra:
  **−727,9 MiB (−35,2%)**.
- `CONTEXTO.md`, armadilhas: **ausência de linha ≠ zero**.
- *Acrescentado depois das respostas (2026-12-05):* G12 — *"`$sum` ignores the non-numeric values and returns the
  sum of the numeric values."* Medido no MongoDB local (parte H, 6 documentos de teste): para `quantity.t`,
  `quantity: {}`, `quantity: null` e campo ausente comportam-se **igual** (`{'quantity.t': null}` e
  `{'quantity.t': {$exists: false}}` apanham os três); `{'quantity.t': 0}` só apanha o zero; 5 documentos somam 10,
  mas **com um NaN a soma dá `nan`**.

Perguntas:
3. **Nomes:** mantêm os da D7/D10 (mistura de inglês e português) ou uniformizam? Nomes descritivos ou curtos?
4. **Tipos** de cada número: códigos e ano; valor; toneladas; cabeças e abelhas; e o `sentido` (texto
   `"Import"`/`"Export"` ou outra coisa)?
5. **Ano sem quantidade** (318.128 entradas): como fica `quantidade` — campo ausente, `null`, `{}`? E como se
   distingue de uma quantidade **zero** (3,2 M zeros em t)?
6. **Abelhas:** onde fica o campo próprio da D7 e com que nome?
7. **Lista `anos`:** como se chama o campo do ano (a D10 escreveu `anos.year`)? A lista tem de estar ordenada?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 3 | Em inglês. | Coerente: `reporter_code`, `partner_code`, `item_code` e `year` já vêm em inglês do Parquet/FAO. Trocar `quantidade`, `cabecas`, `valor_1000usd` (D7) e `sentido` (D10) é uma **revisão de nomes da D7 e da D10** (o desenho não muda). Comprimento (não respondido): nomes de 1 letra poupam 727,9 MiB (−35,2%) de BSON (V8), que contam na **cache** (descomprimida, G9); em **disco** o snappy comprime os nomes repetidos — mede-se na T3.9. Proposta do tutor: nomes **descritivos** (código, consultas e demonstração legíveis; o maior documento tem 3.180 bytes, longe dos 16 MiB); nomes curtos como otimização a medir na Fase 2. Nomes: ver o exemplo a seguir à tabela. | ✔ proposta do tutor, confirmada por AlexandreAlface (2026-12-05) |
| 4 | "Não sei todos os tipos do MongoDB, mas os que fizerem mais sentido para os dados." | Proposta do tutor, a partir do medido: códigos e `year` → **int** (máx. 299 / 1.296 / 2024); `flow` → **string** `"Import"`/`"Export"`; `value_1000usd` → **int** (26,3 M valores, todos inteiros, máx. 40.954.090 < 2.147.483.647; −100,4 MiB face a double, V3); `quantity.t` → **double** (39,6% não inteiros, ≤ 2 casas; o double reproduz o texto nas 52,4 M linhas; dedução: decimal128 não acrescenta nada); `quantity.head` e `quantity.number` → **int** (todos inteiros; máx. 871.686.800). Consequência: o Parquet dá tudo como double e o `pymongo` grava `85.0` como double → a preparação (T3.7) converte para inteiro (liga à secção 6). | ✔ proposta do tutor, confirmada por AlexandreAlface (2026-12-05) |
| 5 | `{}`. "O que oferece a literatura?" | O `$sum` ignora o que não é número (G12): um ano sem quantidade não entra na soma, seja `{}`, `null` ou ausente — medido: para `quantity.t` os três são **iguais**. Só o próprio `quantity` os distingue: com `{}` o campo existe sempre (pode ser obrigatório no `$jsonSchema`, secção 6). Custo de `{}`: poucos MB (dedução: ~16 bytes × 318.128). O zero distingue-se sozinho (`quantity: {t: 0}`). **Dois perigos medidos:** (i) escrever 0 onde não há quantidade transforma "não declarado" em "zero"; (ii) o pandas põe **NaN** nos valores em falta, e um só NaN faz o `$sum` dar **`nan`**. Regra para a T3.7: sem quantidade → `quantity: {}`, nunca 0 nem NaN. | ✔ `{}`, com a regra |
| 6 | "Põe em inglês, como se eu te estivesse a responder; não sei." | Proposta do tutor: **`quantity.number`** — o mesmo critério de `t` e `head`: o campo tem o nome da **unidade** (`No` = número, na FAO), não do produto. Se a FAO juntar outro produto contado em `No`, o nome continua certo (`bees` deixaria de estar). Só *Bees* (1181) o usa: 6.366 entradas, sem toneladas. | ✔ proposta do tutor, confirmada por AlexandreAlface (2026-12-05) |
| 7 | "O que fizer mais sentido, a teu ver." | Proposta do tutor: lista **`years`**, campo **`year`** (a D10 escreveu `anos.year` → `years.year`). **Sem exigir ordem**: nenhuma consulta de P1–P3 depende da posição na lista (filtram por intervalo de anos e agrupam). A regra da D2 deixa a lista quase sempre ordenada numa carga ano a ano, mas uma revisão pode acrescentar um ano antigo no fim; obrigar a ordenar seria um passo a mais em cada carga. | ✔ proposta do tutor, confirmada por AlexandreAlface (2026-12-05) |

Exemplo com os nomes propostos (respostas 3–7; números reais do fluxo Afeganistão ← Argentina, bagaço de
oleaginosas, de `modelacao/padroes_de_acesso.md`); flag e campos da D2 acrescentam-se nas secções 3 e 4:

```json
{ "_id": ObjectId("…"),
  "reporter_code": 2, "partner_code": 9, "item_code": 341, "flow": "Import",
  "years": [ { "year": 2017, "quantity": { "t": 463.11 },  "value_1000usd": 85 },
             { "year": 2019, "quantity": { "t": 1192.62 }, "value_1000usd": 217 } ] }
```

| Antes (D7/D10) | Proposto | Tipo proposto |
|---|---|---|
| `sentido` | `flow` | string (`"Import"`, `"Export"`) |
| `anos` / `anos.year` | `years` / `years.year` | array / int |
| `quantidade.t` | `quantity.t` | double |
| `quantidade.cabecas` | `quantity.head` | int |
| (abelhas, `No`) | `quantity.number` | int |
| `valor_1000usd` | `value_1000usd` | int |
| `reporter_code`, `partner_code`, `item_code` | iguais | int |

## 3. A `flag` (decisão c)

Factos (script 16, parte B):

| Flag | valor | t | cabeças | abelhas |
|---|---:|---:|---:|---:|
| A (oficial) | 99,319% | 98,160% | 97,143% | 99,199% |
| E (estimado) | 0,633% | 0,657% | 0,042% | 0,094% |
| I (imputado por agência recetora) | **0,001%** (380) | **0,709%** (182.894) | 0,907% | 0,236% |
| X (organização externa) | 0,047% | 0,473% | 1,908% | 0,471% |

- **Na mesma entrada de ano**, 309.328 entradas (1,18%) têm flags diferentes entre medidas. As mais frequentes:
  valor A + t I (182.750); valor A + t X (112.249); valor A + t E (3.176); valor A + cabeças X (5.566).
- **No mesmo documento** (todos os anos e medidas): 3.150.270 documentos (94,90%) têm uma só flag; 169.403
  (5,10%) têm duas ou mais.
- A FAO já mudou códigos de flag: revisão de 2023-06-01, *"change T flags to X"* (D3).
- D10: a `flag` fica no esquema porque a P3 a usa (Veracidade: oficial vs estimado/imputado).
- Tamanho (parte G; V1 = 2.067,7 MiB, sem flag): uma `flag` **por ano**: **+301,1 MiB (+14,6%)**; uma flag
  **por medida** (`flag_valor`, `flag_t`, `flag_cabecas`, `flag_n`): **+801,8 MiB (+38,8%)**.
- *Acrescentado depois das respostas (2026-12-05), parte G:* uma flag **por documento**: **+38,0 MiB (+1,8%)**;
  flag por medida **só quando não é A** (ausente = A): **+9,6 MiB (+0,5%)**.
- No CSV da FAO cada linha é um número com a sua flag (`resultados/10_dicionario_dados.md`).

Perguntas:
8. Onde fica a `flag`: **por medida**, **por ano** (uma por entrada) ou por documento? Se ficar uma só e as medidas
   tiverem flags diferentes, qual se guarda?
9. Tipo da `flag`, e onde vive a sua descrição (*"Official figure"*…): no documento, numa coleção de referência,
   ou só no relatório?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 8 | "Penso que é por documento, mas faz-se o que a literatura oferece e fizer sentido." | Por documento **perde informação** (medido): 169.403 documentos (5,10%) têm mais de uma flag — uma só flag não diz que anos são estimados, e a P3 (Veracidade, D10) precisa de saber, ano a ano, se o que os parceiros declaram sobre a Rússia é oficial. A fonte dá a flag **por número** (cada linha do CSV). Opções medidas (BSON; V1 sem flag = 2.067,7 MiB): por documento +38,0 MiB (perde em 5,1% dos documentos); por ano +301,1 MiB (perde em 309.328 entradas, 1,18%); por medida +801,8 MiB (não perde nada); **por medida só quando não é A** +9,6 MiB (não perde nada). Proposta do tutor: a última — `flag_value`, `flag_t`, `flag_head`, `flag_number`, só quando a flag não é A; ausência = A. Custos: as consultas tratam "sem campo" como A; um carregador que se esqueça de escrever um E transforma-o em A sem aviso → verificar na carga (T3.9: contagem de flags por código, MongoDB vs Parquet). | ✔ por medida, só quando não é A — proposta do tutor, confirmada por AlexandreAlface (2026-12-05) |
| 9 | Coleção de referência. "O que achas?" | Concordo: segue a D8 (descrições em coleções de referência, juntadas no fim com `$lookup`); a FAO entrega a tabela pronta (4 linhas, parte F); a base fica capaz de explicar uma flag sem o relatório. Pode guardar também códigos antigos (a FAO trocou T por X em 2023 — D3). `_id` e campos: secção 5. | ✔ |

## 4. Campos da D2: release, data de carga, *soft delete* (decisão d)

Factos:
- D2: `release` e data de carga em **cada ano** da lista `anos` (26.313.458 entradas); coleção `cargas`; valores
  que deixam de vir ficam **marcados** ("já não vem no release X"), encontrados pelas entradas que a última carga
  completa não tocou.
- D3: o nosso release foi publicado a **2025-12-23** (ficheiros de 18/12/2025). Tipos: `full`, `revision`,
  `partial`. Em dezembro de 2023 houve **dois** `full` (2023-12-18 e 2023-12-21) — "ano-mês" não identifica um
  release.
- G7: Date = inteiro de 64 bits, milissegundos desde 1970, UTC.
- Tamanho (parte G; V1 = 2.067,7 MiB): `release` em texto + `data_carga` Date em cada ano: **+1.104,2 MiB
  (+53,4%)**; os dois como Date: **+928,5 MiB (+44,9%)**.
- Alternativa medida (parte G): só uma referência à carga em cada ano, com o release e a data no documento da
  carga — `load_id` **int32**: **+326,2 MiB (+15,8%)**; `load_id` **ObjectId**: **+527,0 MiB (+25,5%)**.
- O que a D2 pede a estes campos: (i) saber de que **release** veio cada valor; (ii) saber o que a **última carga**
  mudou (para regenerar só essa parte de C); (iii) encontrar as entradas que a última carga completa **não tocou**
  (*soft delete*).
- Hoje nenhum valor está marcado (só há um release). Dedução (formato BSON): um campo que só existe nas entradas
  marcadas não ocupa espaço nas outras (como a flag A, resposta 8).
- Nomes em inglês (resposta 3, confirmada).

Perguntas:
10. **`release`:** que valor identifica um release (data de publicação em texto `"2025-12-23"`, como Date, ou
    outro código) e de que tipo?
11. **Data de carga:** que tipo (data com hora? só o dia?)? E precisam de guardar `release` **e** data de carga em
    cada ano, ou chega um identificador da carga (o documento da carga sabe o release e a data)? O que ganham e
    perdem? (Se mudar o que a D2 diz, é uma revisão da D2.)
12. ***Soft delete*:** nome, tipo e o que guarda o campo; e como deixam as consultas de P1–P3 de contar os valores
    marcados?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 10 | Date sem horas. | Certo: as 17 datas da D3 são todas diferentes (incluindo os dois `full` de dezembro de 2023, dias 18 e 21) — a data de publicação identifica o release; ano-mês não chegaria. Como Date, compara-se ("releases depois de…"). "Sem horas" = meia-noite UTC, por convenção (o Date guarda sempre milissegundos — G7). O nosso: `2025-12-23`. Dedução: dois releases no mesmo dia não se distinguiriam; na D3 nunca aconteceu. | ✔ Date, meia-noite UTC |
| 11 | "Só a data." | Leio como "só o dia, sem hora". Problema: a D2 usa a data de carga para saber o que a **última carga mudou** (regenerar só essa parte de C) e o que a última carga completa **não tocou** (*soft delete*). Na demonstração da Fase 1 (D2) carrega-se 1986–2023 e depois 2024 — provavelmente **no mesmo dia**: só com o dia, as duas cargas ficam com a mesma data e deixam de se distinguir. E a duração da carga (T3.9) precisa da hora. Falta a 2.ª parte: `release` + data em cada ano (+928,5 MiB) ou só uma referência à carga (`load_id` int: +326,2 MiB), com o release e a data **com hora** no documento da carga (secção 5)? | rever → ver 11+ |
| 11+ | **`load_id` em cada ano, com hora** (no documento da carga). | Em cada entrada de `years`, `load_id` (int) = `_id` da carga que escreveu esse ano; o `release` (Date) e `started_at`/`finished_at` (Date **com hora**) ficam **uma vez** no documento da carga (`cargas`, resposta 15). Serve as três necessidades da D2: (i) release de cada valor → pela carga; (ii) o que a última carga mudou → `years.load_id` = carga atual (regenerar C); (iii) o que a última carga completa não tocou → `load_id` diferente dela (*soft delete*). Custo: +326,2 MiB (V11), contra +928,5 MiB de release + data em cada ano (V7). Custo aceite: saber o release de um valor obriga a ir à coleção `cargas` (`$lookup`, como os nomes — D8). Muda o texto da D2 ("release e data de carga em cada ano") → **revisão da D2**, a registar na `t3.5-final`. | ✔ (AlexandreAlface, 2026-12-05) |
| 12 | "Não sei, honestamente." | Opções (hoje 0 entradas marcadas; campo ausente = não marcado, sem custo nas outras — dedução, como a flag A): **(a)** `removed_in` — Date do release em que o valor deixou de vir, só nas entradas marcadas; é o que a D2 escreveu ("já não vem no release X") e diz desde quando; **(b)** `removed: true` — diz que saiu, não desde quando; **(c)** mover o ano para uma coleção de arquivo — as consultas não mudam, mas a D2 decidiu manter e marcar no sítio (seria revisão). Exclusão nas consultas: depois de `$unwind` dos anos, `$match: {"years.removed_in": {$exists: false}}` (medido: `$exists: false` só apanha o campo ausente — parte H). Risco: uma consulta sem o filtro conta valores retirados → as consultas de demonstração (T3.13) mostram o filtro. Proposta do tutor: **(a)**, `removed_in`, Date. | ✔ (a) `removed_in` (Date) — proposta do tutor, confirmada (AlexandreAlface, 2026-12-05) |

## 5. Coleções `paises`, `produtos` e `cargas` (decisão e)

Factos (script 16, parte F; tabelas de códigos da FAO que vêm com o release):
- **Países:** 221 nas listas (sem os 34 agregados regionais, códigos ≥ 5000) = 221 nos dados (como declarante ou
  parceiro); nenhum país das listas fica sem dados. Os 198 códigos que estão nas duas listas têm o mesmo M49 e nome.
- **M49:** sempre 3 dígitos; **25 começam por zero** (ex.: `'004` Afeganistão) — como número perderiam o zero.
- Nomes de países: 217 iguais aos dos dados; 4 diferem só em `;` vs `,` (lista `China; mainland`, dados
  `China, mainland`).
- **Produtos:** 572 na lista, 558 nos dados (14 sem dados, ex.: *Soya curd*). **CPC:** 246 começam por zero
  (`0111` trigo), 23 por `F`, 332 têm ponto (`21910.90`); 4 a 8 caracteres; igual na lista e nos dados nos 558.
- Nomes de produtos: 323 iguais; 235 diferem **só na pontuação** — 230 só em `;` vs `,`; 4 em que a lista trocou
  todas as vírgulas por `;` e os dados misturam `,` e `;`; 1 com aspas `"` na lista e `'` nos dados.
- A P1 escolhe os produtos por **prefixo CPC** (D1 v8), ex.: cereais em grão = `011…`.
- Nomes com caracteres não ASCII: 3 países, 2 produtos; o maior nome de produto tem 220 bytes.
- Papéis: 195 países declaram; 26 só aparecem como parceiro (`resultados/02_perfil.txt`).
- Unidades de quantidade de cada produto: secção 2 (538 só t; 18 com cabeças; *Bees* em `No`; 1 sem quantidade). *Correção (2026-12-05): dizia 17 com
  cabeças — erro de soma do tutor (10 + 6 + 1 + 1 = 18; 538 + 18 + 1 + 1 = 558).*
- `cargas` (D2): data, release, documentos criados/alterados, duração; guarda as medições da T3.9.
- `flags` (resposta 9): tabela da FAO com 4 códigos e descrição (A, E, I, X); a FAO usou `T` até 2023 (D3).

Perguntas:
13. **`paises`:** `_id` (código FAO ou ObjectId + campo de código)? Campos e tipos (nome de que ficheiro; `m49`
    texto ou número)? Entram os agregados regionais?
14. **`produtos`:** `_id`? `cpc` texto ou número? Nome de que ficheiro? Guardam a(s) unidade(s) de quantidade do
    produto? Entram os 14 produtos sem dados?
15. **`cargas`** e **`flags`:** `_id` e campos de cada uma (quais obrigatórios)?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 13 | `_id` = código do país. "Os agregados regionais poderiam tornar pesado? O dataset aguenta?" | `_id` = código FAO (int): certo — é o valor que o B2 guarda (`reporter_code`, `partner_code`) e o `$lookup` liga-os diretamente (D8). Peso dos agregados: desprezável (34 documentos, contra 3,3 M no B2). A questão é **para que serviriam**: os agregados têm **0 linhas** nos dados (`02_perfil.txt`) e as listas da FAO só trazem código, M49 e nome — **não dizem que países pertencem a cada região**, logo não servem para agrupar. Faltam: `m49` — proposta: **texto** (25 códigos começam por zero); nome de que ficheiro — proposta: o **dos dados** (dedução: é o original; a lista troca vírgulas por `;`); os 221 países têm todos nome nos dados. | ✔ `_id` = código; `m49` texto; nome dos dados; **agregados de fora** (leitura do tutor de "confirmo 12–15" — corrigir se não for isso) (AlexandreAlface, 2026-12-05) |
| 14 | `_id`: "não sei o melhor"; `cpc` pode ser número; guardar unidades; os 14 sem dados entram (podem aparecer no futuro). | `_id`: proposta do tutor — `item_code` (int), pela razão do 13. **`cpc` como número não funciona** (medido, parte F): 246 começam por zero (`0111` → 111), 23 começam por `F` (não são números), 332 têm ponto (`21910.90` → 21910.9, perde o zero final); e a P1 escolhe por **prefixo** (`011…`), que num número se perde. → texto, sem o apóstrofo. Unidades: ✔ — proposta: `quantity_units`, lista com os campos do B2 que o produto usa (`["t"]`, `["t", "head"]`, `["number"]`), tirada dos dados. 14 sem dados: ✔, coerente com a D2 (um release futuro pode trazê-los); ficam com `quantity_units: []` até haver dados. Nome: como no 13 (dos dados; para os 14 sem dados, da lista). | ✔ `_id` = `item_code`; `cpc` **texto**; `quantity_units`; os 14 entram — propostas do tutor, confirmadas (AlexandreAlface, 2026-12-05) |
| 15 | "Não sei bem." | Proposta do tutor. **`cargas`**: `_id` (int 1, 2, 3… se a resposta 11 for a referência int; senão ObjectId); `release` (Date, resposta 10); `release_type` (`"full"`/`"revision"`/`"partial"`); `years_loaded` (ex.: 1986–2023; depois `[2024]`); `started_at` e `finished_at` (Date **com hora** — a duração é medição da T3.9); `source_sha256` (os zips — `docs/fontes/sha256_zips_faostat.txt`); contagens `rows_read`, `docs_created`, `docs_updated`, `entries_removed` (validação da T3.9). Obrigatórios ao começar: `_id`, `release`, `release_type`, `started_at`; `finished_at` e contagens escrevem-se no fim → uma carga que falhe a meio fica **sem** `finished_at` e vê-se. **`flags`**: `_id` = código (texto, `"A"`), `description` (texto), ambos obrigatórios; só os 4 códigos da tabela da FAO (o `T` aparece na D3 sem descrição nos nossos ficheiros — não se inventa). | ✔ proposta do tutor, confirmada (AlexandreAlface, 2026-12-05); `cargas._id` int (resposta 11+) |

## 6. Validação `$jsonSchema` (decisão f)

O que se decidiu nas secções 1–5 (é isto que o `$jsonSchema` valida; `?` = só existe às vezes):

```text
B2  { _id: ObjectId,
      reporter_code: int, partner_code: int, item_code: int, flow: "Import" | "Export",
      years: [ { year: int,
                 quantity: { t?: double, head?: int, number?: int },     ({} quando não há quantidade)
                 value_1000usd: int,
                 flag_value?, flag_t?, flag_head?, flag_number?: string  (só quando a flag não é A)
                 load_id: int,
                 removed_in?: Date } ] }
índices: _id (automático) + único {partner_code, flow, reporter_code, item_code}
paises   { _id: int (código FAO), name: string (dos dados), m49: string }
produtos { _id: int (item_code), name: string, cpc: string, quantity_units: [string] }
cargas   { _id: int, release: Date, release_type: string, years_loaded: [int], started_at: Date,
           finished_at?: Date, source_sha256?, rows_read?, docs_created?, docs_updated?, entries_removed? }
flags    { _id: string ("A", "E", "I", "X"), description: string }
```

Factos:
- G8: palavras-chave aceites, entre outras: `bsonType`, `required`, `enum`, `minimum`/`maximum`, `properties`,
  `items`, `additionalProperties` (*"Defaults to `true`"* — campos extra entram). Omissões: `$ref`, `format`,
  `default`, o tipo `integer` (*"You must use the BSON type `int` or `long`"*).
- G8: `validationLevel` — `strict` (omissão: valida todas as inserções e atualizações) ou `moderate` (não exige
  validação nas atualizações a documentos que já não cumpriam). `validationAction` — `error` (omissão: rejeita) ou
  `warn` (deixa passar e escreve no *log*).
- G7: o `$type` tem o alias `number` (int, long, double, decimal); o `bsonType` aceita os mesmos aliases (G8).
- Medido no MongoDB 8.0.38 local (script 16, parte H): com `bsonType: "int"`, `85` entra e `85.0` é **rejeitado**;
  com `"double"`, o contrário; com `["int", "long"]`, `85.0` é rejeitado; com `"number"`, entram os dois.
- `pymongo`: `85` → int32, `85.0` → double (secção 2). O Parquet dá todos os valores como double.
- Medido: `flow` tem 2 valores; a flag tem 4 códigos (A, E, I, X), mas a FAO usou `T` até 2023 (D3); sem
  negativos; anos 1986–2024; todas as entradas têm valor; 1,2% sem quantidade. D2: chega um ano novo em cada release.
- Medido (secção 2): o `pymongo` grava um inteiro acima de 2.147.483.647 como **long** (`2579549000` → long).
  Dedução: um campo com `bsonType: "int"` recusaria um valor futuro acima do int32 (hoje o máximo das cabeças é
  871.686.800).
- Não medido: quanto a validação atrasa uma carga de 26,3 M entradas — mede-se no protótipo (T3.8), com e sem
  validador.

Perguntas:
16. **Obrigatórios:** que campos no documento e em cada entrada da lista `anos`?
17. **Tipos:** exatos (`int`, `double`…) ou `number`? O que acontece numa carga se o esquema exigir `int` e o
    script mandar `85.0`?
18. **Limites:** `enum` (sentido, flag), mínimos, ano mínimo/máximo — que valores e porquê?
19. `additionalProperties`, `validationLevel` e `validationAction`: que valores? Validam também `paises`,
    `produtos` e `cargas`?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
Resposta de AlexandreAlface às perguntas 16–19: *"Não sei bem, propõe tu o `$jsonSchema`; pesquisa online e o que a
literatura utiliza para estas coisas, e guarda as referências e para que foram utilizadas."* Proposta do tutor:
`modelacao/T3.5_propostas/AlexandreAlface_validadores.json`, testada com dados reais em
`analises/17_validacao_jsonschema.py` → `resultados/17_validacao_jsonschema.txt` (MongoDB 8.0.38 local, base
temporária): **0 documentos reais rejeitados** (221 países, 572 produtos, 4 flags, 1 carga de teste, 34.870
documentos B2 com 269.208 anos, incluindo anos sem quantidade, com cabeças, com `number` e com flags não A);
**23 de 23** alterações de teste com o resultado esperado. Fontes novas: G14–G19 (a ler).

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 16 | (pede proposta) | **Obrigatórios.** B2: `_id`, `reporter_code`, `partner_code`, `item_code`, `flow`, `years` (pelo menos 1 elemento); em cada ano: `year`, `quantity` (pode ser `{}`), `value_1000usd`, `load_id`. Opcionais: `t`/`head`/`number`, flags (só quando não são A), `removed_in`. Porquê: todas as 26,3 M entradas têm valor (script 16); `quantity` pode ser obrigatório porque a falta se escreve `{}` (resposta 5); cada ano vem de uma carga (11+). `paises`: `_id`, `name`, `m49`; `produtos`: `_id`, `name`, `cpc`, `quantity_units`; `cargas`: `_id`, `release`, `release_type`, `years_loaded`, `started_at` (`finished_at` e contagens só no fim — resposta 15); `flags`: `_id`, `description`. Testado: sem `value_1000usd`, sem `quantity`, sem `load_id` ou com `years` vazio → rejeitado. | ✔ proposta do tutor, aceite por AlexandreAlface sem alterações (2026-12-05: "dá commit, eu nunca iria chegar lá") — proposta inteiramente da IA; declarar na T6.2 |
| 17 | (pede proposta) | **Tipos exatos, não `number`.** `int` em códigos, `year`, `load_id`; `["int", "long"]` em `value_1000usd`, `head`, `number` (inteiros que podem passar o int32 — o `pymongo` passa a long sozinho, medido); `double` em `t`; `date` em `release`, `started_at`, `finished_at`, `removed_in`; `objectId` no `_id`. Porquê: o validador existe para apanhar erros do script de carga, e o erro mais provável é o Parquet dar tudo como double — com `number`, `85.0` entraria num campo inteiro (medido, script 16, parte H). Testado: valor `85.0` e `head` como double → rejeitados; `head` acima do int32 (long) → aceite. | ✔ proposta do tutor, aceite por AlexandreAlface sem alterações (2026-12-05: "dá commit, eu nunca iria chegar lá") — proposta inteiramente da IA; declarar na T6.2 |
| 18 | (pede proposta) | **Limites.** `flow`: `enum` `["Import", "Export"]`. Flags: `enum` `["E", "I", "X"]` — rejeita `"A"` (obriga à convenção da resposta 8) e códigos desconhecidos (ex.: `"T"`); se a FAO criar um código novo, a carga **falha com erro** e atualiza-se o validador com `collMod` (G17) e a coleção `flags` — falhar alto é o que se quer para a Veracidade. `minimum: 0` em quantidades e valor (sem negativos, script 16); medido: também rejeita `NaN`. `year`: `minimum: 1986` e **sem máximo** (D2: cada release traz um ano novo; um máximo rejeitaria a carga seguinte) — testado: 2025 aceite, 1985 rejeitado. Países: códigos 1–4999 (agregados de fora, resposta 13). Padrões: `m49` `^[0-9]{3}$`; `cpc` `^[0-9A-Za-z.]{4,8}$` (5 formas medidas, incluindo `2351f`); `sha256` `^[0-9a-f]{64}$`. **O que o `$jsonSchema` não verifica** (dedução; nas fontes lidas não aparece): que um `reporter_code` exista em `paises` (referência a outra coleção) e que um `year` não se repita dentro de `years` (`uniqueItems` compara elementos inteiros, não um campo) → verificações da carga (T3.9). | ✔ proposta do tutor, aceite por AlexandreAlface sem alterações (2026-12-05: "dá commit, eu nunca iria chegar lá") — proposta inteiramente da IA; declarar na T6.2 |
| 19 | (pede proposta) | **Modos e âmbito.** `additionalProperties: false` em todos os níveis, com `_id` nas `properties` (G15) — apanha nomes errados e nomes embebidos (testado: `reporter_name` rejeitado, D8; `quantity.kg` rejeitado); custo: um campo novo exige `collMod` (G17). `validationLevel: "strict"` e `validationAction: "error"` (as omissões, G8): os dados só entram pelos nossos scripts, por isso um documento inválido é um erro do script e deve parar a carga; `warn` só o escreveria no *log*; `moderate` não faz falta (não há documentos antigos inválidos). As **5 coleções** com validador. Depois de um `collMod`, os documentos antigos não são revalidados (G14, G17) → correr `find({$nor: [{$jsonSchema: …}]})` (G18) e esperar 0 (medido na amostra: 0 nas 5 coleções). `bypassDocumentValidation` não se usa (G16; relevante para `mongorestore` na T5.2). Custo medido (indicativo): inserir os 34.870 documentos B2 da amostra levou **0,64 s com validador e 0,30 s sem** (cerca do dobro; 3 repetições) → medir na carga completa (T3.8/T3.9). Alternativa considerada e não proposta: *Schema Versioning pattern* (G19) — um campo de versão em cada documento para conviver com formas diferentes; não é preciso porque todos os documentos têm a mesma forma e só os nossos scripts escrevem. | ✔ proposta do tutor, aceite por AlexandreAlface sem alterações (2026-12-05: "dá commit, eu nunca iria chegar lá") — proposta inteiramente da IA; declarar na T6.2 |

## 7. Conclusão (vai para o `DECISOES.md` depois da comparação)

Redigida pelo tutor a partir das respostas; secções 1–5 confirmadas por AlexandreAlface (2026-12-05); secção 6
(`$jsonSchema`) proposta inteiramente pelo tutor, a pedido, e aceite sem alterações.

- **B2** (secções 1–3): `_id` ObjectId + os 4 campos da chave no topo; nomes em inglês (`reporter_code`,
  `partner_code`, `item_code`, `flow`, `years`, `year`, `quantity.{t, head, number}`, `value_1000usd`); inteiros
  em códigos, ano, valor, cabeças e `number`; `t` em double; sem quantidade → `quantity: {}` (nunca 0 nem NaN);
  lista `years` sem ordem obrigatória; flag **por medida, só quando não é A** (`flag_value`, `flag_t`,
  `flag_head`, `flag_number`; ausente = A). Revisões: **nomes da D7 e da D10**.
- **Índices**: `_id` (automático) + **um só índice único `{partner_code, flow, reporter_code, item_code}`**, que
  serve a unicidade, o *upsert* da carga e a P3 (medido: recusa duplicados; a P3 usa-o). Revisão: **D10** (junta
  os índices 1 e 2).
- **D2** (secção 4): em cada ano, `load_id` (int) = carga que o escreveu; o `release` (Date, data de publicação) e
  as horas de início/fim ficam no documento da carga; *soft delete* = `removed_in` (Date do release em que o valor
  deixou de vir), só nas entradas marcadas. Revisão: **D2** ("release e data de carga em cada ano" → referência à
  carga).
- **Referência** (secção 5): `paises` (`_id` = código FAO, `name` dos dados, `m49` texto; sem agregados);
  `produtos` (`_id` = `item_code`, `name`, `cpc` texto, `quantity_units`; os 572, incluindo os 14 sem dados);
  `cargas` (`_id` int, `release`, `release_type`, `years_loaded`, `started_at`, `finished_at`, `source_files`,
  contagens); `flags` (`_id` = código, `description`).
- **Validação** (secção 6, proposta do tutor aceite): validadores das 5 coleções em
  `AlexandreAlface_validadores.json` — tipos exatos, `additionalProperties: false`, `strict` + `error`, `year`
  sem máximo; testados com dados reais (script 17).
- **Tamanho** (script 16, parte G, BSON sem compressão, sem índices): B2 com este esquema = **2.249,8 MiB**,
  711 bytes por documento, maior documento 4.344 bytes (limite 16 MiB).

Registado em 2026-12-05, a pedido do dono do repositório e **sem a comparação com mppc-dev** (offline): D11 e
revisões da D2, D7 e D10 no `DECISOES.md`; factos dos scripts 16 e 17 no `CONTEXTO.md`; G4–G19 lidas pelo grupo
(verificada). Pendente: comparar com a proposta de mppc-dev quando existir (mudanças → revisão da D11).
*Atualização (2026-12-05):* mppc-dev reviu a D11 em vez de fazer uma proposta às cegas; as respostas de
AlexandreAlface aos 6 pontos estão no `DECISOES.md` (D11, "Revisão") e no `modelacao/esquema_final.md`.
