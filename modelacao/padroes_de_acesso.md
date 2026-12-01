# Ficha de trabalho — campos do dataset e padrões de acesso (P1, P2, P3)

Ficheiro para o grupo preencher. Objetivo: para cada pergunta, saber **que campos ficam fixos (filtros), que campos
variam (o que se agrupa/compara) e que campos são precisos** — é daqui que sai o desenho dos documentos MongoDB (D5).

- Estatísticas de cada campo: `resultados/10_dicionario_dados.md`
- Decisões e definições pendentes de cada pergunta: `DECISOES.md` (D1)
- Quando uma resposta desta ficha se tornar decisão, passa para o `DECISOES.md`.

---

## Parte 1 — Guia dos campos (o que é cada um, para escolher com base)

### Uma linha real, para ter um exemplo

| reporter | partner | item | element | year | unit | value | flag |
|---|---|---|---|---|---|---|---|
| Afghanistan | Argentina | Cake, oilseeds nes | Import quantity | 2017 | t | 463.11 | A |
| Afghanistan | Argentina | Cake, oilseeds nes | Import value | 2017 | 1000 USD | 85 | A |

Leitura: *"O Afeganistão declarou que, em 2017, importou da Argentina 463,11 toneladas de bagaço de oleaginosas,
no valor de 85 mil USD; é um número oficial."* Cada linha é **um só número**: a quantidade e o valor do mesmo
fluxo estão em **linhas diferentes**.

### Como estes dados ficariam em documentos MongoDB — os modelos em discussão (D5)

Todos os números abaixo são **reais** (tirados do Parquet). Nenhum modelo está escolhido: são para comparar.
Nomes dos campos, tipos, limpeza do apóstrofo e o `_id` também são decisões em aberto — aqui usam-se os nomes do Parquet
e omite-se o `_id`.

Série completa deste fluxo nos dados: o Afeganistão declarou importações deste produto da Argentina só em **2017** e
**2019**. A Argentina **não declarou** nenhuma exportação deste produto para o Afeganistão.

#### Modelo A — um documento por observação (uma linha do CSV = um documento; 52.410.630 documentos)

```json
{ "reporter_code": 2, "reporter": "Afghanistan",
  "partner_code": 9,  "partner": "Argentina",
  "item_code": 341,   "item_cpc": "21910.90", "item": "Cake, oilseeds nes",
  "element_code": 5610, "element": "Import quantity",
  "year": 2017, "unit": "t", "value": 463.11, "flag": "A" }

{ "reporter_code": 2, "reporter": "Afghanistan",
  "partner_code": 9,  "partner": "Argentina",
  "item_code": 341,   "item_cpc": "21910.90", "item": "Cake, oilseeds nes",
  "element_code": 5622, "element": "Import value",
  "year": 2017, "unit": "1000 USD", "value": 85, "flag": "A" }
```
(+ mais 2 documentos iguais para 2019)

#### Modelo B1 — um documento por série: declarante + parceiro + produto + **elemento** (6.640.547 documentos)

```json
{ "reporter_code": 2, "reporter": "Afghanistan",
  "partner_code": 9,  "partner": "Argentina",
  "item_code": 341,   "item": "Cake, oilseeds nes",
  "element": "Import quantity", "unit": "t",
  "anos": [ { "year": 2017, "value": 463.11,  "flag": "A" },
            { "year": 2019, "value": 1192.62, "flag": "A" } ] }

{ "reporter_code": 2, "reporter": "Afghanistan",
  "partner_code": 9,  "partner": "Argentina",
  "item_code": 341,   "item": "Cake, oilseeds nes",
  "element": "Import value", "unit": "1000 USD",
  "anos": [ { "year": 2017, "value": 85,  "flag": "A" },
            { "year": 2019, "value": 217, "flag": "A" } ] }
```

#### Modelo B2 — um documento por série: declarante + parceiro + produto + **sentido** (quantidade e valor juntos; nº de documentos por medir)

```json
{ "reporter_code": 2, "reporter": "Afghanistan",
  "partner_code": 9,  "partner": "Argentina",
  "item_code": 341,   "item": "Cake, oilseeds nes",
  "sentido": "Import",
  "anos": [ { "year": 2017, "quantidade": { "value": 463.11,  "unit": "t", "flag": "A" },
                            "valor":      { "value": 85,      "unit": "1000 USD", "flag": "A" } },
            { "year": 2019, "quantidade": { "value": 1192.62, "unit": "t", "flag": "A" },
                            "valor":      { "value": 217,     "unit": "1000 USD", "flag": "A" } } ] }
```

#### Modelo C — um documento por fluxo bilateral: exportador + importador + produto + ano, com as **duas declarações** (nº de documentos por medir)

Exemplo 1 — os dois lados declararam (vinho, Portugal → Espanha, 2023):

```json
{ "exportador_code": 174, "exportador": "Portugal",
  "importador_code": 203, "importador": "Spain",
  "item_code": 564, "item": "Wine", "year": 2023,
  "declarado_pelo_exportador": { "quantidade_t": 10254.58, "valor_1000usd": 22785, "flag": "A" },
  "declarado_pelo_importador": { "quantidade_t": 6591.28,  "valor_1000usd": 18967, "flag": "A" } }
```

Exemplo 2 — só um lado declarou (o caso do Afeganistão, 2017):

```json
{ "exportador_code": 9, "exportador": "Argentina",
  "importador_code": 2, "importador": "Afghanistan",
  "item_code": 341, "item": "Cake, oilseeds nes", "year": 2017,
  "declarado_pelo_exportador": null,
  "declarado_pelo_importador": { "quantidade_t": 463.11, "valor_1000usd": 85, "flag": "A" } }
```

#### Perguntas para analisar os modelos

1. Quando chega um **ano novo** de dados, o que acontece em cada modelo: inserem-se documentos novos ou atualizam-se
   documentos existentes? Qual destes casos serve melhor a vossa proposta para a **Velocidade** (D2)?
2. Em que modelo uma pergunta que precise de **quantidade e valor juntos** (ex.: valor unitário USD/t) fica mais simples?
3. Em que modelo as **duas declarações do mesmo fluxo** (ex.: P3, Veracidade) se comparam sem juntar documentos?
4. No modelo C, como representariam os 101.842 fluxos com quantidade em **duas unidades** (t e cabeças)?
5. Nomes como `"Afghanistan"` repetem-se em milhões de documentos. Embeber o nome ou guardar só o código e ter uma
   coleção de países à parte? O que ganham e perdem?
6. No vinho 2023, a Espanha declara **importar** de Portugal 6.591 t / 18.967 mil USD (CIF), e Portugal declara
   **exportar** para Espanha 10.255 t / 22.785 mil USD (FOB). O TM_e.pdf diz que, *com quantidades iguais*, o valor
   CIF devia ser maior — mas aqui até as quantidades diferem. Que modelo torna este tipo de verificação mais fácil?
7. Qual destes modelos serve melhor **cada uma** das vossas perguntas (P1, P2, P3)? Algum penaliza alguma?

#### Respostas do grupo — v1 (2026-12-01) e comentários do tutor (IA)

| # | Resposta do grupo | Comentário do tutor | Estado |
|---|---|---|---|
| 1 | Inserem-se documentos novos; vantagem de ter várias fontes temporais. | Só é verdade em **A** e **C**. Em **B1/B2** um ano novo **atualiza** documentos existentes (acrescenta um ano à série). Em **C**, o primeiro lado a declarar cria o documento e o segundo lado, se declarar mais tarde, **atualiza-o**. O que querem dizer com "várias fontes temporais"? | rever: responder modelo a modelo |
| 2 | Modelo C (exemplo 1). | Certo — e também **B2**. Em A e B1 a quantidade e o valor estão em documentos diferentes. | ✔ (C e B2) |
| 3 | Modelo B2. | Não: em B2 cada documento pertence a **um** declarante — o "PT exporta para ES" e o "ES importa de PT" são dois documentos. Só em **C** as duas declarações estão no mesmo documento. | corrigido: C |
| 4 | Guardar as duas unidades. | Concordo com a ideia, mas como fica no JSON? No exemplo C o campo chama-se `quantidade_t` — onde entram as cabeças? Escrever o excerto. | rever: escrever o JSON |
| 5 | Só o código + coleção de países à parte; mais rápido, documentos menores. | Medido (`resultados/11_custo_nomes.txt`): no modelo A os nomes somam ~2,4 GiB (49,4 bytes/linha) vs ~15 KB em coleções à parte. Mas "mais rápido" não é garantido: os gráficos precisam dos nomes → `$lookup` em cada consulta. Há um meio-termo documentado pelo MongoDB (*Extended Reference pattern*, fonte G1 em `docs/fontes/REFERENCIAS.md`) — ler e citar. E se a FAO mudar um nome, quantos documentos têm de atualizar em cada opção? | rever: pesar os dois lados |
| 6 | C (ex. 1) para um ano; B2 se for ao longo dos anos. | Bom raciocínio. Para a diferença ao longo dos anos: B2 lê **2** documentos (um por lado, com todos os anos) mas tem de os alinhar; C lê **~24** documentos (um por ano) já emparelhados. | ✔ — registar o trade-off |
| 7 | B2 e C (ex. 1). | Falta dizer **qual serve cada pergunta** (P1, P2, P3) e porquê. E: têm de escolher **um** só modelo, ou podem ter duas coleções? O que custa ter os mesmos dados duas vezes (espaço, manter as duas iguais quando chega um ano novo → liga à D4, CAP/BASE)? | rever: uma linha por pergunta |

#### Respostas do grupo — v2 (2026-12-01) e comentários do tutor (IA)

Medido (`resultados/12_tamanho_modelos.txt`): **B2 = 3.319.673 documentos** (7,93 anos em média, máx. 39 — longe dos
16 MB); **C = 18.740.781 documentos**, dos quais só **40,2%** têm os dois lados declarados (29,4% só o exportador,
30,4% só o importador).

| # | Resposta do grupo | Comentário do tutor | Estado |
|---|---|---|---|
| 1 | Em C, se o outro lado declarar mais tarde, atualiza-se. | Certo para C. Completo: **A** = insere; **B1/B2** = atualiza (acrescenta o ano à série; insere só se a série for nova); **C** = insere e depois atualiza quando chega o 2.º lado. Com B2, os eventos de um ano novo nos Change Streams (D2) são sobretudo *updates*. | ✔ |
| 4 | Acrescentar um campo para a outra unidade. | Proposta do tutor (a confirmar): em cada ano, `quantidade: { t, cabecas }`, convertendo `1000 An` × 1000 para cabeças e mantendo `No` (abelhas) num campo próprio. A conversão é um passo de **preparação dos dados** a registar. | ✔ decidida (D7) |
| 5 | Pedem ao tutor a melhor forma (grupo sem experiência). | Proposta do tutor (a confirmar): **só códigos nos documentos de dados; nomes, M49 e CPC em coleções de referência** (`paises`, `produtos`); os nomes juntam-se **no fim** das agregações com `$lookup`, quando já só há poucas linhas (ex.: top 5 → 5 junções). Alternativa: *Extended Reference* [G1] (código + nome copiado) — dispensável porque as perguntas só precisam dos nomes no resultado final. | ✔ decidida (D8) |
| 6 | Registar o trade-off; talvez um documento/coleção para cada tipo de uso. | Registado. Ver 7. | ✔ |
| 7 | B2 para P1–P3; C quando necessário. | Certo. P1: B2 com um só sentido. P2: B2 com sentido Export (todos os exportadores). P3: B2 com sentido Import e **parceiro = Rússia** — não precisa de C. C só é precisa para comparar as duas declarações (Veracidade). Falta decidir: C como **coleção própria** (gerada a partir de B2 após cada carga, ex.: `$merge`) ou **calculada quando é precisa**? Se for coleção, enquanto não é regenerada fica desatualizada face a B2 → é um exemplo de *soft state* / consistência eventual (D4). | ✔ decidida: opção (a) (D5) |

### Quem declara

**1. `reporter_code` — código do país declarante.** O país que enviou o número à FAO; é ele que "conta a história".
Numa linha de *Import* é o comprador; numa de *Export* é o vendedor. 195 países.
- Usar para: filtrar ou agrupar por país; é o **identificador** do país (estável).
- Armadilha: um país que não declara (ex.: Rússia 2022–2024) **nunca aparece aqui** nesses anos — só aparece
  como parceiro de outros.

**2. `reporter_m49_raw` — código M49 (ONU) do declarante.** O mesmo país noutra codificação, com apóstrofo (`'004`).
- Usar para: só se cruzarem com dados de outras fontes da ONU. Para as perguntas atuais, provavelmente dispensável.

**3. `reporter` — nome do declarante.** Para gráficos e tabelas legíveis.
- Armadilha: não usar como identificador (há diferenças de pontuação face à tabela de códigos).

### Com quem

**4. `partner_code` — código do país parceiro.** O outro lado do comércio, **segundo o declarante**:
numa linha de *Export* é o destino; numa de *Import* é a origem. 220 países (inclui os 26 que nunca declaram).

**5. `partner_m49_raw`** e **6. `partner`** — como 2 e 3, mas para o parceiro.

### O quê

**7. `item_code` — código do produto.** 558 produtos; 1 código = 1 nome = 1 CPC.
- Armadilha: o mesmo bem aparece em várias formas (o arroz tem 6 códigos; trigo e farinha de trigo são diferentes).
  Definir um conjunto de produtos é uma decisão a registar.

**8. `item_cpc_raw` — código CPC (classificação de produtos da ONU).** É **hierárquico**: os primeiros dígitos dão o
grupo. Ex. medido: os cereais em grão começam por `011` (trigo `0111`, milho `0112`, arroz `0113`, cevada `0115`…).
- Usar para: agrupar produtos por família com um critério citável (confirmar na documentação da CPC).
- Armadilha: 23 produtos têm códigos `F…` (códigos FAO sem CPC oficial) e não seguem a hierarquia.

**9. `item` — nome do produto** (inglês). Para leitura humana.

### Que medida

**10. `element_code` — código do elemento.** Junta três coisas num número: sentido (import/export), medida
(quantidade/valor) e, na quantidade, a unidade (5610 = Import quantity em t; 5608 = em cabeças).
- Armadilha: há 4 códigos de quantidade por sentido. Filtrar por `element` + `unit` costuma ser mais claro.

**11. `element` — o que o número mede:** *Import quantity*, *Import value*, *Export quantity*, *Export value*.
- **Escolha importante:** *Import* = declarado pelo importador, valores **CIF** (com transporte e seguro);
  *Export* = declarado pelo exportador, valores **FOB** (sem) [TM_e.pdf]. O mesmo fluxo pode estar nos dois lados
  com números diferentes — **somar os dois conta a dobrar**.

### Quando

**12. `year_code`** — igual ao `year` em todas as linhas. Dispensável.

**13. `year` — ano a que o comércio se refere** (1986–2024). Não é o ano de publicação.
- Armadilha: 2024 está incompleto (menos países declararam) — comparações com 2024 enganam.

### O número

**14. `unit` — unidade do número:** `t` (toneladas), `An` (cabeças), `1000 An` (milhares de cabeças),
`No` (número, só abelhas), `1000 USD` (milhares de dólares).
- Armadilha: nunca somar números de unidades diferentes. `1000 USD`: o valor 85 = 85 000 USD. Sem ajuste à inflação.

**15. `value` — o número em si.** Sem negativos; **12,3% das linhas são zero** (zero explícito).
- Armadilha: **ausência de linha ≠ zero** — pode ser comércio nulo ou simplesmente não declarado.

### Qualidade

**16. `flag` — de onde vem o número:** A = oficial (98,7%); E = estimado; I = imputado por uma agência recetora;
X = de organização externa.
- Usar para: filtrar só oficiais, ou mostrar a qualidade (Veracidade).

---

## Parte 2 — Exemplo resolvido (não é uma das nossas perguntas)

> "Para que países exportou Portugal vinho em 2023, e quanto (em valor)?"

| Campo | Fixo? (valor) | Varia? | Precisa? | Porquê |
|---|---|---|---|---|
| `reporter_code` | 174 (Portugal) | | sim | filtro: quem exporta |
| `partner_code` | | ✔ | sim | uma linha por destino |
| `partner` | | | sim | nome para a tabela/gráfico |
| `item_code` | 564 (Wine) | | sim | filtro |
| `element` | Export value | | sim | filtro: sentido e medida |
| `year` | 2023 | | sim | filtro |
| `unit` | 1000 USD | | sim | para ler o número |
| `value` | | | sim | o número a mostrar |
| `flag` | | | talvez | indicar a qualidade |
| restantes | | | não | — |

Conclusão do exemplo: filtro em declarante + produto + elemento + ano; resultado = lista de parceiros.

---

## Parte 3 — P1 · Pandemia

> **Qual foi o impacto da pandemia de 2020 no comércio alimentar e quanto tempo demorou a recuperação?**

Definições ainda por decidir (`DECISOES.md`): painel constante de países? valor ou quantidade? o que é
"recuperar"? limite em 2023?

| Campo | Fixo? (valor) | Varia? | Precisa? | Porquê |
|---|---|---|---|---|
| `reporter_code` | | | | |
| `reporter` | | | | |
| `partner_code` | | | | |
| `partner` | | | | |
| `item_code` | | | | |
| `item_cpc_raw` | | | | |
| `item` | | | | |
| `element` | | | | |
| `element_code` | | | | |
| `year` | | | | |
| `unit` | | | | |
| `value` | | | | |
| `flag` | | | | |

Perguntas-guia:
1. "Comércio alimentar" = todos os 558 produtos ou um subconjunto? Se subconjunto, com que campo e critério o filtram?
2. Usam *Import* ou *Export*? Porquê? (Não os dois somados.)
3. Para um "painel constante", que campo vos diz quem declarou em todos os anos?
4. Quantas linhas, aproximadamente, esta pergunta tem de ler — poucas ou quase todas?

Notas do grupo:

-

---

## Parte 4 — P2 · Nichos de Portugal

> **Em que produtos agrícolas entrou ou saiu Portugal do top 5 mundial de exportadores entre 2000 e 2023?**
> Nicho = top 5 mundial (em quantidade, na unidade do produto) **e** RCA > 1 (em valor); 4 blocos de 6 anos;
> dimensão do mercado mostrada + sensibilidade 0/10/50/100 M USD.

| Campo | Fixo? (valor) | Varia? | Precisa? | Porquê |
|---|---|---|---|---|
| `reporter_code` | | | | |
| `reporter` | | | | |
| `partner_code` | | | | |
| `partner` | | | | |
| `item_code` | | | | |
| `item_cpc_raw` | | | | |
| `item` | | | | |
| `element` | | | | |
| `element_code` | | | | |
| `year` | | | | |
| `unit` | | | | |
| `value` | | | | |
| `flag` | | | | |

Perguntas-guia:
1. Para o top 5 e o RCA precisam só das linhas de Portugal, ou das de **todos** os exportadores? Então, o declarante
   é fixo ou varia?
2. O RCA usa o total exportado por Portugal e o total mundial. Que linhas entram nesses totais?
3. O top 5 é "na unidade do produto": que campo garante que comparam toneladas com toneladas e cabeças com cabeças?
4. O parceiro (destino) interessa para esta pergunta?

Notas do grupo:

-

---

## Parte 5 — P3 · Exportações russas segundo os parceiros

> **Para onde foram as exportações agrícolas russas depois de 2022, segundo as declarações dos parceiros?**

Definições ainda por decidir (`DECISOES.md`): períodos de comparação; tratamento de parceiros que deixam de declarar.

| Campo | Fixo? (valor) | Varia? | Precisa? | Porquê |
|---|---|---|---|---|
| `reporter_code` | | | | |
| `reporter` | | | | |
| `partner_code` | | | | |
| `partner` | | | | |
| `item_code` | | | | |
| `item_cpc_raw` | | | | |
| `item` | | | | |
| `element` | | | | |
| `element_code` | | | | |
| `year` | | | | |
| `unit` | | | | |
| `value` | | | | |
| `flag` | | | | |

Perguntas-guia:
1. A Rússia não declara em 2022–2024. Em que campo aparece a Rússia nas linhas de que precisam?
2. Então que `element` usam — e que consequência tem isso nos valores (CIF/FOB)?
3. Para comparar com antes de 2022, usam as declarações da própria Rússia (até 2021) ou as dos parceiros em todos os
   anos? Porquê? (Pensem em comparar "maçãs com maçãs".)
4. A `flag` dos parceiros interessa aqui?

Notas do grupo:

-

---

## Parte 6 — Comparação e conclusão para o modelo de documentos

| Pergunta | Filtro principal (fixo) | O que varia / se agrupa | Linhas lidas (poucas / muitas / quase todas) |
|---|---|---|---|
| P1 | | | |
| P2 | | | |
| P3 | | | |

1. As três perguntas filtram pelo **mesmo** campo, ou por campos diferentes? O que isso diz sobre os índices?
2. Alguma pergunta precisa de quantidade **e** valor do mesmo fluxo ao mesmo tempo? Isso favorece ter os dois no
   mesmo documento?
3. Dos modelos em discussão (por observação · por série · por fluxo bilateral · outro), qual serve melhor as três? Qual
   penaliza qual pergunta?

Conclusão do grupo (vai para a D5 do `DECISOES.md`):

-
