# Contexto do projeto — para retomar numa sessão nova

Guarda só o que não existe noutro ficheiro: factos medidos (com a fonte), o que foi posto de parte, armadilhas e
ambiente. **Fonte de verdade:** `DECISOES.md` (decisões), `resultados/` (números), `docs/fontes/REFERENCIAS.md`
(fontes); estado das tarefas nas Issues. Se este ficheiro e essas fontes divergirem, valem as fontes.

## Projeto

UC de Big Data, Mestrado em Eng. Informática e IoT, IPBeja (docente: Isabel Sofia Sousa Brito). Grupo de dois.
Enunciado: `docs/enunciado/ProjetoBigData2026.pdf`. Fase 1 (40%): 5 Vs (30%), modelo NoSQL (15%),
modelação/implementação MongoDB + CRUD + consultas (40%), arquitetura distribuída CAP/BASE (15%).
Fase 2 (60%): replicação, sharding, aggregation/map-reduce, segurança, ≥ 3 visualizações, avaliação experimental.
Proibido usar dados sintéticos. A professora aprovou o dataset com a condição de propor medidas para a limitação
de **Velocidade**.

## Dados

FAOSTAT Detailed Trade Matrix (comércio agrícola bilateral), release de **23/12/2025** (publicação, D3; os ficheiros dos zips têm data de 18/12/2025).
- CSV longo em `dados/brutos/…(Normalized)/` (8.488.396.197 bytes = 8,5 GB = 7,91 GiB) → Parquet `dados/processados/tm_long.parquet` (423.607.071 bytes = **404,0 MiB**, script 01; antes dizia-se "404 MB" — unidade corrigida na secção 1, script 32).
- Dados **não estão no Git**; o README explica como os obter e verificar (sha256).
- Campos explicados em `resultados/10_dicionario_dados.md` e `modelacao/padroes_de_acesso.md` (Parte 1).

## Factos medidos (com a fonte)

| Facto | Valor | Fonte |
|---|---|---|
| Linhas | 52.410.630 (confirmado sem DuckDB) | `resultados/01_…`, `03_…` |
| Declarantes / parceiros / produtos com dados | 195 / 220 / 558 (não 198/221 do prompt inicial) | `02_perfil.txt` |
| Só aparecem como parceiro | 26 | `02_so_parceiros.csv` |
| Chave natural (declarante, parceiro, produto, elemento, ano) | única, 0 duplicados | `02_perfil.txt` |
| Anos | 1986–2024; **2024 incompleto** (117 declarantes vs 152 em 2023) | `02_por_ano.csv` |
| Flags | A 98,74%; E 0,64%; I 0,35%; X 0,27%; todos os 195 declarantes têm ≥ 1 linha não-A | `02_perfil.txt`, `03_…` |
| Zeros | 11–14% das linhas por elemento | `02_perfil.txt` |
| Quantidades não inteiras | ~39% (TM_e.pdf diz arredondadas à tonelada) | `02_perfil.txt` |
| Fluxos com quantidade em t **e** cabeças | 101.842; 318.128 linhas de valor sem quantidade | `03_validacao_01_02.txt` |
| Rússia | não declara 2022–2024; 149/141 parceiros declaram com ela em 2022/2023 | `05_…`, `06_…` |
| Irão / Emirados | 11 / 10 anos sem declarar (2000–2024) | `05_cobertura_brics.txt` |
| Cortiça | **não existe** no dataset | `07_portugal_exportacoes.txt` |
| Animais vivos | mais declarantes em cabeças do que em t; 2,48% das exportações de PT | `09_unidades_animais.txt` |
| Nomes repetidos | ~2,4 GiB de texto no modelo A (49,4 bytes/linha) vs ~15 KB em referência | `11_custo_nomes.txt` |
| Modelo B2 / C | 3.319.673 docs (máx. 39 anos) / 18.740.781 docs, **40,2%** com os dois lados | `12_tamanho_modelos.txt` |
| CPC | hierárquico: cereais em grão começam por `011`; 23 produtos com códigos `F…` | `02_perfil.txt`, ficha |
| Documentos B2 por filtro | P1 Import 1.742.699 (52,5%); P2 Export 1.576.974 (47,5%); P3 Import + Rússia (185) 15.628 (0,5%) | `13_documentos_por_filtro.txt` |
| Painel constante (Import value, até 2023) | início 2010 → 97; 2015 → 124; **2016 → 130**; 2017 → 135 (160 declarantes em 2019) | `14_tendencia_pre_pandemia.txt` |
| Quantidades suspeitas | *Crude organic material n.e.c.*: Colômbia exporta 3.570 Mt em 2004; Japão ~250 Mt e África do Sul ~190 Mt importadas em 2012–2013 | `14_…` |
| Total de 2020 (todos os produtos, painel 2010–2023) | **não caiu**: Import +4,2% em valor, +3,7% em toneladas | `14_…` |
| Releases da FAO (TM) | `full` em dezembro todos os anos desde 2020 (dois em 2020 e 2023; 2019: outubro; sem entradas em 2016–2017); `revision`/`partial` em 2018, 2019, 2022, 2023 (algumas mexem em anos antigos) | fonte D3 |
| Atraso de publicação | release de dez/2025 traz até 2024 (~1 ano); o ano mais recente chega incompleto | D3 + `02_por_ano.csv` |
| Carga de 2024 em B2 (por ano de referência) | altera 941.016 documentos (94,5%), cria 55.294; 2.323.363 não tocados | `15_ingestao_incremental.txt` |
| Entradas de ano em B2 | 26.313.458 (7,93 por documento) — custo de campos por ano (`release`, data de carga) | `15_…` |
| Coleção C por ano | 2024: 718.345 de 18.740.781 documentos (3,8%) — o que um ano novo regenera | `15_…` |
| Medidas em cada ano do B2 | valor + t 97,6%; só valor 318.128 (1,2%); **nenhum ano sem valor**; `An` e `1000 An` nunca no mesmo ano | `16_esquema_campos.txt` |
| Tipos dos valores | valor: todos inteiros (máx. 40.954.090); t: 39,6% não inteiros, ≤ 2 casas, máx. 2.579.549.000 (> int32); cabeças e `No` inteiros; o double do Parquet reproduz o texto nas 52,4 M linhas | `16_…` |
| Flags dentro do mesmo ano / documento | 309.328 anos (1,18%) com flags diferentes entre medidas (valor A + t I: 182.750); 169.403 documentos (5,1%) com mais de uma flag; flag I: 0,001% no valor vs 0,709% nas toneladas | `16_…` |
| Tabelas de códigos | 221 países nas listas = 221 nos dados (34 agregados, sem dados); M49 com 3 dígitos (25 com zero inicial); 572 produtos na lista, 558 com dados; CPC: 246 com zero inicial, 23 `F…`, 332 com ponto, 1 com `f` final; nomes da lista ≠ dados só na pontuação | `16_…`, `17_…` |
| Tamanho BSON do B2 (esquema D11) | 2.249,8 MiB sem compressão nem índices; 711 bytes/doc; maior 4.344 bytes | `16_…` (VF) |
| Comportamento do MongoDB (medido) | `_id` composto: a ordem dos campos conta (*upsert* noutra ordem duplica); um NaN faz o `$sum` dar NaN; `bsonType: "int"` rejeita `85.0` | `16_…` (parte H) |
| Validadores da D11 (revistos) | 0 documentos reais rejeitados; 27/27 testes com o resultado esperado (21 recusados e 6 aceites); inserção da amostra (34.870 docs) 0,30 s sem validador, 0,78 s com (2,6×; com o validador anterior: 2,1× aqui, 1,3× na máquina de mppc-dev — reportado por ele) | `17_validacao_jsonschema.txt` |
| B2 inteiro num MongoDB local | 3.319.673 docs, **0 rejeitados** pelo validador e pelo índice único; carga ~2 min (indicativo); 2.249,8 MiB de dados, **488 MiB no disco** (snappy); índices `_id` 34,9 + chave única 45,0 + `{reporter_code, flow}` 15,3 MiB | `18_revisao_indices_tipos.txt` |
| Consultas por país (B2 inteiro) | Portugal (174) sem índice próprio: `COLLSCAN`, 3,3 M docs, 961 ms; com `{reporter_code, flow}`: 33.860 docs, 23 ms; P3: `IXSCAN`, 15.628 docs, 12 ms; todos os Export: `COLLSCAN`, ~1 s | `18_…` |
| Custo do 3.º índice nas escritas | inserir 300.000 docs +9,2% (6,5 → 7,1 s); `$push` de um ano novo não ficou mais lento (−9,8%, causa não investigada) | `18_…` |
| Tipos numéricos gravados | pymongo: `100` → int, `100.0` → double, `2579549000` → long; **mongosh: `100` e `100.0` → int**, `2579549000` → double, `Double(100)` → double | `18_…` (parte E) |
| Ano máximo no validador | `$expr` com `{$year: "$$NOW"}` junto ao `$jsonSchema` funciona no 8.0.38 (aceita o ano atual, rejeita o seguinte e 20250) | `18_…` (parte D) |
| Margem até ao int32 (2.147.483.647) | 0 valores acima; `head` máx. 871.686.800 (40,6%; México ← Países Baixos, *Other live animals*, 2011); `value_1000usd` 1,9%; `number` 9,1%; `$sum` de int32 acima do limite → long | `19_margem_inteiros.txt` |
| Limpeza do Parquet | M49 (declarante e parceiro) e CPC com apóstrofo em **todas** as 52.410.630 linhas; 0 valores ou flags nulos; 0 falhas de conversão; `1000 An` × 1000 sempre inteiro (97.634 linhas) | `20_factos_preparacao.txt` |
| Tempos da preparação (B2 inteiro, sem MongoDB) | DuckDB → 26,3 M linhas "documento + ano" 2,4 s; Python agrupa 52,3 s; alternativa DuckDB agrupa 9,2 s + Python 28,1 s; intermédio em Parquet 261,7 MiB (linhas) / 202,6 MiB (documentos) | `20_…` |
| Chegada de 2024 corrida duas vezes (amostra ~1%) | `$push` + upsert: 9.973 anos repetidos; pipeline `$filter` + `$concatArrays` + upsert: igual ao esperado, 0 modificados na 2.ª; `$pull` + `$push`: 535 `$pull` recusados (`years: []` viola `minItems`) e 535 repetidos. `insert_many` 2.ª vez: tudo recusado (11000); carga inicial numa coleção vazia: `insert_many` 1,76 s vs *upsert* com pipeline 5,05 s (2,9×) | `20_…` |
| Campo a `null` / tipos no intermédio | o validador da D11 rejeita `quantity.t`, `quantity.head` e `flag_value` a null; um Parquet guarda os tipos se forem convertidos no DuckDB antes de escrever (valor `int`, `t` `float`) | `20_…` |
| Preparação com o DuckDB a 4 GB | agrupar em listas com `ORDER BY y` dentro da lista **falha por falta de memória** (máquina de mppc-dev e aqui, mesmo com `preserve_insertion_order=false` e `threads=4`); sem esse `ORDER BY` passa (12,8 s, 209 MiB); linhas ordenadas 4,8 s / 158 MiB; Python agrupa 49,9 s, pico 5.333 MiB (= 5,2 GiB; antes "5,3 GiB", corrigido na secção 1) | `21_preparacao_memoria.txt`, `20_…_mppc-dev.txt` |
| Script de preparação (22, V3) | B2 inteiro 21,3 s com 4 GB (pico 4,3 GiB); passa com 3 GB, falha com 2 GB; 1986–2023: 3.264.379 docs / 25.317.148 anos; 2024: 996.310; Portugal: 32.971; todas as conferências contra o Parquet batem | `22_preparar_b2_*.txt`, `22_margem_memoria.txt` |
| Preparações de Portugal (script 22) | 2024: 14.415 docs (889 novos, 13.526 já existentes — dedução 33.860 − 32.971); 1986–2024: 33.860 docs / 302.816 anos; **o sha256 do `trade_flows.parquet` muda** entre duas preparações iguais (`countries`/`items`/`flags` não) | `22_preparar_b2_*_r174.txt` |
| Carregador no protótipo (script 23, Portugal) | falha simulada depois de 15.000 docs → retoma com F1: 17.971 criados, 0 modificados; 2024: 889 criados, 13.526 alterados; todas as verificações e o estado inteiro (= `1986-2024_r174`) batem; documento apagado à mão → "já carregado" com 5 FALHAs; pico 269 MiB; ~1–4 s por carga (indicativo) | `23_carregar_faostat_trade_proto.txt` |
| Variantes da carga (script 24, Portugal, mediana de 3) | validador antes 1,69 s vs depois 1,77 s (1,17 + 0,60 de `collMod` + `$nor`); índices (A) 1,72 / (B) 1,63 / (C) 1,75 s — ruído; **sem índice único, retomar com `insert_many` → 15.000 duplicados e o índice único falha (11000)**; `{campo: null}` apanha também os ausentes, `$type: "null"` só os null; sha256 de 200,6 MiB: 0,13 s | `24_variantes_carga_1986-2023_r174.txt` |
| Script 22 na máquina de 8 GB (mppc-dev, 4 GB de limite — reportado por ele) | B2 inteiro **passa**, 18/18 conferências ok, **317,8 s** (aqui 21,3 s; `trade_flows` 218,1 vs 13,2 s); Portugal 11–14 s; pico não medido (a medição apanhou o *launcher* da `.venv`) | `22_preparar_b2_todos_mppc-dev.txt`, `22_preparar_b2_*_r174_mppc-dev.txt` |
| Linhas do Parquet = medidas do B2 | a soma de `value_1000usd` + `t` + `head` + `number` nos manifestos = linhas do Parquet por período: 1986–2023 50.429.674; 2024 1.980.956; tudo 52.410.630 (aritmética de números medidos) | manifestos do 22, `02_por_ano.csv` |
| Cache do WiredTiger (esta máquina) | 15.380 MiB (31.784 MB de RAM, 20 CPUs; `mongod` só com `--bind_ip_all`) — medido 2026-12-06 (`serverStatus`/`hostInfo`) | T3.9, ficha |
| Script 24 com o B2 inteiro (mediana de 3) | validador antes 161,1 s vs depois 168,1 s (`$nor` 54,1 s); índices (A) 172,6 vs (C) 169,0 s → o carregador não muda | `24_variantes_carga_1986-2023.txt` |
| Carga completa (`faostat_trade`, mediana de 3) | 1986–2023 `insert_many` **341,3 s** (escrita 108,8, verificações 129,5, ler 60,7; 30.002 docs/s; pico 772 MiB); 2024 F1 **283,7 s** (escrita 140,6; 7.086 docs/s; 55.294 criados, 941.016 alterados); base = manifesto `todos`; medidas = linhas do Parquet; "já carregado" 67 s | `23_carregar_faostat_trade_snappy.txt`, `…_t39_medicao_{2,3}.txt` |
| Tamanhos da `faostat_trade` (depois de `fsync`) | `trade_flows` 2.249,8 MiB de dados, **802,4 MiB no disco** (769,8–804,1), 139,9 MiB de índices; base 943,0 MiB disco + índices; carga direta de 1986–2024: disco **554,8 MiB** (dois tempos ≈ +45%) | idem, `…_t39_todos.txt` |
| Retomas com o B2 inteiro | falha do cliente (bloco 326): F1 cria 1.634.379, 574,8 s; SIGKILL ao servidor (bloco 142): MongoDB de volta em 4 s, F1 cria 2.557.879 (ficaram 706.500 ≥ 705.000 confirmados), 604,7 s; tudo confere | `…_t39_teste_retoma.txt`, `…_t39_teste_servidor.txt` |
| `--lote 1000` vs 5000 (carga 1) | 336,1 vs 341,3 s; pico 663 vs 772 MiB | `…_t39_lote1000.txt` |
| Nomes e compressor no disco (B2 1986–2024) | VF snappy 554,9 MiB; VF zstd 308,2 (−44,5%); 1 letra snappy 516,0 (−7,0%; BSON −36,8%); 1 letra zstd 286,1 | `25_nomes_disco_todos.txt` |
| `faostat_trade` final (zstd, T3.9) | carga 1 336,5 s, carga 2 277,0 s; `trade_flows` 2.249,8 MiB de dados, **465,1 MiB no disco**, 139,4 MiB de índices; base **604,7 MiB** disco + índices (snappy era 943,0) | `23_carregar_faostat_trade.txt` |
| Carga completa na máquina de 8 GB (mppc-dev, Windows, MongoDB 8.0.23, zstd) | prep. 4 GB: 1986–2023 255,8 s, 2024 13,5 s; `faostat_trade` (`--lote 5000`): carga 1 **627,4 s** (escrita 199,6 s, 16.354 docs/s; verif. 233,2 s; pico Python 347 MiB; cache 2.638/3.543 MiB), carga 2 **539,0 s** (escrita 296,7 s, 3.358 docs/s; verif. 195,6 s; pico 161 MiB; cache 2.734/3.543 MiB), "já carregado" 113,7 s; contagens 100% iguais (`52.410.630` medidas = Parquet); disco **366,2 MiB** + índices 139,5 MiB = **505,9 MiB**; `--lote 1000` (carga 1, `t39_lote1000`): 654,1 s, escrita 198,5 s (16.442 docs/s), pico 339 MiB | `22_preparar_b2_{1986-2023,2024}_mppc-dev.txt`, `23_carregar_{faostat_trade,t39_lote1000}_mppc-dev.txt` |
| Consultas com os filtros da T3.1 (`faostat_trade`, 3 índices, cache quente) | P1 cereais (CPC `011`, Import, 2016–2023) `COLLSCAN` 3.319.673 examinados → 27.484 (0,83%), 2.500 ms; P1 só no painel de 130: o planeador escolhe `declarante_flow` (1,44 M examinados) e fica 10% mais lenta do que o `COLLSCAN` (2.755 vs 2.499 ms); P2 `COLLSCAN` ~23 s (agregação inteira); P3 `IXSCAN` 15.628, 151 ms; sem `$elemMatch` na janela de anos a P1 apanha +354 documentos | `26_indices_faostat_trade.txt` |
| Índices candidatos (T3.11, cópia da `trade_flows`) | `{flow, item_code}`: 21,2 MiB, P1 2.460 → 362 ms (42.587 examinados), P2 +1,3%, inserir +7,5%, F1 −0,9%; `{years.year}` (multikey): 127,4 MiB, P1 3,3× e P2 +45% mais lentas; `{years.load_id}`: 19,2 MiB, verificações carga 1 +12,3% / carga 2 −25,2%, inserir +13,7%, F1 +15,2% | `26_indices_faostat_trade.txt` |
| Índices criados antes vs depois dos dados | antes da carga (como o 23 faz) 139,3 MiB vs depois 91,9 MiB (+51,7%; `chave_unica` 80,2 vs 38,3); os índices não usam o zstd (só *prefix compression*) | idem |
| `faostat_trade` com 4 índices (T3.11) | `flow_item` criado sem recarregar ("já carregado", 0 falhas): índices **160,6 MiB** (35,9% do disco dos dados, 446,8 MiB), disco + índices **607,3 MiB** | `26_indices_faostat_trade_inventario.txt` |
| *Soft delete* nas cargas reais (T3.12) | a regra da D12 marca **0** entradas nas 4 cargas (protótipo e `faostat_trade`: um só release); procurar na `faostat_trade` 2–4 s (`COLLSCAN`) | `27_crud_factos.txt` (A2) |
| Entradas marcadas e filtros (T3.12) | validador aceita `removed_in_load_id` int, recusa double/string (121); filtro **no documento** `{"years.removed_in_load_id": {$exists: false}}` perde o fluxo inteiro (0 em vez de 1; protótipo 33.858 em vez de 33.859); a F1 apaga a marca quando o ano volta | `27_crud_factos.txt` (A5), `27_crud_faostat_trade_proto.txt` |
| CRUD no protótipo (T3.12) | R1 pela chave: 1 documento examinado (`chave_unica`, protótipo e `faostat_trade`); R2 Portugal Export com 2024 em vigor: 8.783 (20.086 examinados); D1/C1/U1 com X (PT→Dinamarca, açúcar, só 2024) e Y (PT→Espanha, azeite, 39 anos); carga 3 **simulada** (2024 real sem X e Y): 14.413 modificados, 2 marcadas; base reposta (impressão digital igual), também com falhas simuladas; R3 (P1, cereais, PT) 267 fluxos / `faostat_trade` 27.484 (`flow_item`); R4 (P3, PT ← Rússia) 60 / `faostat_trade` 10.792 (`chave_unica`); fluxos P3 com flag não A em 2017–2023: PT 0; `faostat_trade` 78 no valor, 580 nas toneladas | `27_crud_faostat_trade_proto.txt` (+ `_falha_D1/D2`) |
| 23 com *soft delete* (T3.12) | Portugal 1986–2023 + 2024: 0 marcas, `entries_removed` 0, estado = manifesto; teste negativo → FALHA nas 2 verificações novas; "já carregado" na `faostat_trade`: verificação (c) 18,7 → 26,6 s (total 73,1 s); depois da revisão do PR #52 (sem marcas, o 2.º teste não corre) 21,3 s (total 68,1 s) | `23_carregar_t312_teste_carga.txt`, `23_carregar_faostat_trade.txt` |
| Consultas de demonstração (T3.13, `faostat_trade`, só lida) | painel constante de Import 2016–2023 calculado na base = **130** (152–162 declarantes por ano); P1 cereais do painel 23.948 fluxos (`flow_item`, 42.587 examinados); azeite exportado por 112/122/137/147 declarantes nos 4 blocos (`flow_item`, 6.074 examinados, 18 ms); ovinos 2000–2023: 137 em cabeças, 115 em t, 968 fluxos com as duas no mesmo ano; Rússia: 0 fluxos de Export em 2022–2024, 149/141 parceiros declaram com ela (Import: 145/138); flags P3 2022: toneladas 97,6% A, valor 99,3% A; `distinct` de Import por ano usa o `flow_item` e examina 52,5%; declarantes 2023 vs 2024 = 152 vs 117 (37 sem 2024; Chile e Maurícia só em 2024; `COLLSCAN`, 2,4 s); `countDocuments` = `GROUP <- FETCH <- IXSCAN` no `explain`; 71 conferências iguais (Parquet + scripts) | `28_consultas_faostat_trade.txt` |
| A mesma consulta com e sem índice (T5.3, `faostat_trade`, só lida; `hint: {$natural: 1}`; mediana de 5, cache quente) | C4 azeite Export 2018–2023 (`distinct`): `flow_item` 6.074 examinados, **16 ms** vs `COLLSCAN` 3.319.673, 2.280 ms (**147×**); C1 Import 2019 (`distinct`): `flow_item` (só o prefixo `flow`) 1.742.699 examinados, **4.055 ms** vs `COLLSCAN` **2.312 ms** (o índice é 1,75× mais lento); C9 2024: só `COLLSCAN`, 2.625 ms; **0 planos rejeitados** na C1 e na C4 (o `COLLSCAN` não foi candidato); 7 conferências iguais | `29_desempenho_faostat_trade.txt` |
| A mesma consulta com e sem índice na máquina de 8 GB (T5.3, `mppc-dev`, Windows 11, MongoDB 8.0.23, cache 3.543 MiB, só lida, mediana de 5) | C4 azeite: `flow_item` **23 ms** `[21–44]` vs `COLLSCAN` **3.891 ms** `[3.795–3.970]` (**168,8×**); C1 Import 2019: `flow_item` **6.913 ms** vs `COLLSCAN` **4.313 ms** (índice 1,60× mais lento; 0 planos rejeitados); C9 2024: `COLLSCAN` **4.732 ms**; 7/7 conferências iguais (`156 s`) | `29_desempenho_faostat_trade_mppc-dev.txt` |
| Administração (T5.2, `faostat_trade` só lida, `dbHash` igual no início e no fim) | `mongodump` 8,9 s / 2.249,9 MiB (= BSON); `--gzip` 17,7 s / **287,7 MiB** (12,8%); `mongorestore` ~95 s (contagens, índices, validador, zstd e `dbHash` iguais; recarregar do Parquet: 613,4 s); `trade_flows` **446,8 MiB no disco = 300,9 em uso + 145,9 livres para reuso** vs cópia restaurada 308,0 (1,451× = os +45% da D12, também com zstd); índices 160,6 vs 113,7 MiB; `compact` `dryRun` 132,0 MiB; durante o dump +0,0 MiB lidos do disco para a cache; compose testado (mesma imagem, mesmo `dbHash`) | `30_administracao_faostat_trade.txt` |
| Perfil de candidatas a *shard key* (T4.3, DuckDB `4GB`, `tm_long.parquet`) | `trade_flows` (`3.319.673` docs): `{flow}` card. 2 (máx. 52,50%); `{reporter_code}` card. 195 (máx. Países Baixos 80.024 = 2,41%, rácio 181× em docs B2); `{partner_code}` card. 220 (máx. EUA 79.078 = 2,38%); `{partner_code, flow}` card. 439 (máx. 49.244 = 1,48%); `{flow, item_code}` card. 1.107 (máx. 19.899 = 0,60%); **`{partner_code, flow, reporter_code}`** card. **58.215**, máx. **458 docs (0,0138%)**, 2024 espalha por **27.956** chaves; `mirror_flows` (`18.740.781` docs): `{year}` card. 39 e **card. 2024 = 1** (718.345 docs num só valor); `{exporter_code, importer_code}` card. 34.495, máx. 15.490 (0,08%), 19.295 chaves em 2024; todas as conferências ok | `31_perfil_sharding.txt` |
| Volume relativo à máquina de 8 GB (secção 1, script 32: contas sobre saídas gravadas) | CSV 7,91 GiB = 99,8% da RAM (7,92 GiB); dados (BSON) + índices da `trade_flows` 2.410,4 MiB = **68,0%** da cache (3.543 MiB; 15,7% da daqui); 2024 (incompleto) acrescentou **78,5 MiB** de BSON (+3,6%); linhas 1986 → 2023 ×5,19 (declarantes ×1,75, linhas por declarante ×2,97) | `32_factos_5vs.txt` |
| Carga incremental vs recarga de tudo (secção 1, script 32; mesma máquina, snappy) | escrita F1 de 2024 **140,6 s** (mediana de 3; 996.310 docs, 141 µs/doc) vs `insert_many` de 1986–2024 numa base vazia **116,7 s** (3.319.673 docs, 35 µs/doc, ×4,0 por documento); total 283,7 vs 358,6 s (−20,9%; as 3 cargas de 2024 incluíram `--conferir-estado`; a recarga é uma corrida) → a medida da Velocidade **não é mais rápida**: o ganho é não duplicar, rastrear e não apagar a base | `32_factos_5vs.txt` (de `23_carregar_t39_*`, `…_snappy`) |
| Nomes em `trade_flows`, coleções de referência e auto-comércio (FB2) | nomes repetidos nos `3.319.673` docs de `trade_flows`: **151,4 MiB** só texto UTF-8 (`6,7%` dos `2.249,8 MiB` de BSON; vs `2.467 MiB` nas 52,4 M linhas do CSV); 4 coleções de referência: **0,21 MiB** (`0,11` dados + `0,10` índices); validadores da base iguais ao JSON nas 5 coleções; `0` órfãos em toda a `trade_flows`; `mirror_flows`: `18.740.781` sem auto-comércio + **30.365** auto-comércio (`exporter=importer`) = `18.771.146` | `36_exemplos_esquema.txt` |

## Decisões

Estão **só** no `DECISOES.md` (D0–D12: o que se decidiu, alternativas, porquê e estado). Não se copiam para aqui,
para não haver duas versões. Termos usados lá: P1/P2/P3 (perguntas), modelos A/B1/B2/C (ver
`modelacao/padroes_de_acesso.md`).

## O que foi posto de parte (e porquê)

- Casos de estudo colados de outra IA (soja, embargo russo, vinho/cevada da Austrália, arroz da Índia, peste suína):
  afirmações externas não verificadas; ver `REFERENCIAS.md`, "Afirmações consultadas e não usadas".
- Pergunta intra-BRICS (opção A) e EUA→China (opção C): preterida pela P3 (opção B).
- Dependência de trigo da Rússia/Ucrânia: substituída pela P2 de Portugal.
- Cortiça (não existe nos dados); produção de azeitona (o dataset é de comércio, não de produção);
  "correlação" produção/preço (choca com D6 e seria espúria).

## Armadilhas dos dados (não esquecer)

- Unidades de tamanho: MiB/GiB (2^20/2^30) ≠ MB/GB (10^6/10^9). O 01 grava bytes: o CSV tem 8,49 GB = 7,91 GiB e o Parquet
  404,0 MiB = 423,6 MB (dizia-se "8,5 GB / 404 MB", misturando as duas). No relatório só MiB/GiB, como nas medições do MongoDB.
- Percentagens arredondadas não se dividem: a flag I no valor é 0,001% no 16 (3 casas) e o rácio t/valor dava ×709;
  com as contagens é ×491 (script 32, secção 1).

- Somar Import + Export conta o mesmo fluxo a dobrar; Import = CIF (importador), Export = FOB (exportador).
- Ausência de linha ≠ zero. 2024 incompleto. Valores em milhares de USD nominais.
- Nunca somar unidades diferentes. Nomes diferem da tabela de códigos só em pontuação → usar códigos.
- O Parquet dá todos os valores como double: converter para inteiro antes de gravar (o validador `int` rejeita
  `85.0`). Valores em falta do pandas são NaN: nunca os gravar (um NaN estraga o `$sum`; o validador rejeita-o).
- Nem o validador nem o índice único impedem um **ano repetido** dentro de `years` (script 20): conferir na carga.
- Entradas marcadas (*soft delete*): filtrar **por entrada** (`$elemMatch` ou depois de `$unwind`), nunca
  `{"years.removed_in_load_id": {$exists: false}}` no documento — exclui o fluxo inteiro (script 27; D11 revista na T3.12).
- Num `$expr`, um campo **ausente** compara como menor do que qualquer número (`$lte: ["$campo", 5]` dá verdadeiro):
  juntar `{campo: {$exists: true}}` (erro apanhado pelo teste negativo do 23 na T3.12).
- Conferir contra um resultado antigo só com o **mesmo recorte** (anos, sentido, unidade, auto-comércio): o 09 conta
  2000–2023 e exclui `reporter = partner`; a 1.ª versão da C5 contou 1986–2024 e "falhou" (147 vs 137) com os dados certos.
  A C5 não exclui o auto-comércio (decisão da F2) e dá o mesmo 137/115 nos dois recortes (script 28, T3.13).
- Auto-comércio (`reporter_code = partner_code`): 63.949 linhas no dataset (`02_perfil.txt`); nenhuma consulta o exclui —
  decidir na F2 (#38).
- Fronteira com a Fase 2 (D12, revisão T3.13): o `countDocuments` embrulha `$match` + `$group` (G51), o `distinct` é um
  método de agregação de uso único (G50), as projeções aceitam expressões de agregação (G52) e o 27 já usa `aggregate()`;
  o que fica para a Fase 2 são as *pipelines* analíticas (`$group`/`$sum`) que respondem a P1–P3.
- Janela de anos: `years.year: {$gte: a, $lte: b}` deixa cada limite ser cumprido por um ano diferente (P1: +354 documentos errados); usar `years: {$elemMatch: {year: {…}}}` (G44, script 26).
- Um índice que serve um filtro pouco seletivo pode deixar a consulta mais lenta do que ler a coleção (o planeador da 8.0 escolhe-o na mesma): P1 no painel com `declarante_flow`, `{years.year}`, `{years.load_id}` na carga 1 (script 26; G41, G42); C1 do 28 com o `flow_item` só pelo prefixo `flow` (1,75×; script 29). Quando só há um índice aplicável, o `explain` mostra 0 planos rejeitados: o planeador nem compara com o `COLLSCAN` — só o `hint: {$natural: 1}` o mostra.
- O tamanho no disco (`storageSize`) lido logo a seguir a uma carga sai baixo: o WiredTiger escreve por *checkpoints* (G36); no protótipo, "disco 0,0 MiB" com 24,3 MiB de dados. O script 18 fazia `fsync` antes (G37); o 23 passou a fazer `fsync` na T3.9.
- Depois de uma paragem brusca do servidor, a contagem e os tamanhos do `$collStats`/`estimated_document_count` ficam errados até um `validate` (medido: 3.125.627 em vez de 3.264.379; G39, G40): contar com `count_documents`/`find_one`.
- O disco (`storageSize`) de uma coleção que foi **atualizada** inclui espaço livre para reuso (`freeStorageSize`; o `dbStats` só o
  mostra com `freeStorage: 1`): a `trade_flows` tem 145,9 de 446,8 MiB livres. Comparar disco entre bases com cargas diferentes só
  descontando-o, ou numa cópia restaurada (script 30; G58).
- No mongosh, `100.0` fica **int** (o JavaScript não distingue): toneladas sem casas decimais escrevem-se `Double(100)`;
  inteiros acima de 2.147.483.647 escrevem-se `Long("…")` (senão ficam double e o validador recusa-os).

## Ambiente

- Python: `.venv/bin/python` (duckdb, pandas, pyarrow, pymongo; ver `requirements.txt`).
- Relatório: `cd relatorio/latex && latexmk 01-main-document.tex` (o `latexmkrc` da pasta escolhe o LuaLaTeX e põe os
  auxiliares em `build/`, ignorada pelo Git; o PDF fica em `relatorio/latex/`; `latexmk -c` limpa) compila aqui (TeX Live 2026, 2026-12-07)
  depois de uma linha da classe alterada: `\DeclareRobustCommand{\pt-en}` → `\protected\def\pt-en#1#2` (comentada em
  `ipbeja-format.cls`). TikZ e `array` acrescentados em `01-main-document.tex`. Scripts: 30 e 31 são dos PRs #56/#58; o
  da secção 1 é o 32.
- MongoDB **8.0.38** (medido 2026-12-05, máquina do AlexandreAlface): contentor Podman `mongodb` (imagem `mongo:8.0`,
  volume `mongodb-data`), em `127.0.0.1:27017`, **sem autenticação**; `pymongo` 4.20.2 liga-se. Já existe uma base
  `mestrado` que não é deste projeto — o projeto usa **`faostat_trade`** (coleção B2 `trade_flows`; D12), com
  `MONGO_URI`/`MONGO_DB`. Os scripts 16 (parte H), 17, 18 e 19 criam e apagam bases temporárias `t35_teste_*` e o 20
  `t37_teste_preparacao`; o 18 carrega o B2 inteiro (~6 min, ~10 GB livres). O script 22 (preparação) escreve em
  `dados/processados/preparado/<anos>/` (fora do Git).
  Base **`faostat_trade`** carregada na T3.9 (1986–2023 + 2024, cargas 1 e 2; fica para a T3.11–T3.13). Os testes da T3.9 usam
  bases `t39_*` (apagadas no fim); o script 25 cria e apaga `t39_teste_nomes`. Desde a T3.11 a `trade_flows` tem **4 índices** (+ `flow_item`;
  também na `faostat_trade_proto`); o script 26 só lê a `faostat_trade` e cria/apaga `t311_teste_indices` e `t311_teste_escritas` (~45 min).
  Base **`faostat_trade_proto`** (protótipo da T3.8, Portugal, cargas 1 e 2) **fica** para a T3.12/T3.13; recria-se com
  o script 23 e `--recomecar`. O script 27 (T3.12) escreve **só** no protótipo e repõe-no (impressão digital igual); cria e
  apaga `t312_teste`; os testes do 23 da T3.12 usaram `t312_teste_carga` (apagada). `analises/b2_operacoes.py` (F1 e
  *soft delete*) é importado pelo 23, pelo 27 e pelo 28. O 28 (T3.13) só lê a `faostat_trade` (não cria bases; recusa o protótipo). O 24 cria e apaga `t38_teste_variantes`. Releases conhecidos pelo carregador:
  `docs/fontes/releases.json` (um release novo regista-se lá antes de carregar). `psutil` no `requirements.txt`
  (pico de memória no Windows).
  Máquina de mppc-dev (reportado por ele): Windows, 8 GB de RAM, MongoDB 8.0.23 — usar `DUCKDB_MEMORY_LIMIT=4GB`
  (scripts 17–22; nos outros, PR dele; o 21 e o 22 já usam 4GB por omissão). Regra da D12: testar na máquina mais fraca. Na T3.9, mppc-dev reportou
  (ficha `t3.9-carga-mppc-dev`): MongoDB como **serviço nativo do Windows**, 7,92 GiB de RAM, 12 CPUs, cache do WiredTiger
  3.543 MiB. O contentor daqui foi criado à mão (rede `mongo-net`, sem *healthcheck*, reinício `no`); o mesmo descrito em
  `mongodb/docker-compose.yml` (T5.2; usa a rede do compose). O script 30 (T5.2) só lê a `faostat_trade`; cria e apaga a base `t52_restauro`,
  o contentor `t52_mongodb` (porta 27018, volume `t52_mongodb_data`) e os dumps em `dados/backups/t52/` (fora do Git); corre o
  `mongodump`/`mongorestore` num contentor descartável da imagem (`--entrypoint`: o da imagem passa para o uid 999, que não escreve na
  pasta montada); o compose com Podman precisa do serviço (`podman system service` + `DOCKER_HOST`, ou `podman.socket`). Docker e Podman disponíveis. Máquina: 31 GiB RAM, 20 CPUs, ~880 GB livres; portátil com i7-13650HX (14 núcleos, 20 threads; `resultados/34_maquinas.txt`, 2026-12-08). O portátil do mppc-dev tem um i7-9750H (indicado pelo grupo, não medido; 12 CPUs medidos).
- Fase 2 (D20, 2026-12-30, proposta para revisão de `AlexandreAlface`; revê a intenção preliminar de 2026-12-06 de usar MongoDB Atlas): clusters (*replica set* e *sharded cluster*) em **Docker/Podman local** e visualizações em **Python**. Endereço e base continuam por `MONGO_URI`/`MONGO_DB` (D12).
- Repositório: GitHub público (desde 2026-12-10) `AlexandreAlface/bigdata-faostat-trade`, colaborador `mppc-dev`.
