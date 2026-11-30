# Contexto e pedido — Trabalho de Big Data (FAOSTAT Detailed Trade Matrix)

Analisa a minha proposta de solução de exploração e caracterização dos dados descrita abaixo. Não me dês a solução; quero que sejas o meu tutor.

Podes escrever e correr scripts de exploração dos dados, mas nas decisões de modelação MongoDB, arquitetura distribuída e CAP/BASE quero que me faças perguntas e me apontes problemas, não que decidas por mim. Responde em português de Portugal.

## Regras que tens de cumprir (vêm do enunciado da UC)

- Não inventes nada: dados, resultados, métricas, gráficos, consultas ou referências. Só reportas números que saíram de código que correste aqui.
- Separa sempre o que é medido do que é dedução tua ("dedução:").
- Guarda todos os scripts em `analises/` e os outputs (texto/CSV) em `resultados/`, com nomes claros. São evidências para o relatório.
- Mantém um ficheiro `DECISOES.md` com as decisões tomadas, alternativas consideradas e porquê (o enunciado pede registo de decisões e versões intermédias).
- Os ficheiros são grandes (8 GB): lê em streaming/chunks, nunca tudo para memória. Antes de usar uma biblioteca (pandas, polars, duckdb), verifica se está instalada.

## Projeto

UC de Big Data, Mestrado em Eng. Informática e IoT (IPBeja). Projeto em duas fases com MongoDB:
- Fase 1 (40%): caracterização segundo os 5 Vs (30%), escolha do modelo NoSQL (15%), modelação/implementação MongoDB com carregamento, preparação, CRUD e consultas (40%), arquitetura distribuída com CAP e BASE (15%).
- Fase 2 (60%): replicação, sharding, aggregation/map-reduce, segurança, visualizações e avaliação experimental.
- Proibido usar dados sintéticos.

A professora aprovou o dataset com uma condição: propor medidas para minimizar uma das limitações (velocidade ou variedade). Escolhemos a velocidade.

## Dados

Fonte: FAOSTAT, domínio Detailed Trade Matrix (TM), release de 18/12/2025.
- Formato longo: `~/Mestrado/BD/projeto/Trade_DetailedTradeMatrix_E_All_Data_(Normalized)/Trade_DetailedTradeMatrix_E_All_Data_(Normalized).csv` (8,0 GB, UTF-8)
- Formato largo: `~/Mestrado/BD/projeto/Trade_DetailedTradeMatrix_E_All_Data/` (NOFLAG 1,6 GB; com flags 2,0 GB; colunas Y1986…Y2024)
- Tabelas de códigos: Elements, Flags, ItemCodes, PartnerCountries, ReporterCountries
- Documentação oficial: TM_e.pdf (FAO, 2015, 1 página)

Colunas (formato longo): Reporter Country Code, Reporter Country Code (M49), Reporter Countries, Partner Country Code, Partner Country Code (M49), Partner Countries, Item Code, Item Code (CPC), Item, Element Code, Element, Year Code, Year, Unit, Value, Flag

## O que já medimos (verificado)

| Verificação | Resultado |
|---|---|
| Registos formato longo | 52.410.630 (= células preenchidas no formato largo) |
| Séries formato largo | 6.640.547 (~7,9 anos com valor por série, ~20% de preenchimento) |
| Elementos com dados | 4: Import value 13.255.349; Import quantity 13.136.376; Export value 13.058.109; Export quantity 12.960.796 |
| Flags | A (Official figure) 51.748.350 = 98,7%; E (Estimated) 336.136; I (Imputed by a receiving agency) 185.994; X (External organization) 140.150 |
| Year = Year Code | sim, em todas as linhas |
| Declarante = parceiro | 63.949 linhas |
| Agregados (código ≥ 5000) | 34 nas listas de códigos, 0 nas linhas de dados |
| Países/territórios | 198 declarantes, 221 parceiros |
| Só aparecem como parceiro | 23 (12 países reais, ex.: Coreia do Norte, Somália, Eritreia, Sudão do Sul, Chade; 11 territórios mínimos/históricos) |
| Codificação | UTF-8 |

## Problemas conhecidos

- Códigos M49 e CPC vêm com apóstrofo (`'004`); alguns CPC começam por "F" (`'F0030`) — não são sempre numéricos.
- O mesmo produto aparece em várias formas (ex.: arroz tem ≥ 6 códigos); óleo de girassol só aparece como "crude".
- Dados não reconciliados (TM_e.pdf): exportações declaradas por A ≠ importações declaradas por B (desfasamento temporal, comércio geral vs especial, má classificação, perdas, erros, confidencialidade, triangulação, fuga aduaneira).
- Exportações geralmente FOB, importações geralmente CIF; a FAO usa 12% nos índices, mas a diferença real vai de 10% a 35% ou mais.
- O PDF diz que as quantidades estão arredondadas à tonelada, mas há valores como 463.110000 t → documentação possivelmente desatualizada.
- Não sabemos o ano de publicação de cada valor nem se existem releases antigos.

## Decisões em aberto (é aqui que quero que sejas tutor)

1. Velocidade: ingestão incremental (por release/por ano) + reprodução cronológica dos dados reais com Change Streams. Dúvida: reproduzir por ano de referência ou assumir um atraso de publicação (pressuposto sem fonte)?
2. Revisões: queremos versionar (valor atual + versões anteriores). Problema: só temos um release, por isso não há revisões reais; não podemos inventá-las.
3. CAP/BASE: durante uma carga incremental, é aceitável ler dados misturados de dois releases? O que muda se cada documento souber a que release pertence?
4. Modelo de documentos: um documento por observação (52 M), por série (6,6 M) ou outro agrupamento? Limite de 16 MB por documento.

## Perguntas de interesse (enviadas à professora)

- Que países dependem de um único fornecedor para importar trigo, arroz ou milho?
- Como mudaram os fornecedores de trigo e óleo de girassol antes e depois da guerra na Ucrânia (2021 vs 2023–2024)?
- Impacto da pandemia de 2020 no comércio alimentar e tempo de recuperação.
- Balança comercial agroalimentar de Portugal 1986–2024 e principais parceiros.
- Maiores exportadores de azeite e vinho e evolução.
- Para os países que não declaram, que parte do comércio é conhecida só pelos parceiros?

## Primeiras análises que proponho (critica-as antes de as correres)

1. Número de registos por ano (crescimento ao longo do tempo → Volume/Velocidade).
2. Número de registos por declarante (desequilíbrio → impacto numa chave de sharding).
3. Tamanho estimado de documentos se agrupar por declarante, por declarante+produto e por série (vs. limite de 16 MB).
4. Distribuição das flags por ano e por declarante.
5. Comparação de declarações espelhadas (export A→B vs import B←A) em quantidade e valor, e rácio import/export em valor.
6. Quantas quantidades não são inteiras (contradição com o PDF).
7. Comércio e flags dos 23 países que só aparecem como parceiros.

Começa por me dizer o que achas desta lista (o que falta, o que é inútil, por que ordem fazer) e só depois corre as análises, uma de cada vez, mostrando o resultado e o que ele significa.
