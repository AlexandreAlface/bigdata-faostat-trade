# Registo de decisões — Projeto Big Data (FAOSTAT Detailed Trade Matrix)

Cada decisão: o que se decidiu, alternativas consideradas, porquê, evidência (script/resultado), fontes
([IDs] de `docs/fontes/REFERENCIAS.md`) e estado. Uso de IA: `ia/REGISTO_USO_IA.md`.
Estados: **em aberto** · **decidida** · **revista** (nunca apagar uma decisão revista; acrescentar a nova).

---

## D0 — Manter o dataset FAOSTAT TM
- Estado: **decidida** (2026-12-05) — ver "Decisão" no fim desta secção; o resto fica como histórico.
- Alternativas: manter / trocar de dataset
- A favor: Veracidade rica (declarações espelhadas, flags, FOB/CIF), perguntas com valor, dados reais e aprovados pela professora.
- Contra: Velocidade fraca (atualização anual, um só release); Variedade baixa (esquema tabular uniforme).
- Evidência: `resultados/00_inspecao_inicial.txt`
- **Decisão (2026-12-05):** manter o dataset (grupo). A professora aprovou-o com a condição de propor medidas para
  a Velocidade (D2); o trabalho dos scripts 00–12 assenta nele.

## D1 — Perguntas de interesse prioritárias
- Estado: **decidida** (2026-11-30) — versão final no fim desta secção; as anteriores ficam como histórico.
- Porquê importa: são elas que definem os padrões de acesso e, logo, o modelo de documentos.
- Candidatas (2026-11-30): casos de estudo de choques comerciais (ver `resultados/04_viabilidade_casos.txt`)
  e uma pergunta geopolítica.
- Pergunta geopolítica, v1: "quota do comércio agroalimentar intra-BRICS entre 2000 e 2023".
  Fim em 2023 evita 2024 incompleto e o alargamento dos BRICS de 2024. Por definir: denominador,
  composição do grupo, lado da declaração, âmbito de "agroalimentar" (ver `resultados/05_cobertura_brics.txt`).

- Perguntas v2 (2026-11-30), propostas pelo grupo:
  1. Impacto da pandemia de 2020 no comércio alimentar e tempo de recuperação.
  2. Países que dependem de um único fornecedor para importar trigo, arroz ou milho.
  3. Mudança dos fornecedores de trigo e óleo de girassol antes/depois da guerra na Ucrânia (2021 vs 2023–2024).
  4. Uma pergunta geopolítica (por escolher).
  Viabilidade: `resultados/06_viabilidade_perguntas_v2.txt`.
- **Versão final (v3, 2026-11-30)** — juntar 2 e 3; geopolítica = opção B (alternativas: A intra-BRICS, C EUA→China):
  - **P1 Pandemia:** impacto da pandemia de 2020 no comércio alimentar e tempo de recuperação.
    Por definir: painel constante de países, valor vs quantidade, definição de "recuperação", limite em 2023.
  - **P2 Dependência e guerra:** que países importadores dependiam mais do trigo da Rússia e da Ucrânia em 2021,
    e como mudou essa dependência em 2022–2023? Por definir: limiar de dependência, produtos ("trigo" = 15? 16?),
    valor vs quantidade, mínimo de importação.
  - **P3 Rússia (dados espelhados):** para onde foram as exportações agrícolas russas depois de 2022, segundo as
    declarações dos parceiros? Por definir: períodos de comparação, tratamento de parceiros que deixam de declarar.
  - Porquê estas: cobrem três padrões de acesso diferentes (agregação global por ano; importador × produto;
    por parceiro) e ligam-se aos Vs (Valor; Veracidade via dados espelhados).
  - Alterações face às perguntas enviadas à professora: **comunicar-lhe**.
  - **Comunicado à professora** (o grupo confirmou em 2026-12-05 que está feito — T0.1, #1).
- **Revisão v4 (2026-12-01) — P2 substituída** (a dependência do trigo sai; P3 mantém a geopolítica):
  - **P2 Nichos de Portugal:** em que produtos agrícolas entrou ou saiu Portugal do top 5 mundial de
    exportadores entre 2000 e 2023? (opção C; alternativas A — fotografia 2019–2023, B — evolução só dos
    atuais top 5, rejeitada por enviesamento de sobrevivência)
  - Decidido: evolução no tempo; critério fixado antes de escolher produtos (evita escolher a dedo);
    medida em toneladas (escolha do grupo, a rever — ver pendentes).
  - Pendentes: limiar de dimensão do mercado (o de 50 M USD do script 07 é arbitrário); se o RCA de Balassa
    (WITS) complementa o top 5; toneladas vs valor; regra para oscilações anuais no top 5.
  - Cortiça excluída: não existe no dataset (`resultados/07_portugal_exportacoes.txt`).
  - Produção de azeitona excluída: o dataset é de comércio, não de produção (`resultados/08_viabilidade_azeite.txt`).
- **Atualização v5 (2026-12-01) — critérios da P2 decididos pelo grupo:**
  - **Nicho = top 5 mundial de exportadores E RCA > 1.** Top 5 mede o peso no mercado mundial; o RCA de Balassa
    mede a especialização de Portugal [M1, M2]. Alternativa rejeitada: só top 5 (ignora a especialização).
    Variante usada: RCA calculado sobre o total de exportações **agrícolas** (o dataset não tem os restantes bens) —
    declarar no relatório.
  - **Cada medida na sua unidade:** ranking top 5 em **toneladas** (comparação dentro do mesmo produto);
    RCA e limiar de dimensão de mercado em **valor** (somar toneladas de produtos diferentes não faz sentido).
    Alternativas rejeitadas: tudo em toneladas (RCA inviável; faltam quantidades em 318.128 linhas de valor e os
    animais vivos estão em cabeças — `resultados/03_validacao_01_02.txt`); tudo em valor.
  - **Oscilações anuais:** comparar **intervalos de tempo** e verificar se cada produto subiu ou desceu
    (entrou/saiu do critério). Alternativas rejeitadas: ranking ano a ano (ruidoso); médias móveis.
  - Pendentes: duração dos intervalos (2000–2023 = 24 anos); valor do limiar de dimensão de mercado e sua
    justificação; tratamento de produtos em cabeças (animais vivos) no ranking em toneladas.
  - Fontes: `docs/fontes/REFERENCIAS.md` (M1–M5), todas ainda **a ler** — confirmar antes de citar.
- **Atualização v6 (2026-12-01):**
  - **Intervalos: 4 blocos de 6 anos** — 2000–2005, 2006–2011, 2012–2017, 2018–2023. Alternativas rejeitadas:
    6 blocos de 4 anos (mais ruído); só início vs fim (esconde quando se deu a mudança).
  - Fontes M1–M5 lidas pelo grupo (estado "verificada" em `REFERENCIAS.md`).
  - Pendentes: limiar de dimensão de mercado (valor) e justificação; produtos em cabeças no ranking em toneladas.
- **Atualização v7 (2026-12-01) — P2 fechada:**
  - **Animais vivos incluídos, ranking em cabeças** (unidade do próprio produto; o top 5 compara países dentro do
    mesmo produto). Em todos os animais vivos há mais declarantes em cabeças do que em toneladas (ex.: ovinos 137 vs
    115; bovinos 152 vs 132) e pesam 2,48% das exportações agrícolas de Portugal 2000–2023
    (`resultados/09_unidades_animais.txt`). Alternativa rejeitada: excluir — perderia os ovinos, candidato a nicho
    no script 07 (4.º mundial, 6,2% em valor).
  - **Limiar de dimensão de mercado: A + B.** A — sem limiar fixo; cada nicho é apresentado com a dimensão do
    mercado mundial do produto. B — análise de sensibilidade com limiares de 0, 10, 50 e 100 M USD/ano, verificando
    se a lista de nichos muda. Porquê: as fórmulas (top 5, RCA) não exigem limiar; um valor fixo seria arbitrário;
    em mercados pequenos as quotas são instáveis (ex.: azeitonas, mercado mundial de 92 M USD/ano).
    Alternativa rejeitada: um limiar fixo (ex.: 50 M USD do script 07).
- **Atualização v8 (2026-12-05) — P1 em parte definida (T3.1, #13; adianta parte da T3.2, #14):**
  - **Sentido Import** (declarações dos importadores). Alternativa rejeitada: Export (proposta mppc-dev, FOB) — a
    Rússia não declara em 2022–2024 e desapareceria nos anos da recuperação (`resultados/05_cobertura_brics.txt`).
  - **Quantidade e valor**: a diferença entre os dois mostra o efeito dos preços.
  - **Produtos: subconjunto alimentar pelo CPC**, critério e fonte por encontrar. Alternativa rejeitada: os 558
    (proposta mppc-dev) — inclui produtos não alimentares, com quantidades suspeitas (ex.: *Crude organic material
    n.e.c.*, Colômbia 3.570 Mt exportadas em 2004 — `resultados/14_tendencia_pre_pandemia.txt`).
  - **Anos 2016–2023** (base 2016–2019); painel constante = declarantes de Import value em todos esses anos
    (130). Alternativas: 2015 (124 países; base com a queda de −8,3% em valor e +4,7% em toneladas de 2015);
    2017 (135 países; base de 3 anos); 1986–2024 (proposta mppc-dev; 2024 incompleto).
  - Medido, a ter em conta: com todos os produtos e o painel 2010–2023, o total de 2020 **não caiu** (+4,2% em
    valor, +3,7% em toneladas — `14_…`). O impacto mede-se na Fase 2 com o subconjunto.
  - Pendentes (Fase 2, T3.2): prefixos CPC e fonte; definição de "recuperação".

## D2 — Medida para a limitação de Velocidade
- Estado: **decidida** (2026-12-05) — ver "Decisão" no fim desta secção; o resto fica como histórico.
- Estado anterior: em aberto (proposta: ingestão incremental + reprodução cronológica com Change Streams)
- Dúvida: reproduzir por ano de referência ou assumir atraso de publicação (sem fonte)?
- Restrição (2026-12-05): os Change Streams só funcionam em replica set ou sharded cluster [G3, a ler] → na Fase 1
  a D2 é a proposta (desenho); a implementação fica para a Fase 2, quando houver replica set (ver D9).
- **Decisão (2026-12-05)** — T3.3 (#15), propostas paralelas e comparação
  (`modelacao/T3.3_propostas/comparacao.md`); G3 e D3 verificadas:
  - **Problema (medido):** a FAO publica um `full` da TM em dezembro todos os anos desde 2020 (dois em 2020 e em 2023), com `revision` /
    `partial` em alguns anos que mexem também em anos antigos [D3]. O release de 23/12/2025 traz até 2024
    (~1 ano de atraso) e 2024 chega incompleto (117 declarantes vs 152 em 2023, `02_por_ano.csv`).
  - **Ingestão incremental idempotente:** cada release carrega-se por *upsert* sobre a chave única da D10; dentro do
    documento, cada ano é **substituído se existir, acrescentado se não existir** (o mesmo passo serve ano novo e
    revisão; repetir a carga não duplica). Alternativa rejeitada: acrescentar sempre o ano (mppc-dev) — duplica se a
    carga correr duas vezes, e num `full` o carregador não sabe se o ano é novo ou revisto. Medido (script 15):
    2024 altera 941.016 documentos B2 (94,5%) e cria 55.294.
  - **Rastreabilidade (→ T3.5):** `release` e **data de carga em cada ano** da lista `anos` (26.313.458 entradas)
    + coleção **`cargas`** (data, release, documentos criados/alterados, duração). Alternativa rejeitada: `release`
    só no documento (perde a origem dos anos não revistos). A data de carga é precisa porque todos os valores da
    demonstração vêm do mesmo release.
  - **Valores que deixam de vir** num `full` ou removidos por revisão: **mantidos e marcados** (*soft delete*:
    "já não vem no release X"), encontrados pelas entradas que a última carga completa não tocou. Alternativas
    rejeitadas: apagar (perde histórico); adiar para a Fase 2. Ponto levantado por mppc-dev.
  - **Coleção C:** regenera-se **só o que mudou** (2024 = 718.345 de 18.740.781 documentos, 3,8%), escolhido pela
    data de carga; durante a regeneração há mistura → *soft state* (D4). Alternativa rejeitada: reconstruir C
    inteira ao lado e trocar (100% reescrito).
  - **Demonstração:** por **ano de referência**, sem simular datas de atraso. Fase 1: carregar 1986–2023 e fazer
    chegar 2024 (AlexandreAlface). Fase 2: *replay* ano a ano 1986→2024 com medições (débito, latência B2→C,
    `w:1` vs `w:"majority"`) (mppc-dev). Frase de honestidade: *"A demonstração usa dados reais do release de
    23/12/2025 … Não reproduz a história real das publicações da FAO: os anos anteriores já estão nas versões
    revistas em 2025."* (texto completo em `modelacao/T3.3_propostas/AlexandreAlface.md`, secção 4).
  - **Fase 2 — Change Streams** [G3]: um consumidor do B2 regenera C; vantagens face a regenerar no fim da carga:
    C atualizada mais cedo, apanha alterações fora da carga (CRUD), a carga não precisa de conhecer C; *resume
    tokens*. Com uma carga por ano o ganho de rapidez é pequeno. **Alertas de qualidade** (ideia de mppc-dev) como
    ideia da Fase 2, com o critério do valor unitário padrão [M6, a ler] — só assinalar, não corrigir (D6);
    proposta do tutor, confirmada pelo grupo. Nível do teste: o M6 agrega ao parceiro Mundo; **inclinação do grupo:
    bilateral** (adaptação), a decidir na Fase 2 depois de medir os dois níveis (`comparacao.md`, secção 5).
  - **Limitação (dois atrasos):** o atraso da **fonte** (~1 ano, FAO) não muda; a proposta reduz o atraso de
    **ingestão** (publicação → base atualizada), sem recarga completa nem duplicados.

## D3 — Versionamento / revisões
- Estado: **decidida** (2026-12-05) — resolvida pela D2: `release` e data de carga em cada ano + coleção `cargas`;
  valores que deixam de vir ficam marcados (*soft delete*). Nomes e tipos dos campos: T3.5.
- Estado anterior: em aberto.
- Problema: só existe um release; não se podem inventar revisões. Mantém-se: as revisões citam-se da fonte D3,
  não se demonstram com os nossos dados.

## D4 — CAP/BASE durante cargas incrementais
- Estado: **em aberto**
- Dúvida: é aceitável ler dados misturados de dois releases? Efeito de cada documento saber o seu release.
- Exemplo real de *soft state* já decidido: a coleção derivada C fica desatualizada face a B2 até ser regenerada após cada carga (D5).
  (a) troca frescura por velocidade; (b) troca velocidade por frescura — escolhida (a), ver argumento na D5.
- Contributo da T3.3 (2026-12-05, D2): durante uma carga, B2 tem documentos com e sem o ano novo, e durante a
  regeneração parcial C também — aceite pelo grupo como consistência eventual (BASE), porque os dados mudam uma
  vez por ano. Cada valor sabe o seu release e data de carga. Termo corrigido: é BASE, não CAP. Fecha na T4.1.

## D5 — Granularidade do documento
- Estado: **decidida** (2026-12-01) — ver "Decisão" no fim desta secção; o histórico fica abaixo.
- Alternativas: por observação (52 M) · por série (6,6 M) · por fluxo bilateral · outros agrupamentos
- Depende de: D1, análises de unicidade da chave, ordem do ficheiro e tamanhos.
- **Em análise (2026-12-01)** — ficha `modelacao/padroes_de_acesso.md`, respostas v1/v2:
  - Medido (`resultados/12_tamanho_modelos.txt`): A = 52.410.630 docs; B1 = 6.640.547; **B2 = 3.319.673** (7,93 anos
    em média, máx. 39); **C = 18.740.781** (40,2% com os dois lados declarados).
  - Inclinação do grupo: **B2 como coleção principal** (serve P1, P2 e P3); **C só para a Veracidade**
    (comparar as duas declarações do mesmo fluxo). Trade-off registado: B2 lê 2 documentos por fluxo ao longo dos
    anos mas tem de os alinhar; C lê 1 documento por ano já emparelhado.
  - Por confirmar: C como coleção própria (derivada de B2) ou calculada a pedido; representação das duas unidades
    de quantidade; nomes só em coleções de referência (proposta do tutor, a confirmar pelo grupo).
- **Decisão (2026-12-01):**
  - **Coleção principal = modelo B2:** um documento por declarante + parceiro + produto + sentido (Import/Export),
    com a quantidade e o valor de cada ano dentro do documento (3.319.673 documentos; máx. 39 anos por documento).
    Serve as três perguntas: P1 (um só sentido, todos os documentos), P2 (sentido Export, todos os exportadores),
    P3 (sentido Import, parceiro = Rússia).
  - **Coleção derivada = modelo C (opção a):** um documento por fluxo exportador + importador + produto + ano com as
    duas declarações, **gerada a partir de B2 depois de cada carga** (ex.: aggregation pipeline com `$merge`).
    Usada para a Veracidade (só 40,2% dos fluxos têm os dois lados declarados).
  - Alternativa rejeitada para C — **opção b, calcular a pedido:** em cada consulta, uma agregação sobre B2 emparelha as
    declarações de exportação e de importação. Está sempre atualizada (sem atraso face a B2), mas cada consulta
    repete um trabalho pesado sobre os 3,3 M documentos e não fica nada guardado.
    Porquê (a): as comparações da Veracidade são consultadas muitas vezes e os dados só mudam quando chega uma carga
    nova; vale a pena calcular uma vez e guardar. Custo aceite: entre a carga em B2 e a regeneração de C, C está
    desatualizada → **soft state / consistência eventual (BASE)** — usar como exemplo na D4.
  - Modelos rejeitados como coleção principal: A (52 M documentos; quantidade e valor separados); B1 (quantidade e
    valor em documentos diferentes).
  - **Argumento CAP/BASE para o relatório:** a opção (a) troca **frescura por velocidade**; a opção (b) troca
    **velocidade por frescura**. Escolheu-se (a) porque os dados só mudam quando chega uma carga nova (uma vez por
    ano), e um atraso de horas na regeneração de C não muda as conclusões. É um caso real de *soft state* /
    consistência eventual no próprio sistema, não um exemplo teórico.

## D6 — Natureza das conclusões: só factos, sem causas
- Estado: **decidida** (2026-11-30)
- Decisão: o relatório constata factos medidos (ex.: "a quota passou de X para Y"); não atribui causas.
- Porquê: os dados mostram fluxos de comércio, não os motivos; a atribuição causal exigiria outros dados e métodos.
- Consequência: acontecimentos (pandemia, guerra, tarifas) servem para delimitar períodos de comparação, não como explicação.

## D7 — Representação da quantidade (duas unidades)
- Estado: **decidida** (2026-12-01)
- Decisão: em cada ano do documento, `quantidade: { t, cabecas }` e `valor_1000usd`; valores em `1000 An` são
  multiplicados por 1000 e guardados em cabeças; o produto Bees (unidade `No`) fica num campo próprio.
- Porquê: 101.842 fluxos têm quantidade em toneladas **e** em cabeças (`resultados/03_validacao_01_02.txt`);
  um só campo `quantidade_t` perdia as cabeças. Uma unidade única para cabeças permite somar e comparar.
- Alternativa rejeitada: lista `[{valor, unidade}]` com as unidades originais (mais fiel ao CSV, mais difícil de
  consultar e somar).
- Consequência: a conversão `1000 An` → cabeças é um passo da **preparação dos dados** (descrever no relatório).

## D8 — Nomes de países e produtos: referenciar, não embeber
- Estado: **decidida** (2026-12-01)
- Decisão: os documentos de dados guardam **só os códigos** (país, produto); nomes, M49 e CPC ficam em coleções de
  referência (`paises`, `produtos`). Os nomes juntam-se **no fim** das agregações com `$lookup`.
- Porquê:
  1. A junção é barata porque acontece depois de agregar: as perguntas reduzem milhões de documentos a poucos
     resultados (ex.: top 5 → 5 junções), e as coleções de referência são minúsculas (~15 KB de nomes no total).
  2. Documentos menores: os nomes repetidos custariam até ~2,4 GiB de texto no modelo A
     (`resultados/11_custo_nomes.txt`); documentos menores cabem melhor em memória.
  3. Mudar um nome (ex.: a FAO renomear um país) altera 1 documento de referência, em vez de milhões.
  4. A coleção de referência é o sítio natural para os dados fixos do país/produto (M49, CPC).
- Alternativa rejeitada: *Extended Reference pattern* [G1] — copiar o nome para cada documento evita o `$lookup`,
  mas duplica dados que as perguntas só usam no resultado final.
- Proposta do tutor (IA), confirmada pelo grupo.

## D9 — Âmbito da Fase 1: só o que o enunciado pede
- Estado: **decidida** (2026-12-05, grupo: "só o que o enunciado pede para a Fase 1")
- Origem: revisão das 34 Issues face ao enunciado (secção 3, Fase 1; secção 5, critérios), feita pelo tutor (IA).
- Decisão:
  1. **Passam para a Fase 2** (Issues abertas com a etiqueta `fase-2`): respostas completas a P1–P3 (#38, antes na
     T3.13), geração de C com `$merge` (T3.10, #22 — é aggregation pipeline), definições pendentes de P1/P3
     (T3.2, #14), comparação das declarações espelhadas (T1.7, #10). Na Fase 1 a T3.13 fica com consultas de
     demonstração que usam os índices.
  2. **Acrescentadas à Fase 1** (o enunciado pede e não tinham tarefa): diagrama da arquitetura Big Data (T1.8, #35 —
     critério "Vs. Arquitetura"); administração (T5.2, #36); desempenho com e sem índice (T5.3, #37); validação das
     contagens da carga (na T3.9); validação `$jsonSchema` (na T3.5).
  3. **Fechadas**: T0.3 (#3, regra de cada sessão, não tarefa); T2.2 (#12, junta-se à T2.1); T3.4 (#16, D3 resolve-se
     com um campo de release na T3.5).
- Porquê: a Fase 2 avalia Aggregation/MapReduce (25%) e avaliação experimental/visualização (25%); fazer já as
  respostas completas deixaria a Fase 2 sem material novo. A Velocidade (condição da professora) continua na Fase 1
  como proposta, porque os Change Streams exigem replica set (D2).
- Alternativa rejeitada: manter as 34 tarefas como estavam (adiantar trabalho da Fase 2).

## D10 — Índices da coleção principal (B2) e campos exigidos pelas perguntas
- Estado: **decidida** (2026-12-05) — T3.1 (#13), comparação das propostas dos dois membros
  (`modelacao/T3.1_propostas/comparacao.md`).
- Confirma a **D5 (B2)** a partir dos padrões de acesso: P1, P2 e P3 usam quantidade **e** valor do mesmo fluxo; A e
  B1 separam-nos; C não é precisa para P1–P3.
- Documentos B2 lidos pelos filtros (`resultados/13_documentos_por_filtro.txt`, de 3.319.673): P1 Import 1.742.699
  (52,5%, máximo — subconjunto por definir); P2 Export 1.576.974 (47,5%); P3 Import + Rússia (185) 15.628 (0,5%).
- Índices:
  1. **`{partner_code, sentido}`** — P3 (a única seletiva). Alternativa rejeitada: `{sentido, partner_code}` (mppc-dev);
     com `partner_code` à frente serve também "Rússia nos dois sentidos" (prefixo — confirmar no manual do MongoDB).
  2. **Chave única `{reporter_code, partner_code, item_code, sentido}`** (proposta mppc-dev): impede duplicados e
     acelera as atualizações em cada carga anual (D2). Se passa a ser o `_id`: T3.5.
  3. `{sentido, item_code}` — **candidato** só para a P1 (filtra por lista de produtos); o ganho depende do tamanho
     do subconjunto. Alternativa rejeitada: para a P2 (agrupa por produto mas não filtra). Um índice que nenhuma
     consulta usa só custa espaço e escritas.
  4. Anos da lista (`anos.year`) — **candidato**; reduz a P1 de 52,5% para 33,9% dos documentos (1.124.305 com algum
     ano em 2016–2023, script 13). *Revisão (2026-12-05, revisão do PR #41 por mppc-dev): antes citava 1.075.527
     (~32%), medido para 2017–2023, a janela anterior à D1 v8.* Fontes: G4 (prefixo), G5 (índices sobre listas), a ler.
     Cria-se só se a medição com `explain` (T5.3) mostrar que compensa.
- **`flag` guardada no esquema**: a P3 usa-a para a Veracidade (oficial vs estimado/imputado) — argumento de mppc-dev.
- Nomes só no fim (D8); `element_code`/`unit` implícitos nos campos do esquema (D7).
- Correção registada: o tutor disse que no B2 o ano "não escolhe documentos"; não é exato — exclui os documentos sem
  nenhum ano no intervalo (script 13).

---

## Versões intermédias
| Data | O que mudou |
|---|---|
| 2026-11-30 | Criação do registo com as decisões em aberto |
| 2026-11-30 | Reorganização da pasta do projeto (ver `README.md`); caminhos dos scripts 00–02 atualizados |
| 2026-11-30 | Validação de 01/02: corrigido total fixo no código (02), tabela vazia no relatório, rótulos de quinquénio, ordem das linhas; criado 03 (validação independente). Números corrigidos face ao prompt inicial: 195 declarantes e 220 parceiros com dados (não 198/221); 26 só-parceiros (não 23) |
| 2026-11-30 | D1 fechada (P1 pandemia, P2 dependência do trigo russo/ucraniano, P3 exportações russas via dados espelhados); D6 decidida (só factos, sem causas); scripts 04–06 de viabilidade |
| 2026-12-01 | P2 substituída por nichos de Portugal (opção C); cortiça e produção de azeitona excluídas (scripts 07–08); critérios da P2: RCA + top 5, cada medida na sua unidade, intervalos de tempo; criados `docs/fontes/REFERENCIAS.md` e `ia/REGISTO_USO_IA.md` |
| 2026-12-01 | P2: intervalos de 6 anos (4 blocos); fontes M1–M5 verificadas pelo grupo; TM_e.pdf (D2) junto às fontes |
| 2026-12-01 | P2 fechada: animais vivos incluídos com ranking em cabeças (script 09); limiar de mercado = transparência + sensibilidade (0/10/50/100 M USD) |
| 2026-12-01 | Dicionário de dados (script 10) e ficha de trabalho `modelacao/padroes_de_acesso.md` (guia dos campos, exemplos reais dos modelos A/B1/B2/C, fichas P1–P3 para preencher) |
| 2026-12-01 | Ficha de padrões de acesso: respostas v1/v2 do grupo com comentários; medidos B2 (3,3 M docs) e C (18,7 M; 40,2% com os dois lados) — script 12; custo dos nomes — script 11; D5 em análise |
| 2026-12-01 | D5 decidida (B2 principal + C derivada, opção a); D7 (quantidade em t e cabeças) e D8 (nomes em coleções de referência) decididas; D4 ligada ao exemplo de soft state |
| 2026-12-01 | Fontes G1–G2 lidas pelo grupo; criados `PLANO_FASE1.md` (tarefas por critério), `CONTEXTO.md` e `CLAUDE.md` para sessões novas por tarefa |
| 2026-12-01 | Trabalho em equipa: `COLABORACAO.md` (Issues, uma branch por tarefa, PR revisto pelo outro), modelo de PR, `.claude/settings.json` partilhado; 34 Issues (#1–#34) criadas a partir do plano |
| 2026-12-01 | Menos duplicação: estado das tarefas só nas Issues (`PLANO_FASE1.md` passa a mapa, histórico mantido com ✔); resumo das decisões retirado do `CONTEXTO.md` (tudo já estava no `DECISOES.md`, verificado) |
| 2026-12-05 | D9 decidida (âmbito da Fase 1): 4 tarefas passam para a Fase 2, 3 novas Issues (#35–#37) e #38 (Fase 2), 3 fechadas (#3, #12, #16); D2: Change Streams exigem replica set |
| 2026-12-05 | D0 decidida (manter o dataset); D1: alterações às perguntas comunicadas à professora (T0.1) |
| 2026-12-05 | T3.1: propostas paralelas (AlexandreAlface, mppc-dev) e comparação; D1 v8 (P1: Import, quantidade e valor, subconjunto CPC, 2016–2023); D10 (índices e `flag`); scripts 13–14 |
| 2026-12-05 | Revisão do PR #41 (mppc-dev): D10 com o nº de documentos da P1 para 2016–2023 (script 13 atualizado); fontes G4/G5; registo de uso de IA de mppc-dev |
| 2026-12-05 | T3.3: propostas paralelas de Velocidade e comparação; D2 decidida (ingestão incremental idempotente, release e data de carga por ano, *soft delete*, demonstração por ano de referência, Change Streams e alertas na Fase 2); D3 decidida; D4 com o contributo da T3.3; script 15; fontes D3 e G3 verificadas, M6 nova |
| 2026-12-05 | Revisão do PR #44 (mppc-dev): D2 com dois `full` em 2020 e 2023; alertas — M6 agrega ao parceiro Mundo, inclinação do grupo bilateral, a decidir na Fase 2; registo de uso de IA com a tabela reparada |
