# T3.9 — Proposta de AlexandreAlface: carga completa, medições e contagens finais

Feita sem ver a proposta do outro membro: mppc-dev faz a mesma Issue (#21) em paralelo, com as perguntas do seu
próprio tutor, e depois o tutor compara as duas. Responder por palavras próprias; o tutor comenta. As perguntas
marcadas com **★** mudam código (o carregador, script 23, o script 24 ou um script novo); as outras mudam o que se mede ou
mostra. Ler antes: `DECISOES.md` (D11 e D12, com as revisões da T3.8, incluindo a "comparação com mppc-dev") e
`modelacao/T3.8_propostas/comparacao.md` (o que ficou para a T3.9).

**Já decidido (não se reabre aqui; se uma resposta o mudar, isso é uma revisão dessa decisão):**
- D11 (esquema, tipos, validadores `strict`/`error`, índices `_id` + único `{partner_code, flow, reporter_code,
  item_code}` + `{reporter_code, flow}`, nomes em inglês; a ficha da T3.5 deixou "o efeito dos nomes no disco" para
  **medir na T3.9**, ponto 3).
- D12: base `faostat_trade`, coleção `trade_flows`; preparação (script 22) → intermédio → carregador (script 23);
  forma escolhida pelo estado da coleção (vazia → `insert_many`; com documentos → F1); retoma automática com F1;
  "já carregado" = sha256 dos zips + anos + subconjunto, e verifica; `finished_at` = terminou e conferiu;
  `--lote` (omissão 5.000). Proteções: na `faostat_trade`, nem subconjunto, nem `--recomecar`, nem
  `--falhar-depois-de`.
- D2: demonstração por ano de referência — carregar 1986–2023 e depois fazer chegar 2024.
- Regra da máquina mais fraca (D12): cada passo pesado testa-se com 4 GB.
- Mapa: T3.9 carga completa (tempos, tamanhos, contagens) → T3.11 índices e tamanho → T3.12 CRUD (inclui o *soft
  delete*) → T3.13 consultas; T5.1 = secção do relatório com as medições da T3.9, T3.11, T5.2 e T5.3.

**O que já existe (2026-12-06, máquina de AlexandreAlface):**
- Preparações do script 22 em `dados/processados/preparado/`: `1986-2023` (`trade_flows.parquet` 200,6 MiB),
  `2024` (9,8 MiB), `todos` (1986–2024, 209,4 MiB) e as de Portugal (`*_r174`).
- MongoDB 8.0.38 (Podman, `127.0.0.1:27017`). Bases: `faostat_trade_proto` (protótipo, fica), `mestrado` (não é do
  projeto). **A `faostat_trade` ainda não existe.** 31 GiB de RAM, 20 CPUs, ~880 GB livres.
- `analises/23_carregar.py` (carregador) e `analises/24_variantes_carga.py` (variantes de validador e de índices; base
  temporária `t38_teste_variantes`).

---

## 1. A carga completa: o que se mede e como se apresenta (tema a)

Factos:
- **O que vai entrar** (manifestos do script 22):

  | Carga | Forma (D12) | Documentos | Anos (documento + ano) | Soma de `value_1000usd` |
  |---|---|---:|---:|---:|
  | 1 — `1986-2023` | `insert_many` (coleção vazia) | 3.264.379 | 25.317.148 | 62.558.009.697 |
  | 2 — `2024` | F1 (coleção com documentos) | 996.310 | 996.310 | 3.734.925.964 |
  | estado final esperado = `todos` | — | 3.319.673 | 26.313.458 | 66.292.935.661 |

  Script 15: a carga de 2024 **altera 941.016** documentos (94,5%), **cria 55.294** e deixa 2.323.363 sem tocar.
  Dedução (aritmética): anos e soma do estado final = carga 1 + carga 2.
- **Já medido com o B2 inteiro** (script 18, esta máquina, uma só carga de 1986–2024, indicativo): 117 s no total,
  76 s dentro do `insert_many`; 2.249,8 MiB de dados (BSON), **488,0 MiB no disco** (snappy); índices `_id` 34,9 +
  chave única 45,0 + `{reporter_code, flow}` 15,3 MiB.
- **O que o script 23 já mede e escreve** em `resultados/23_carregar_<MONGO_DB>.txt`: tempo das fases "1. manifesto e
  sha256", "3. coleções e índices", "5. referências", "6a. B2 ler e converter", "6b. B2 escrever", "7. verificações"
  e total; documentos por segundo na escrita; pico de memória **do processo Python** (`resource`/`psutil`);
  `$collStats` de cada coleção (dados, disco, cada índice). Não mede: a memória do `mongod` (processo à parte, no
  contentor), o tempo dos exemplos e da tabela `loads` (só entram no total). Os índices criam-se com a coleção vazia, por isso
  o custo de os manter entra no "6b".
- **Tamanho no disco logo depois da carga:** no protótipo, a 1.ª carga escreveu "dados 24,3 MiB; **disco 0,0 MiB**" e a
  2.ª "dados 25,5; disco 5,0 MiB" (`resultados/23_…_proto.txt`); hoje a base `faostat_trade_proto` tem 6,1 MiB no
  disco (`dbStats`, medido 2026-12-06). O script 18 fazia `fsync` antes do `$collStats` (`analises/18_…py`, linha 149);
  o 23 não faz. Fonte G36 (a ler): o WiredTiger escreve no disco por *checkpoints* "at intervals of 60 seconds"; G37
  (a ler): o `fsync` "flushes all pending writes from the storage layer to disk".
- Ritmos do protótipo (Portugal, indicativos): F1 na retoma 9.972 documentos/s; F1 na chegada de 2024 7.524/s. Script
  20 (C5, amostra): F1 2,9× mais lenta do que o `insert_many` numa coleção vazia.
- **Repetir a carga completa:** a `faostat_trade` não aceita `--recomecar` (proteção da D12) → uma 2.ª corrida dá
  "já carregado". Repetir obriga a apagar a base à mão ou a usar outra base (`MONGO_DB`), que escreve noutro ficheiro
  de resultados (`23_carregar_<MONGO_DB>.txt`).
- **Cadeia de tamanhos** que já existe: CSV 8,5 GB → `tm_long.parquet` 404 MB → intermédio 200,6 + 9,8 MiB → BSON
  2.249,8 MiB → disco 488,0 MiB + 95,2 MiB de índices (os dois últimos do script 18, carga única de 1986–2024).
- Só mppc-dev perguntou isto na T3.8 (comparação, secção 4): uma **carga direta de 1986–2024** (`todos`), para
  comparar tempos com 1986–2023 + 2024. Dedução: a F1 de 2024 faz crescer 941.016 documentos já gravados; o tamanho
  no disco depois disso pode não ser igual ao de uma carga única (não medido).

Perguntas:
1. ★ Quantas vezes se corre a carga completa para medir? Uma só na `faostat_trade` (a que fica para a T3.11–T3.13),
   ou também repetições noutra base para ter uma mediana? O que vai para o relatório como "o tempo da carga"?
2. ★ Quando e como se leem os tamanhos: logo a seguir à carga (como o 23 faz hoje), depois de um `fsync` (como o 18), ou
   depois de esperar? E quais: dados (`size`), disco (`storageSize`), cada índice, o total da base (`dbStats`)?
3. ★ Memória: chega o pico do Python (o que o 23 mede), ou também querem a do `mongod` (a cache do WiredTiger)? Na
   máquina de 8 GB, qual dos dois processos acham que vai pesar mais, e porquê?
4. Mede-se também a carga direta de 1986–2024 (`todos`), para comparar tempo e disco com 1986–2023 + 2024? Se sim, em
   que base (a `faostat_trade` fica com as duas cargas da D2)?
5. Como se apresenta no relatório (T5.1): tabela de tempos por fase? a cadeia de tamanhos do CSV até ao disco? um
   gráfico? Que unidades (o CSV está em GB, os tamanhos do MongoDB em MiB)?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 1 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** **Uma carga oficial na `faostat_trade`** (1986–2023, depois 2024): é a que fica para a T3.11–T3.13. **Mais duas repetições numa base temporária `t39_medicao`** (apagada no fim), para dar a **mediana de 3** e o intervalo mín.–máx. No relatório: mediana (mín.–máx.), "indicativo, uma máquina". Porquê: um só tempo não distingue o efeito do ruído (no script 24 as variantes de Portugal diferiram menos do que o ruído), e a proteção da D12 impede repetir na `faostat_trade` — e ainda bem. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 2 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** **`fsync` antes de ler os tamanhos**, como o script 18 (G37), porque sem ele o disco sai baixo (protótipo: 0,0 MiB; G36: *checkpoints* de 60 em 60 s). Registar: dados (`size`), disco (`storageSize`), cada índice e o total dos índices por coleção, e o `dbStats` da base (o que se compara com o Atlas, D12). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 3 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** **As duas.** O pico do Python fica como está e junta-se o `mongod`: cache configurada, bytes na cache no fim da carga e memória residente (`serverStatus`). Dedução: na máquina de 8 GB pesa mais o `mongod`, cuja cache pode ir até 50% de (RAM − 1 GB) (G36), enquanto o Python fica limitado a um bloco (181–277 MiB no protótipo). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 4 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** **Sim**, na mesma `t39_medicao`, uma vez: custa ~2 min (script 18), responde à pergunta que só mppc-dev fez na T3.8 e mostra se a F1 de 2024 deixa o disco maior do que uma carga única (os 941.016 documentos crescem depois de gravados). A `faostat_trade` fica só com as duas cargas da D2. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 5 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** Três peças para a T5.1: (i) **tabela de tempos por fase**, com as duas máquinas lado a lado; (ii) **tabela da cadeia de tamanhos** CSV → Parquet → intermédio → BSON → disco + índices, que mostra o Volume (T1.1) e o efeito da compressão; (iii) um gráfico de barras dessa cadeia. **Tudo em MiB** (2^20 bytes), com o CSV convertido, e uma nota a dizer isso: misturar GB e MiB confunde (8,5 GB ≠ 8,5 GiB). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

## 2. O script 24 com o B2 inteiro: validador e 2.º índice, antes ou depois (tema b)

Factos:
- Estado das perguntas 5 e 6 da T3.8: o carregador cria **validador e os dois índices antes** da carga; "índice único
  depois" (B) está **excluída por correção** (retomar sem ele deixou 15.000 duplicados e o índice deixou de se poder
  criar — script 24, parte C). Por decidir com o B2 inteiro: validador antes vs depois; 2.º índice antes (A) vs
  depois (C).
- Com Portugal (script 24, mediana de 3, indicativo): validador antes 1,69 s vs depois 1,17 + 0,60 (`collMod` +
  `$nor`) = 1,77 s; índices (A) 1,72 s, (B) 1,53 + 0,11 = 1,63 s, (C) 1,70 + 0,04 = 1,75 s — **ruído**. Na amostra do
  script 17 o validador custou 2,6× a inserir; no script 18 o 3.º índice custou +9,2% (300.000 documentos).
- **Como o 24 está escrito** (código): lê o Parquet **inteiro para a memória** (`read_table(...).to_pylist()`, todos
  os documentos numa lista do Python) e faz `deepcopy` de cada bloco antes de o inserir. Dedução: com os 3.264.379
  documentos, a memória deve ser da ordem do Python a agrupar o B2 inteiro no script 21 (pico 5,3 GiB), por isso
  não corre na máquina de 8 GB tal como está.
- **Quanto trabalho é** (código + dedução): parte A = 2 variantes × 3 repetições = 6 cargas completas; parte B =
  3 × 3 = 9; parte C = mais 3 cargas e meia. Cerca de 18 cargas × 76–117 s (script 18) ≈ **25–35 min**. Mais: a parte
  C faz a F1 em 1.000 documentos **sem o índice único**; sem índice, cada atualização tem de procurar na coleção toda
  (dedução; uma leitura completa de 3,3 M documentos levou ~1 s no script 18) → ~1.000 s ≈ **17 min** só nesse passo.
  As partes D (`$type: "null"`) e E (sha256: 200,6 MiB em 0,13 s) não dependem do tamanho e já estão medidas.
- O 24 mede só o `insert_many` (carga 1). O efeito do 2.º índice na F1 (carga 2) só tem o número do script 18:
  acrescentar um ano com `$push` **não ficou mais lento** (−9,8%, causa não investigada).
- Se uma variante "depois" ganhasse, isso mudava o carregador (★) e era uma revisão da D11/D12. Com o validador depois,
  um documento inválido entra e só é encontrado no `$nor` (G18), já dentro da base.

Perguntas:
6. **Antes de verem os números:** que diferença chega para mudar o carregador? (ex.: "menos de X% → fica como está,
   porque o 'antes' já está implementado e um inválido nunca entra"). Porque é que vale a pena fixar isto antes de
   medir?
7. ★ Que partes do 24 correm com o B2 inteiro (A? B? C? D e E já estão medidas) e com quantas repetições? O 24 precisa
   de mudar para isso (ler em blocos em vez de tudo para a memória; escolher as partes; o passo da F1 sem índice)?
8. Corre só nesta máquina (31 GiB) ou também na de 8 GB? Se só aqui, como se diz isso no relatório?
9. O 24 corre **antes** da carga na `faostat_trade` (se o resultado mudar o carregador, a carga fica feita com o código
   novo) ou depois? Que risco tem cada ordem?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 6 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** Critério fixado **antes** de medir: só se muda o carregador se a variante "depois" for **≥ 20% mais rápida no total e fora do intervalo mín.–máx.** das 3 repetições da variante "antes"; caso contrário fica "antes" (já implementado, um inválido nunca entra, a retoma não depende de nada). Porquê fixar antes: escolher a regra depois de ver o número deixa encaixar a regra no resultado — e na apresentação podem perguntar porquê 20% e não 10%. Os 20% são uma margem acima do ruído visto com Portugal (as variantes ficaram todas a menos de 10% umas das outras, script 24). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 7 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** ★ Com o B2 inteiro, **só o que falta decidir**: parte A (validador antes vs depois) e, da parte B, **(A) vs (C)** — a (B) está excluída por correção. 3 repetições. **Não repetir a C** (a correção já ficou provada com Portugal, e o passo da F1 sem índice custaria ~17 min sem mudar nada), nem a D e a E (já medidas, não dependem do tamanho). **Mudar o 24:** ler o Parquet em blocos (como o 23) em vez de o pôr todo na memória, e uma opção `--partes` para escolher as partes. Dedução: ~15 cargas → ~25–30 min aqui. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 8 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** **Só aqui.** Com leitura em blocos o 24 até cabia em 8 GB, mas ~15 cargas na máquina de mppc-dev demorariam horas (o script 22 lá levou ~15× mais). No relatório: "variantes medidas só na máquina de 31 GiB; a carga escolhida foi medida nas duas". | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 9 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** **Antes** da carga oficial. Se o 24 mudar o carregador, a `faostat_trade` já fica carregada com o código final. Depois obrigaria a apagar a `faostat_trade` à mão (o `--recomecar` é recusado lá) e a carregar outra vez. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

## 3. Custo das verificações com 26,3 M entradas e retoma a meio com o B2 inteiro (tema c)

Factos:
- **Tempo das verificações no protótipo** ("7. verificações", script 23): 0,98 s na carga 1 (288.401 entradas), 1,15 s
  na carga 2 (14.415 entradas + `--conferir-estado` com 302.816), 0,63–0,97 s no "já carregado". Dedução, se crescer
  na proporção das entradas (25.317.148 / 288.401 ≈ 88×): ~1,5 min na carga 1 — não medido.
- **O que as verificações leem** (código do 23): (a) `$match` por `years.load_id` + `$unwind` + `$group` e um
  `count_documents` pelo mesmo filtro — **não há índice em `years.load_id`**, por isso leem a coleção toda (dedução);
  (b) anos repetidos (`$setUnion` em todos os documentos); (c) 4 `distinct` na `trade_flows`, um `$or` de 15 campos com `$type:
  "null"` (a coleção toda); os exemplos para a demonstração (2 agregações) e, com `--conferir-estado`, mais um `$unwind`
  da base inteira (26,3 M entradas). O tempo sai como um só número ("7. verificações").
- Cache do WiredTiger nesta máquina: **15.380 MiB** (`serverStatus`, 2026-12-06) — os 2.249,8 MiB do B2 cabem com
  folga. Na de 8 GB → secção 5.
- **Retoma:** a `faostat_trade` recusa `--falhar-depois-de` e `--recomecar` (proteções da D12). Com `--lote 5000` a
  carga 1 tem 653 blocos (3.264.379 / 5.000) → "a meio" ≈ bloco 326. No protótipo, a retoma depois de 15.000 de 32.971
  criou 17.971, modificou 0 e as verificações bateram. Dedução (script 20, C5): retomar com F1 custa ~2,9× o
  `insert_many` → ~3–4 min para o B2 inteiro. Uma base completa ocupa ~0,5 GB no disco (script 18); há ~880 GB livres.
- `--falhar-depois-de` mata **o processo Python** (`os._exit`); o `mongod` continua a correr e fica com o que já tinha
  confirmado. Uma falha **do servidor** (parar o contentor a meio) nunca foi testada.

Perguntas:
10. ★ Onde corre a retoma com o B2 inteiro: numa base temporária com o 23 tal como está (e apagada no fim?), ou de
    outra forma? O que se confere no fim para dizer "a retoma deu o mesmo que uma carga sem falha"?
11. Que falha se simula: só a do cliente (já existe) ou também a do servidor (parar o contentor a meio)? O que esperam
    que aconteça à base e à `loads` em cada caso, e o que diria cada resultado no relatório (D4, CAP/BASE)?
12. Se as verificações demorarem minutos em cada carga, aceitam esse custo, ou mudam alguma coisa? Que critério usam
    (ex.: comparar com o tempo da escrita)? Atenção ao que já está decidido: mexer nos índices é D10/D11 e T3.11.
13. ★ Querem o tempo de cada verificação em separado (hoje é um só número), para saber qual pesa?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 10 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** ★ Numa **base temporária `t39_teste_retoma`**, com o 23 como está: carga 1 com `--recomecar --falhar-depois-de 326` (a meio dos 653 blocos), depois a mesma carga sem opções (→ retoma com F1). Confere-se: as verificações (a)–(c) contra o manifesto (iguais às da carga sem falha) e contadores `docs_created` = 3.264.379, `docs_updated` = 0. Mede-se o tempo da retoma (dedução: ~3–4 min). No fim apaga-se a base; o resultado fica em `resultados/23_carregar_t39_teste_retoma.txt`. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 11 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** **As duas, na mesma base temporária.** A do cliente já existe e é reprodutível. A do servidor (`podman stop`/`kill` do contentor a meio da carga, voltar a arrancar, correr o 23 outra vez) custa uma corrida a mais e dá ao relatório um caso real para a D4/T4: esperado (dedução, a confirmar pela medição) — o `mongod` volta a arrancar com o que tinha guardado, a `loads` fica sem `finished_at` e a retoma com F1 completa a carga. Se o resultado for outro, é um achado. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 12 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** **Aceitar.** As verificações são o que dá sentido ao `finished_at` (D12). Critério: se demorarem menos do que a escrita, não se discute; se demorarem mais, regista-se qual pesa (pergunta 13) e fica como ponto para a T3.11 (um índice novo é D10/D11, não se decide aqui). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 13 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** ★ **Sim:** um tempo por verificação (a), (b), (c), (d), exemplos e `--conferir-estado`. Custa uma linha de código por bloco e diz qual pesa. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

## 4. O efeito dos nomes dos campos no disco (tema d — D11, ponto 3)

Factos:
- D11, ponto 3: nomes em inglês, descritivos; **rejeitados** os nomes de 1 letra (−35,2% de BSON, que conta na cache
  descomprimida — G9, verificada); "em disco o snappy comprime nomes repetidos → **medir na T3.9**".
- Script 16 (BSON do B2 inteiro, sem compressão): V1 (base, nomes da D7/D10) 2.067,7 MiB; **V8 = V1 com nomes de 1 letra
  1.339,8 MiB (−727,9 MiB, −35,2%)**; VF (esquema decidido) 2.249,8 MiB. O VF com nomes curtos **não foi medido**.
- No disco só há um número: VF com snappy, 488,0 MiB (script 18, com `fsync`). Nunca se mediu uma variante com nomes
  curtos no disco, nem outro compressor. G36 (a ler): além do snappy, as coleções podem usar `zlib` e `zstd`.
- Medir obriga a carregar uma variante numa base à parte: o validador da D11 tem os nomes longos, por isso não serve
  para os nomes curtos (código). Uma carga do B2 inteiro leva ~2 min aqui (script 18).

Perguntas:
14. Medem ou não? Que frase do relatório fica mais forte com o número? Se a poupança no disco for grande, isso reabre
    a D11 (lembrem-se do que a D11 diz sobre a cache)?
15. ★ Se medirem: que variantes (VF vs VF com nomes curtos? também `zstd`?), com o B2 inteiro ou uma amostra, em que
    base, e que tamanhos (dados, disco, índices)? Precisa de um script novo (25) ou cabe no 24?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 14 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** **Medir.** A D11 (ponto 3) deixou a promessa "medir na T3.9": sem o número, fica uma lacuna no relatório. **Não reabre a D11:** os nomes curtos foram rejeitados pela **cache**, onde os dados estão descomprimidos (G9, verificada), não pelo disco. O número do disco só quantifica o custo aceite da legibilidade ("x MiB no disco, 35% na cache"). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 15 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** ★ **Script novo `25_nomes_disco.py`** (o 24 é sobre validador e índices). Três variantes do B2 inteiro, cada uma numa base temporária `t39_teste_nomes` (apagada no fim), sem validador (o da D11 tem os nomes longos), com os mesmos índices: **VF** (snappy), **VF com nomes de 1 letra** (snappy) e **VF com `zstd`** (G36). Por variante: dados, disco e índices, depois de `fsync`. ~2 min cada (script 18). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

## 5. Esta máquina vs a de 8 GB de mppc-dev, e o que vai para o relatório (tema e)

Factos:
- **Esta máquina:** Linux (Fedora), 31 GiB de RAM, 20 CPUs, MongoDB 8.0.38 em contentor Podman, arrancado só com
  `--bind_ip_all` (sem limite de cache); cache do WiredTiger 15.380 MiB (`serverStatus`/`hostInfo`, 2026-12-06).
- **Máquina de mppc-dev** (reportado por ele): Windows, 8 GB de RAM, MongoDB 8.0.23. Script 22 (B2 inteiro, 4 GB de
  limite no DuckDB): 317,8 s (aqui 21,3 s); pico de memória não medido. **Não está registado** se o MongoDB dele corre
  como serviço do Windows ou em contentor (Docker Desktop), nem o tipo de disco.
- G36 (a ler): a cache por omissão é "the larger of either: 50% of (RAM - 1GB), or 0.256 GB"; num contentor sem acesso
  a toda a RAM, "you must set --wiredTigerCacheSizeGB". G38 (a ler): no Docker Desktop com WSL 2, a VM recebe por
  omissão "50% of total memory on Windows". Dedução: MongoDB nativo com 8 GB → cache ~3,5 GB; em WSL 2 por omissão →
  VM com ~4 GB → cache ~1,5 GB, **menos do que os 2.249,8 MiB do B2** (G9: a cache guarda os dados descomprimidos).
- `--lote`: com 1.000 o protótipo deu o mesmo resultado que com 5.000 (comparação da T3.8, ponto 5); tempos e memória
  nunca comparados. Pico do 23 com Portugal: 181–277 MiB (lotes de 5.000).
- Os dois scripts escrevem `resultados/23_carregar_faostat_trade.txt` → as duas branches mexem no mesmo ficheiro.
  Precedente: os resultados de mppc-dev entraram com o sufixo `_mppc-dev` (ex.: `22_preparar_b2_todos_mppc-dev.txt`).
- Para carregar, mppc-dev precisa das suas preparações `1986-2023` e `2024` (script 22; o B2 inteiro levou-lhe 317,8 s).
  O sha256 dos intermédios dele será diferente do meu (muda a cada preparação), mas o dos zips é o mesmo → o
  `releases.json` reconhece o release.

Perguntas:
16. ★ O que se regista de cada máquina para os números se poderem comparar (SO, RAM, CPU, disco, MongoDB nativo ou em
    contentor, versão, tamanho da cache)? O 23 deve escrevê-lo no cabeçalho do resultado, ou fica numa tabela à mão?
17. Que corridas em cada máquina? (ex.: carga 1 + carga 2 com `--lote 5000`; repetir com `--lote 1000` noutra base;
    Portugal?) Lembrem-se de quanto demora a máquina de 8 GB e de que a `faostat_trade` só aceita uma carga.
18. ★ Como se chamam os resultados de mppc-dev, para não colidirem com os meus no merge?
19. O que vai para a T5.1: números absolutos das duas máquinas, a razão entre elas (como os ~15× do script 22), ou os
    dois? O que se conclui sobre a regra da máquina mais fraca se a cache não chegar para o B2?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 16 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** ★ **No cabeçalho do 23**, automaticamente: SO, RAM, CPUs, versão do MongoDB e cache configurada (`hostInfo`/`serverStatus`), e o `--lote`. **À mão**, numa tabela da comparação: o tipo de disco e se o MongoDB corre nativo ou em contentor (mppc-dev diz como é o dele). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 17 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** Matriz mínima. **Aqui:** `faostat_trade` carga 1 + carga 2 (`--lote 5000`); `t39_medicao`: mais 2 repetições, a carga direta `todos` e uma carga 1 com `--lote 1000`. **mppc-dev:** carga 1 + carga 2 na sua `faostat_trade` (`--lote 5000`) e, se o tempo deixar, uma carga 1 com `--lote 1000` numa base temporária. Portugal não (já feito na T3.8). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 18 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** Como na T3.7/T3.8: os resultados de mppc-dev entram com o **sufixo `_mppc-dev`** (ele renomeia o ficheiro antes do commit, ex.: `23_carregar_faostat_trade_mppc-dev.txt`). Não precisa de código. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 19 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** **Os dois:** tabela com os números absolutos de cada máquina e uma coluna com a razão. Conclusão a tirar só do que se medir: se a carga passa na máquina de 8 GB, a regra da máquina mais fraca fica cumprida ("funciona, em x vezes o tempo"); se a cache dele for menor do que o B2, diz-se isso como facto medido, sem atribuir a lentidão a uma causa que não se mediu (D6). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

## 6. Contagens finais: MongoDB vs Parquet (tema f)

Factos:
- **O que o 23 já confere** (D12, ponto 10, revisão T3.8): (a) desta carga vs o seu manifesto — documentos, anos,
  `value_1000usd`, `t`, `head`, `number`, `quantity: {}`, 4 flags não A, soma do valor; (b) anos repetidos, 221 / 572 /
  4; (c) 0 códigos órfãos, 0 `null`, 0 `load_id` desconhecidos, índices presentes, `docs_created` coerente; (d) contadores
  do pymongo = números da base. Com `--conferir-estado PASTA`, a base inteira vs o manifesto de outra pasta.
- **A ligação ao Parquet é indireta:** MongoDB = manifesto (script 23) e manifesto = `tm_long.parquet` (o script 22
  confere-o; "todas as conferências contra o Parquet batem"). O título da Issue #21 diz "MongoDB vs Parquet".
- Não conferidos pelo 23: "M49 com 3 dígitos" e "CPC sem apóstrofo" (estão no manifesto; o validador obriga o padrão
  — resposta 23 da T3.8).
- **Facto novo (aritmética de números medidos):** a soma das 4 medidas do manifesto (`value_1000usd` + `t` + `head` +
  `number`) é **igual ao número de linhas do Parquet** em cada período — 1986–2023: 50.429.674; 2024: 1.980.956; tudo:
  52.410.630 (= soma de `resultados/02_por_ano.csv`). Cada linha do Parquet vira exatamente uma medida.
- Não estão no manifesto: soma de `t`, `head` e `number`; contagens por ano, por declarante ou por código de flag
  (`E`/`I`/`X` em separado); documentos por `flow` (script 13: Import 1.742.699, Export 1.576.974, no B2 inteiro).
  Dedução: um erro que não mude contagens nem a soma do valor (ex.: um `t` trocado entre dois anos, um ano errado)
  passa nas verificações atuais.
- Existe a pasta `todos` (manifesto 1986–2024: 3.319.673 documentos, 26.313.458 anos) — o estado esperado depois da
  carga 2. No protótipo, a carga 2 correu com `--conferir-estado …/1986-2024_r174` e bateu.

Perguntas:
20. A cadeia indireta (MongoDB = manifesto = Parquet) chega para o "MongoDB vs Parquet" da Issue? O que diriam a quem
    perguntasse na apresentação "como sabem que não se perdeu nenhuma linha das 52,4 M"?
21. ★ Acrescentam contagens? Quais, e para cada uma: que erro apanharia que as atuais não apanham, e quanto custa?
    (Se entrar no manifesto, muda também o script 22 — ★ nos dois.)
22. ★ Na carga 2 (2024), confere-se a base inteira com o manifesto `todos` (`--conferir-estado`)? O que isso prova que
    as verificações da carga 2 sozinhas não provam?

| # | Resposta (AlexandreAlface) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 20 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** **Sozinha não chega**, porque é indireta. Com o facto novo há uma conferência **direta** e barata: cada linha do Parquet é exatamente uma medida no MongoDB. Resposta para a apresentação: "contámos as medidas no MongoDB, ano a ano, e são iguais às linhas do Parquet: 52.410.630". | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 21 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** ★ **Uma verificação nova no 23:** medidas por ano no MongoDB (soma das 4 medidas, por `years.year`, nas entradas desta carga) = linhas por ano do `tm_long.parquet` (lido com o pyarrow, só a coluna do ano; o caminho vem do manifesto). Apanha uma linha perdida e um ano errado, que as atuais não apanham. **Não mexe no script 22 nem no manifesto.** Rejeitado: a soma de `t` (double, obrigava a tolerância; apanha pouco a mais). | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |
| 22 | "Já estou enjoado de perguntas" (pedido de proposta) | **Proposta do tutor:** **Sim**, `--conferir-estado dados/processados/preparado/todos`. Prova que a carga 2 **não estragou o que a carga 1 deixou**: as verificações da carga 2 só olham para as entradas com `load_id` 2, e a F1 reescreveu 941.016 documentos que tinham anos de 1986–2023. | ✔ confirmado (AlexandreAlface, 2026-12-06) — proposta do tutor |

---

## Conclusão (2026-12-06)

As 22 respostas foram pedidas ao tutor ("já estou enjoado de perguntas") e **confirmadas por AlexandreAlface sem
alterações** → são todas **propostas do tutor** (declarar na T6.2). Uma ideia de mppc-dev foi acrescentada, com crédito: correr
outra vez a carga de 2024 na `faostat_trade` para ver o "já carregado" com o B2 inteiro (a ficha dele, a2). Medições
nesta máquina (31 GiB, 20 CPUs, MongoDB 8.0.38 em Podman, cache de 15.380 MiB); tempos indicativos.

**Implementado:**
- `analises/23_carregar.py`:
  - cabeçalho com a máquina;
  - tempo de cada verificação;
  - **verificação (e)**: medidas por ano = linhas por ano do `tm_long.parquet`;
  - tamanhos depois de `fsync`, com o `dbStats` e a memória do `mongod`;
  - ligação perdida → FALHA registada;
  - **correção:** a forma escolhe-se com `find_one` e não com `estimated_document_count` (ver a retoma do servidor,
    abaixo).
- `analises/24_variantes_carga.py`: lê em blocos; `--partes`, `--indices`; veredicto com o critério da R6.
- `analises/25_nomes_disco.py` (novo).

### 1. Script 24 com o B2 inteiro (`resultados/24_variantes_carga_1986-2023.txt`, mediana de 3 [mín.–máx.])

| Variante | Total (s) | Critério (R6: ≥ 20% e abaixo do mínimo) |
|---|---:|---|
| validador antes | 161,1 [160,9–162,6] | — |
| validador depois (inserir 113,5 + `collMod` e `$nor` 54,1) | 168,1 [167,3–168,2] | 4,4% **mais lenta** → fica **antes** |
| (A) índices antes | 172,6 [170,8–174,9] | — |
| (C) `declarante_flow` depois (inserir 163,9 + criar 5,1) | 169,0 [166,1–170,6] | 2,1% mais rápida → fica **(A)** |

O carregador **não muda**: validador e os dois índices antes da carga. As perguntas 5 e 6 da T3.8 ficam fechadas.

### 2. Carga completa — `faostat_trade` + 2 repetições (`resultados/23_carregar_{faostat_trade_snappy,t39_medicao_2,t39_medicao_3}.txt`)

| Fase (s; mediana [mín.–máx.]) | Carga 1 — 1986–2023, `insert_many` | Carga 2 — 2024, F1 |
|---|---:|---:|
| 6a. ler e converter (Python) | 60,7 [60,7–62,2] | 2,8 [2,8–2,9] |
| 6b. escrever | 108,8 [108,5–111,5] | 140,6 [139,9–142,9] |
| 7. verificações | 129,5 [127,6–129,8] | 114,4 [113,3–114,4] |
| total (com referências, exemplos e tamanhos) | **341,3** [338,5–345,8] | **283,7** [283,2–286,9] |
| documentos/s na escrita | 30.002 | 7.086 |
| pico de memória do Python | 772 MiB [768–781] | 401 MiB [396–404] |

- **Contagens (as 3 repetições):**
  - carga 1: 3.264.379 criados;
  - carga 2: **55.294 criados e 941.016 alterados** (= script 15);
  - `--conferir-estado todos`: a base inteira bate com o manifesto `todos` (3.319.673 documentos, 26.313.458 anos,
    soma 66.292.935.661);
  - **(e)**: medidas = linhas do Parquet — 50.429.674 (1986–2023) e 1.980.956 (2024), 0 anos diferentes.
- **"Já carregado" com o B2 inteiro** (ideia de mppc-dev): não escreveu nada; 67,0 s de verificações; 0 falhas.
- **Tempo de cada verificação** (mediana, s):

  | Verificação | Carga 1 | Carga 2 |
  |---|---:|---:|
  | (a) contagens desta carga | 52,1 | 17,0 |
  | (e) medidas por ano vs Parquet | 41,9 | 14,8 |
  | (b) anos repetidos e referências | 15,3 | 15,8 |
  | (c) órfãos, null, `load_id`, índices | 18,3 | 19,1 |
  | `--conferir-estado` | — | 44,5 |
  | exemplos (fora do "7") | 39,5 | 25,9 |

  Na carga 1 as verificações (129,5 s) **levam mais do que a escrita** (108,8 s). Pela R12 isto fica registado e é um
  **ponto para a T3.11**: pesam a (a), a (e) e os exemplos, que filtram por `years.load_id`, um campo sem índice.
- **Tamanhos depois de `fsync`, `trade_flows`** (mediana das 3):

  | Momento | Dados | Disco | Índices |
  |---|---:|---:|---:|
  | Depois da carga 1 | 2.171,3 MiB | 534,0 MiB | 131,4 MiB |
  | Depois da carga 2 | 2.249,8 MiB (= scripts 16 e 18) | 802,4 MiB [769,8–804,1] | 139,9 MiB |

  Base `faostat_trade` inteira: **943,0 MiB** de disco + índices.
- **Carga direta de `todos`** (`t39_todos`, pergunta de mppc-dev na T3.8): 358,6 s; disco **554,8 MiB**, índices
  138,5 MiB. → **A carga em dois tempos deixa o disco ~45% maior** (802,4 vs 554,8 MiB) com os mesmos dados (dedução:
  os 941.016 documentos que crescem são regravados e o espaço antigo fica no ficheiro; causa não investigada →
  `compact`, T5.2). O script 18 tinha medido 488,0 MiB de disco e 95,2 MiB de índices para os mesmos 2.249,8 MiB de
  dados; a diferença para os 554,8 / 138,5 de agora não foi investigada.
- **Memória do `mongod` no fim:**
  - na `faostat_trade`: residente 2.964 MiB e cache 2.735 MiB depois da carga 1; 3.356 / 3.015 MiB depois da carga 2;
  - nas corridas seguintes subiu até 12.480 MiB, porque o servidor é o mesmo e a cache acumula as bases anteriores;
  - por isso só o 1.º número representa uma carga sozinha.
  - Dedução: na máquina de mppc-dev (cache de 3.543 MiB, reportado por ele) a cache fica cheia.
- **`--lote 1000`** (`t39_lote1000`, 1 corrida): total 336,1 s, escrita 112,4 s, pico 663 MiB. Com 5.000 (mediana):
  341,3 s, 108,8 s, 772 MiB → **mesmo tempo, −14% de memória no Python**.

### 3. Retomas com o B2 inteiro (bases temporárias, apagadas no fim)

- **Falha do cliente** (`t39_teste_retoma`, `--falhar-depois-de 326` = 1.630.000 documentos):
  - a retoma com F1 criou **1.634.379** e modificou **0**;
  - no fim, `docs_created` = 3.264.379 e `docs_updated` = 0; todas as verificações ok;
  - 574,8 s (escrita 341,9 s, 9.549 documentos/s — 3,1× mais lenta do que o `insert_many`).
- **Falha do servidor** (`t39_teste_servidor`, `podman kill` = SIGKILL ao contentor 40 s depois do início):
  - o 23 registou "LIGAÇÃO PERDIDA no bloco 142" (710.000 lidos; 141 blocos confirmados = 705.000);
  - o MongoDB voltou em 4 s; a retoma criou **2.557.879**, modificou 0 e as verificações bateram (604,7 s);
  - dedução: ficaram na base 706.500 documentos (3.264.379 − 2.557.879) → **nenhum documento confirmado se
    perdeu** e 1.500 do bloco em curso tinham entrado.
  - **Achado:** depois da paragem brusca, o `$collStats` contava **3.125.627** documentos (a contagem real é
    3.264.379), mesmo depois do `fsync`. A documentação confirma-o (G39, G40): a contagem e os tamanhos rápidos ficam
    errados até se correr `validate`.
  - Consequência no código: o 23 escolhia a forma com `estimated_document_count()`. Depois de uma paragem logo no
    início de uma carga inicial, a estimativa podia dar 0 com documentos na base → `insert_many` → erro 11000 → a
    retoma ficava impossível.
  - **Corrigido** com `find_one` e testado (retoma de Portugal → F1). O 23 também avisa quando o `$collStats` não bate
    com a contagem real.
  - Para o relatório (D4): com um só nó, os escritos confirmados sobreviveram a um SIGKILL; a carga ficou "não
    terminada" na `loads` e a retoma completou-a sem duplicados.

### 4. Nomes dos campos e compressor no disco (`resultados/25_nomes_disco_todos.txt`, B2 1986–2024, depois de `fsync`, 1 corrida)

| Variante | Dados (cache) | Disco | Índices | Disco + índices | Inserir |
|---|---:|---:|---:|---:|---:|
| VF (nomes da D11, snappy) | 2.249,8 MiB | 554,9 | 132,3 | 687,2 | 125,8 s |
| VF, zstd | 2.249,8 | **308,2 (−44,5%)** | 132,6 | 440,9 | 126,6 s |
| 1 letra, snappy | **1.422,1 (−36,8%)** | 516,0 (**−7,0%**) | 140,6 | 656,6 | 151,5 s |
| 1 letra, zstd | 1.422,1 | 286,1 (−48,4%) | 131,9 | 418,0 | 152,3 s |

- **D11, ponto 3, medido:** os nomes curtos poupam 36,8% de BSON (o que conta na cache — G9), mas só **7,0% no disco**,
  porque o snappy já comprime os nomes repetidos. **A D11 fica** (resposta 14): o custo aceite da legibilidade é
  ~39 MiB no disco e ~828 MiB na cache.
- **Achado fora das perguntas:** o **zstd** corta o disco em 44,5% (−246,7 MiB) sem mudar o tempo de inserir (uma
  corrida). Não estava em nenhuma decisão → **em aberto** para o grupo, com a comparação. Proposta do tutor: zstd na
  `trade_flows` — interessa para o Atlas (943 MiB hoje) e para os backups (T5.2). Custo: o compressor escolhe-se ao
  criar a coleção (G36), por isso mudá-lo obriga a recarregar. Depois de uma decisão, entra como revisão da D11.

### 5. Para a comparação com mppc-dev

Na máquina de 8 GB falta:
- a carga 1 + carga 2 na `faostat_trade` dele (`--lote 5000`), com o 23 desta branch, que já escreve a máquina, a
  memória do `mongod` e o tempo de cada verificação;
- se o tempo deixar, uma carga 1 com `--lote 1000` numa base temporária;
- os resultados com o sufixo `_mppc-dev` (R18).

### 6. Fecho (2026-12-06) — zstd decidido, sem a comparação

AlexandreAlface decidiu o zstd na `trade_flows` e avançar sem a comparação com mppc-dev (decisão do dono do
repositório). O 23 cria a `trade_flows` com zstd e recusa uma que já exista com outro compressor. A `faostat_trade` foi
recarregada (`resultados/23_carregar_faostat_trade.txt`; os números com snappy ficam em `…_snappy.txt`):

| `faostat_trade` | snappy (mediana de 3) | zstd (1 corrida) |
|---|---:|---:|
| carga 1 — total | 341,3 s | 336,5 s |
| carga 2 — total | 283,7 s | 277,0 s |
| `trade_flows` no disco | 802,4 MiB | **465,1 MiB** |
| base — disco + índices | 943,0 MiB | **604,7 MiB** |

Todas as verificações ok, incluindo `--conferir-estado todos` e o "já carregado". A `faostat_trade_proto` foi refeita
com a demonstração da T3.8 e o 23 final, com as mesmas contagens.

