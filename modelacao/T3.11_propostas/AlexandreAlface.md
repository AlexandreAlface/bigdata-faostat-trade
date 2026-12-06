# T3.11 — Proposta de AlexandreAlface: índices da `trade_flows` e tamanho (Issue #23)

Feita em paralelo com mppc-dev (no início da sessão, 2026-12-06, ele ainda não tinha branch nem ficha da T3.11). Se ele
não avançar, fecha-se sem a comparação, como na T3.9 (decisão do dono do repositório).

**Formato pedido por AlexandreAlface:** primeiro os factos; depois **só 3 perguntas ★** (as que mudam código ou uma
decisão — respondes tu); o resto são **propostas do tutor**, explicadas com fonte e medição, que confirmas de uma vez
("sim", ou "muda a proposta X").

**Já decidido (não se reabre aqui):** D10/D11 — índices `_id` + único `chave_unica {partner_code, flow, reporter_code,
item_code}` + `declarante_flow {reporter_code, flow}`; candidatos da D10 por medir: (3) `{flow, item_code}` para a P1 e
(4) `years.year` para a P1. D12 — validador e índices criados **antes** da carga (T3.9, script 24); o índice único tem de
existir durante a carga (T3.8: sem ele, a retoma deixou 15.000 duplicados). D11 (T3.9) — `trade_flows` com zstd.

**Evidência:** `analises/26_indices.py` → `resultados/26_indices_faostat_trade.txt` (MongoDB 8.0.38, esta máquina:
31 GiB, 20 CPUs, cache 15.380 MiB; tempos **indicativos**, cache quente, mediana de 5 nas consultas, 3 nas verificações
e nas escritas). A `faostat_trade` foi só **lida**; os índices candidatos e as escritas mediram-se em bases temporárias
`t311_teste_*`, apagadas no fim. Fontes novas G41–G45 (`docs/fontes/REFERENCIAS.md`, **a ler**).

---

## 1. Factos medidos

### 1.1 Inventário da `faostat_trade` (parte A, depois de `fsync`)

| | MiB | bytes/doc | Configuração no WiredTiger |
|---|---:|---:|---|
| dados (BSON, o que ocupa na cache) | 2.249,8 | 711 | — |
| disco da coleção (zstd) | 446,8 | — | `block_compressor=zstd` |
| `_id_` | 35,5 | 11,2 | `block_compressor` nenhum, `prefix_compression=true` |
| `chave_unica` | 80,2 | 25,3 | idem |
| `declarante_flow` | 23,7 | 7,5 | idem |
| **índices (total)** | **139,3** | 44,0 | = 31,2% do disco dos dados |

- **Os índices não usam o zstd** (nem nenhum compressor de blocos; só *prefix compression* — G9). Por isso a troca para
  zstd na T3.9 cortou o disco dos dados (802,4 → 465,1 MiB) e deixou os índices iguais (139,9 → 139,4 MiB).
- O disco dos dados lido agora é **446,8 MiB**; logo depois da carga (T3.9) era 465,1 MiB, com os mesmos dados.
  Dedução: o WiredTiger reaproveitou espaço entretanto (*checkpoints*); causa não investigada.
- Na máquina de mppc-dev (PR #50): índices **139,5 MiB**, iguais aos daqui; disco 366,2 MiB.
- Cache: os índices são 0,9% da cache daqui. Dedução (aritmética): são 3,9% dos 3.543 MiB da cache de mppc-dev.

### 1.2 Índices criados antes vs depois dos dados (parte C, cópia da `trade_flows` com `$out`)

| Índice | `faostat_trade` (criado **antes** da carga) | cópia (criado **depois** dos dados) | Diferença |
|---|---:|---:|---:|
| `_id_` | 35,5 MiB | 35,1 MiB | +1,2% |
| `chave_unica` | 80,2 | 38,3 | **+109,6%** |
| `declarante_flow` | 23,7 | 18,5 | +27,6% |
| total | 139,3 | 91,9 | **+51,7%** |

- Criados depois dos dados: `chave_unica` 5,8 s, `declarante_flow` 4,9 s. O MongoDB lê a coleção e "dumps the sorted
  keys into the index" (G43): o índice fica compacto.
- Dedução: na carga, as chaves chegam fora de ordem (o 22 agrupa sem ordenar — V3) e o índice cresce com páginas
  meio cheias. Isto explica também o 45,0 MiB do script 18, que inseria ordenado por declarante, contra os 80,2 de agora.
  O `_id` (ObjectId crescente) não muda.

### 1.3 Consultas com os filtros da T3.1 na `faostat_trade` (parte B)

P1a = cereais (CPC `011…`, 15 produtos) de todos os declarantes; P1b = os mesmos só no painel constante 2016–2023
(130 declarantes, como no script 14). Agregação = `$match` + `$unwind` + `$match` do ano + `$group`.

| Consulta | Plano escolhido | Docs examinados | Devolvidos | Agregação (ms) |
|---|---|---:|---:|---:|
| P1a cereais, Import, 2016–2023 | `COLLSCAN` | 3.319.673 | 27.484 | 2.500 |
| P1b + painel de 130 | `IXSCAN(declarante_flow)` | 1.438.965 | 23.948 | 2.755 |
| P1b com `COLLSCAN` forçado | `COLLSCAN` | 3.319.673 | 23.948 | **2.499** |
| P2 Export, 2000–2023 | `COLLSCAN` | 3.319.673 | 1.403.953 | 22.986 |
| P3 Rússia (185) parceiro, Import, 2017–2023 | `IXSCAN(chave_unica)` | 15.628 | 10.792 | 151 |
| Portugal (174) declarante (CRUD) | `IXSCAN(declarante_flow)` | 33.860 | 33.860 | 210 |
| Rússia parceiro, 2 sentidos (CRUD) | `IXSCAN(chave_unica)` | 33.938 | 33.938 | 226 |

- **A P1 não tem índice:** lê a coleção inteira para devolver 0,83% (27.484). Seletividade: Import 52,5%; Import +
  cereais 1,28%; + janela 2016–2023 0,83%.
- **A P1b mostra que um índice pode piorar:** o planeador escolhe o `declarante_flow` (o único que serve) e examina
  1,44 M documentos — 10% mais lento do que o `COLLSCAN`. G41: o planeador escolhe entre os planos "given the available
  indexes"; G42: *"some queries may perform faster without indexes"*.
- **P3 e as consultas por país já estão servidas** (150–230 ms).
- **Janela de anos:** com `$elemMatch` (o mesmo ano dentro de 2016–2023) a P1a seleciona 27.484 documentos; sem ele
  (`years.year: {$gte: 2016, $lte: 2023}`, cada condição pode ser cumprida por um ano diferente) seleciona 27.838
  (**+354 documentos errados**). G44: só com `$elemMatch` o MongoDB junta os dois limites.

### 1.4 Índices candidatos (parte C, na cópia)

| Candidato | Criar | Tamanho | P1a | P1b | P2 |
|---|---:|---:|---|---|---|
| (sem candidato) | — | — | `COLLSCAN` 2.460 ms | `declarante_flow` 2.754 ms | `COLLSCAN` 22.737 ms |
| **`{flow, item_code}`** (D10, cand. 3) | 5,2 s | **21,2 MiB** (6,7 B/doc) | `IXSCAN`, 42.587 docs, **362 ms (6,8×)** | `IXSCAN(flow_item)`, **341 ms (8,1×)** | escolhe-o: 1,58 M docs, 23.023 ms (+1,3%) |
| `{years.year}` (D10, cand. 4; multikey) | 30,0 s | **127,4 MiB** (40,2 B/doc) | `IXSCAN`, 8,59 M chaves, 2,14 M docs, **8.163 ms (3,3× mais lento)** | `declarante_flow` 2.779 ms | escolhe-o: 20,5 M chaves, **33.068 ms (+45%)** |

- `{years.year}`: um ano é uma chave (multikey, G5), por isso uma janela de anos sem `flow` à frente apanha a maior parte
  da coleção. O planeador escolhe-o mesmo assim, por ser o único índice que serve.

### 1.5 `{years.load_id}` e as verificações do script 23 (parte C; o ponto deixado pela T3.9)

| Verificação (mesmas pipelines do 23) | Carga 1 sem → com (s) | Carga 2 sem → com (s) |
|---|---|---|
| (a) contagens | 53,4 → 58,9 (+10,2%) | 16,8 → 12,2 (−27,2%) |
| (e) medidas por ano | 41,4 → 45,2 (+9,2%) | 14,3 → 11,0 (−22,9%) |
| exemplos | 39,7 → 46,9 (+18,3%) | 25,4 → 19,0 (−25,3%) |
| **soma** | **134,5 → 151,0 (+12,3%)** | **56,5 → 42,2 (−25,2%; −14,3 s)** |

- Índice: 19,2 MiB, multikey, 11,7 s a criar. Resultados iguais com e sem.
- Carga 1: o `load_id` 1 está em 98% dos documentos (3.264.379); o índice é usado e examina os mesmos documentos que o
  `COLLSCAN`, com um passo a mais. Carga 2: 30% (996.310) — aí ganha.
- Dedução: a maior parte do tempo das verificações é o `$unwind` + `$group` de 25 M entradas, que nenhum índice evita.

### 1.6 Custo nas escritas (parte D: 300.000 documentos aleatórios, validador da D11, mediana de 3, ordem rodada)

| Variante | Inserir (s) | vs 3 índices | F1 do último ano, `load_id` 3 (s) | vs 3 índices |
|---|---:|---:|---:|---:|
| 3 índices (hoje) | 9,02 | — | 32,97 | — |
| + `{years.load_id}` | 10,25 | **+13,7%** | 37,99 | **+15,2%** |
| + `{flow, item_code}` | 9,69 | +7,5% | 32,66 | −0,9% (ruído) |

- Dedução: a F1 não muda `flow` nem `item_code`, por isso a entrada do `{flow, item_code}` não se reescreve; o
  `load_id` muda em cada carga, e o seu índice sim (G13: cada índice afetado pela escrita é atualizado).

---

## 2. Perguntas ★ (mudam o carregador ou a D10/D11)

**★1. `{flow, item_code}` passa de candidato a índice criado pelo carregador?**
Factos: §1.3 e §1.4. A P1 passa de 3,32 M documentos examinados para 42.587 (2.460 → 362 ms, ambos na cópia do script 26; na `faostat_trade` o `COLLSCAN` deu 2.500 ms); a P2 continua igual
(+1,3%); custa 21,2 MiB (criado depois; antes da carga, dedução por §1.2, mais) e +7,5% a inserir, 0% na F1. O
subconjunto de produtos da P1 ainda não está definido (T3.2, Fase 2): aqui mediu-se com os cereais (1,28% do B2).
Pensa: a P1 da Fase 2 vai usar um subconjunto pequeno (cereais, alguns grupos CPC) ou "todos os alimentos"? Que ordem
dos campos — `{flow, item_code}` (o da D10; serve também filtros só por `flow`) ou `{item_code, flow}` (serve "um produto
nos dois sentidos")? ESR (G45): os dois campos são de igualdade (um `$in` com menos de 201 valores conta como igualdade).

**★2. O candidato 4 da D10 (`years.year`) é rejeitado?**
Factos: §1.4. É o maior índice medido (127,4 MiB, quase o tamanho dos outros três juntos), demora 30 s a criar e torna a
P1a 3,3× mais lenta e a P2 45% mais lenta, porque o planeador o escolhe. A D10 dizia "cria-se só se a medição com
`explain` mostrar que compensa".

**★3. `{years.load_id}` (o ponto da T3.9): cria-se ou não?**
Factos: §1.5 e §1.6. A carga inicial fica 12,3% mais lenta nas verificações; a carga anual poupa 14,3 s nas verificações
mas a escrita F1 fica 15,2% mais lenta (na carga 2 da T3.9 a escrita foram 136 s). Pensa: uma carga anual (≈ 1 M
documentos) ganha ou perde no total? E a carga inicial, que só acontece uma vez?

| # | Resposta (AlexandreAlface) | Comentário do tutor | Estado |
|---|---|---|---|
| ★1 | "sim" | Ordem não indicada → **proposta do tutor:** `{flow, item_code}` (o nome da D10; serve também filtros só por `flow`; a P2 não perde: +1,3%). Ressalva: medido com os cereais; com o subconjunto final da P1 (T3.2, Fase 2) mede-se outra vez. | ✔ decidido (AlexandreAlface, 2026-12-06) |
| ★2 | "sim" (rejeitado) | Coerente com a regra da D10 ("só se compensar"): é o maior índice e piora a P1 e a P2. | ✔ decidido |
| ★3 | "não" | A conta dá-te razão (dedução): numa carga anual as verificações poupariam 14,3 s, mas a F1 ficaria ~15% mais lenta (~+20 s sobre os 136 s de escrita da carga 2); a carga inicial perde nas duas. | ✔ decidido |

---

## 3. Propostas do tutor (por confirmar de uma vez)

**Proposta A — índices criados antes da carga: fica (sem mudar o carregador).** Os índices da `faostat_trade` ocupam
mais 51,7% do que se fossem criados depois (§1.2). Mantém-se "antes" porque o índice único tem de existir durante a
carga (D12, T3.8 — correção, não velocidade) e a T3.9 mediu que criar o `declarante_flow` depois não muda o tempo (2,1%,
abaixo do critério de 20%). O espaço recupera-se, se for preciso, com uma operação de administração (reconstruir o
índice ou `compact`) → **T5.2**. Vai para o relatório como facto medido, com os dois números.

**Proposta B — se ★1 = sim, como se cria na `faostat_trade` sem recarregar.** O 23 cria os índices no passo 3, antes
do "já carregado". Basta acrescentar o índice ao 23 (e à verificação (c) "índice em falta") e correr outra vez a carga de
2024: cria o índice, não escreve dados e verifica tudo (≈ 67 s, T3.9). O tamanho será o de "criado depois", como na
cópia. *Correção (revisão do PR #51, mppc-dev):* o "já carregado" do 23 não imprime tamanhos — mediu-se com o script 26
`--so-inventario` (ver a Conclusão).

**Proposta C — tamanhos para o relatório (T5.1).** Uma tabela só (§1.1 + §1.2): dados BSON 2.249,8 MiB; disco zstd
(465,1 logo depois da carga, 446,8 hoje — dizer que varia); índices por nome (e o total) criados antes vs depois;
índices = ~31% do disco dos dados e não comprimidos pelo zstd; as duas máquinas (139,3 vs 139,5 MiB). Para o Atlas
(D12): disco + índices **586,1 MiB** antes do `flow_item`; **607,3 MiB** com ele (ver a Conclusão). Não pôr os bytes/doc nem os candidatos rejeitados na tabela; os rejeitados
entram numa frase cada, com o número (`years.year` 3,3× mais lento; `load_id` +15% na F1).

**Proposta D — janela de anos sempre com `$elemMatch`** nas consultas (T3.13 e Fase 2): sem ele a P1a apanha 354
documentos a mais (§1.3, G44). Vai para as regras das consultas da T3.13.

**Proposta E — fronteira com a T3.13 e a T5.3** (para não medir duas vezes):
- **T3.11 (esta):** que índices existem e porquê; medições com e sem cada candidato → script 26.
- **T3.13 (consultas de demonstração):** as pipelines de P1, P2, P3 e as de país, com os filtros do script 26; mostra
  o `explain` só para dizer que índice cada uma usa. **Não repete** os tempos com/sem índice.
- **T5.3 (desempenho):** é a secção do relatório "a mesma consulta com e sem índice". Usa o `resultados/26_…`: o
  exemplo principal é a P1a sem/com `{flow, item_code}` (3,32 M → 42.587 documentos; 2.460 → 362 ms, medidos na cópia), mais os dois
  contra-exemplos (a P1b com o `declarante_flow` e o `years.year`). Única medição nova que vale a pena: o script 26 na
  máquina de 8 GB (mppc-dev), se houver tempo — é uma cache 4× menor, informação que não temos.

**Proposta F — o ponto da T3.9 fica fechado assim:** as verificações demoram por causa do `$unwind` de 25 M entradas,
não por falta de índice (§1.5; **dedução**); o 23 não muda por causa delas.

| Proposta | Estado |
|---|---|
| A, B, C, D, E, F | ✔ confirmadas por AlexandreAlface ("sim se for o melhor") — **propostas do tutor** |

---

## Conclusão (2026-12-06)

- **Ficam 4 índices** na `trade_flows`: `_id`, `chave_unica`, `declarante_flow` e **`flow_item {flow, item_code}`**.
  Rejeitados: `{years.year}` e `{years.load_id}`. Registo: `DECISOES.md`, D10 (revisão T3.11) e D11.
- **Código:** `analises/23_carregar.py` cria o `flow_item` no passo 3 e confirma-o na verificação (c);
  `analises/26_indices.py` ganhou `--so-inventario` (só a parte A).
- **Sem recarregar** (proposta B): a carga de 2024 corrida outra vez deu "já carregado" na `faostat_trade` (índice criado
  em 5,2 s; verificações 65,1 s; 0 falhas — `resultados/23_carregar_faostat_trade.txt`) e na `faostat_trade_proto`.
- **Tamanho final** (`resultados/26_indices_faostat_trade_inventario.txt`, depois de `fsync`): índices **160,6 MiB**
  (`_id_` 35,5, `chave_unica` 80,2, `declarante_flow` 23,7, `flow_item` 21,2); disco dos dados 446,8 MiB (zstd); disco +
  índices **607,3 MiB**. O `flow_item` tem o tamanho de "criado depois" (21,2 MiB, igual à cópia); numa carga nova a
  partir de uma base vazia será criado antes e, pela §1.2, deve ficar maior (dedução).
- **Sem a comparação com mppc-dev:** não fez ficha da T3.11 (verificado no GitHub no início e no fim da sessão).


---

## Revisão do PR #51 por mppc-dev (2026-12-06)

mppc-dev conferiu os números contra `resultados/` (todos batem) e reviu o código. O que se corrigiu:

- **2.500 vs 2.460 ms:** a ★1, a proposta E e o `esquema_final.md` passaram a dizer 2.460 → 362 ms, os dois medidos na
  cópia (na `faostat_trade` o `COLLSCAN` deu 2.500 ms). O DECISOES e o CONTEXTO já estavam certos.
- **Proposta B:** o "já carregado" do 23 não imprime tamanhos; mediu-se com o `--so-inventario` do 26. **Proposta F:**
  marcada como dedução.
- **Script 26:**
  - deixou de dividir por zero quando a `faostat_trade` já tem o `flow_item`: a comparação antes/depois usa só os
    índices que existem nas duas;
  - recusa correr se `t311_teste_indices` ou `t311_teste_escritas` já existirem (como os scripts 16–25) e apaga-as mesmo
    se falhar a meio (`atexit`, também com Ctrl+C);
  - o cabeçalho passa a dizer que só as consultas têm uma corrida de aquecimento antes;
  - `--sufixo` (ex.: `_mppc-dev`).
  Testado: recusa com uma base `t311_*` existente sem a apagar; corrida curta (`--rep 1`, amostra 20.000) com a
  `faostat_trade` de 4 índices até ao fim (saída de teste apagada). As medições de `resultados/26_indices_faostat_trade.txt`
  não mudam: as correções não tocam no que se mede.
- **Aquecimento nas verificações** (o cabeçalho do resultado já gravado diz "cada medição depois de uma corrida de
  aquecimento", o que só é verdade nas consultas): as 3 repetições de cada verificação ficaram muito juntas (ex.: carga 1,
  (a) 53,4 [53,4–53,4] s sem índice; 58,9 [58,8–59,4] com), por isso a 1.ª repetição não se destaca nesta máquina. Na
  máquina de 8 GB pode destacar-se: ver o intervalo [mín–máx].
- Também: estado da D11 com a T3.11; README (passo 24 com o `flow_item`, passo 27 com as opções novas).

**Pontos de opinião levantados (as decisões ficam como estão):**
- Ordem `{flow, item_code}` vs `{item_code, flow}`: escolhida pela regra do prefixo (G4), não medida — já está registada na
  D10 como proposta do tutor.
- Atlas: com o `flow_item`, a base passa os 512 MB que mppc-dev atribui ao plano M0 (dedução dele: ~527 MiB na máquina de
  8 GB; aqui 607,3 MiB). O limite do M0 ainda **não tem fonte** registada → decide-se com o plano do Atlas (D12, nota),
  não na T3.11.
- P3 e Portugal sem índice (T5.3): ficam os números do script 18 (Portugal 961 → 23 ms) e os do 26 (P1a); a P3 sem
  índice não se mede agora (prazo de 10/12).
- `$in` com mais de 200 produtos (G45): cabe na ressalva da D10 — mede-se quando a T3.2 (Fase 2) fixar o subconjunto.
