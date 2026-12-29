# Verificação da Relação entre Índices e *Shard Key* (`trade_flows` e `mirror_flows`) (FB3, #71)

*Rascunho de secção para integração no relatório da Fase 2 (revisto e confirmado por `AlexandreAlface` no PR #75), em resposta direta ao 3.º comentário do feedback da docente da Fase 1: «Por último, verificar a relação entre os índices e a shard key».*

*Decisão de referência:* **D19** (complementa `D10`, `D11` e `D15`) em `DECISOES.md`. *Evidência automatizada:* `analises/37_auditoria_indices_shardkey.py` → `resultados/37_auditoria_indices_shardkey.txt` (`0` falhas sobre a `faostat_trade` real, MongoDB `8.0.23`, portátil com `8 GB` de RAM; também reproduzido sem falhas no portátil com `32 GB` de RAM). *Fontes:* `A8`, `A9` e `G11` (`verificada`), mais `A18` (`$merge`) e `A19` (*MongoDB Limits and Thresholds*, em estado `a ler` até leitura humana pelo grupo — Regra 4) em `docs/fontes/REFERENCIAS.md`.

---

## 1. Regras do MongoDB 8.0 que ligam índices e *shard key*

Num *sharded cluster* MongoDB (`[A8]`, `[A9]`, `[G11]`, `[A18]`, `[A19]`), os índices e a *shard key* estão sujeitos a cinco restrições estruturais que auditámos diretamente sobre os índices reais da `faostat_trade` e sobre a especificação de `mirror_flows` (script `37`):

1. **Índice de suporte obrigatório (*shard key index*):** toda a coleção *sharded* precisa de um índice cujo prefixo (ou definição exata) seja a *shard key* `[A9]`. Segundo a página oficial de limites do MongoDB 8.0 (`[A19]`), esse índice **não** pode ser **descendente, parcial, geoespacial, *multikey* (sobre arrays), de texto nem *wildcard***.
2. **Unicidade global (`unique: true`):** numa coleção *sharded* por intervalos (*ranged*), o MongoDB só consegue garantir unicidade global em índices `unique` se a *shard key* for **prefixo exato** desse índice (e nunca em índices *hashed*, que não suportam `unique`) `[A9]`, `[G11]`.
3. **Diferença crítica no `sh.shardCollection`:** passar o parâmetro `unique: true` diretamente no comando `sh.shardCollection(ns, shardKey, true)` exige que a **própria *shard key*** seja única (e não apenas o índice composto mais longo que a contém). Quando a unicidade vive num índice composto mais largo do que a *shard key*, o particionamento deve ser ativado **sem** `unique: true` — mantendo-se a unicidade global através do índice composto `[A9]`.
4. **Encaminhamento (`mongos`):** *Dedução* a partir das regras do MongoDB `[A8]`/`[A9]` (por validar experimentalmente no cluster na tarefa `FB3.5`): consultas ou escritas cujo filtro inclui o início (prefixo) da *shard key* são encaminhadas apenas aos *shards* relevantes (***targeted***); consultas que usam índices sem esse prefixo são enviadas a todos os *shards* em paralelo (***scatter-gather***), onde cada *shard* continua a executar um `IXSCAN` local pelo índice correspondente.
5. **Requisito do operador `$merge` em coleções *sharded* (`[A18]`):** o `$merge` identifica o documento de destino pelos campos indicados em `on`, exige um índice `unique` exatamente sobre esses campos e, numa coleção *sharded*, exige que `on` contenha a **shard key inteira**.

---

## 2. Matriz completa: Índices × *Shard Key* em `trade_flows`

Na `trade_flows` (`3.319.673` documentos), a *shard key* escolhida em `D15` é **`{partner_code: 1, flow: 1, reporter_code: 1}`** (*ranged*, cardinalidade `58.215`, máx. `458` docs). O script `37` auditou todos os quatro índices reais da base (`0` conflitos, `0` índices extra necessários; a coluna de encaminhamento no `mongos` é **dedução** a partir das regras `[A8]`/`[A9]`, a medir no cluster em `FB3.5`):

| Índice (script `37`, 8 GB RAM) | Campos | Relação com a *shard key* | Unicidade no cluster | Encaminhamento no `mongos` *(Dedução — por medir em `FB3.5`)* | Execução local por *shard* |
|---|---|---|---|---|---|
| `_id_` (`36,2 MiB`) | `{_id: 1}` | Não contém a *shard key* | **Apenas local por *shard*** *(mitigada por `ObjectId`)* | *Dedução:* *scatter-gather* *(nenhuma consulta nossa filtra só por `_id`)* | `IDHACK` / `IXSCAN(_id_)` |
| **`chave_unica`** (`80,3 MiB`, `unique: true`) | `{partner_code: 1, flow: 1, reporter_code: 1, item_code: 1}` | **Suporta a *shard key* (prefixo exato dos 3 primeiros campos)**; ascendente, escalar no `$jsonSchema` (cumpre `[A19]`) | **Global garantida** (todos os produtos do mesmo triplo ficam no mesmo *shard*) | *Dedução:* ***targeted*** em `R1`/`C3` e escritas `F1`/`CRUD` (`1` *shard*); ***targeted*** em `P3`/`R4`/`C7`/`C8` (prefixo `partner_code + flow`) | `IXSCAN(chave_unica)` |
| `declarante_flow` (`22,9 MiB`) | `{reporter_code: 1, flow: 1}` | Não contém o prefixo `partner_code` | Não único | *Dedução:* *scatter-gather* em consultas por declarante (`R2` Portugal, `C6` Rússia exportador) | `IXSCAN(declarante_flow)` local *(compromisso aceite)* |
| `flow_item` (`21,2 MiB`) | `{flow: 1, item_code: 1}` | Não contém o prefixo `partner_code` | Não único | *Dedução:* *scatter-gather* em `P1` (`R3`/`C2`) e `P2` (`C4`/`C5`) | `IXSCAN(flow_item)` local *(paraleliza a `P2` `~23 s` e reduz docs lidos em cada *shard* na `P1`)* |

*(Nota: os tamanhos dos índices no portátil com 32 GB de RAM eram `35,5`, `80,2`, `23,7` e `21,2 MiB`, totalizando os mesmos `160,6 MiB` — script `26`.)*

### Prova empírica de porquê `sh.shardCollection` **não** leva `unique: true` (script `37`)
A medição direta sobre a `faostat_trade` confirma que a *shard key* de 3 campos **não é única por si só**:
- No triplo bilateral `(partner_code: 203 [Espanha], flow: "Export", reporter_code: 174 [Portugal])` existem **`416` documentos** distintos (um por produto agrícola exportado por Portugal para Espanha).
- No maior triplo da coleção — `(partner_code: 79 [Alemanha], flow: "Import", reporter_code: 11 [Áustria])` — existem **`458` documentos** (`58.215` triplos distintos no total, confirmando exatamente o script `31`).

Consequentemente, na Fase 2 o particionamento da `trade_flows` deve ser ativado **sem** `unique: true`:
```javascript
sh.shardCollection("faostat_trade.trade_flows", { partner_code: 1, flow: 1, reporter_code: 1 })
```
O MongoDB reutiliza `chave_unica` como índice de suporte (mantendo exatamente 4 índices, sem redundância) e continua a impedir qualquer fluxo duplicado nos 4 campos através da restrição `unique: true` de `chave_unica` `[A9]`.

---

## 3. Auditoria das operações de escrita do código existente (script `37`)

A auditoria automática sobre `analises/23_carregar.py` (análise AST a todas as chamadas de escrita sobre `tf`), `analises/b2_operacoes.py` e `analises/27_crud.py` confirma a compatibilidade total das operações de produção com o *sharding*:

- **Carregador (`analises/23_carregar.py`, auditado por AST no script `37`):** as únicas escritas diretas sobre `trade_flows` são `tf.insert_many(docs, ordered=False)` na carga inicial (coleção vazia, linha `528`) e `tf.bulk_write([op_f1(d) for d in docs], ordered=False)` nas cargas seguintes (linha `530`), além da chamada a `marcar_removidos(tf, ...)` no passo `6c`.
- **Carga anual incremental `op_f1`** (`UpdateOne(chave(doc), [...], upsert=True)` em `b2_operacoes.py`): inclui os 4 campos da chave natural por igualdade — contendo sempre a *shard key* completa → *Dedução:* **100% *targeted* a 1 único *shard*** (zero *two-phase write* nem *broadcast*).
- **Operações CRUD de escrita (Parte B de `27_crud.py`):** `apagar_fluxo` (`delete_one(k)`), `apagar_ano` (`update_one(k, ...)`), `mudar_valor` (`update_one(k, ...)`) e `criar_fluxo` (`insert_one(doc)`) operam todas sobre a chave completa `k` → *Dedução:* ***targeted* a 1 único *shard***.
- ***Soft delete* (`marcar_removidos` em `b2_operacoes.py`):** usa `update_many` → *Dedução:* *broadcast* controlado a todos os *shards* uma vez no fim de cada carga `full` (comportamento previsto e aceitável dada a periodicidade anual).
- *Nota de rigor:* apenas nos testes unitários descartáveis da Parte A de `27_crud.py` (executados numa base temporária local `t312_teste`) existem `3` chamadas `update_one({"_id": ...})` sem a *shard key*; não fazem parte das operações de produção.

---

## 4. Relação Índices ↔ *Shard Key* ↔ `$merge` na coleção derivada `mirror_flows` (Fase 2, Issue `#22`)

Na Fase 1 (Cap. 5, Tabela 6 / `D15`), a *shard key* escolhida para `mirror_flows` (`18.740.781` documentos sem auto-comércio) foi `{exporter_code: 1, importer_code: 1}` (`34.495` chaves, máx. `15.490` docs = `0,08%`), mas os índices da coleção não tinham ainda sido especificados. Em **D19**, fecha-se essa lacuna definindo:

| Índice (`mirror_flows`, Fase 2) | Campos | Relação com a *shard key* | Unicidade | Encaminhamento no `mongos` *(Dedução — por medir em `FB3.5`)* |
|---|---|---|---|---|
| `_id_` (automático) | `{_id: 1}` | Não contém a *shard key* | Apenas local por *shard* | *Dedução:* *scatter-gather* |
| **`chave_unica_mirror`** (`unique: true`) | `{exporter_code: 1, importer_code: 1, item_code: 1, year: 1}` | **Suporta a *shard key* `{exporter_code, importer_code}` (prefixo exato)** e suporta o `on` do `$merge` `[A18]` | **Global garantida** (0 fluxos bilaterais duplicados) | *Dedução:* ***targeted*** nas escritas `$merge` / *Change Streams* (`1` *shard*) e na `P3` por exportador Rússia (`exporter_code: 185`, prefixo) |

### Obrigação do `$merge` e de `chave_unica_mirror` (`[A18]`)
Na construção e atualização incremental da `mirror_flows` na Fase 2 (`#22`), o estágio `$merge` liga diretamente os índices à *shard key* `[A18]`:
- O `$merge` localiza cada documento existente pelos campos indicados na cláusula **`on`** e **exige um índice único com exatamente esses campos**; sem esse índice único, o `$merge` falha com erro.
- Numa coleção *sharded*, a cláusula **`on` tem obrigatoriamente de incluir a *shard key* inteira**.
- Por isso, **`chave_unica_mirror` tem de ser criada antes do primeiro `$merge`**, usando `on: ["exporter_code", "importer_code", "item_code", "year"]` (que coincide exatamente com o índice único e contém a *shard key* `{exporter_code, importer_code}` como prefixo). Sem indicar `on`, o `$merge` procura também por `_id` — *Dedução:* como cada execução da *pipeline* gera um `_id` novo, nunca encontraria o documento antigo para o atualizar.

Ordem prevista para a Fase 2 (também **sem** `unique: true` na *shard key*, pois há vários produtos e anos por par exportador-importador):
```javascript
// 1. Criar primeiro o índice único que suporta a shard key e o $merge
db.mirror_flows.createIndex(
  { exporter_code: 1, importer_code: 1, item_code: 1, year: 1 },
  { unique: true, name: "chave_unica_mirror" }
)
// 2. Ativar sharding sem unique: true (unicidade global garantida por chave_unica_mirror)
sh.shardCollection("faostat_trade.mirror_flows", { exporter_code: 1, importer_code: 1 })
// 3. Executar a pipeline $merge com on exatamente igual a chave_unica_mirror:
//    { $merge: { into: "mirror_flows", on: ["exporter_code", "importer_code", "item_code", "year"], ... } }
```
Eventuais índices secundários (ex.: `{year: 1, item_code: 1}` para a tarefa `T1.7` `#10`) só serão criados na Fase 2 após medição de seletividade e custo de escrita com `explain("executionStats")`, seguindo a mesma metodologia medida da Fase 1.

---

## 5. Roteiro de validação experimental no cluster *sharded* da Fase 2 (`FB3.5`)

Quando o *sharded cluster* (`configsvr` + `mongos` + *shards* em *replica set*) for levantado na Fase 2, validar experimentalmente as deduções acima (gravando a saída em `resultados/`):
1. Correr `sh.shardCollection("faostat_trade.trade_flows", {partner_code: 1, flow: 1, reporter_code: 1})` com `chave_unica` já existente e confirmar via `db.trade_flows.getIndexes()` que continuam exatamente **4 índices** (nenhum índice redundante criado).
2. Inserir via `mongos` um documento duplicado pela chave natural e confirmar recusa global com erro **`11000`**.
3. Executar `explain("executionStats")` via `mongos` para: (a) `R1` e `P3` (`C7`/`C8`) — confirmar plano `SINGLE_SHARD` / subconjunto *targeted* usando `chave_unica`; (b) `R2`/`C6` (`declarante_flow`) e `C2`/`C4` (`flow_item`) — confirmar `SHARD_MERGE` (*scatter-gather*) com `IXSCAN` local em cada *shard*.
4. Repetir os passos 1–3 para `mirror_flows` com `chave_unica_mirror` criada antes do primeiro `$merge` (`on: ["exporter_code", "importer_code", "item_code", "year"]`).
