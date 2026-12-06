# T3.7 — Proposta de AlexandreAlface: script de preparação (e o que fica pronto da carga)

Feita sem ver a proposta do outro membro (mppc-dev faz a mesma Issue em paralelo; depois o tutor compara).
Responder por palavras próprias; o tutor comenta. Ler antes: `DECISOES.md` (D2, D7, D8, D11 com a "Revisão"),
`modelacao/esquema_final.md`. Evidência nova: `analises/20_factos_preparacao.py` →
`resultados/20_factos_preparacao.txt`. Fontes novas G28–G32 em `docs/fontes/REFERENCIAS.md`: **a ler**.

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
| 1 | | | |
| 2 | | | |
| 3 | | | |

## 2. Um script ou dois

Factos:
- O plano separa T3.7 (preparação), T3.8 (protótipo) e T3.9 (carga completa **com medição** de tempos e tamanhos
  e validação das contagens).
- Tempos medidos no B2 inteiro (indicativos, uma corrida, máquina de AlexandreAlface):

  | Passo | Tempo | Fonte |
  |---|---:|---|
  | DuckDB: 52,4 M linhas → 26.313.458 linhas "documento + ano" (unidades lado a lado) | 2,4 s | script 20, B1 |
  | Python: agrupar essas linhas em 3.319.673 documentos (como os scripts 17 e 18) | 51,2 s | script 20, B2 |
  | Alternativa: DuckDB agrupa em listas (8,8 s) + Python só tira nulos e converte tipos (27,9 s) | 36,7 s | script 20, B3 |
  | Carga do B2 inteiro (preparação + inserção), dos quais dentro de `insert_many` | 117 s / 76 s | script 18, A |

- Um ficheiro intermédio em Parquet (fora do Git, em `dados/`) ocupa 261,7 MiB (linhas "documento + ano") ou
  202,6 MiB (documentos já agrupados); o Parquet de origem tem 404,0 MiB (script 20, B4).
- A máquina de mppc-dev tem 8 GB de RAM (Windows; `DUCKDB_MEMORY_LIMIT=4GB`) — reportado por ele.

Perguntas:
4. **Um script** (prepara e carrega de seguida) **ou dois** (prepara → ficheiro intermédio; outro carrega e mede)?
   O que ganham e o que perdem em cada caso? Pensem em: o que a T3.9 quer medir (só a carga, ou preparação + carga);
   repetir a carga sem preparar de novo; o protótipo da T3.8; o colega a correr no Windows.
5. Se escolherem dois: o que fica no ficheiro intermédio (as linhas "documento + ano" ou os documentos já agrupados)
   e em que formato? O que tem de sobreviver à passagem pelo ficheiro (lembrem-se dos tipos: `85.0` vs `85`)?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 4 | | | |
| 5 | | | |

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
| 6 | | | |
| 7 | | | |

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
| 8 | | | |
| 9 | | | |
| 10 | | | |
| 11 | | | |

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
| 12 | | | |
| 13 | | | |
| 14 | | | |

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
| 15 | | | |
| 16 | | | |

---

## Conclusão (preenche-se depois das respostas)
