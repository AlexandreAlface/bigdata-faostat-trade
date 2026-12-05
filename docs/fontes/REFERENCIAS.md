# Referências e fontes consultadas

Todas as fontes usadas (ou consultadas) ao longo do projeto, para a bibliografia do relatório (regra 4 do enunciado).
Cada entrada: ID (para citar no `DECISOES.md`), referência, URL, data de acesso, para que serviu, estado.

Estados: **a ler** (encontrada, ainda não lida na íntegra) · **verificada** (lida pelo grupo; o conteúdo usado confere)
· **não usada** (consultada e posta de parte, com o motivo).

> Regra: uma fonte só entra no relatório com estado **verificada**. Resultados de pesquisa ou resumos de IA não contam como leitura.

## Dados

| ID | Referência | URL / local | Acesso | Para que serviu | Estado |
|---|---|---|---|---|---|
| D1 | FAO (2025). FAOSTAT — Detailed Trade Matrix (TM), release de 23/12/2025 (publicação, D3; ficheiros dos zips com data de 18/12/2025). | Bulk download FAOSTAT; ficheiros em `dados/brutos/zips-originais/` (sha256 em `sha256_zips_faostat.txt`) | 2026-11-21 (download) | Dataset do projeto | verificada |
| D2 | FAO (2015). Detailed Trade Matrix — notas metodológicas (TM_e.pdf, 1 página). | `docs/fontes/TM_e.pdf` | — | FOB/CIF (fator 12%, intervalo 10–35%), dados não reconciliados e motivos, arredondamento à tonelada | verificada |
| D3 | FAOSTAT — histórico de atualizações (*Update History — Detailed trade matrix*, 1 página, 2015–2025). | `docs/fontes/FAOSTAT_history_updates.pdf` | — | Releases / Velocidade (D2): `full` em dezembro todos os anos desde 2020 (dois em 2020 e 2023); `revision`/`partial` em alguns anos | verificada (AlexandreAlface, 2026-12-05) |

## Métodos e indicadores

| ID | Referência | URL | Acesso | Para que serviu | Estado |
|---|---|---|---|---|---|
| M1 | Balassa, B. (1965). Trade Liberalisation and "Revealed" Comparative Advantage. *The Manchester School*, 33(2), 99–123. | (obter via b-on / biblioteca) | — | Definição original do índice RCA (P2) | verificada (grupo, 2026-12-01) — confirmar volume/páginas na b-on |
| M2 | World Bank — WITS, *Trade Indicators* (fórmula do RCA). | https://wits.worldbank.org/wits/wits/witshelp/Content/Utilities/e1.trade_indicators.htm | 2026-12-01 | Fórmula RCA = (x_ij / X_it) / (x_wj / X_wt); RCA > 1 = vantagem revelada (P2) | verificada (grupo, 2026-12-01) |
| M3 | Wikipedia — *Revealed comparative advantage*. | https://en.wikipedia.org/wiki/Revealed_comparative_advantage | 2026-12-01 | Ponto de partida; variantes (ex.: RSCA simétrico). Não citar como fonte primária | verificada (grupo, 2026-12-01) |
| M4 | World Bank Blogs, The Trade Post — *Does your country export what it should?* | https://blogs.worldbank.org/en/trade/does-your-country-export-what-it-should | 2026-12-01 | Uso do RCA na prática | verificada (grupo, 2026-12-01) |
| M5 | UNCTADstat — RCA Radar. | https://unctadstat.unctad.org/EN/RcaRadar.html | 2026-12-01 | Exemplo institucional de RCA | verificada (grupo, 2026-12-01) |
| M6 | FAO, UNSD & ITC (2019). *Trade data processing and validation methodology — Part: UN Comtrade* (joint paper). | https://comtradeapi.un.org/files/v1/app/wiki/UNSD_Method_trade_data_processing_v6-17_Jun_2019.pdf | 2026-12-05 | Critério de valores extremos para os alertas de qualidade (D2, Fase 2): valor unitário (valor/quantidade) dos fluxos de cada declarante por produto e sentido **agregados ao parceiro Mundo**, comparado com um valor unitário padrão (SUV = mediana dos países declarantes no ano anterior, sem extremos), intervalo SUV ×100 / ÷100 (pp. 5–6); extremos: mediana de 0,099% (quantidades) entre conjuntos de dados, com grande dispersão (p. 5, fig. 1 p. 6) | a ler |

## MongoDB — modelação

| ID | Referência | URL | Acesso | Para que serviu | Estado |
|---|---|---|---|---|---|
| G1 | Coupal, D. & Alger, K. (2019). *Building with Patterns: The Extended Reference Pattern*. MongoDB Blog. | https://mongodb.com/blog/post/building-with-patterns-the-extended-reference-pattern | 2026-12-01 | Embeber vs referenciar nomes de países/produtos (D5, pergunta 5 da ficha) | verificada (grupo, 2026-12-01) |
| G2 | MongoDB University — *Schema Design Patterns and Antipatterns* (aplicar padrões). | https://learn.mongodb.com/learn/course/schema-design-patterns-and-antipatterns/schema-design-patterns-and-anti-patterns/apply-schema-design-patterns?page=7 | 2026-12-01 | Aplicar o padrão a dados existentes com aggregation pipeline | verificada (grupo, 2026-12-01) |
| G3 | MongoDB Manual — *Change Streams* (disponibilidade: só replica sets e sharded clusters). | https://www.mongodb.com/docs/manual/changeStreams/ | 2026-12-05 | Restrição da D2: implementação da Velocidade com Change Streams só na Fase 2 | verificada (AlexandreAlface, 2026-12-05) |
| G4 | MongoDB Manual — *Compound Indexes* (regra do prefixo / *Index Prefixes*). | https://www.mongodb.com/docs/manual/core/indexes/index-types/index-compound/ | 2026-12-05 | Ordem dos campos no índice composto `{partner_code, sentido}` (D10) | a ler |
| G5 | MongoDB Manual — *Multikey Indexes* (índices sobre campos de lista / array). | https://www.mongodb.com/docs/manual/core/indexes/index-types/index-multikey/ | 2026-12-05 | Índice candidato sobre `anos.year` e custo em memória (D10) | a ler |

## Enunciado e regras

| ID | Referência | Local | Para que serviu | Estado |
|---|---|---|---|---|
| E1 | Brito, I. S. S. Enunciado do trabalho da UC de Big Data (IPBeja/ESTIG), 2026. | `docs/enunciado/ProjetoBigData2026.pdf` | Requisitos e critérios | verificada |
| E2 | Zagalo, N. (2026). Estudar com IA na UA: usar, verificar, assumir. | https://www.ua.pt/pt/inovacaopedagogica/comofazer (citado no enunciado) | Regras de uso de IA | a ler |

## Afirmações consultadas e não usadas

Texto colado na conversa de 2026-11-30 (origem: outra ferramenta, com citações truncadas — "gide", "epthinktank", "+2").
Nenhuma destas afirmações foi verificada; os casos foram postos de parte na D1.

| Afirmação | Motivo de não uso |
|---|---|
| Exportações agroalimentares da UE para a Rússia −43% (ago/2014–jun/2015), atribuída ao Parlamento Europeu | Fonte original não identificada; caso abandonado |
| Quota da Austrália nas importações chinesas de vinho: 27,46% (2020) → 0,14% (1.º sem. 2023) | Fonte original não identificada; caso abandonado |
| Índia: proibição de exportação de arroz branco não-basmati (20/07/2023), levantada em set/2024 com preço mínimo de 490 USD/t | Fonte original não identificada; caso abandonado |
| Importações chinesas de carne de porco projetadas em 3,7 Mt em 2020 (USDA) | Fonte original não identificada; caso abandonado |
