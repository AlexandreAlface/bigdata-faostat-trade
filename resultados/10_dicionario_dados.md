# Dicionário de dados — FAOSTAT Detailed Trade Matrix (formato longo)

Gerado por `analises/10_dicionario_dados.py` sobre `dados/processados/tm_long.parquet` (52,410,630 linhas).

**Chave natural (única, 0 duplicados — `resultados/02_perfil.txt`):** declarante + parceiro + produto + elemento + ano.
Cada linha = um número (`Value`) que um **declarante** reporta sobre o comércio com um **parceiro**,
para um **produto**, um **elemento** (import/export × quantidade/valor) e um **ano**.

## Resumo

| # | Coluna no CSV | Coluna no Parquet | Tipo | Distintos | Vazios | Mín. | Máx. |
|---|---|---|---|---|---|---|---|
| 1 | Reporter Country Code | `reporter_code` | inteiro | 195 | 0 | 1 | 299 |
| 2 | Reporter Country Code (M49) | `reporter_m49_raw` | texto | 195 | 0 | '004 | '894 |
| 3 | Reporter Countries | `reporter` | texto | 195 | 0 | Afghanistan | Zimbabwe |
| 4 | Partner Country Code | `partner_code` | inteiro | 220 | 0 | 1 | 299 |
| 5 | Partner Country Code (M49) | `partner_m49_raw` | texto | 220 | 0 | '004 | '894 |
| 6 | Partner Countries | `partner` | texto | 220 | 0 | Afghanistan | Zimbabwe |
| 7 | Item Code | `item_code` | inteiro | 558 | 0 | 15 | 1296 |
| 8 | Item Code (CPC) | `item_cpc_raw` | texto | 558 | 0 | '0111 | 'F1293 |
| 9 | Item | `item` | texto | 558 | 0 | Abaca, manila hemp, raw | hydrogenated oils and fats |
| 10 | Element Code | `element_code` | inteiro | 10 | 0 | 5607 | 5922 |
| 11 | Element | `element` | texto | 4 | 0 | Export quantity | Import value |
| 12 | Year Code | `year_code` | inteiro | 39 | 0 | 1986 | 2024 |
| 13 | Year | `year` | inteiro | 39 | 0 | 1986 | 2024 |
| 14 | Unit | `unit` | texto | 5 | 0 | 1000 An | t |
| 15 | Value | `value` | real (double) | 1,054,062 | 0 | 0 | 2.57955e+09 |
| 16 | Flag | `flag` | texto | 4 | 0 | A | X |

## Detalhe por campo

### 1. Reporter Country Code → `reporter_code` (inteiro)

Código FAO do país **declarante** (quem envia os dados à FAO). Códigos ≥ 5000 são agregados regionais: existem na tabela de códigos mas não nos dados.

- Valores distintos: 195 · vazios: 0
- Mais frequentes: `150` (3.9%); `68` (3.6%); `79` (3.4%); `231` (3.2%); `106` (2.9%)

### 2. Reporter Country Code (M49) → `reporter_m49_raw` (texto)

Código M49 (ONU) do declarante, com apóstrofo inicial (`'004`). Útil para cruzar com outras fontes da ONU.

- Valores distintos: 195 · vazios: 0
- Mais frequentes: `'528` (3.9%); `'250` (3.6%); `'276` (3.4%); `'840` (3.2%); `'380` (2.9%)

### 3. Reporter Countries → `reporter` (texto)

Nome do declarante. Difere da tabela de códigos só em pontuação (`,` vs `;`) — usar o código como identificador.

- Valores distintos: 195 · vazios: 0
- Mais frequentes: `Netherlands (Kingdom of the)` (3.9%); `France` (3.6%); `Germany` (3.4%); `United States of America` (3.2%); `Italy` (2.9%)

### 4. Partner Country Code → `partner_code` (inteiro)

Código FAO do país **parceiro** (destino de uma exportação ou origem de uma importação, segundo o declarante).

- Valores distintos: 220 · vazios: 0
- Mais frequentes: `231` (3.6%); `68` (3.3%); `79` (3.2%); `150` (3.0%); `229` (2.9%)

### 5. Partner Country Code (M49) → `partner_m49_raw` (texto)

Código M49 do parceiro, com apóstrofo.

- Valores distintos: 220 · vazios: 0
- Mais frequentes: `'840` (3.6%); `'250` (3.3%); `'276` (3.2%); `'528` (3.0%); `'826` (2.9%)

### 6. Partner Countries → `partner` (texto)

Nome do parceiro.

- Valores distintos: 220 · vazios: 0
- Mais frequentes: `United States of America` (3.6%); `France` (3.3%); `Germany` (3.2%); `Netherlands (Kingdom of the)` (3.0%); `United Kingdom of Great Britain and Northern Ireland` (2.9%)

### 7. Item Code → `item_code` (inteiro)

Código FAO do **produto**. Identificador estável (1 código = 1 nome = 1 CPC nos dados).

- Valores distintos: 558 · vazios: 0
- Mais frequentes: `1232` (1.8%); `1293` (1.4%); `22` (1.3%); `168` (1.2%); `623` (1.2%)

### 8. Item Code (CPC) → `item_cpc_raw` (texto)

Código CPC (classificação de produtos da ONU), com apóstrofo. Códigos começados por `F` são códigos FAO sem CPC oficial.

- Valores distintos: 558 · vazios: 0
- Mais frequentes: `'F1232` (1.8%); `'F1293` (1.4%); `'F0022` (1.3%); `'23670.01` (1.2%); `'F0623` (1.2%)

### 9. Item → `item` (texto)

Nome do produto (em inglês).

- Valores distintos: 558 · vazios: 0
- Mais frequentes: `Food preparations n.e.c.` (1.8%); `Crude organic material n.e.c.` (1.4%); `Pastry` (1.3%); `Sugar confectionery` (1.2%); `Fruit prepared n.e.c.` (1.2%)

### 10. Element Code → `element_code` (inteiro)

Código do **elemento** (o que é medido). Na quantidade, o código muda com a unidade (ex.: 5610 = Import quantity em t; 5608 = em cabeças).

- Valores distintos: 10 · vazios: 0
- Mais frequentes: `5622` (25.3%); `5922` (24.9%); `5610` (24.8%); `5910` (24.4%); `5908` (0.2%)

### 11. Element → `element` (texto)

Import quantity, Import value, Export quantity, Export value. Import = declarado pelo importador (valores CIF); Export = declarado pelo exportador (valores FOB) [TM_e.pdf].

- Valores distintos: 4 · vazios: 0
- Mais frequentes: `Import value` (25.3%); `Import quantity` (25.1%); `Export value` (24.9%); `Export quantity` (24.7%)

### 12. Year Code → `year_code` (inteiro)

Igual a Year em todas as linhas (redundante).

- Valores distintos: 39 · vazios: 0
- Mais frequentes: `2021` (4.3%); `2022` (4.3%); `2023` (4.2%); `2020` (4.1%); `2019` (4.1%)

### 13. Year → `year` (inteiro)

Ano de referência do fluxo (não é o ano de publicação). 2024 está incompleto (menos declarantes).

- Valores distintos: 39 · vazios: 0
- Mais frequentes: `2021` (4.3%); `2022` (4.3%); `2023` (4.2%); `2020` (4.1%); `2019` (4.1%)

### 14. Unit → `unit` (texto)

Unidade do valor: `t` (toneladas), `An` (cabeças), `1000 An` (milhares de cabeças), `No` (número; só no produto Bees), `1000 USD` (milhares de USD; o dataset não indica ajuste à inflação).

- Valores distintos: 5 · vazios: 0
- Mais frequentes: `1000 USD` (50.2%); `t` (49.2%); `An` (0.4%); `1000 An` (0.2%); `No` (0.0%)

### 15. Value → `value` (real (double))

O número medido, na unidade de `Unit`. Sem negativos; há zeros explícitos. O texto original fica em `value_raw` (6 casas decimais).

- Valores distintos: 1,054,062 · vazios: 0
- Mais frequentes: `0` (12.3%); `1` (5.9%); `2` (3.4%); `3` (2.4%); `4` (1.9%)

### 16. Flag → `flag` (texto)

Qualidade do dado: A = oficial; E = estimado; I = imputado por uma agência recetora; X = de organização externa.

- Valores distintos: 4 · vazios: 0
- Mais frequentes: `A` (98.7%); `E` (0.6%); `I` (0.4%); `X` (0.3%)

## Combinações elemento × unidade (onde a unidade muda o significado do número)

| element_code | element | unit | linhas |
|---|---|---|---|
| 5607 | Import quantity | No | 3,357 |
| 5608 | Import quantity | An | 96,543 |
| 5609 | Import quantity | 1000 An | 43,776 |
| 5610 | Import quantity | t | 12,992,700 |
| 5622 | Import value | 1000 USD | 13,255,349 |
| 5907 | Export quantity | No | 3,009 |
| 5908 | Export quantity | An | 104,047 |
| 5909 | Export quantity | 1000 An | 53,858 |
| 5910 | Export quantity | t | 12,799,882 |
| 5922 | Export value | 1000 USD | 13,058,109 |

## Colunas extra do Parquet (criadas pelo script 01)

- `value_raw`: texto original de `Value`, para verificação.
- `cast_fail_codes`, `cast_fail_value`: marcam falhas de conversão para número — 0 linhas com falha (`resultados/01_csv_para_parquet.txt`).

## Notas de qualidade já medidas (para não esquecer)

- 101.842 fluxos têm quantidade em duas unidades (t e cabeças); 318.128 linhas de valor não têm quantidade; nenhuma quantidade sem valor (`resultados/03_validacao_01_02.txt`).
- Quantidades não inteiras em ~39% das linhas de quantidade, apesar de o TM_e.pdf dizer que estão arredondadas à tonelada (`resultados/02_perfil.txt`).
- Os dados não estão reconciliados: o mesmo fluxo pode ser declarado pelos dois lados com números diferentes [TM_e.pdf].
