# T3.1 — Proposta de AlexandreAlface: fichas "fixo / varia" (P1, P2, P3, Parte 6)

Feita sem ver a proposta do outro membro. Estrutura copiada das Partes 3–6 de `modelacao/padroes_de_acesso.md`
(guia dos campos: Parte 1 desse ficheiro; estatísticas: `resultados/10_dicionario_dados.md`).
Colunas: **Fixo?** = filtro (com o valor) · **Varia?** = o que se agrupa/compara · **Precisa?** = sim / não / talvez.

---

## Parte 3 — P1 · Pandemia

> **Qual foi o impacto da pandemia de 2020 no comércio alimentar e quanto tempo demorou a recuperação?**

Definições ainda por decidir (`DECISOES.md`): painel constante de países? valor ou quantidade? o que é
"recuperar"? limite em 2023?

| Campo | Fixo? (valor) | Varia? | Precisa? | Porquê |
|---|---|---|---|---|
| `reporter_code` | só os declarantes do painel constante (presentes em todos os anos 2017–2023) | ✔ | sim | painel constante; resultado **por país** |
| `reporter` | | | só no fim | nome para o resultado (`$lookup` no fim, D8) |
| `partner_code` | | | não | somam-se todas as origens de cada importador |
| `partner` | | | não | — |
| `item_code` | subconjunto de produtos (lista tirada da coleção `produtos` pelo prefixo CPC) | | sim | filtro dos documentos B2 (opção a) |
| `item_cpc_raw` | prefixos CPC de "bens essenciais" (**por definir, com fonte**) | | sim | critério do subconjunto |
| `item` | | | só no fim | nome para o resultado (D8) |
| `element` | sentido = Import; medidas: quantidade **e** valor | | sim | Import: a Rússia aparece como parceiro em 2022–2024 (não declara exportações). Os dois: a diferença mostra o efeito dos preços (inflação) |
| `element_code` | | | não | o sentido e a medida já estão no `element` |
| `year` | 2017–2023 | ✔ | sim | base de 3 anos antes de 2020 (tendência) + recuperação; 2024 incompleto |
| `unit` | t (quantidade) e 1000 USD (valor) | | sim | nunca somar unidades diferentes; animais em cabeças ficam fora da soma em t |
| `value` | | | sim | o número que se soma |
| `flag` | (todas) | | talvez | não é filtro: A = 98,74% das linhas; pode servir para mostrar a qualidade |

Perguntas-guia:
1. "Comércio alimentar" = todos os 558 produtos ou um subconjunto? Se subconjunto, com que campo e critério o filtram?
2. Usam *Import* ou *Export*? Porquê? (Não os dois somados.)
3. Para um "painel constante", que campo vos diz quem declarou em todos os anos?
4. Quantas linhas, aproximadamente, esta pergunta tem de ler — poucas ou quase todas?

Notas do grupo:

| # | Resposta (AlexandreAlface, 2026-12-05) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 1 | Subconjunto de "bens essenciais", com o campo hierárquico (CPC). | Falta o critério: que prefixos CPC e com que fonte? Nem todos os 558 produtos são alimentos; 23 códigos `F…` fora da hierarquia. | por fechar |
| 2 | v1: Export ("perceber que países perderam capacidade de exportar"). v2: **Import**. | Export perdia a Rússia em 2022–2024 (não declara; `resultados/05_…`); com Import a Rússia aparece como parceiro. "Perderam capacidade" é causa (choca com D6). Custo do Import: importadores que não declaram ficam de fora. | ✔ Import — escrever o porquê |
| 3 | v1: `partner_code`. v2: **`reporter_code`** (+ ano). | `partner_code` apanha países que não declararam (ex.: Rússia em 2022). Painel constante = declarantes presentes em todos os anos do período. | ✔ |
| 4 | Fatia grande → o índice perde utilidade. Anos **2017–2023**, só Import. ~2,1–2,2 M linhas/ano (todos os elementos, `resultados/02_por_ano.csv`). | No B2 o ano está **dentro** do documento: um filtro de anos não escolhe documentos, só partes de cada um (**corrigido na Parte 6**). Filtro ao nível do documento = `sentido` (+ produtos, se for subconjunto). | ✔ — confirmar na tabela |
| 5 | Porquê 2017: uma base antes da pandemia ajuda a entender as tendências que os países já seguiam. | Bom argumento: compara-se com uma tendência, não com um só ano (2019 sozinho podia ser atípico). | ✔ |
| 6 | Tabela (v1): `reporter_code` varia; `partner_code` não é preciso; `element` fixo = Import. | `reporter_code` é também filtro (só os declarantes do painel). `element` → no B2 é o campo `sentido` = Import; quantidade vs valor fica para a T3.2 (Fase 2). Faltam produto, ano, unidade, valor e flag. | em curso |
| 7 | `year` filtro e varia; `unit` fixo = t; `value` precisa. | `year` ✔. `unit` = t é, na prática, escolher **quantidade** (contradiz "medida por decidir") e deixa de fora os animais em cabeças; somar t de produtos diferentes mistura bens pesados e leves. Valor (1000 USD) soma entre produtos, mas tem efeito de preço (USD nominais). `value` ✔. | em curso |
| 8 | "Com o valor vê-se a inflação"; produto = subconjunto CPC (fixo); `flag` = todos. | Produto ✔ (prefixos e fonte por definir — ligar à resposta 1). `flag` todos: não é filtro; justificar (A = 98,74%). Ambíguo: o valor é rejeitado por causa da inflação, ou usam-se os dois (diferença = efeito de preço)? Nomes por responder. | em curso |
| 9 | (b) os dois — quantidade e valor; nomes só no resultado final; resultado **por país**; filtro por CPC com a **opção (a)**: buscar a lista de `item_code` à coleção `produtos` e filtrar o B2 com ela. | ✔ Quantidade e valor no mesmo documento é um argumento a favor do B2 (D5). (a) lê a coleção pequena primeiro (dezenas de KB) em vez de juntar `produtos` a milhões de documentos. Consequência para a Parte 6: o `item_code` é filtro ao nível do documento. | ✔ |

---

## Parte 4 — P2 · Nichos de Portugal

> **Em que produtos agrícolas entrou ou saiu Portugal do top 5 mundial de exportadores entre 2000 e 2023?**
> Nicho = top 5 mundial (em quantidade, na unidade do produto) **e** RCA > 1 (em valor); 4 blocos de 6 anos;
> dimensão do mercado mostrada + sensibilidade 0/10/50/100 M USD.

| Campo | Fixo? (valor) | Varia? | Precisa? | Porquê |
|---|---|---|---|---|
| `reporter_code` | | ✔ | sim | todos os exportadores: o top 5 compara países |
| `reporter` | | | só no fim | nome para o resultado (D8) |
| `partner_code` | | | não | somam-se todos os destinos |
| `partner` | | | não | — |
| `item_code` | | ✔ | sim | top 5 e RCA calculados produto a produto |
| `item_cpc_raw` | | | não | o RCA usa o total de **todos** os produtos agrícolas (D1 v5) |
| `item` | | | só no fim | nome para o resultado (D8) |
| `element` | sentido = Export; medidas: quantidade **e** valor | | sim | Export mantém a D5 e os números declarados por Portugal; quantidade → top 5; valor → RCA e dimensão do mercado |
| `element_code` | | | não | o sentido e a medida já estão no `element` |
| `year` | 2000–2023 | ✔ (4 blocos de 6 anos) | sim | comparação por intervalos (D1 v6) |
| `unit` | fixa **dentro de cada produto** (t; cabeças nos animais vivos) | | sim | o top 5 compara países no mesmo produto (D1 v7) |
| `value` | | | sim | o número que se soma |
| `flag` | (todas) | | talvez | não é filtro, como na P1 |

Perguntas-guia:
1. Para o top 5 e o RCA precisam só das linhas de Portugal, ou das de **todos** os exportadores? Então, o declarante
   é fixo ou varia?
2. O RCA usa o total exportado por Portugal e o total mundial. Que linhas entram nesses totais?
3. O top 5 é "na unidade do produto": que campo garante que comparam toneladas com toneladas e cabeças com cabeças?
4. O parceiro (destino) interessa para esta pergunta?

Notas do grupo:

| # | Resposta (AlexandreAlface, 2026-12-05) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 1 | `reporter_code` varia: todos os exportadores. | ✔ O top 5 precisa de todos. | ✔ |
| 2 | Usar **Import**, como na P1 (por causa da Rússia em 2022–2023). | Contradiz a D5 ("P2: B2 com sentido Export"). Com Import, o exportador é o **`partner_code`** (choca com a resposta 4) e os números de Portugal passam a ser os declarados pelos importadores (CIF; ex.: vinho PT→ES 2023, 10.255 t declaradas por PT vs 6.591 t por ES). O RCA [M2] usa exportações; versão com dados espelhados precisa de justificação. | v2 abaixo |
| 2 (v2) | **Terceira via:** manter **Export** (D5) e medir o problema: assinalar os produtos em que um país que deixou de declarar (ex.: Rússia 2022–2023) estava no top 5 do bloco anterior. Escolhida com dúvidas ("parece uma boa opção"). | Mantém a D5, os números declarados por Portugal (FOB) e o RCA como em [M2]; a falha fica à vista (Veracidade) em vez de escondida. Falta a justificação por palavras próprias. | ✔ — justificar |
| 2 (just.) | "Export mantém a D5 e os números de Portugal." | ✔ | ✔ |
| 5 | Produto **varia** (top 5 e RCA calculados por produto). | ✔ | ✔ |
| 6 | CPC: todos os produtos; medidas: as duas; `year` filtro e varia, 2000–2023; nomes só quando necessário (no fim). | ✔ Todos os produtos → o `item_cpc_raw` não é preciso. `flag` por responder. | ✔ |
| 7 | `flag`: todas. | ✔ Coerente com a P1. | ✔ |
| 3 | `unit` fixo. | Fixo **dentro de cada produto** (t, ou cabeças nos animais vivos — D1 v7), não igual para todos. | ✔ com correção |
| 4 | `partner_code` não é preciso. | Com Export (v2): ✔ não é preciso. | ✔ |

---

## Parte 5 — P3 · Exportações russas segundo os parceiros

> **Para onde foram as exportações agrícolas russas depois de 2022, segundo as declarações dos parceiros?**

Definições ainda por decidir (`DECISOES.md`): períodos de comparação; tratamento de parceiros que deixam de declarar.

| Campo | Fixo? (valor) | Varia? | Precisa? | Porquê |
|---|---|---|---|---|
| `reporter_code` | | ✔ | sim | quem compra = destino das exportações russas |
| `reporter` | | | só no fim | nome para o resultado (D8) |
| `partner_code` | **185** (Russian Federation, `resultados/05_cobertura_brics.txt`) | | sim | a Rússia só aparece como parceiro em 2022–2024 (não declara) |
| `partner` | | | não | é sempre a Rússia |
| `item_code` | (todos os produtos agrícolas) | | sim | não é filtro; agrupar por produto ou não fica para a T3.2 |
| `item_cpc_raw` | | | não | todos os produtos |
| `item` | | | só no fim | nome para o resultado (D8) |
| `element` | sentido = Import; medidas: quantidade **e** valor | | sim | sempre as declarações dos parceiros (CIF), em todos os anos → série comparável |
| `element_code` | | | não | o sentido e a medida já estão no `element` |
| `year` | 2017–2023 | ✔ | sim | base 2017–2021 antes de 2022; 2024 incompleto; períodos exatos na T3.2 (Fase 2) |
| `unit` | 1000 USD (valor); quantidade na unidade de cada produto | | sim | nunca somar unidades diferentes |
| `value` | | | sim | o número que se soma |
| `flag` | (todas) | | talvez | não é filtro, como na P1 e na P2 |

Perguntas-guia:
1. A Rússia não declara em 2022–2024. Em que campo aparece a Rússia nas linhas de que precisam?
2. Então que `element` usam — e que consequência tem isso nos valores (CIF/FOB)?
3. Para comparar com antes de 2022, usam as declarações da própria Rússia (até 2021) ou as dos parceiros em todos os
   anos? Porquê? (Pensem em comparar "maçãs com maçãs".)
4. A `flag` dos parceiros interessa aqui?

Notas do grupo:

| # | Resposta (AlexandreAlface, 2026-12-05) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 1 | A Rússia aparece no **`partner_code`**. | ✔ É o único sítio onde aparece em 2022–2024. | ✔ |
| 2 | Sentido **Import**. | ✔ Falta a consequência nos valores (CIF vs FOB). | em curso |
| 3 | Usar **sempre as declarações dos parceiros** (Import), também antes de 2022. | ✔ Mesma fonte em todos os anos → série comparável ("maçãs com maçãs"); misturar Export russo (FOB) até 2021 com Import dos parceiros (CIF) depois criaria um salto artificial. | ✔ |
| 4 | `reporter_code` **varia**: é quem compra. | ✔ Os destinos das exportações russas são os declarantes. | ✔ |
| 5 | Todos os produtos; quantidade e valor; anos 2017–2023; `flag` todas; nomes no fim. | ✔ Coerente com P1 e P2. | ✔ |

---

## Parte 6 — Comparação e conclusão para o modelo de documentos

| Pergunta | Filtro principal (fixo) | O que varia / se agrupa | Linhas lidas (poucas / muitas / quase todas) |
|---|---|---|---|
| P1 | `sentido` = Import + lista de `item_code` (CPC) | declarante (painel), ano 2017–2023 | **muitos**: até 1.742.699 docs (52,5%), todos os produtos; 1.075.527 com algum ano em 2017–2023 |
| P2 | `sentido` = Export | declarante, produto, ano (4 blocos 2000–2023) | **muitos**: 1.576.974 docs (47,5%); 1.403.953 com algum ano em 2000–2023 |
| P3 | `partner_code` = 185 + `sentido` = Import | declarante (quem compra), ano 2017–2023 | **poucos**: 15.628 docs (0,5%); 10.792 com algum ano em 2017–2023 |

Medido: `resultados/13_documentos_por_filtro.txt` (de 3.319.673 documentos B2).

1. As três perguntas filtram pelo **mesmo** campo, ou por campos diferentes? O que isso diz sobre os índices?
2. Alguma pergunta precisa de quantidade **e** valor do mesmo fluxo ao mesmo tempo? Isso favorece ter os dois no
   mesmo documento?
3. Dos modelos em discussão (por observação · por série · por fluxo bilateral · outro), qual serve melhor as três? Qual
   penaliza qual pergunta?

Observações do tutor (IA) recolhidas nas Partes 3–5, para usar aqui (não são a conclusão):
- P1: filtros ao nível do documento = `sentido` (Import) + lista de `item_code` (da coleção `produtos`, pelo CPC);
  o ano está **dentro** do documento B2 (ver correção abaixo). Lê uma fatia grande.
- P2: único filtro ao nível do documento = `sentido` (Export) → lê 47,5% dos documentos (medido, script 13); um índice ajuda pouco.
- P3: `partner_code` = Rússia é o primeiro filtro que escolhe **poucos** documentos (0,5%, medido, script 13) → é onde um índice faz diferença.
- **Correção do tutor (2026-12-05):** foi dito acima (P1, nota 4) que o ano "não escolhe documentos" no B2. Não é
  exato: um filtro sobre o ano dentro da lista (ex.: `anos.year` entre 2017 e 2023) **exclui os documentos sem
  nenhum ano no intervalo** — na P1, de 1.742.699 para 1.075.527 (script 13). O que o B2 não evita é ler os outros
  anos dos documentos escolhidos. Confirmar no manual do MongoDB (consultas e índices sobre campos de listas) antes
  de usar no relatório.

Conclusão do grupo (vai para a D5 do `DECISOES.md`):

| # | Resposta (AlexandreAlface, 2026-12-05) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 1 | Filtros: P1 `sentido` + `item_code`; P2 `sentido`; P3 `partner_code`. São **filtros diferentes**. | ✔ Na P3 falta o `sentido` (= Import). Falta: o que isso diz sobre os índices; colunas "varia" e "documentos lidos". | em curso |
| 2 | A P3 é a que lê poucos documentos → **índice composto `partner_code` + `sentido`**. | ✔ P1/P2 leem fatias grandes (dedução, a medir). Por decidir: a ordem dos campos no índice; índice para a P1 depende do tamanho do subconjunto de produtos (a medir). | ✔ |
| 3 | Modelos: A e B1 obrigam a juntar dois documentos (quantidade e valor separados); **B2 lê menos**; C não é preciso (nenhuma ficha usa os dois lados do mesmo fluxo). **Conclusão: B2.** | ✔ Confirma a D5 a partir dos padrões de acesso. Custo aceite: o ano está dentro do documento, por isso uma consulta por anos lê o documento inteiro (média 7,93 anos, máx. 39 — `resultados/12_tamanho_modelos.txt`). | ✔ |
| 4 | Índice sobre os anos da lista para a P1: "se reduzir e continuar a responder à questão, vale a pena". | Reduz de 52,5% para ~32% da coleção (script 13) — continua a ser uma fatia grande. Custos: tamanho (uma entrada por ano de cada documento — dedução: ~26 M entradas = 3,32 M docs × 7,93 anos, script 12) e atualização em cada carga anual; e o MongoDB pode preferir ler a coleção toda quando a fatia é grande. Proposta: **candidato**, decidido por medição na T5.3 (`explain` com e sem índice). | candidato — medir na T5.3 |
| 5 | Ordem do índice da P3: consulta futura mais provável = "tudo o que envolve a Rússia, nos dois sentidos"; "a 2 (todas as importações) lê menos documentos". | A 1.ª parte leva a **`partner_code` primeiro** → índice `{partner_code, sentido}`, que serve também a consulta "Rússia nos dois sentidos" (prefixo). A 2.ª parte está trocada: todas as importações = 1.742.699 docs (52,5%); só Import da Rússia = 15.628 (0,5%) — script 13. Regra do prefixo a confirmar no manual do MongoDB. | ✔ com correção |
