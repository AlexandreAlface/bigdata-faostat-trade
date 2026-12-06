# T3.8 — Comparação das propostas de AlexandreAlface e mppc-dev (tutor, 2026-12-06)

Fontes: `modelacao/T3.8_propostas/AlexandreAlface.md` (25 perguntas, respostas e propostas do tutor confirmadas;
carregador `analises/23_carregar.py` e variantes `analises/24_variantes_carga.py` **corridos**) e
`modelacao/T3.8_propostas/mppc-dev.md` (10 perguntas do seu próprio tutor, temas a–f; **sem código**: o carregador
`mongodb/carregar_b2.py` é só proposto). Pela primeira vez cada tutor de IA fez as suas próprias perguntas
(decisão de AlexandreAlface, "para ter variedade").

## 1. Factos novos trazidos por mppc-dev (máquina de 8 GB, Windows, `DUCKDB_MEMORY_LIMIT=4GB`)

| Medição | mppc-dev (8 GB) | AlexandreAlface (31 GiB) | Fonte |
|---|---:|---:|---|
| Script 22, B2 inteiro: passou? | sim, 18/18 conferências ok | sim | `22_preparar_b2_todos_mppc-dev.txt`, `22_preparar_b2_todos.txt` |
| … tempo total | **317,8 s** | 21,3 s | idem |
| … passo `trade_flows.parquet` | 218,1 s | 13,2 s | idem |
| Portugal 1986–2023 / 2024 / 1986–2024 | 11,2 / 13,9 / 13,6 s | 1,9 / 1,5 / 1,8 s | `22_preparar_b2_*_r174*.txt` |
| Pico de memória | **não medido** (a medição apanhou o *launcher* `.venv\Scripts\python.exe`, 4 MiB — reportado por ele) | 4,3 GiB (script 22) | `22_margem_memoria.txt`, conversa de mppc-dev |

- Dedução: na máquina mais fraca a preparação completa demora ~15× mais (317,8 / 21,3), mas **passa com 4 GB** —
  fecha o "por medir" da T3.7 (o script 22 na máquina de 8 GB).
- Contagens de Portugal iguais às minhas nas três preparações (documentos, anos, medidas, flags, soma do valor).
  O sha256 do `trade_flows.parquet` não se compara entre máquinas (muda a cada preparação — medido nesta T3.8).

## 2. Onde coincidem (chegaram ao mesmo sem verem a do outro)

| Tema | Os dois |
|---|---|
| Subconjunto | **Portugal (174)**; cobre a P2 e quase tudo do esquema; limite: 0 flags não A em `number`, P1/P3 só com Portugal |
| Base | **`faostat_trade_proto`** via `MONGO_DB` |
| Script | **o mesmo carregador** para a T3.8 e a T3.9 |
| Validador | **antes** da carga (`strict`/`error`) |
| Índices | **único antes** (sem ele há duplicados e a F1 faz `COLLSCAN`); `{reporter_code, flow}` também antes por omissão |
| Nulos e `load_id` | omitidos ao ler o Parquet em blocos; `quantity: {}` sem medidas; `load_id` em cada ano |
| Forma | **automática**: `trade_flows` vazia → `insert_many`; com documentos → F1 |
| Referências | **`ReplaceOne` com *upsert* por `_id`, em todas as cargas** |
| `loads` | manifesto obrigatório; escrita no início sem `finished_at`, completada no fim **depois das verificações**; falha → pára sem `finished_at` |
| Demonstração | 1986–2023 → 2024 (889 criados, 13.526 alterados) → repetir 2024 → comparar com `1986-2024_r174` |

## 3. Divergências (o grupo decide)

| # | Ponto | AlexandreAlface (implementado) | mppc-dev (proposto) | Evidência / comentário do tutor |
|---|---|---|---|---|
| 1 | **"Já carregado": chave** | sha256 **dos zips** + anos + **subconjunto** (`loads.reporter_code`, revisão da D11) | `source_files` (sha256) + anos; subconjunto resolvido por bases separadas | **Medido:** o sha256 do intermédio muda a cada preparação → se `source_files` incluir o intermédio, uma preparação repetida dos mesmos dados **volta a carregar** (a F1 não estraga, mas o "já carregado" não funciona). Sem o subconjunto na chave, Portugal e depois o mundo na mesma base → o mundo não entrava; "bases separadas" depende de ninguém se enganar na `MONGO_DB` (o 23 recusa um subconjunto na `faostat_trade` e mistura de subconjuntos numa base). |
| 2 | **"Já carregado": o que faz** | não escreve, **mas corre as verificações** (testado: documento apagado → 5 FALHAs, código 1) | recusa recarregar | Com "só recusar", uma base estragada depois da carga responde "já carregado" sem ninguém conferir. |
| 3 | **Retoma de uma carga não terminada** | **automática** (a `loads` diz o estado); outra chave ou > 1 → recusa | com **`--retomar`** explícito | A favor da flag: a pessoa sabe que está a retomar. Contra: sem a flag, o que faz o carregador com uma carga aberta? (a proposta não diz — tem de recusar); na Fase 2 (carga anual agendada, D2) ninguém está lá para pôr a flag. Ambas são seguras se a outra chave recusar. |
| 4 | **Retoma: com que forma** | **F1** (coleção com documentos), qualquer recusado = falha (revisão da D12, ponto 9) | `insert_many(ordered=False)` "ignora duplicados 11000" (conversa de mppc-dev, c7) **e** modo automático (com documentos → F1) | **Incoerência na proposta de mppc-dev:** numa retoma a coleção já tem documentos, logo o seu próprio modo automático escolhe F1, não `insert_many`. Medido (script 23): retoma com F1 → 17.971 criados, 0 modificados, tudo certo. Com `insert_many` seria preciso aceitar 11000 como "normais" → um 11000 verdadeiro (duplicado no intermédio, carga em paralelo) passava despercebido. |
| 5 | **Forçar a forma** | sem opção (nada a trocar à mão) | `--modo inicial|incremental` opcional | Dedução: `inicial` numa coleção com documentos → tudo recusado com 11000 (script 20, C1) → falha; `incremental` numa vazia → certo mas 2,9× mais lento (C5). Não há caso em que forçar ajude. |
| 6 | **Tamanho dos lotes** | 5.000 fixo | **configurável** (`--lote`): 5.000 no `insert_many`, 1.000–2.000 na F1 para a RAM de 8 GB | **Ideia boa de mppc-dev**, sem efeito na correção. Medido aqui: pico do carregador 269 MiB (Portugal, lotes de 5.000; script 23). Falta medir na máquina de 8 GB e com o B2 inteiro (T3.9). Proposta do tutor: acrescentar `--lote` (omissão 5.000) e medir dois tamanhos na T3.9. |
| 7 | **Carregar sem o 3.º índice** | variantes medidas fora do carregador (script 24, base temporária) | `--sem-indices-secundarios` para a T3.11/T5.3 | Dedução: a T5.3 ("a mesma consulta com e sem índice") pode apagar e recriar o índice, ou forçar a leitura sem índice com um *hint*, sem recarregar 3,3 M documentos (fonte por registar se se escolher o *hint*). Com Portugal, criar o índice depois levou 0,04 s (script 24). |
| 8 | **Filtro das verificações por carga** | entradas com **`years.load_id` = esta carga** | entradas com **`years.year` nos anos do manifesto** | Na demonstração dão o mesmo (dedução: antes da carga 2 não havia entradas de 2024; a carga 1 escreveu todos os anos 1986–2023). Diferem quando um release `full` **deixa de trazer** um valor: a entrada antiga fica com o ano trazido e o `load_id` antigo (D12, ponto 8) → o filtro por ano conta-a e dá uma **falsa falha**; o filtro por `load_id` conta só o que esta carga escreveu. |
| 9 | **Pico de memória no Windows** | `psutil` (`peak_wset`), acrescentado ao `requirements.txt` | `GetProcessMemoryInfo` por `ctypes` (sem dependência nova) | Os dois medem **dentro do processo** (resolve o problema do *launcher* que mppc-dev encontrou). Dedução: o `peak_wset` do psutil lê o mesmo contador do Windows. Escolha de gosto: uma dependência a mais vs código Win32 à mão. |
| 10 | **Onde fica o script** | `analises/23_carregar.py` | `mongodb/carregar_b2.py` | O `CLAUDE.md` manda os scripts para `analises/NN_nome.py` (com saída em `resultados/`); a pasta `mongodb/` está prevista para o `docker-compose` (T5.2). |
| 11 | **Conversão `float()`/`int()`** | não converte (o pyarrow entrega `DOUBLE` como `float` e `INTEGER`/`BIGINT` como `int`) | converte sempre | Medido: 0 recusados pelo validador `strict` nas duas cargas (um `t` que viesse inteiro seria recusado). Converter é uma defesa a mais, sem custo relevante (dedução). |

## 4. O que só um dos tutores perguntou (o ganho da variedade)

- **Só na de AlexandreAlface:** de onde vêm a **data e o tipo do release** (o manifesto não os tem e a `loads` exige-os
  → `docs/fontes/releases.json`); proteções da base `faostat_trade`; contadores certos depois de uma retoma
  (`docs_before`); códigos órfãos e campos `null` (`$type: "null"` — medido: `{campo: null}` apanha também os
  ausentes); *soft delete* explicitamente fora (`entries_removed` ausente); falha simulada reprodutível
  (`--falhar-depois-de`); `finished_at` = terminou e conferiu. **Na de mppc-dev ficam por responder** a data/tipo do
  release e os contadores numa retoma.
- **Só na de mppc-dev:** **tamanho dos lotes** para 8 GB; uma **carga direta 1986–2024** para comparar tempos com
  1986–2023 + 2024; o problema do *launcher* na medição de memória no Windows; o que a T3.11/T5.3 vão precisar.

## 5. Erros contra os dados

Nenhum. Todos os números da proposta de mppc-dev batem com os resultados (889, 13.526, 33.860, 302.816, 418.190.971;
93,8% vs 94,5% do script 15). A referência ao Vietname vem da fonte D3 (verificada). Limite: a proposta de mppc-dev
não foi corrida (não há carregador dele), por isso as suas escolhas não têm medição própria.

## 6. Para decidir

1. Divergências 1 e 2 ("já carregado"): sha256 dos zips + subconjunto + verificar (AlexandreAlface) ou `source_files` + recusar (mppc-dev)?
2. Divergência 3: retoma automática ou com `--retomar`?
3. Divergência 4: retoma com F1 (medido) — mppc-dev concorda, dada a incoerência apontada?
4. Divergência 5: há razão para `--modo`?
5. Divergência 6: acrescentar `--lote` ao script 23 (omissão 5.000)?
6. Divergência 7: `--sem-indices-secundarios` no carregador, ou a T5.3 resolve sem recarregar?
7. Divergência 8: filtrar as verificações por `load_id` ou por ano?
8. Divergências 9–11: `psutil` ou `ctypes`; `analises/23` ou `mongodb/`; converter tipos ou não?
9. **Medição que falta:** correr o script 23 com Portugal na máquina de 8 GB de mppc-dev (tempo e pico de memória,
   que hoje só existem nesta máquina) — os comandos estão no `README.md` (passo 24).

| # | Decisão do grupo | Comentário do tutor | Estado |
|---|---|---|---|
| 1 | "O mais *bullet proof*": a de AlexandreAlface — sha256 dos zips + anos + subconjunto (`loads.reporter_code`), e o "já carregado" **verifica** | Fecha os dois buracos medidos/deduzidos (sha256 do intermédio muda; Portugal e depois o mundo na mesma base). | ✔ AlexandreAlface, 2026-12-06 — proposta do tutor |
| 2 | "Ficamos com o meu": retoma **automática** (outra chave ou > 1 aberta → recusa) | Sem `--retomar`; a carga agendada da Fase 2 (D2) retoma sem ninguém. | ✔ AlexandreAlface, 2026-12-06 |
| 3 | (com a 2) retoma com **F1**; qualquer recusado é falha | Resolve a incoerência da proposta de mppc-dev (modo automático escolhe F1 numa retoma). Medido no script 23. | ✔ AlexandreAlface, 2026-12-06 |
| 4 | **Sem `--modo`** | A forma decide-se só pelo estado da coleção; forçar não ajuda em nenhum caso (dedução a partir do script 20, C1 e C5). | ✔ AlexandreAlface, 2026-12-06 |
| 5 | "`--lote` *god tier*": acrescentado ao script 23 (omissão 5.000) — **ideia de mppc-dev** | Feito. Teste com `--lote 1000` numa base temporária (`t38_teste_lote`, apagada): as duas cargas deram o mesmo (32.971 criados; depois 889 e 13.526; verificações ok). Medir dois tamanhos na máquina de 8 GB e com o B2 inteiro (T3.9). | ✔ AlexandreAlface, 2026-12-06 |
| 6 | **Sem `--sem-indices-secundarios`** no carregador | A T5.3 compara com e sem índice apagando/recriando o índice ou forçando a leitura sem ele, sem recarregar; as variantes de índices medem-se no script 24. | ✔ AlexandreAlface, 2026-12-06 |
| 7 | Filtrar as verificações por **`years.load_id`** | O filtro por ano daria uma falsa falha quando um `full` deixa de trazer um valor (dedução). | ✔ AlexandreAlface, 2026-12-06 |
| 8 | **`psutil`** (fica no `requirements.txt`); o carregador fica em **`analises/23_carregar.py`** (regra do `CLAUDE.md`); **não se convertem tipos** (o validador `strict` recusaria um tipo errado; 0 recusados) | — | ✔ AlexandreAlface, 2026-12-06 |
| 9 | mppc-dev **não pode agora** | Fica para a **T3.9**: o script 23 na máquina de 8 GB (Portugal e o B2 inteiro, `--lote` 5.000 e 1.000; tempo e pico de memória). | adiada para a T3.9 |
