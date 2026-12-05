# Proposta T3.1 — `mppc-dev`

Proposta individual para as fichas "fixo / varia" (P1, P2, P3) e Parte 6 de `modelacao/padroes_de_acesso.md` (Issue #13).

> Referências:
> - Estatísticas dos campos: `resultados/10_dicionario_dados.md`
> - Decisões já fechadas (D1, D5, D7, D8): `DECISOES.md`

---

## Parte 3 — P1 · Pandemia

> **Qual foi o impacto da pandemia de 2020 no comércio alimentar e quanto tempo demorou a recuperação?**

Definições ainda por decidir (`DECISOES.md`): painel constante de países? valor ou quantidade? o que é "recuperar"? limite em 2023?

| Campo | Fixo? (valor) | Varia? | Precisa? | Porquê |
|---|---|---|---|---|
| `reporter_code` | | ✔ | sim | identifica quem declarou; permite construir o painel constante de países |
| `reporter` | | ✔ | sim | nome do país declarante (via coleção de referência, D8) |
| `partner_code` | | ✔ | sim | mantido na proposta para não perder granularidade dos fluxos afetados |
| `partner` | | ✔ | sim | nome do parceiro (via coleção de referência, D8) |
| `item_code` | | ✔ | sim | todos os 558 produtos do dataset (sem filtro de subconjunto) |
| `item_cpc_raw` | | ✔ | sim | classificação do produto (permite distinguir tipo de item) |
| `item` | | ✔ | sim | nome do produto (via coleção de referência, D8) |
| `element` | Export (quantity e value) | ✔ | sim | sentido fixo em Export (FOB, sem frete/seguro); medida varia entre quantidade e valor consoante o item |
| `element_code` | 5907, 5908, 5909, 5910, 5922 | ✔ | sim | códigos de Export (valor + quantidades nas respetivas unidades) |
| `year` | | ✔ | sim | todos os anos disponíveis (1986–2024; atenção a 2024 incompleto) |
| `unit` | | ✔ | sim | distingue `1000 USD`, `t`, `An`/`1000 An`, `No` consoante o tipo de item |
| `value` | | | sim | o valor/quantidade a agregar |
| `flag` | | | não | excluída nesta proposta |

Perguntas-guia:
1. "Comércio alimentar" = todos os 558 produtos ou um subconjunto? Se subconjunto, com que campo e critério o filtram?
   - **Proposta:** todos os 558 produtos do dataset (comércio agrícola total), usando valor e/ou quantidade consoante o tipo do item.
2. Usam *Import* ou *Export*? Porquê? (Não os dois somados.)
   - **Proposta:** **Export**, porque reflete o valor líquido (FOB) sem taxas/custos extra de frete e seguro (CIF).
3. Para um "painel constante", que campo vos diz quem declarou em todos os anos?
   - **Proposta:** `reporter_code` (identifica univocamente que países declararam em cada ano).
4. Quantas linhas, aproximadamente, esta pergunta tem de ler — poucas ou quase todas?
   - **Proposta:** **muitas / cerca de metade** do CSV (todas as linhas de Export ao longo de todos os anos; no modelo B2, todos os documentos com `sentido: "Export"`).

Notas (`mppc-dev`):

- Mantidos praticamente todos os campos (apenas `flag` sai), para cobrir tudo o que foi afetado.
- Ponto para discutir na comparação: confirmar se `partner_code`/`partner` e os nomes (`reporter`, `item`) são necessários numa agregação global ou se bastam os códigos de declarante/produto, e como tratar 2024 (incompleto) ao ler todos os anos.

---

## Parte 4 — P2 · Nichos de Portugal

> **Em que produtos agrícolas entrou ou saiu Portugal do top 5 mundial de exportadores entre 2000 e 2023?**
> Nicho = top 5 mundial (em quantidade, na unidade do produto) **e** RCA > 1 (em valor); 4 blocos de 6 anos; dimensão do mercado mostrada + sensibilidade 0/10/50/100 M USD.

| Campo | Fixo? (valor) | Varia? | Precisa? | Porquê |
|---|---|---|---|---|
| `reporter_code` | | ✔ | sim | tem de variar (todos os países exportadores) para calcular o ranking top 5 mundial e o total mundial do RCA; depois filtra-se Portugal (`174`) no resultado |
| `reporter` | | | não | só interessa identificar Portugal (`174`) — se preciso no resultado, obtém-se via coleção de referência (D8) |
| `partner_code` | | | não | o destino não entra no cálculo do top 5 mundial nem do RCA (somam-se todos os parceiros) |
| `partner` | | | não | — |
| `item_code` | | ✔ | sim | agrupa por produto para calcular o ranking e o RCA de cada produto |
| `item_cpc_raw` | | | não | não é necessário para a P2 |
| `item` | | ✔ | sim | nome do produto para apresentar a lista final de nichos (via coleção de referência, D8) |
| `element` | Export (quantity e value) | ✔ | sim | sentido fixo em Export; precisa de quantidade (top 5) e de valor (RCA e dimensão de mercado) |
| `element_code` | 5907, 5908, 5909, 5910, 5922 | ✔ | sim | códigos de Export (valor + quantidades nas respetivas unidades) |
| `year` | 2000–2023 | ✔ | sim | intervalo fixo 2000–2023, agrupado nos 4 blocos de 6 anos (exclui 1986–1999 e 2024) |
| `unit` | | ✔ | sim | garante comparação na unidade do produto (`t` com `t`, cabeças com cabeças para animais vivos) e `1000 USD` para valor/RCA |
| `value` | | | sim | quantidades e valores a somar por país, produto e bloco de 6 anos |
| `flag` | | | não | não é necessária nesta proposta |

Perguntas-guia:
1. Para o top 5 e o RCA precisam só das linhas de Portugal, ou das de **todos** os exportadores? Então, o declarante é fixo ou varia?
   - **Proposta:** de **todos** os exportadores (`reporter_code` varia), para calcular o ranking mundial por item e o total mundial do RCA.
2. O RCA usa o total exportado por Portugal e o total mundial. Que linhas entram nesses totais?
   - **Proposta:** todas as linhas de **Export value** (`5922`, `1000 USD`) de todos os países exportadores e de todos os produtos em `2000–2023` (agrupadas nos 4 blocos de 6 anos).
3. O top 5 é "na unidade do produto": que campo garante que comparam toneladas com toneladas e cabeças com cabeças?
   - **Proposta:** `unit` (e `element_code`), que separa `t`, cabeças (`An`/`1000 An` convertidas em D7) e `1000 USD`.
4. O parceiro (destino) interessa para esta pergunta?
   - **Proposta:** **não** (`partner_code` e `partner` removidos, pois o total exportado soma todos os destinos).

Notas (`mppc-dev`):

- Volume de leitura: **muitas** linhas (todas as exportações mundiais de 2000–2023 — cerca de 24 dos 39 anos, mas de todos os países e produtos; no modelo B2 lê todos os documentos com `sentido: "Export"` que tenham anos em 2000–2023).

---

## Parte 5 — P3 · Exportações russas segundo os parceiros

> **Para onde foram as exportações agrícolas russas depois de 2022, segundo as declarações dos parceiros?**

Definições ainda por decidir (`DECISOES.md`): períodos de comparação; tratamento de parceiros que deixam de declarar.

| Campo | Fixo? (valor) | Varia? | Precisa? | Porquê |
|---|---|---|---|---|
| `reporter_code` | | ✔ | sim | são os países parceiros que declaram importar da Rússia (os destinos das exportações russas) |
| `reporter` | | ✔ | sim | nome do país destino para apresentar os resultados (via coleção de referência, D8) |
| `partner_code` | 185 (Russian Federation) | | sim | filtro principal: a Rússia aparece como parceiro (origem) porque não declara em 2022–2024 |
| `partner` | | | não | fixo na Rússia (`185`), já se conhece o nome |
| `item_code` | | ✔ | sim | permite agregar no total ou decompor por produto agrícola |
| `item_cpc_raw` | | | não | não é necessário nesta proposta |
| `item` | | ✔ | talvez | nome do produto se os resultados forem apresentados por produto (via coleção de referência, D8) |
| `element` | Import (quantity e value) | ✔ | sim | apenas Import (declarações dos parceiros sobre o que receberam da Rússia); valor + quantidade |
| `element_code` | 5607, 5608, 5609, 5610, 5622 | ✔ | sim | códigos de Import (valor + quantidades nas respetivas unidades) |
| `year` | | ✔ | sim | compara antes vs. depois de 2022 usando sempre declarações dos parceiros (evitando 2024 incompleto) |
| `unit` | | ✔ | sim | separa `1000 USD` (valor, em base CIF) das unidades de quantidade (`t`, cabeças, etc.) |
| `value` | | | sim | valores e quantidades importados da Rússia por cada parceiro |
| `flag` | | ✔ | sim | relevante para Veracidade: como a Rússia não declarou em 2022–2024, importa verificar se os dados dos parceiros são oficiais (`A`) ou estimados/imputados (`E`/`I`) |

Perguntas-guia:
1. A Rússia não declara em 2022–2024. Em que campo aparece a Rússia nas linhas de que precisam?
   - **Proposta:** em **`partner_code = 185`** (os parceiros é que aparecem em `reporter_code`).
2. Então que `element` usam — e que consequência tem isso nos valores (CIF/FOB)?
   - **Proposta:** apenas **Import** (valor + quantidade; nunca Export). Consequência: os valores ficam em base **CIF** (incluem frete e seguro).
3. Para comparar com antes de 2022, usam as declarações da própria Rússia (até 2021) ou as dos parceiros em todos os anos? Porquê? (Pensem em comparar "maçãs com maçãs".)
   - **Proposta:** declarações de **Import dos parceiros em todos os anos** (antes e depois de 2022), para comparar sempre os mesmos dados na mesma base (CIF com CIF).
4. A `flag` dos parceiros interessa aqui?
   - **Proposta:** **sim** — aqui a Veracidade ganha peso especial, pois a Rússia não declarou e não se deve confundir dados oficiais com estimativas sem o assinalar/filtrar.

Notas (`mppc-dev`):

- Volume de leitura: **poucas** linhas (filtra por um único `partner_code = 185` e um único sentido `Import`).

---

## Parte 6 — Comparação e conclusão para o modelo de documentos e índices

| Pergunta | Filtro principal (fixo) | O que varia / se agrupa | Linhas lidas (poucas / muitas / quase todas) |
|---|---|---|---|
| P1 | `sentido = Export` | `reporter_code`, `item_code`, `year` (+ `partner_code` na proposta) | muitas (~metade da coleção) |
| P2 | `sentido = Export`, `year` em `2000–2023` | `reporter_code`, `item_code`, blocos de 6 anos | muitas |
| P3 | `sentido = Import`, `partner_code = 185` | `reporter_code`, `item_code`, `year`, `flag` | poucas |

1. As três perguntas filtram pelo **mesmo** campo, ou por campos diferentes? O que isso diz sobre os índices (no modelo B2 já decidido em D5)?
   - **Proposta (explicação do tutor, confirmada por `mppc-dev`):** têm apenas `sentido` em comum, mas padrões de acesso e seletividade distintos: P1 é agregação global (`Export`, todos os países/anos); P2 agrega por país e produto num intervalo de anos (`2000–2023`); P3 filtra diretamente por um único parceiro (`partner_code = 185`, `Import`). Por isso não basta um único índice — a P3 beneficia de um índice seletivo em `sentido + partner_code`, enquanto P1/P2 leem fatias grandes.
2. Alguma pergunta precisa de quantidade **e** valor do mesmo fluxo ao mesmo tempo? Isso reforça a escolha do modelo B2 (D5)?
   - **Proposta (explicação do tutor, confirmada por `mppc-dev`):** **sim** — nas propostas acima, P1, P2 e P3 usam quantidade e valor em simultâneo. Isto reforça claramente o modelo **B2** (3,3 M docs): ao contrário de A (52,4 M) e B1 (6,6 M), que separam quantidade e valor em documentos diferentes, B2 traz ambos no mesmo documento e na mesma entrada de ano, reduzindo leituras e evitando junções.
3. Que **índices** propões criar na coleção principal (B2) para suportar P1, P2 e P3 — e porquê?
   - **Proposta do tutor, confirmada por `mppc-dev`** (criar índices onde justificam, tendo em conta o custo em RAM/escritas):
     1. `{ reporter_code: 1, partner_code: 1, item_code: 1, sentido: 1 }` (`unique: true`) — chave natural única de B2; impede duplicados, acelera *upserts* na carga incremental (D2) e suporta consultas por declarante (`reporter_code`).
     2. `{ sentido: 1, partner_code: 1 }` — índice seletivo para a **P3** (`Import` + `partner_code = 185`, 1 país em 220), reduzindo drasticamente os documentos lidos (e útil para o teste `explain()` da T5.3).
     3. `{ sentido: 1, item_code: 1 }` — suporta consultas filtradas ou agrupadas por produto dentro de um sentido (útil em **P2** e exploração por item). *(Evita-se para já índice multikey em `anos.year` pelo maior custo em RAM, a reavaliar se necessário nos testes da Fase 1/2.)*

Conclusão (`mppc-dev`):

- As fichas P1–P3 confirmam o modelo **B2** (D5) como coleção principal e motivam 3 índices específicos na coleção principal (chave única, `sentido + partner_code` para P3, e `sentido + item_code` para P2/consultas por produto).
- Pontos em aberto para discutir na comparação com o `AlexandreAlface`: necessidade de `partner_code` e nomes na P1; tratamento de 2024 na P1; e inclusão ou não do 3.º índice (`sentido + item_code`) face ao custo de memória.
