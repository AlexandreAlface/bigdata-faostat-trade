# Contexto do projeto — para retomar numa sessão nova

Resumo do que foi estabelecido até 2026-12-01. **Fonte de verdade:** `DECISOES.md` (decisões), `resultados/`
(números), `docs/fontes/REFERENCIAS.md` (fontes). Se este ficheiro e essas fontes divergirem, valem as fontes.

## Projeto

UC de Big Data, Mestrado em Eng. Informática e IoT, IPBeja (docente: Isabel Sofia Sousa Brito). Grupo de dois.
Enunciado: `docs/enunciado/ProjetoBigData2026.pdf`. Fase 1 (40%): 5 Vs (30%), modelo NoSQL (15%),
modelação/implementação MongoDB + CRUD + consultas (40%), arquitetura distribuída CAP/BASE (15%).
Fase 2 (60%): replicação, sharding, aggregation/map-reduce, segurança, ≥ 3 visualizações, avaliação experimental.
Proibido usar dados sintéticos. A professora aprovou o dataset com a condição de propor medidas para a limitação
de **Velocidade**.

## Dados

FAOSTAT Detailed Trade Matrix (comércio agrícola bilateral), release de 18/12/2025.
- CSV longo em `dados/brutos/…(Normalized)/` (8,5 GB) → Parquet `dados/processados/tm_long.parquet` (404 MB, script 01).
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

## Decisões (resumo — detalhe no `DECISOES.md`)

- **D1 Perguntas:** P1 pandemia 2020 e recuperação; **P2 nichos de Portugal** (top 5 mundial em quantidade, na
  unidade do produto, **e** RCA de Balassa > 1 em valor; 4 blocos de 6 anos 2000–2023; dimensão do mercado mostrada
  + sensibilidade 0/10/50/100 M USD; animais em cabeças); **P3** exportações agrícolas russas depois de 2022 segundo
  as declarações dos parceiros.
- **D5 Modelo:** **B2** = coleção principal (declarante + parceiro + produto + sentido, quantidade e valor por ano);
  **C** = coleção derivada (fluxo exportador + importador + produto + ano, duas declarações), regenerada de B2 após
  cada carga → exemplo real de *soft state* (frescura trocada por velocidade).
- **D6:** só factos, sem causas.
- **D7:** `quantidade: { t, cabecas }` por ano; `1000 An` × 1000; abelhas (`No`) em campo próprio.
- **D8:** só códigos nos documentos; nomes/M49/CPC em `paises` e `produtos`; `$lookup` no fim das agregações.
- **Em aberto:** D0 (confirmar), D2 Velocidade, D3 versionamento, D4 CAP/BASE.

## O que foi posto de parte (e porquê)

- Casos de estudo colados de outra IA (soja, embargo russo, vinho/cevada da Austrália, arroz da Índia, peste suína):
  afirmações externas não verificadas; ver `REFERENCIAS.md`, "Afirmações consultadas e não usadas".
- Pergunta intra-BRICS (opção A) e EUA→China (opção C): preterida pela P3 (opção B).
- Dependência de trigo da Rússia/Ucrânia: substituída pela P2 de Portugal.
- Cortiça (não existe nos dados); produção de azeitona (o dataset é de comércio, não de produção);
  "correlação" produção/preço (choca com D6 e seria espúria).

## Armadilhas dos dados (não esquecer)

- Somar Import + Export conta o mesmo fluxo a dobrar; Import = CIF (importador), Export = FOB (exportador).
- Ausência de linha ≠ zero. 2024 incompleto. Valores em milhares de USD nominais.
- Nunca somar unidades diferentes. Nomes diferem da tabela de códigos só em pontuação → usar códigos.

## Ambiente

- Python: `.venv/bin/python` (duckdb, pandas, pyarrow, pymongo; ver `requirements.txt`).
- MongoDB **ainda não instalado**; Docker e Podman disponíveis. Máquina: 31 GiB RAM, 20 CPUs, ~880 GB livres.
- Repositório: GitHub privado `AlexandreAlface/bigdata-faostat-trade`, colaborador `mppc-dev`.
