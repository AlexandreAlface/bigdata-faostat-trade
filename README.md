# Comércio agrícola mundial — a FAOSTAT Detailed Trade Matrix em MongoDB

Fase 1 do projeto da unidade curricular de Big Data (Mestrado em Engenharia Informática e Internet das Coisas,
IPBeja, 2026). Guardamos numa base MongoDB o comércio de produtos agrícolas entre países da FAOSTAT, de 1986 a 2024
(52.410.630 linhas), com uma carga anual incremental para a Velocidade, e respondemos a três perguntas: o impacto da
pandemia (P1), os nichos de Portugal (P2) e as exportações da Rússia depois de 2022 (P3).

- **Relatório:** [`relatorio/latex/01-main-document.pdf`](relatorio/latex/01-main-document.pdf)
- **Apresentação:** [`relatorio/apresentacao/apresentacao_fase1.pptx`](relatorio/apresentacao/apresentacao_fase1.pptx)
- **Decisões do grupo** (alternativas e porquê): [`DECISOES.md`](DECISOES.md)
- **Uso de IA:** [`ia/REGISTO_USO_IA.md`](ia/REGISTO_USO_IA.md)
- **Resultados de cada script**, tal como os corremos: [`resultados/`](resultados/)

## Como reproduzir

Todos os comandos correm na pasta raiz do repositório. Os dados da FAO não estão no Git (são grandes demais): o
passo 1 descarrega-os. Cada script grava o que mediu em `resultados/`; depois de o correr, `git diff resultados/`
mostra o que mudou em relação ao nosso resultado (os tempos variam de máquina para máquina; as contagens não devem
variar).

### O que é preciso

| | |
|---|---|
| Sistema | Linux ou Windows: tudo correu num portátil Linux com 32 GB de RAM, e a preparação, as cargas, o CRUD, as consultas e o desempenho (scripts 22, 23, 27, 28 e 29) correram também num portátil Windows com 8 GB de RAM (Apêndice D do relatório) |
| Python | 3.15 (usámos o 3.15.2); as bibliotecas estão em `requirements.txt` |
| MongoDB | 8.0, sem autenticação, em `127.0.0.1:27017`; o mais simples é o contentor de `mongodb/docker-compose.yml` (Docker ou Podman) |
| Disco | cerca de 15 GB livres: 0,8 GB de zips, 11,6 GB de CSV extraídos, 0,8 GB de Parquet e ficheiros preparados, menos de 1 GB de base |
| Tempo | o passo mais demorado são as duas cargas do passo 5: cerca de 10 min no portátil de 32 GB e 20 min no de 8 GB; os outros passos levam segundos a poucos minutos (sem contar o download) |

No **Windows**, onde está `.venv/bin/python` escreve-se `.venv\Scripts\python`, e as variáveis de ambiente definem-se
antes do comando, em PowerShell: `$env:MONGO_DB="faostat_trade_proto"`.

### 1. Descarregar os dados da FAO

Na FAOSTAT, domínio **Detailed Trade Matrix** (<https://www.fao.org/faostat/en/#data/TM>, opção *Bulk Download*),
descarregar `Trade_DetailedTradeMatrix_E_All_Data_(Normalized).zip` e `Trade_DetailedTradeMatrix_E_All_Data.zip`
para `dados/brutos/zips-originais/`, e confirmar que são do release que usámos (23/12/2025):

```bash
mkdir -p dados/brutos/zips-originais        # pôr lá os dois zips
(cd dados/brutos/zips-originais && sha256sum -c ../../../docs/fontes/sha256_zips_faostat.txt)
```

Os dois têm de dar `OK` (no Windows, comparar com `Get-FileHash <zip> -Algorithm SHA256` no PowerShell). Se a FAO já tiver publicado um release mais recente, os sha256 não batem e o carregador
(script 23) recusa os ficheiros de propósito: só carrega releases registados em `docs/fontes/releases.json`.

### 2. Extrair os zips

```bash
(cd dados/brutos &&
 unzip "zips-originais/Trade_DetailedTradeMatrix_E_All_Data_(Normalized).zip" -d "Trade_DetailedTradeMatrix_E_All_Data_(Normalized)" &&
 unzip "zips-originais/Trade_DetailedTradeMatrix_E_All_Data.zip" -d "Trade_DetailedTradeMatrix_E_All_Data")
```

No Windows, extrair cada zip para uma pasta com o mesmo nome do zip (sem `.zip`), dentro de `dados/brutos/`.

### 3. Ambiente Python e conversão para Parquet

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python analises/01_csv_para_parquet.py
```

O script converte o CSV de 7,91 GiB num Parquet de 404 MiB (`dados/processados/tm_long.parquet`).
`resultados/01_csv_para_parquet.txt` tem de indicar **52.410.630 linhas**.

### 4. Arrancar o MongoDB

```bash
docker compose -f mongodb/docker-compose.yml up -d      # ou: podman compose -f mongodb/docker-compose.yml up -d
```

Fica em `127.0.0.1:27017`, com os dados num volume. Para outro endereço ou outra base, os scripts leem as variáveis
`MONGO_URI` e `MONGO_DB`. Para parar: `docker compose -f mongodb/docker-compose.yml down` (com `down -v` apaga-se
também a base).

### 5. Preparar e carregar a base completa (`faostat_trade`)

```bash
.venv/bin/python analises/22_preparar_b2.py --anos 1986-2023
.venv/bin/python analises/22_preparar_b2.py --anos 2024
.venv/bin/python analises/22_preparar_b2.py              # todos os anos, só para conferir o estado final
.venv/bin/python analises/23_carregar.py dados/processados/preparado/1986-2023
.venv/bin/python analises/23_carregar.py dados/processados/preparado/2024 --conferir-estado dados/processados/preparado/todos
```

A preparação (script 22, DuckDB) agrupa as linhas da FAO num documento por fluxo e confere o resultado contra o
Parquet. A 1.ª carga escreve 1986–2023; a 2.ª acrescenta 2024 como chegaria um release novo, que é a medida
proposta para a Velocidade. Cada carga só termina com **OK** se todas as verificações baterem certo. Correr outra vez
a mesma carga não duplica nada: o script responde que ela já está carregada.

Tempos medidos (Tabela 3 do relatório): preparação 21 s no portátil de 32 GB e 5 min no de 8 GB; cargas
337 s + 277 s no de 32 GB e 627 s + 539 s no de 8 GB.

### 6. Criar o protótipo para o CRUD (só Portugal)

Os casos CRUD escrevem e apagam, por isso correm numa base à parte, `faostat_trade_proto`, só com as declarações de
Portugal (código FAO 174):

```bash
.venv/bin/python analises/22_preparar_b2.py --anos 1986-2023 --declarante 174
.venv/bin/python analises/22_preparar_b2.py --anos 2024 --declarante 174
MONGO_DB=faostat_trade_proto .venv/bin/python analises/23_carregar.py dados/processados/preparado/1986-2023_r174
MONGO_DB=faostat_trade_proto .venv/bin/python analises/23_carregar.py dados/processados/preparado/2024_r174
```

### 7. CRUD, consultas e desempenho

```bash
.venv/bin/python analises/27_crud.py           # casos CRUD no protótipo (Tabela 4); repõe a base no fim
.venv/bin/python analises/28_consultas.py      # 9 consultas na base completa, conferidas contra o Parquet (~1 min)
.venv/bin/python analises/29_desempenho.py     # a mesma consulta com e sem índice (Tabela 7, ~1,5 min)
```

Saídas: `resultados/27_crud_faostat_trade_proto.txt`, `resultados/28_consultas_faostat_trade.txt` e
`resultados/29_desempenho_faostat_trade.txt`. Os scripts 28 e 29 só leem a base; terminam com erro se uma
conferência falhar.

Para ver o CRUD passo a passo (foi o que usámos na apresentação), há um menu com os casos da Tabela 4 já escritos:
cada opção explica o que faz, mostra o código e corre-o depois de um Enter. Só escreve no protótipo e repõe-o ao
sair (ou com a opção R):

```bash
.venv/bin/python analises/35_demo_crud.py            # menu: 1–11 um caso, T todos por ordem, E estado, R repor
.venv/bin/python analises/35_demo_crud.py --teste    # sem perguntas: corre tudo, repõe e confere (13 verificações)
```

### 8. Opcional: os outros números do relatório

| Script | O que mede | Tempo |
|---|---|---|
| `analises/26_indices.py` | Índices: tamanho, consultas com e sem cada índice, custo nas escritas (Tabela 2) | ~45 min |
| `analises/30_administracao.py` | Cópia de segurança e restauro (`mongodump`/`mongorestore`), espaço, compose testado à parte (Capítulo 6); precisa do Docker ou Podman, ver o ponto 31 da lista abaixo | ~5 min |
| `analises/31_perfil_sharding.py` | Candidatas a shard key (Tabela 5) | ~20 s |
| `analises/32_factos_5vs.py` | Junta e confere os números do Capítulo 2 a partir das saídas gravadas | < 1 s |

### Recompilar o relatório (opcional)

O PDF já está no repositório. Para o gerar de novo é preciso uma distribuição LaTeX com LuaLaTeX e biber (por
exemplo, TeX Live):

```bash
cd relatorio/latex && latexmk 01-main-document.tex
```

### Se alguma coisa falhar

- **Mensagens "RECUSADO: …"** são proteções de propósito: por exemplo, o script 27 recusa escrever na base completa,
  e o 23 recusa um release que não conhece ou uma pasta cujo sha256 não confere com o manifesto.
- **Pouca memória:** os scripts 22, 28 e 31 limitam o DuckDB a 4 GB (variável `DUCKDB_MEMORY_LIMIT`, por exemplo
  `DUCKDB_MEMORY_LIMIT=3GB`); o script 01 fixa o limite no próprio código (`SET memory_limit='12GB'`).
- **Uma carga interrompida** (falta de luz, Ctrl+C): correr o mesmo comando outra vez retoma-a sem duplicar.
- **O CRUD parou a meio sem repor o protótipo:** voltar a carregá-lo com
  `MONGO_DB=faostat_trade_proto .venv/bin/python analises/23_carregar.py dados/processados/preparado/1986-2023_r174 --recomecar`
  e depois a carga de `2024_r174`.

## Estrutura

| Pasta / ficheiro | Conteúdo |
|---|---|
| `DECISOES.md` | Registo de decisões, alternativas e porquê (exigido pelo enunciado) |
| `PLANO_FASE1.md` | Mapa das tarefas da Fase 1 por critério de avaliação (IDs T*.*, Issues #n) e ordem sugerida; o estado vive nas Issues |
| `PLANO_FASE2.md` | Mapa das tarefas da Fase 2 por critério de avaliação (IDs F2-*.*, Issues `#10`, `#14`, `#22`, `#38`, `#69–#71`, `#76–#94`) e ordem de trabalho na Issue `#95` |
| `FEEDBACK_FASE1_CHECKLIST.md` | Checklist partilhada dos 3 pontos a melhorar indicados pela docente na Fase 1 (`FB1–FB3`) |
| `CONTEXTO.md` | Para retomar numa sessão nova: factos medidos (com a fonte), o que foi posto de parte, armadilhas, ambiente |
| `CLAUDE.md` | Instruções lidas automaticamente pelo Claude Code em cada sessão (papel de tutor, regras, registo) |
| `COLABORACAO.md` | Como os dois membros trabalham: Issues, uma branch por tarefa, PRs revistos pelo outro, checklist |
| `docs/enunciado/` | Enunciado da UC |
| `docs/fontes/` | Documentação e fontes citáveis (FAO, MongoDB, artigos) |
| `ia/` | Prompt e registo do uso de IA (Declaração de Uso de IA, regras 1 e 6); as conversas exportadas ficam só no disco (`ia/conversas/` fora do Git desde 2026-12-08) |
| `dados/brutos/` | Ficheiros originais da FAO — **não alterar** |
| `dados/brutos/zips-originais/` | Zips descarregados da FAOSTAT (release de 23/12/2025; ficheiros com data de 18/12/2025) |
| `dados/processados/` | Dados derivados (ex.: `tm_long.parquet`), sempre regeneráveis por um script de `analises/` |
| `analises/` | Scripts de exploração, numerados pela ordem de execução |
| `resultados/` | Saídas dos scripts (texto/CSV), com o mesmo prefixo numérico do script |
| `modelacao/` | Fichas de trabalho da modelação (ex.: `padroes_de_acesso.md` — guia dos campos e padrões de acesso P1–P3) |
| `mongodb/` | Scripts de criação, carregamento, CRUD e consultas |
| `relatorio/` | Relatório e apresentação; o PDF final do relatório é `relatorio/latex/01-main-document.pdf` (compilado com `latexmk` nessa pasta) |
| `.venv/` | Ambiente Python (não mover) |

## Convenções

- Script `analises/NN_nome.*` → resultados `resultados/NN_*`.
- Só se reportam números que saíram de um script em `analises/`; deduções marcadas como "dedução:".
- Cada decisão (com alternativas e porquê) vai para `DECISOES.md`; nunca se apaga, acrescenta-se a revisão.
- Cada fonte consultada (incluindo web, com data de acesso) vai para `docs/fontes/REFERENCIAS.md`; só se cita no relatório com estado "verificada".
- Uso de IA: `ia/REGISTO_USO_IA.md`; no fim de cada sessão exportar a conversa (`/export`) para `ia/conversas/` (fica só no disco: `ia/conversas/` está fora do Git desde 2026-12-08).
- Correr os scripts com o Python da venv: `.venv/bin/python analises/NN_nome.py`

## Ordem de execução

1. `analises/00_inspecao_inicial.sh` — tabelas de códigos e amostra do CSV
2. `analises/01_csv_para_parquet.py` — converte o CSV longo (8 GB) em `dados/processados/tm_long.parquet`
3. `analises/02_perfil.py` — perfil dos dados (elementos, flags, anos, declarantes, só-parceiros)
4. `analises/03_validacao_01_02.py` — validação independente dos scripts 01 e 02
5. `analises/04_viabilidade_casos.py` — cobertura dos dados para os casos de estudo propostos
6. `analises/05_cobertura_brics.py` — anos em que BRICS e EUA declaram, e cobertura por dados espelhados
7. `analises/06_viabilidade_perguntas_v2.py` — produtos e cobertura para pandemia, cereais e guerra na Ucrânia
8. `analises/07_portugal_exportacoes.py` — principais exportações de Portugal e nichos (quota mundial)
9. `analises/08_viabilidade_azeite.py` — quantidade e valor de azeite/azeitona de Portugal (valor unitário)
10. `analises/09_unidades_animais.py` — unidades dos animais vivos e peso nas exportações de Portugal
11. `analises/10_dicionario_dados.py` — dicionário de dados → `resultados/10_dicionario_dados.md`
12. `analises/11_custo_nomes.py` — espaço ocupado pelos nomes repetidos (embeber vs referenciar)
13. `analises/12_tamanho_modelos.py` — nº de documentos dos modelos B2 e C; fluxos com um ou dois lados declarados
14. `analises/13_documentos_por_filtro.py` — nº de documentos B2 que os filtros de P1, P2 e P3 selecionam (T3.1)
15. `analises/14_tendencia_pre_pandemia.py` — painel constante por ano de início, tendência de Import/Export antes de 2020 e origem dos saltos em toneladas (base da P1)
16. `analises/15_ingestao_incremental.py` — carga incremental no B2 por ano de referência (documentos criados vs alterados por ano) e documentos da coleção C por ano (T3.3, D2)
17. `analises/16_esquema_campos.py` — factos para o esquema final (T3.5): medidas e flags em cada ano do B2, tipos e máximos, unidades por produto, tabelas de códigos (M49, CPC, nomes) e tamanho BSON do B2 em variantes (`_id`, nomes, tipos, flag, campos da D2)
18. `analises/17_validacao_jsonschema.py` — testa a proposta de validadores `$jsonSchema` da T3.5 (`modelacao/T3.5_propostas/AlexandreAlface_validadores.json`) com dados reais num MongoDB local (base temporária): documentos reais aceites, casos de erro rejeitados, tempo com e sem validador
19. `analises/18_revisao_indices_tipos.py` — revisão da T3.5 (pontos de mppc-dev): carrega o B2 inteiro num MongoDB local (base temporária, ~6 min, ~10 GB livres), compara as consultas por país com e sem o índice `{reporter_code, flow}` (tempo e custo nas escritas), testa o ano máximo estático vs dinâmico (`$$NOW`) e os tipos numéricos gravados pelo pymongo e pelo mongosh
20. `analises/19_margem_inteiros.py` — margem dos campos inteiros do B2 até ao limite do int32 (maior valor, fluxo, série) e tipo do `$sum` quando a soma passa o limite
21. `analises/20_factos_preparacao.py` — factos para a T3.7 (preparação): o que há para limpar no Parquet (apóstrofos, unidades, flags), tempo de cada passo da preparação do B2 inteiro (DuckDB vs Python, ficheiro intermédio) e, num MongoDB local (base temporária, amostra de ~1%), a carga inicial e a chegada de 2024 corridas duas vezes com três formas de atualização; carga inicial com `insert_many` vs *upsert*; tipos num ficheiro intermédio
22. `analises/21_preparacao_memoria.py` — preparação do B2 inteiro com o DuckDB limitado a 4 GB (a máquina de 8 GB de mppc-dev): 7 variantes de ficheiro intermédio, cada uma num processo à parte (terminou ou não, tempo, pico de memória, tamanho)
23. `analises/22_preparar_b2.py` — **script de preparação (T3.7, D12)**: verifica o Parquet (pára se houver unidade nova, nulos, `An` + `1000 An`…), transforma e agrupa no DuckDB e escreve os ficheiros intermédios (`trade_flows`, `countries`, `items`, `flags` em Parquet + `manifesto.json`) em `dados/processados/preparado/<anos>/`, conferidos contra o Parquet. Opções `--anos 1986-2023|2024` e `--declarante 174` (protótipo da T3.8); `DUCKDB_MEMORY_LIMIT` (omissão 4GB)
24. `analises/23_carregar.py` — **carregador (T3.8/T3.9, D12)**: lê uma pasta do script 22 (só com `manifesto.json` e sha256 iguais; release em `docs/fontes/releases.json`), cria as 5 coleções com os validadores da D11 e os índices, regista a carga na `loads` (já carregado / retoma / recusa), carrega o B2 em blocos (`insert_many` com a coleção vazia, F1 com documentos), verifica contra o manifesto e fecha a carga. `MONGO_URI`/`MONGO_DB`; opções `--recomecar`, `--falhar-depois-de N`, `--conferir-estado PASTA` (não na base `faostat_trade`). Saída `resultados/23_carregar_<MONGO_DB>.txt` (acrescenta). Demonstração da T3.8: `MONGO_DB=faostat_trade_proto` com `1986-2023_r174` (`--recomecar --falhar-depois-de 3`), `2024_r174` (recusada), `1986-2023_r174` duas vezes (retoma, já carregado), `2024_r174 --conferir-estado …/1986-2024_r174`, `2024_r174` (já carregado) **T3.9:** cabeçalho com a máquina (RAM, CPUs, cache do WiredTiger, `--lote`), tempo de cada verificação, verificação (e) medidas por ano = linhas por ano do `tm_long.parquet`, tamanhos depois de `fsync` (+ `dbStats` e memória do `mongod`), `trade_flows` com zstd (recusa outro compressor), ligação perdida → falha registada, forma escolhida com `find_one` (a contagem estimada falha depois de uma paragem brusca). Carga completa: `.venv/bin/python analises/23_carregar.py dados/processados/preparado/1986-2023` e depois `… preparado/2024 --conferir-estado dados/processados/preparado/todos` (base `faostat_trade`); repetições, `todos`, `--lote 1000` e retomas (cliente e servidor) em bases `t39_*`, apagadas no fim. **T3.11:** cria também o índice `flow_item` `{flow, item_code}` (P1) e confere-o na verificação (c); numa base já carregada, cria-o ao correr outra vez uma carga ("já carregado": não escreve dados). **T3.12:** num release `full`, depois de escrever e antes de verificar, faz o *soft delete* (`b2_operacoes.marcar_removidos`; `entries_removed` na `loads`) e a verificação (c) confere as marcas (`removed_in_load_id` desconhecido; marca que não é de uma carga posterior); teste em `t312_teste_carga` (apagada) → `resultados/23_carregar_t312_teste_carga.txt`, com um teste negativo
25. `analises/24_variantes_carga.py` — medições que não entram no carregador (T3.8): validador antes/depois, índices antes/depois (A/B/C), retoma sem índice único, `$type: "null"` vs `null`, custo do sha256; base temporária `t38_teste_variantes`. `--pasta` (omissão Portugal 1986–2023; na T3.9 o B2 inteiro). **T3.9:** lê o Parquet em blocos (não tudo para a memória); `--partes` e `--indices`; mediana [mín.–máx.] e veredicto com o critério fixado antes (≥ 20% e abaixo do mínimo). B2 inteiro: `--pasta dados/processados/preparado/1986-2023 --partes A,B --indices A,C`
26. `analises/25_nomes_disco.py` — **T3.9, D11 ponto 3**: o B2 (omissão `todos`) carregado 4 vezes numa base temporária `t39_teste_nomes` — nomes da D11 vs nomes de 1 letra, compressor snappy vs zstd — e, depois de `fsync`, dados, disco e índices de cada variante
27. `analises/26_indices.py` — **T3.11, D10/D11**: índices da `trade_flows` (lê a `faostat_trade` sem a alterar): inventário (tamanho e compressão de cada índice), consultas com os filtros de P1 (cereais, todos e painel), P2, P3 e por país (`explain` + tempo da agregação, com e sem `COLLSCAN` forçado), índices criados antes vs depois dos dados, candidatos `{flow, item_code}`, `{years.year}` e `{years.load_id}` (numa cópia `t311_teste_indices`) e o seu custo nas escritas (`insert` e F1, amostra de 300.000 em `t311_teste_escritas`); bases temporárias apagadas no fim. `MONGO_URI`/`MONGO_DB`, `DUCKDB_MEMORY_LIMIT` (painel da P1); ~45 min; `--so-inventario` (só a parte A → `…_inventario.txt`), `--sufixo` (ex.: `_mppc-dev`); recusa se as bases `t311_*` já existirem e apaga-as mesmo se falhar a meio
28. `analises/27_crud.py` — **T3.12, CRUD (D2, D11, D12)**: `--parte A` factos (lê o protótipo e a `faostat_trade`; base temporária `t312_teste`) → `resultados/27_crud_factos.txt`; parte B (omissão) as operações CRUD no protótipo `faostat_trade_proto` com dados reais de Portugal — R1/R2 leituras pela chave e pelo país, R3/R4 leituras com os filtros de P1 (cereais) e P3 (Rússia), D1 Delete físico, C1/U1 Create/Update pela F1 a partir de `preparado/2024_r174`, U2 repetida, C2/U3 recusadas, D2 *soft delete* com uma carga 3 **simulada** (o ficheiro real de 2024 sem 2 fluxos) — e repõe a base (impressão digital igual antes e depois) → `resultados/27_crud_faostat_trade_proto.txt`; recusa escrever na `faostat_trade`. `--falhar-em D1|C1|D2` testa a reposição; `--sufixo _<máquina>` muda o nome da saída; recusa sem os 4 índices da T3.11; uma recusa não apaga o resultado anterior. Usa `analises/b2_operacoes.py` (F1 e *soft delete*, o mesmo código do 23; não é um passo, é importado). Se parar sem repor: o 23 com `1986-2023_r174 --recomecar` e depois `2024_r174` (`MONGO_DB=faostat_trade_proto`).
29. `analises/28_consultas.py` — **T3.13, consultas de demonstração (D12, revisão T3.13)**: 9 consultas de leitura com os filtros de P1 (painel constante, cereais do painel, um fluxo só com a janela), P2 (exportadores de um produto por bloco, unidades, quem deixa de declarar) e P3 (quem declara com a Rússia, flags), mais 2024 incompleto — só `find`/`countDocuments`/`distinct` (sem `aggregate()`: agregações são da Fase 2), cada uma com objetivo, código, índice (`explain`), resultado, interpretação e conferência contra o Parquet e scripts anteriores → `resultados/28_consultas_faostat_trade.txt` (~1 min; código 1 se uma conferência falhar). Só lê a `MONGO_DB` (omissão `faostat_trade`); recusa sem os 4 índices da T3.11, com cargas por terminar ou de um subconjunto (protótipo) e sem o Parquet; `DUCKDB_MEMORY_LIMIT`, `--sufixo _<máquina>`.
30. `analises/29_desempenho.py` — **T5.3, a mesma consulta com e sem índice (D10)**: C1, C4 e C9 do 28 com `explain("executionStats")` (plano, planos rejeitados, chaves e documentos examinados, devolvidos) e tempo do comando real (mediana de `--rep`, omissão 5, depois de um aquecimento), uma vez com o plano escolhido e outra com o `COLLSCAN` forçado (`hint: {$natural: 1}`; a C9 só tem `COLLSCAN`) → `resultados/29_desempenho_faostat_trade.txt` (~1,5 min; código 1 se uma conferência falhar). Só lê a `MONGO_DB` (omissão `faostat_trade`); recusa sem os 4 índices da T3.11 ou com cargas por terminar/de um subconjunto; `--sufixo _<máquina>`. O exemplo P1a (índice criado vs não) e os contra-exemplos da T3.11 estão no 26.
31. `analises/30_administracao.py` — **T5.2, administração**: `mongodump` da `MONGO_DB` (sem e com `--gzip`: tempo e tamanho) com o `$currentOp` e o `serverStatus` durante o dump; `mongorestore` para a base temporária `t52_restauro` com conferência de contagens, índices, opções (validador, compressor) e `dbHash`; `validate`; tamanhos da original vs restaurada; `compact` com `dryRun` (estimativa, não compacta); profiler só na cópia; `serverStatus`/`dbStats`/`$collStats`; `mongodb/docker-compose.yml` testado num contentor, porta e volume temporários (`t52_mongodb`, 27018), com o dump restaurado lá e conferido → `resultados/30_administracao_faostat_trade.txt` (~5 min; código 1 se uma conferência falhar). A `MONGO_DB` só é lida (`dbHash` igual no início e no fim); o contentor `mongodb` não é tocado (as ferramentas correm num contentor descartável da mesma imagem, `--ferramentas local` usa as do PATH); recusa nomes `t52_*` como origem, restos de outra corrida (`--recomecar`), porta/contentor/volume reais no teste e dumps fora de `dados/`; apaga tudo o que é `t52_*` no fim, também se falhar. Com Podman, o compose precisa do serviço: `podman system service --time=0 unix://$PWD/dados/backups/podman.sock &` e `DOCKER_HOST=unix://$PWD/dados/backups/podman.sock … --compose "docker compose"` (ou `systemctl --user start podman.socket` e `podman compose`). `--partes`, `--manter-dump`, `--sufixo _<máquina>`.
32. `analises/31_perfil_sharding.py` — **T4.3, perfil de candidatas a *shard key* (D15)**: mede a partir de `dados/processados/tm_long.parquet` (DuckDB, `DUCKDB_MEMORY_LIMIT`, omissão `4GB`, só leitura) a cardinalidade, o enviesamento (mín., mediana, p95, máx., quota top-1/top-5) e a dispersão na carga anual de `2024` para 9 candidatas em `trade_flows` (B2) e 7 candidatas em `mirror_flows` (C), conferindo todos os totais contra os scripts 12, 13, 15, 18, 22, 23, 26 e 28 → `resultados/31_perfil_sharding.txt` (~20 s).
33. `analises/32_factos_5vs.py` — **T1.1–T1.6, capítulo 2 (5 Vs)**: não mede nada de novo; junta os números que o capítulo 2 cita a partir das saídas gravadas (01, 02, 03, 12, 15, 16, 21, 22, 23, 26) e faz as contas derivadas (MiB/GiB, rácios entre as duas máquinas, medianas das cargas repetidas, carga incremental de 2024 vs recarga de tudo, percentagens); confere os números que aparecem em mais de um ficheiro e reconta no Parquet as linhas e os declarantes por ano → `resultados/32_factos_5vs.txt` (< 1 s; código 1 se uma conferência falhar). `DUCKDB_MEMORY_LIMIT` (omissão 4GB). Os números 30 e 31 são dos PRs #56 (T5.2) e #58 (mppc-dev).
34. `analises/33_exemplo_apresentacao.py` — **T6.4, apresentação**: não mede nada de novo sobre a base; tira do `tm_long.parquet` (DuckDB, `DUCKDB_MEMORY_LIMIT`, omissão `4GB`) as linhas reais de um fluxo (Portugal → Espanha, azeite, Export: as 16 colunas de 2023 e 2024 e o fluxo inteiro, 78 linhas em 39 anos) e as linhas por unidade e por flag de todo o conjunto, para os slides "Os dados", "Unidades e flags" e "Das linhas da FAO aos documentos"; confere com os scripts 01, 02, 10 e 27 → `resultados/33_exemplo_apresentacao.txt` (~5 s; código 1 se uma conferência falhar).
35. `analises/34_maquinas.py` — **T6.1, Apêndice D do relatório**: não mede nada sobre a base; grava a ficha da máquina onde corre (processador, núcleos e threads, RAM, tipo de máquina pelo chassis SMBIOS, sistema operativo, Python) e, se o MongoDB responder, o `hostInfo` e a cache do WiredTiger; só lê. Corre em Linux e em Windows (`--sufixo _mppc-dev` na máquina do mppc-dev) → `resultados/34_maquinas<sufixo>.txt` (< 1 s).
36. `analises/35_demo_crud.py` — **T6.4, CRUD ao vivo na apresentação**: não mede nada de novo; menu no terminal com os casos da Tabela 4 (R1–R4, D1, C1, U1, U2, C2, U3, D2), cada um com explicação, o código pymongo e o resultado (e o plano do `explain` nas leituras). As operações são as do 27 (F1 e soft delete de `b2_operacoes.py`). Só escreve no protótipo (recusa a `faostat_trade`, que só lê em R2–R4); repõe-no (apaga as cargas simuladas e volta a escrever pela F1 o ficheiro real `preparado/2024_r174`) com a opção R, ao sair, depois de um Ctrl+C e ao arrancar se encontrar restos de uma demonstração anterior, e confere a impressão digital do 27. `--teste`: corre tudo sem perguntas → `resultados/35_demo_crud_teste.txt` (código 1 se alguma verificação falhar)
37. `analises/36_exemplos_esquema.py` — **FB2 (#70), exemplos reais determinísticos e verificação completa do esquema MongoDB (D18)**: só de leitura sobre `faostat_trade` e `tm_long.parquet` (DuckDB `4GB`); compara exatamente os 5 validadores `$jsonSchema` da base contra `AlexandreAlface_validadores.json`, valida `block_compressor=zstd`, mede o tamanho em disco das 4 coleções de referência (`0,21 MiB`), verifica `0` códigos órfãos em toda a `trade_flows`, mede os nomes repetidos em `trade_flows` (`151,4 MiB`) e os `30.365` registos de auto-comércio em `mirror_flows`, e extrai documentos reais determinísticos das 5 coleções (`23/23` verificações OK) → `resultados/36_exemplos_esquema.txt`
38. `analises/37_auditoria_indices_shardkey.py` — **FB3 (#71), auditoria formal Índices ↔ *Shard Key* (D19)**: só de leitura sobre `faostat_trade`; verifica prefixo de `chave_unica` sobre a *shard key*, conformidade com os limites oficiais do MongoDB 8.0 (`[A19]`: ascendente, não-parcial, não-geoespacial, não-*multikey* via `$jsonSchema`, não-texto, não-*wildcard*), ausência de conflitos `unique`, prova empírica de `sh.shardCollection` sem `unique: true` (`416` docs em PT→ES, máx. `458`, `58.215` triplos), encaminhamento `mongos` previsto (`Dedução:` até `FB3.5`), auditoria AST das escritas em `23_carregar.py` + `b2_operacoes.py` + `27_crud.py` e compatibilidade de `chave_unica_mirror` com `$merge` (`[A18]`, `0` falhas) → `resultados/37_auditoria_indices_shardkey.txt`
