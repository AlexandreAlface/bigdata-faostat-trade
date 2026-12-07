# T3.12 — Proposta de AlexandreAlface: código CRUD com casos do domínio (Issue #24)

AlexandreAlface faz a secção 3 sozinho; mppc-dev faz a secção 4 e **revê o PR** (divisão de 2026-12-07, `ia/REGISTO_USO_IA.md`).
Não há proposta paralela para comparar.

**Formato pedido por AlexandreAlface:** primeiro os factos; depois **só as perguntas ★** (as que mudam código ou uma
decisão — respondes tu); o resto são **propostas do tutor**, explicadas com fonte e medição, que confirmas de uma vez
("sim", ou "muda a proposta X").

**Já decidido (não se reabre aqui):** D2 — valores que deixam de vir num `full` ficam **mantidos e marcados**
(*soft delete*; apagar foi rejeitado: perde histórico). D11 — `years.removed_in_load_id` (int ≥ 1, a carga que deixou de
trazer o valor; ausente = em vigor), validador `strict`, `years` com `minItems: 1`, chave única
`{partner_code, flow, reporter_code, item_code}`. D12, ponto 7 — a carga anual escreve os anos com a **F1** (`$filter` +
`$concatArrays`, *upsert*); ponto 8 — *soft delete* **só num release `full`, só nos anos que a carga traz, só nas entradas
que ela não escreveu**; "código e demonstração na T3.12". D10 (revisão T3.11) — 4 índices; janelas de anos sempre com
`$elemMatch`; fronteira T3.13/T5.3.

**Bases:** `faostat_trade_proto` (Portugal, cargas 1 e 2 da T3.8; fica para a T3.12) e `faostat_trade` (**só leitura**).

**Evidência:** `analises/27_crud.py --parte A` → `resultados/27_crud_factos.txt` (MongoDB 8.0.38, esta máquina; tempos
indicativos). As duas bases só foram **lidas**; os testes de escrita correram numa base temporária `t312_teste` (cópia de
2 documentos reais, apagada no fim). Fontes novas G46–G48 (`docs/fontes/REFERENCIAS.md`, **a ler**).

---

## 1. Factos medidos

### 1.1 Estado das bases (A1)

| Base | Documentos | Entradas (documento + ano) | Marcadas | Cargas |
|---|---:|---:|---:|---|
| `faostat_trade_proto` | 33.860 | 302.816 | 0 | 1: 1986–2023, `full`, Portugal, 32.971 criados · 2: 2024, `full`, Portugal, 889 criados, 13.526 alterados |
| `faostat_trade` | 3.319.673 | 26.313.458 | 0 | 1: 1986–2023, `full`, 3.264.379 criados · 2: 2024, `full`, 55.294 criados, 941.016 alterados |

As 4 cargas são do **mesmo release** (23/12/2025) e nenhuma tem `entries_removed` (o 23 ainda não faz *soft delete*:
"fica para a T3.12", D12 revisão T3.8, ponto 4).

### 1.2 A regra do *soft delete* nas cargas reais (A2, só contar)

Regra (D12, ponto 8): carga `full`; entrada de um ano que a carga traz (`years_loaded`); `load_id` ≠ esta carga; ainda
sem marca; no subconjunto da carga (`reporter_code`, se houver).

| Base | Carga | Entradas que marcaria | Procurar |
|---|---|---:|---|
| proto | 1 (1986–2023) | 0 | `IXSCAN(declarante_flow)`, 0,05 s |
| proto | 2 (2024) | 0 | `IXSCAN(declarante_flow)`, 0,06 s |
| `faostat_trade` | 1 (1986–2023) | 0 | `COLLSCAN`, 3,81 s |
| `faostat_trade` | 2 (2024) | 0 | `COLLSCAN`, 2,18 s |

- **Com dados reais não há nenhum caso:** um só release, e cada carga traz anos que nenhuma outra escreveu. Dedução: dá
  sempre 0 com este release, seja qual for a ordem das cargas.
- **Custo de procurar na base inteira:** 2–4 s, contra 277–337 s de cada carga completa (T3.9), ou seja ~1% (dedução:
  aritmética de números medidos). Sem índice nos anos (`{years.year}` e `{years.load_id}` foram rejeitados na T3.11),
  é um `COLLSCAN`.

### 1.3 Documentos de Portugal no protótipo (A3)

| História | Documentos |
|---|---:|
| só 2024 (criados pela carga 2) | 889 |
| 2024 + anos anteriores (alterados pela carga 2) | 13.526 |
| sem 2024 | 19.445 |
| com um só ano (qualquer) | 9.217 |

Escolhidos pela **regra fixa dos exemplos do script 23** (o de maior valor em 2024), dados reais:
- **X** (criado pela carga 2): Portugal → Dinamarca, *Raw cane or beet sugar* (162), Export, **só 2024**:
  20.553,38 t, 12.885 mil USD.
- **Y** (alterado pela carga 2): Portugal → Espanha, *Olive oil* (261), Export, **39 anos** (1986–2024); 2024:
  128.105,7 t, 819.843 mil USD.

### 1.4 Leituras por chave (A4, `explain("executionStats")`)

| Leitura | Proto | `faostat_trade` |
|---|---|---|
| Y pela chave natural (4 campos) | `IXSCAN(chave_unica)`: 1 chave, **1 documento** examinado, 0 ms | igual: 1 documento, 0 ms |
| Portugal, Export | `IXSCAN(declarante_flow)`: 20.086 examinados = devolvidos, 14 ms | igual: 20.086, 25 ms |
| Portugal, Export, 2024 em vigor (`$elemMatch`) | 20.086 examinados → 8.783 devolvidos, 49 ms | igual: 8.783, 46 ms |

Os tempos (ms e s) são de uma corrida e **variam entre corridas** (indicativos); os planos e os documentos examinados não
mudam. *Correção da revisão do PR #52 (mppc-dev):* as tabelas §1.2 e §1.4 tinham os tempos da 1.ª corrida da parte A e não
os da corrida gravada em `resultados/27_crud_factos.txt`; agora têm os da corrida final.

As leituras de um fluxo ou de um país já estão servidas pelos índices da D10/D11. O ano filtra-se depois do `FETCH` (não
há índice nos anos — T3.11).

### 1.5 O que acontece a uma entrada marcada (A5, base `t312_teste`: X e Y reais; a marca escreve-se à mão e a base apaga-se no fim)

- Marcar a entrada 2024 de X e de Y com `update_many` + `arrayFilters` (`years.$[e].removed_in_load_id = 3`, int):
  2 documentos modificados; o **validador `strict` aceita** a marca. Entradas em vigor 40 → 38.
- `removed_in_load_id` como double (`3.0`) ou string (`"3"`): **recusado (121)**.
- **Que documentos cada filtro devolve** (X só tem 2024, marcado; Y tem 38 anos em vigor + 2024 marcado):

| Filtro | Documentos | Certo? |
|---|---:|---|
| `{"years.removed_in_load_id": {$exists: false}}` — **a forma escrita na D11, ponto 8** | **0** | **não**: perde Y (38 anos em vigor) |
| `{years: {$elemMatch: {removed_in_load_id: {$exists: false}}}}` (algum ano em vigor) | 1 (Y) | sim |
| `{years: {$elemMatch: {year: 2023, removed_in_load_id: {$exists: false}}}}` | 1 (Y) | sim |
| `{years: {$elemMatch: {year: 2024, removed_in_load_id: {$exists: false}}}}` | 0 | sim |
| `{"years.year": 2024}` (ignora a marca) | 2 | não: conta 2024 marcados |

- **A F1 apaga a marca quando o ano volta:** reescrever a entrada 2024 real de Y com a F1 do 23 → 1 modificado; 1 só
  entrada 2024 (sem duplicar), **sem marca**; 39 anos. Dedução: a F1 tira o ano e põe a entrada nova, e a nova não traz
  a marca. Se um release futuro voltar a trazer o valor, ele volta a estar em vigor sem código extra.
- `$pull` do único ano de X: **recusado (121, `minItems: 1`)**. Um fluxo apaga-se fisicamente como documento, não ano a
  ano até ficar vazio (como no script 20, C2: 535 `$pull` recusados).
- Inserir outro documento com a chave natural de Y: **recusado (11000, `chave_unica`)**.
- Valor de 2024 de Y escrito como double (`819843.0`, como vem do Parquet): **recusado (121)** — por isso o 23 converte
  com `int()`/`float()` (armadilha do `CONTEXTO.md`).

**Fontes:** G46 (`$[<identifier>]`: *"identifies the array elements that match the arrayFilters conditions for an update
operation, e.g. db.collection.updateMany()"*); G47 (sem `$elemMatch`, *"the query selects those documents whose array
contains any combination of elements that satisfies the conditions"*); G48 (`$elemMatch` *"matches documents that contain
an array field with at least one element that matches all the specified query criteria"*). **Nenhuma destas páginas diz
o que faz `$exists: false` num campo dentro de uma lista**: o comportamento da tabela acima é o **medido** (A5).

---

## 2. Perguntas ★ (mudam o carregador ou uma decisão)

**★1. O *soft delete* entra no carregador (`23_carregar.py`), ou fica só na demonstração do 27?**
Factos: §1.2 e §1.5. A D12, ponto 8, define-o como um passo **da carga**: um release `full` que deixa de trazer um valor só
é detetado por quem carrega esse release. Hoje o 23 escreve "Soft delete não aplicado (T3.12)". Procurar as entradas custa
2–4 s na base inteira (~1% de uma carga).
- **(A)** No 23 e no 27, com **o mesmo código**: a F1 e o *soft delete* passam para um módulo partilhado
  (`analises/b2_operacoes.py`, sem número porque não é um passo da ordem de execução: o 23 e o 27 importam-no). Corre
  depois de escrever todos os blocos e antes das verificações; escreve `entries_removed` na `loads`. Custo: mexer no 23
  (testar de novo no protótipo e um "já carregado" na `faostat_trade`, que não escreve nada).
- **(B)** No 23 e no 27, com o código copiado (cerca de 10 linhas iguais nos dois). Custo: duas cópias que podem
  divergir.
- **(C)** Só no 27 (demonstração); o 23 continua sem ele e fica escrito como limitação. Custo: um `full` futuro carregado
  pelo 23 não marca nada e os valores antigos continuam "em vigor" sem aviso.

Pensa: se em dezembro de 2026 a FAO publicar um `full` sem um valor que já estava na base, qual destas três o deteta?
Ser um módulo sem número quebra a regra dos nomes do `CLAUDE.md` (`analises/NN_nome.py`)? Repara que a regra é sobre
scripts que produzem resultados.

**★2. Como se demonstra o *soft delete* sem caso real e sem inventar dados (regra "proibido usar dados sintéticos")?**
Factos: §1.2 (0 casos com o release que temos) e §1.5. O que se pode simular sem inventar nenhum valor é **a ausência**:
- **(A)** Uma **carga 3 simulada** no protótipo: o ficheiro real de 2024 de Portugal (`preparado/2024_r174`, 14.415
  documentos) **sem X e sem Y**, escrito com a F1 como `load_id` 3 (release 23/12/2025, `full`, anos [2024]). A regra
  marca as entradas 2024 de X e de Y (as únicas que a carga 3 não escreveu). Todos os valores escritos são reais; a única
  coisa simulada é "este release não trouxe X e Y", e a saída diz isso em cada linha. No fim a base volta ao estado
  anterior (proposta B).
- **(B)** Só o caso real: a regra corre sobre as cargas 1 e 2 e marca 0 (§1.2). O código existe, mas nunca se vê uma
  marca.
- **(C)** Um release anterior **real** da FAO (por exemplo, o de dezembro de 2024), carregado antes do atual: as ausências
  seriam reais. **Não verificado:** não sei se a FAO disponibiliza releases antigos para descarregar (não há fonte
  registada). Seriam mais 8,5 GB e a preparação e carga outra vez, a 3 dias da entrega.

Pensa: omitir dois documentos reais de um ficheiro real é "dado sintético"? Como o escreverias numa frase no relatório,
ao lado da frase de honestidade da D2 ("não reproduz a história real das publicações da FAO")?

| # | Resposta (AlexandreAlface) | Comentário do tutor | Estado |
|---|---|---|---|
| ★1 | "A" | Módulo partilhado `analises/b2_operacoes.py` (F1, conversão dos documentos, *soft delete*), importado pelo 23 e pelo 27: o que a demonstração mostra é o código que a carga corre. | ✔ decidido (AlexandreAlface, 2026-12-07) |
| ★2 | "A" — depois de perguntar "mas nós simulamos as cargas, não?" | Sim: as cargas 1 e 2 já partem um só release por ano de referência (D2, frase de honestidade); a carga 3 é o mesmo tipo de simulação (corta um ficheiro real, não inventa valores). Diferença a dizer no relatório: a chegada de um ano novo tem fonte (D3); um valor que deixa de vir **não tem fonte nem caso medido** — demonstra-se com uma ausência simulada. A regra 5 do enunciado (não fabricar evidências) obriga a que a saída diga "simulação" em cada linha. | ✔ decidido |

---

## 3. Propostas do tutor (por confirmar de uma vez)

**Proposta A — os casos CRUD (todos com dados reais de Portugal; a mesma regra fixa do 23 para escolher X e Y).**
Cada caso imprime o que significa no domínio, a operação (pymongo), o **antes** e o **depois** (documento resumido e
contagens) e como se desfaz.

| # | Caso no domínio | Operação | Antes → depois | Desfaz-se com |
|---|---|---|---|---|
| R1 | "O que exporta Portugal para Espanha em azeite, ano a ano, e de que release vem cada valor?" | `find_one` pela chave natural (`chave_unica`, 1 documento) + `$lookup` dos nomes (`countries`, `items`) e da carga (`load_id` → `loads.release`) | — (leitura) | — |
| R2 | "Que fluxos de exportação de Portugal têm 2024 em vigor?" | `count_documents` + 3 exemplos, com `$elemMatch` (ano + sem marca), `declarante_flow` | — | — |
| D1 | **Delete físico** — "anular a carga de 2024 em dois fluxos" (operação de administração: carga feita por engano) | X: `delete_one` (só tinha 2024; o `$pull` do único ano é recusado — §1.5); Y: `$pull` do ano 2024 | X existe → não existe; Y 39 → 38 anos | C1 e U1 |
| C1 | **Create** — "um fluxo novo aparece num release": Portugal começa a exportar açúcar para a Dinamarca em 2024 | F1 com *upsert* da linha real de X lida de `preparado/2024_r174/trade_flows.parquet` (como o 23 cria) | X não existe → existe, 1 ano | (é ele que repõe o D1) |
| C2 | Create recusado: o mesmo fluxo duas vezes | `insert_one` com a chave de Y | 11000; base igual | — |
| U1 | **Update** — "chega o ano novo de um fluxo que já existia": 2024 do azeite para Espanha | F1 da linha real de Y do mesmo ficheiro | 38 → 39 anos | (repõe o D1) |
| U2 | Update repetido (a carga corre duas vezes) | a mesma F1 outra vez | 0 modificados; 39 anos, sem ano repetido | — |
| U3 | Update recusado: o valor com o tipo do Parquet | `$set` de `819843.0` (double) | 121; base igual | — |
| D2 | **Soft delete** — "o release seguinte deixou de trazer X e Y" (se ★2 = A) | carga 3 simulada (★2) + marcar (`update_many` + `arrayFilters`, G46) + leituras com e sem o filtro certo (proposta D) | 0 → 2 entradas marcadas; `entries_removed` 2 | repor os documentos guardados antes + apagar a `loads` 3 |

Não entram, porque não têm caso real: uma **revisão** de um valor (não existe outro release para dar o valor revisto: seria
inventar um número) e mudar um nome de país (os nomes dos dados e da lista só diferem na pontuação — script 16).

**Proposta B — onde corre e como se garante "a base como estava".**
- **Escritas só na `faostat_trade_proto`.** O 27 **recusa** escrever se `MONGO_DB` for a `faostat_trade` (como as proteções
  do 23). Também recusa começar se o protótipo não estiver no estado da T3.8 (cargas 1 e 2 terminadas, 0 marcas): assim
  não se demonstra sobre um estado desconhecido.
- **Leituras R1/R2 também na `faostat_trade`** (só leitura), para mostrar o mesmo plano com 3,3 M documentos (§1.4).
- **Impressão digital** do protótipo **antes e no fim**: nº de documentos e de entradas + sha256 dos documentos (BSON,
  ordenados pela chave natural, **sem o `_id`**) + as 5 coleções. No fim tem de ser **igual**; senão o script diz FALHA.
  Porquê sem o `_id`: o C1 recria X com um ObjectId novo, como faria uma carga real. Nada aponta para o `_id` do B2 (a
  chave são os 4 campos, D11, ponto 1).
- **Antes de cada escrita guardam-se os documentos tocados** (X, Y e, no D2, os 14.415 de 2024). Se o script falhar a
  meio, a base recupera-se com os dois comandos da T3.8 (`23_carregar.py … 1986-2023_r174 --recomecar` e depois
  `… 2024_r174`; ~5 s). O README diz isto.

**Proposta C — o código do *soft delete* (o que muda conforme a ★1).**
- Uma operação só: `update_many` com o filtro da §1.2 e `{$set: {"years.$[e].removed_in_load_id": L}}` com o mesmo
  `arrayFilters`. É idempotente: as entradas já marcadas ficam de fora.
- **Ordem na carga:** **depois** de todos os blocos escritos e **antes** das verificações e do `finished_at`. Se corresse
  a meio, marcaria entradas que a carga ainda ia reescrever. Dedução: numa retoma a F1 reescreve as entradas trazidas, sem
  marca (§1.5), e a regra corre outra vez com o mesmo resultado.
- `entries_removed` = entradas marcadas por esta carga, contadas na base (como os outros contadores, D12 revisão T3.8).
- **Verificações novas (c):** `removed_in_load_id` que não existe na `loads` = 0; entrada marcada pela carga que a
  escreveu (`removed_in_load_id` ≤ `load_id`) = 0.
- Só `full` (`revision`/`partial` nunca marcam; o tipo vem de `releases.json`).

**Proposta D — o que as leituras fazem com as entradas marcadas (corrige a D11, ponto 8, e o `esquema_final.md`).**
- **Filtrar sempre por entrada, nunca por documento:** no filtro, `years: {$elemMatch: {…, removed_in_load_id: {$exists:
  false}}}`; depois de um `$unwind`, `{"years.removed_in_load_id": {$exists: false}}` (aí cada entrada é um documento).
  A forma da D11 (`{"years.removed_in_load_id": {$exists: false}}` no documento) **perde o documento inteiro** quando um só
  ano está marcado: §1.5, 0 em vez de 1.
- **Contar fluxos** = documentos com algum ano em vigor (`$elemMatch`). X marcado (todos os anos marcados) continua na
  coleção mas não conta.
- **Leitura de histórico** (R1 com `--com-removidos`, ou uma linha à parte): mostra as entradas marcadas com "já não vem
  no release de 23/12/2025 (carga 3)". É para isto que se marca em vez de apagar (D2).
- Esta regra passa para a T3.13 (as consultas de P1–P3).

**Proposta E — Update e Delete: regras que ficam escritas.**
- Anos de um fluxo: **só F1** (substitui o ano se existir, acrescenta se não). Nunca `$push` (duplica numa 2.ª corrida;
  script 20, C2). Tipos: `int()` nos inteiros, `float()` em `t` (§1.5: o double do Parquet é recusado).
- Os 4 campos da chave **não se alteram**: identificam o fluxo. Um fluxo "com outra chave" é outro documento (apagar +
  criar).
- **Delete físico só em administração** (anular uma carga feita por engano, bases de teste); o desaparecimento de dados da
  fonte é **sempre *soft delete*** (D2). Um fluxo apaga-se inteiro (`delete_one`), não ano a ano (§1.5).

**Proposta F — fronteira com a T3.13.**
- **T3.12 (esta):** operações sobre **um fluxo ou um país** — ler pela chave ou pelo declarante, com nomes e com o release
  de cada valor; criar, atualizar, apagar e marcar, com antes/depois; a regra das entradas marcadas.
- **T3.13:** as **agregações** de P1, P2 e P3 na `faostat_trade` (filtros da T3.1, `$elemMatch` na janela, índice de cada
  uma com `explain`) — **com a regra da proposta D**. Somas, tops e RCA são da T3.13/Fase 2, não daqui.

| Proposta | Estado |
|---|---|
| A, B, C, D, E, F | ✔ confirmadas por AlexandreAlface ("sim, desde que faça jus ao enunciado e ao nosso projeto") — **propostas do tutor** |

Enunciado (secção 3, Fase 1): *"Apresentação do código de criação e operações CRUD (Create, Read, Update, Delete)"*. O
**código de criação** (coleções, validadores `$jsonSchema`, índices, compressor) já está no passo 3 do `23_carregar.py` e
em `modelacao/T3.5_propostas/AlexandreAlface_validadores.json`; as **operações CRUD** ficam no 27, cada uma numa função
curta, para se poder mostrar no relatório e nos slides.

---

## Conclusão (2026-12-07)

**Código**
- `analises/b2_operacoes.py` (novo, ★1 A): `documento`, `op_f1` (a F1), `filtro_soft_delete`, `marcar_removidos`,
  `contar_marcadas`, `EM_VIGOR`. Importado pelo 23 e pelo 27: a demonstração corre o mesmo código que a carga.
- `analises/23_carregar.py`: passo **6c. soft delete** num release `full` (depois de escrever, antes de verificar); grava
  `entries_removed`; verificação (c) com **`removed_in_load_id` desconhecido** e **marca que não é de uma carga posterior**
  à que escreveu a entrada; `years.removed_in_load_id` entra no teste de `null`. Testado numa base temporária
  (`resultados/23_carregar_t312_teste_carga.txt`): as duas cargas de Portugal com 0 marcas, `entries_removed` 0 e o estado
  inteiro igual ao manifesto `1986-2024_r174`; **teste negativo** com duas marcas erradas escritas à mão → FALHA nas duas
  (1 e 1). Esse teste apanhou um erro meu: num `$expr` um campo ausente compara como menor do que qualquer número (a
  1.ª versão contou 38 em vez de 1); corrigido com `$exists` antes de ir para o PR.
- "Já carregado" depois da mudança: protótipo e `faostat_trade` com 0 falhas (as duas só lidas). Na `faostat_trade` a
  verificação (c) passou de 18,7 s para **26,6 s** (+7,9 s; uma corrida de cada, indicativo); o "já carregado" inteiro
  73,1 s (soma das fases no resultado; antes escrevi 74 s, o tempo da shell com o arranque do processo). *Depois da revisão
  do PR #52:* sem nenhuma marca o 2.º teste novo não corre → (c) **21,3 s** (+2,6 s face a 18,7 s), "já carregado" 68,1 s.
- `analises/27_crud.py`: parte A (factos, §1) e parte B (os casos da proposta A) →
  `resultados/27_crud_faostat_trade_proto.txt`. `--falhar-em D1|D2` testa a reposição
  (`…_falha_D1.txt`, `…_falha_D2.txt`: nos dois o protótipo ficou como estava, código 3).

**Resultado da parte B** (protótipo; ~12 s na 1.ª versão, **13 s** com R3/R4 — `16:10:53 → 16:11:06`; 12 s na corrida final)
- R1: Portugal → Espanha, azeite: 2021–2023 da carga 1 e 2024 (819.843 mil USD) da carga 2, as duas do release de
  23/12/2025. `IXSCAN(chave_unica)`, 1 documento examinado (no protótipo e na `faostat_trade`).
- R2: 8.783 fluxos de exportação de Portugal com 2024 em vigor (as duas bases); os 3 maiores: Espanha/azeite 819.843,
  Brasil/azeite 477.576, Itália/cigarros 380.484 mil USD. No protótipo o planeador escolheu umas vezes o `declarante_flow` e
  outras o `flow_item`. Os dois examinam os mesmos 20.086 documentos, porque no protótipo todos os Export são de Portugal
  (dedução).
- D1: `$pull` do único ano de X recusado (121) → `delete_one(X)`; `$pull` do 2024 de Y → 33.860 → 33.859 documentos,
  302.816 → 302.814 entradas; a impressão digital muda (prova de que deteta a diferença).
- C1 + U1: a F1 com as linhas reais do ficheiro de 2024 → 1 criado (X), 1 modificado (Y); contagens de volta ao início.
  U2: 0 criados, 0 modificados, 0 anos repetidos. C2: 11000. U3: 121. X e Y iguais ao início (sem o `_id`; o de X é novo).
- D2 **[SIMULAÇÃO]**: a carga 3 (ficheiro real de 2024 sem X e Y) modifica 14.413 documentos; `marcar_removidos` marca
  **2** entradas (`entries_removed` 2); o histórico de Y mostra 2024 "já não vem no release de 2025-12-23 (carga 3)".
  Fluxos com algum ano em vigor 33.859; **filtro da D11 33.858** (perde Y); Portugal Export com 2024 em vigor 8.781
  (sem olhar para a marca, 8.783); exportações de 2024 em vigor 10.209.373 + marcadas 832.728 (= X + Y). Invariantes 0;
  marcar outra vez → 0 marcas novas.
- Reposição: 14.415 documentos e `loads` 3 → **impressão digital igual antes e depois; 0 marcas.**

**Registo:** D11 (ponto 8 corrigido), D12 (ponto 8 implementado) e D2 em `DECISOES.md`; factos e armadilhas no
`CONTEXTO.md`; `esquema_final.md` com o filtro por entrada. Para a T3.13: a regra da proposta D em todas as consultas.
Para o relatório (T6.2): ★1 e ★2 respondidas por AlexandreAlface; propostas A–F do tutor, confirmadas.

---

## Acrescento (2026-12-07): R3 e R4 — um caso CRUD por pergunta

Pergunta de AlexandreAlface: "isso não se faz para as 3 perguntas?". Resposta do tutor: as **agregações** de P1–P3 são da
T3.13 (e, pelo enunciado, *MapReduce / Aggregation* é da **Fase 2**, alínea c); o protótipo só tem Portugal como
declarante, por isso P1 e P3 inteiras só fazem sentido na `faostat_trade`. O CRUD já tocava a P2 (Y = azeite, nicho de
Portugal). **Proposta do tutor, confirmada por AlexandreAlface ("sim, acrescenta R3 e R4"):** duas leituras simples
(contagem com o filtro da pergunta + `explain`; os 3 maiores com um `aggregate` só de `$unwind`/`$sort`/`$limit`/`$lookup` — sem `$group` nem somas, que são as agregações analíticas da T3.13/Fase 2), no protótipo e, só com leitura, na `faostat_trade` com o filtro da pergunta:

| # | Pergunta | Protótipo (Portugal) | `faostat_trade` (todos os declarantes) |
|---|---|---|---|
| R3 | P1 — cereais (CPC `011`, 15 produtos) importados com algum ano em vigor em 2016–2023 (`$elemMatch`) | 267 fluxos; `IXSCAN(flow_item)`, 390 examinados; maiores em 2020: trigo de França 139.201 → 154.615 → 160.051 mil USD (2019–2021); milho da Ucrânia 158.168 → 138.255 → 177.355; milho do Brasil 143.735 → 134.891 → 134.446 | 27.484 fluxos (= script 26); `IXSCAN(flow_item)`, 42.587 examinados |
| R4 | P3 — importações declaradas da Rússia com algum ano em vigor em 2017–2023, com a flag | 60 fluxos; `IXSCAN(chave_unica)`, 93 examinados; maiores em 2022: milho 16.264 mil USD, bagaço/sêmea de trigo 2.717, polpa de beterraba 1.820 — todos flag A | 10.792 fluxos (= script 13/26); `IXSCAN(chave_unica)`, 15.628 examinados |

Os números da `faostat_trade` coincidem com os dos scripts 13 e 26 (conferência cruzada). Não são as respostas: a P1 soma o
painel de declarantes e a P3 junta o que todos os parceiros declaram (agregações — T3.13/Fase 2).

**Proposta do tutor para o relatório (do enunciado, Fase 2, alínea c):** apresentar cada caso CRUD com **objetivo, código,
resultado e interpretação** — o formato que o enunciado pede para as agregações; aplica-se igual aqui e deixa a secção
coerente com a Fase 2.

---

## Revisão do PR #52 por mppc-dev (2026-12-07; revisão preliminar, a partir do diff — ele ainda vai correr os scripts na máquina de 8 GB)

Cada ponto conferido contra o código e `resultados/`. **Todos se confirmaram**; o que se mudou:

**1. Números** — os tempos da §1.2/§1.4 vinham da 1.ª corrida da parte A (refeita depois da arrumação do código: comparei os
factos e esqueci-me dos tempos) → atualizados para a corrida gravada, com a nota "variam entre corridas"; "74 s" → 73,1 s
(o resultado); "~12 s" → 13 s com R3/R4; os `…_falha_*.txt` refeitos com a versão final (incluem R3/R4).

**2. `analises/27_crud.py`**
- `--sufixo` (como o 26): `…_mppc-dev.txt` sem apagar os daqui.
- **A saída só se escreve depois das proteções** (`comecar_a_gravar`): testado — a recusa na `faostat_trade` não cria
  ficheiro e a recusa com `t312_teste` existente deixa `27_crud_faostat_trade_proto.txt` igual (sha256).
- **Reposição por conteúdo:** no `finally`, X e Y comparam-se com os guardados (sem `_id`, anos ordenados) e repõem-se se
  diferirem; o C1 e o U1 passaram a escritas separadas e há `--falhar-em C1` (X criado, Y ainda sem 2024) → **reposto,
  impressão digital igual**. Comentário dos `guardados_2024` corrigido (o `_id` de X já é o novo).
- R3 lê 2019–2021 com `ano_em_vigor` (proposta D também no cliente).
- **Recusa sem os 4 índices** (`chave_unica`, `declarante_flow`, `flow_item`) no protótipo e na `faostat_trade`, com a forma
  de os criar (23, "já carregado").
- Windows: `with open(…, "rb")`; caminhos com `/`.
- Terminologia: R1/R3/R4 usam `aggregate` só para nomes ($lookup) e "os 3 maiores" ($unwind/$sort/$limit); a única soma
  ($group) é a do D2, para mostrar o efeito do filtro. Docstring e ficha dizem-no.
- R4: os 3 exemplos são todos flag A → o 27 conta agora os fluxos com alguma flag não A em 2017–2023: protótipo **0** (valor e
  toneladas); `faostat_trade` **78** no valor e **580** nas toneladas — a Veracidade da P3 só aparece na base completa.

**3. `analises/23_carregar.py`**
- `tabela_loads` com a coluna **`removidas`** (`entries_removed`).
- Passo 6c dentro de `try/except ConnectionFailure` (como o passo 6): regista e sai com código 1 sem `finished_at`. **Não
  testado** (precisaria de parar o servidor durante os ~2–4 s do *soft delete*).
- (c): sem marcas, o 2.º teste não corre → 26,6 → **21,3 s** na `faostat_trade`.
- `--conferir-estado` conta só as **entradas em vigor** (filtro por entrada) e avisa se houver marcadas. Teste negativo
  refeito com `--conferir-estado`: AVISO e 302.814 anos em vez de 302.816 (as 2 marcadas fora) — FALHA esperada, escrita no
  resultado antes da corrida.

**4. Documentação** — `esquema_final.md` com 607,3 MiB (T3.11) ao lado dos 604,7 da T3.9; fonte nova **G49** (`$exists`: só
*"returns only the documents that do not contain the field"*; **não fala de listas** → a correção da D11 continua a assentar na
medição, com G47 como apoio); G41–G49 continuam "a ler" — só o grupo as pode passar a "verificada", depois de as ler.

**Pontos de opinião:** a mensagem da revisão trazia as posições de mppc-dev como texto de exemplo ("[EDITAR ANTES DE
ENVIAR]") → **não se registam como posição dele** até ele as confirmar.
