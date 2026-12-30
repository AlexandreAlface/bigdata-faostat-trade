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
- *Revisão (2026-12-05, T3.5 — ver D11):* em cada ano da lista guarda-se **`load_id`** (int, a carga que escreveu
  esse ano) em vez de `release` + data de carga; o `release` (Date, data de publicação) e as horas de início e fim
  ficam **uma vez** no documento da carga (`cargas`). Serve as mesmas três necessidades — de que release veio cada
  valor; o que a última carga mudou (regenerar C); o que a última carga completa não tocou (*soft delete*) — com
  +326,2 MiB de BSON em vez de +928,5 MiB (`resultados/16_esquema_campos.txt`). Rejeitado: data de carga só com o
  dia (duas cargas no mesmo dia, como na demonstração, não se distinguiriam). *Soft delete* = campo `removed_in`.
- *Revisão (2026-12-05, revisão de mppc-dev — ver D11):* *soft delete* = **`removed_in_load_id`** (int, a carga que
  deixou de trazer o valor), não `removed_in` (Date); a coleção `cargas` passa a chamar-se **`loads`**.
- *Revisão (2026-12-07, T3.12 — ver D12, revisão T3.12):* o *soft delete* está implementado no carregador e demonstrado.
  Com o release que temos **não há nenhum caso** (a regra marca 0 entradas nas 4 cargas reais — script 27, A2); a
  demonstração usa uma **ausência simulada** (o ficheiro real de 2024 de Portugal sem 2 fluxos; nenhum valor inventado).
  Acrescento à frase de honestidade (para o relatório): a chegada de um ano novo tem fonte (D3); um valor que deixa de vir
  **não tem fonte nem caso medido** — é uma possibilidade aceite na T3.3 (ponto de mppc-dev), demonstrada com uma
  ausência simulada.

## D3 — Versionamento / revisões
- Estado: **decidida** (2026-12-05) — resolvida pela D2: `release` e data de carga em cada ano + coleção `cargas`;
  valores que deixam de vir ficam marcados (*soft delete*). Nomes e tipos dos campos: T3.5.
- Estado anterior: em aberto.
- Problema: só existe um release; não se podem inventar revisões. Mantém-se: as revisões citam-se da fonte D3,
  não se demonstram com os nossos dados.
- *Nomes e tipos (2026-12-05, T3.5; revistos no mesmo dia — D11):* ver D11 e a revisão da D2 — `years.load_id`,
  `loads.release` (Date), `years.removed_in_load_id` (int). Antes: `cargas.release` (Date),
  `years.removed_in` (Date).

## D4 — CAP/BASE durante cargas incrementais
- Estado: **decidida** (2026-12-07 — T4.1, #26; proposta individual de `mppc-dev`, para revisão de `AlexandreAlface`) — ver "Decisão" no fim desta secção; o texto anterior fica como histórico.
- Estado anterior: em aberto.
- Dúvida: é aceitável ler dados misturados de dois releases? Efeito de cada documento saber o seu release.
- Exemplo real de *soft state* já decidido: a coleção derivada C fica desatualizada face a B2 até ser regenerada após cada carga (D5).
  (a) troca frescura por velocidade; (b) troca velocidade por frescura — escolhida (a), ver argumento na D5.
- Contributo da T3.3 (2026-12-05, D2): durante uma carga, B2 tem documentos com e sem o ano novo, e durante a
  regeneração parcial C também — aceite pelo grupo como consistência eventual (BASE), porque os dados mudam uma
  vez por ano. Cada valor sabe o seu release e data de carga. Termo corrigido: é BASE, não CAP. Fecha na T4.1.
- **Decisão (2026-12-07, T4.1, #26 — `mppc-dev`; `modelacao/T4_propostas/mppc-dev.md`, Bloco A; proposta do tutor a partir da ronda `v1` e correções técnicas, confirmada por `mppc-dev`):**
  - **Leituras durante cargas incrementais:** permitidas sem bloqueios globais nem transações multi-documento.
    *Porquê:* a fonte atualiza-se uma vez por ano (~1 ano de atraso, `D3`), a carga incremental de `2024` altera/cria `996.310` documentos em lotes de `5.000` (`136,1 s` de escrita em 31 GiB / `296,7 s` em 8 GB — `resultados/23_carregar_faostat_trade*.txt`), envolver ~1 M documentos numa única transação multi-documento colide com o limite por omissão de `60 s` e pressão na cache WiredTiger (`[A4]`, a ler), e a integridade de cada documento é assegurada pela atomicidade ao nível do documento da pipeline `F1` (`[G31]`).
    *Alternativas rejeitadas:* bloquear a coleção durante a carga (sacrifica disponibilidade sem necessidade); transação multi-documento global (inviável para ~1 M documentos).
  - **Controlo e deteção de mistura com o esquema D11/D12:**
    1. Consultar `loads` (`{finished_at: {$exists: false}}`) deteta em 1 consulta se existe uma carga em curso ou interrompida; análises finais/reprodutíveis podem aguardar a escrita de `finished_at`.
    2. `years.load_id` garante rastreabilidade do release por ano, mas **não substitui `loads.finished_at` numa `revision` de anos antigos**: como a `F1` substitui o ano no sítio sem manter cópia anterior em `years`, filtrar `load_id != carga_em_curso` num ano revisto omitiria esse ano nos documentos já atualizados em vez de recuperar o valor antigo.
  - **Concretização de BASE (`[A2]`, a ler):**
    - *Basically Available:* `trade_flows` continua legível durante os 2–5 min de carga em lotes (Fase 1) e serve P1–P3 enquanto `mirror_flows` regenera (Fase 2).
    - *Soft state:* estado intermédio observável durante os lotes e antes do passo 6c (*soft delete*) em `trade_flows` (Fase 1), e desfasamento temporário de `mirror_flows` (`718.345` docs em `2024` = `3,8%` de `18.740.781` — `resultados/15_ingestao_incremental.txt`) face a `trade_flows` (Fase 2, já decidido em D5).
    - *Eventually consistent:* convergência selada por `loads.finished_at` após retoma idempotente `F1` e verificações `(a)`–`(e)` iguais ao `tm_long.parquet` (`52.410.630` medidas, Fase 1), e via *Change Streams* sobre o `oplog` com *resume tokens* (`[G3]`) + replicação entre nós (Fase 2).
  - **Fronteira CAP vs BASE:** o `C` do teorema CAP (`[A1]`, a ler) refere-se à consistência/linearizabilidade entre **nós distribuídos** face a uma **partição de rede (`P`)**, não à validação de esquema (`$jsonSchema`). A mistura durante lotes e o atraso de `mirror_flows` ocorrem mesmo num único nó sem partição → **BASE** aplicacional (distinto do CAP da replicação, fechado na D16).
  - Fontes: `D3`, `G3`, `G31` (verificadas); `A1`, `A2`, `A4` (`a ler` em `REFERENCIAS.md`).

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
- *Revisão (2026-12-05, T3.5 — ver D11): só os nomes mudam* (nomes em inglês): `quantity: { t, head, number }` e
  `value_1000usd`; as abelhas (`No`) ficam em `quantity.number` (nome da unidade, não do produto). Tipos: `t` double;
  `head`, `number` e `value_1000usd` inteiros. Sem quantidade → `quantity: {}` (nunca 0 nem NaN).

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
- *Campos das coleções de referência (2026-12-05, T3.5):* ver D11 (`paises`, `produtos`, mais `cargas` e `flags`;
  nomes revistos no mesmo dia: `countries`, `items`, `loads`, `flags`).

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
- *Revisão (2026-12-07, T3.13):* "consultas de demonstração" = linguagem de consulta, sem `aggregate()` nosso — ver D12,
  revisão T3.13 (corrige a frase "T3.13 = agregações" da revisão T3.12).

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
- *Revisão (2026-12-05, T3.5 — ver D11):* os índices 1 e 2 juntam-se num só **índice único
  `{partner_code, flow, reporter_code, item_code}`**: a unicidade é sobre a combinação dos 4 valores (G11), serve
  o filtro do *upsert* (G10) e, pela regra do prefixo (G4), a P3. Medido no MongoDB local (script 16, parte H):
  recusa a mesma chave escrita noutra ordem; `{partner_code: 185, sentido: "Import"}` usa-o (`IXSCAN`);
  `{sentido}` sozinho não (`COLLSCAN`). Ficam 2 índices (`_id` + este) em vez de 3 — cada índice custa nas
  escritas (G13). Nomes: `sentido` → `flow`; `anos.year` → `years.year` (candidato 4); `{sentido, item_code}` →
  `{flow, item_code}` (candidato 3). A `flag` fica por medida, só quando não é A (D11).
- *Revisão (2026-12-05, revisão de mppc-dev — ver D11):* acrescenta-se o índice **`{reporter_code, flow}`** (consultas
  por país declarante, medidas no script 18): ficam 3 índices — `_id`, a chave única e este.
- *Revisão (2026-12-06, T3.11 — candidatos medidos; proposta de AlexandreAlface `modelacao/T3.11_propostas/AlexandreAlface.md`,
  **sem a comparação com mppc-dev**, que não fez ficha da T3.11 — decisão do dono do repositório, como na T3.9):*
  evidência `resultados/26_indices_faostat_trade.txt` e `…_inventario.txt` (script 26; `faostat_trade` só lida, candidatos
  numa cópia; MongoDB 8.0.38, cache quente, tempos indicativos); fontes G41–G45 (a ler).
  1. **Candidato 3 `{flow, item_code}` → criado** (★1, AlexandreAlface: "sim"). P1 de cereais (CPC `011`, 15 produtos,
     Import, 2016–2023): sem ele `COLLSCAN`, 3.319.673 documentos examinados para 27.484 devolvidos, 2.460 ms; com ele
     `IXSCAN`, 42.587 examinados, **362 ms (6,8×)**; no painel de 130 declarantes 2.754 → 341 ms. A P2 (`flow: "Export"`)
     passa a usá-lo sem perder (22.737 → 23.023 ms, +1,3%). Custo: **21,2 MiB**; inserir +7,5%, F1 −0,9% (ruído; a F1 não
     muda `flow` nem `item_code` — dedução). Ordem `{flow, item_code}` (o nome da D10; serve também filtros só por `flow`)
     e não `{item_code, flow}` — **proposta do tutor**, aceite. Ressalva: medido com os cereais (1,28% do B2); o
     subconjunto final da P1 é da T3.2 (Fase 2) — se for muito maior, o ganho desce (dedução) e mede-se outra vez.
  2. **Candidato 4 `years.year` → rejeitado** (★2, "sim"): 127,4 MiB (40,2 bytes/documento; multikey, uma chave por ano),
     30 s a criar, e o planeador escolhe-o: P1a 2.460 → **8.163 ms (3,3× mais lento)**, 2,14 M documentos examinados; P2
     22.737 → 33.068 ms (+45%).
  3. **`{years.load_id}` (ponto da T3.9) → não se cria** (★3, "não"). Verificações do 23: carga 1 134,5 → 151,0 s (+12,3%:
     o `load_id` 1 está em 98% dos documentos e o índice é usado na mesma), carga 2 56,5 → 42,2 s (−14,3 s); escritas
     inserir +13,7%, F1 +15,2% (dedução: sobre os 136 s de escrita da carga 2, ~+20 s > os 14 s poupados). As verificações
     demoram pelo `$unwind` de 25 M entradas, não pelo filtro (dedução) — o ponto da T3.9 fica fechado.
  4. **Índices antes da carga: mantém-se** (proposta A). Medido: criados antes ocupam **+51,7%** do que criados depois dos
     dados (139,3 vs 91,9 MiB; `chave_unica` 80,2 vs 38,3 — 2,1×; `_id` igual); G43: a criação sobre dados existentes
     ordena as chaves. O índice único tem de existir durante a carga (T3.8); o espaço recupera-se, se preciso, na T5.2.
  5. Factos para as consultas: com os índices de antes, a P1 só com o painel de 130 declarantes escolhia o
     `declarante_flow` e ficava 10% mais lenta do que o `COLLSCAN` (2.755 vs 2.499 ms; G41, G42); a janela de anos
     escreve-se **sempre com `$elemMatch`** (sem ele a P1 apanha +354 documentos; G44) — proposta D, para a T3.13.
  6. **Fronteiras** (proposta E): a T3.13 mostra as consultas e o índice que cada uma usa (sem repetir com/sem índice); a
     T5.3 escreve "a mesma consulta com e sem índice" a partir do script 26 (P1a com/sem `{flow, item_code}` e os dois
     contra-exemplos); medição nova só o script 26 na máquina de 8 GB, se houver tempo.
  **Ficam 4 índices:** `_id`, `chave_unica`, `declarante_flow`, **`flow_item`**. Implementado no 23 (cria-o e confirma-o na
  verificação (c)); criado na `faostat_trade` e na `faostat_trade_proto` sem recarregar, com a carga de 2024 a dar "já
  carregado" (proposta B; 0 falhas). `faostat_trade` depois: índices **160,6 MiB** (35,9% do disco dos dados, 446,8 MiB),
  disco + índices **607,3 MiB**. Os índices não usam o zstd (só *prefix compression*; G9) — na máquina de mppc-dev (PR #50)
  os 3 índices mediam o mesmo (139,5 MiB). Respostas ★ de AlexandreAlface; propostas A–F do tutor, confirmadas por
  AlexandreAlface ("sim se for o melhor") → declarar na T6.2.
- *Revisão (2026-12-07, T5.3 — medição sem decisão nova; nota `modelacao/T5.3_propostas/AlexandreAlface.md`, AlexandreAlface
  sozinho, mppc-dev revê o PR):* evidência `resultados/29_desempenho_faostat_trade.txt` (script 29; `faostat_trade` só lida;
  a mesma consulta do 28 com o plano escolhido e com `hint: {$natural: 1}`; mediana de 5, cache quente, indicativo).
  1. **Os 4 índices ficam.** C4 (azeite, Export, 2018–2023, `distinct`): `flow_item` 6.074 documentos examinados, 16 ms, vs
     `COLLSCAN` 3.319.673, 2.280 ms (147×) — confirma o `flow_item` também para a P2 de um produto.
  2. **Facto novo (contra-exemplo):** C1 (Import 2019, `distinct`) usa o `flow_item` só pelo prefixo `flow` (52,5% da
     coleção): 4.055 ms vs 2.312 ms com o `COLLSCAN` (1,75× mais lento); o `explain` mostra 0 planos rejeitados (o
     `COLLSCAN` não foi candidato). C9 (2024): só `COLLSCAN`, 2.625 ms (o `{years.year}` continua rejeitado: ponto 2 acima).
  3. **Proposta do tutor (por confirmar):** não pôr `hint` na C1 do 28 (o `hint` fixa o plano mesmo quando os dados mudam;
     consulta de controlo, uma vez por release); no relatório, a C4 passa a exemplo principal (Fase 1, sem `aggregate()`,
     só muda o `hint`), a P1a do 26 fica como a medição que justificou o índice, a C1 como contra-exemplo — muda a
     ordem do ponto 6 acima.
  - *Confirmação (2026-12-07):* AlexandreAlface confirmou as duas propostas do ponto 3 ("sim, todas") → **proposta do
    tutor, confirmada pelo grupo** (declarar na T6.2): sem `hint` na C1; no relatório, C4 exemplo principal, P1a do 26 a
    medição que justificou o índice, C1 contra-exemplo.
- *Revisão (2026-12-07, T5.2 — ponto 4 da revisão T3.11):* o espaço dos índices criados antes da carga recupera-se com
  `mongodump`/`mongorestore` (113,7 vs 160,6 MiB) ou `compact`; **não se recupera agora** (proposta do tutor,
  confirmada por AlexandreAlface: "sim, todas") — números e porquê na D12, revisão T5.2.

## D11 — Esquema final: documento B2, índices, coleções de referência e validação
- Estado: **revista** (2026-12-07, T3.12: ponto 8 — o filtro das entradas marcadas é por entrada; ver a revisão T3.12 no fim
  desta secção). Antes: **revista** (2026-12-06, T3.11: ponto 2 com o 4.º índice `{flow, item_code}` — ver a D10). Antes: **revista** (2026-12-06, T3.8: campos da `loads`; T3.9: ponto 3 medido e **zstd** na `trade_flows` — ver as
  revisões no fim desta secção). Antes: **revista** (2026-12-05, revisão de mppc-dev — ver "Revisão" no fim desta secção; nomes, `removed_in`, índices,
  tipos e ano máximo mudaram). Antes: **decidida** (2026-12-05) — T3.5 (#17), proposta de AlexandreAlface
  (`modelacao/T3.5_propostas/AlexandreAlface.md`, respostas, comentários do tutor e conclusão). **Sem a comparação
  com a proposta paralela de mppc-dev** (ainda por fazer; mppc-dev offline): o dono do repositório decidiu avançar.
  Quando a proposta de mppc-dev existir, compara-se e qualquer mudança entra aqui como revisão.
- Evidência: `resultados/16_esquema_campos.txt` (script 16: medidas, flags, tipos, tabelas de códigos, tamanho
  BSON, comportamento do MongoDB na parte H) e `resultados/17_validacao_jsonschema.txt` (script 17: validadores
  testados com dados reais). Fontes: G4, G6–G19.
- Revê: D2 (`load_id`), D7 (nomes), D10 (índices, nomes); concretiza D3 e D8.
- **Documento B2** (exemplo com números reais):
  ```json
  { "_id": ObjectId("…"), "reporter_code": 2, "partner_code": 9, "item_code": 341, "flow": "Import",
    "years": [ { "year": 2017, "quantity": { "t": 463.11 },  "value_1000usd": 85,  "load_id": 1 },
               { "year": 2019, "quantity": { "t": 1192.62 }, "value_1000usd": 217, "load_id": 1 } ] }
  ```
  1. **`_id` ObjectId + os 4 campos da chave no topo.** Rejeitado: a chave como `_id` composto — com ele, um
     *upsert* com os campos noutra ordem **criou um duplicado** (medido; G6: na comparação de documentos a ordem
     conta); poupava só 22,2 MiB (1,1%).
  2. **Índices:** `_id` + único `{partner_code, flow, reporter_code, item_code}` (revisão da D10).
  3. **Nomes em inglês, descritivos:** `flow` ("Import"/"Export"), `years`, `year`, `quantity.{t, head, number}`,
     `value_1000usd`, `load_id`, `removed_in`. Rejeitado: nomes de 1 letra (−35,2% de BSON, que conta na cache
     descomprimida — G9; em disco o snappy comprime nomes repetidos → medir na T3.9).
  4. **Tipos:** `int` em códigos, `year`, `load_id`; inteiros (`int`/`long`) em `value_1000usd`, `head`, `number`;
     `double` em `t`; `date` em `removed_in`. Medido: os 26,3 M valores são inteiros (máx. 40.954.090 — cabe em
     int32; −100,4 MiB face a double); `t` tem 39,6% não inteiros, no máximo 2 casas, e o double reproduz o texto
     original nas 52,4 M linhas; cabeças e `No` são inteiros.
  5. **Sem quantidade → `quantity: {}`**; zero = `{t: 0}`. Nunca 0 nem NaN no lugar de uma falta: o `$sum` ignora
     o que não é número (G12), mas **um só NaN faz a soma dar NaN** (medido).
  6. **`years` sem ordem obrigatória** — nenhuma consulta de P1–P3 depende da posição.
  7. **Flag por medida, só quando não é A** (`flag_value`, `flag_t`, `flag_head`, `flag_number`; ausente = A):
     +9,6 MiB e não perde nada (a FAO dá uma flag por número). Rejeitados: por documento (+38,0 MiB; perde
     informação em 169.403 documentos, 5,1%, com mais de uma flag), por ano (+301,1 MiB; perde em 309.328
     entradas, 1,18%), por medida sempre (+801,8 MiB). Custo aceite: as consultas tratam a ausência como A; a carga
     confere as contagens de flags contra o Parquet (T3.9). Descrições na coleção `flags`.
  8. **Campos da D2:** `load_id` em cada ano; *soft delete* = `removed_in` (Date do release em que o valor deixou
     de vir), só nas entradas marcadas; as consultas excluem-nas com `{"years.removed_in": {$exists: false}}`.
     Rejeitados: booleano (não diz desde quando); coleção de arquivo (contra a D2: manter e marcar no sítio).
- **Coleções de referência (D8) e do sistema (D2):**
  - `paises`: `_id` = código FAO (int), `name` (como vem nos dados), `m49` (texto, 3 dígitos — 25 começam por
    zero). **Sem os agregados regionais** (34; 0 linhas nos dados; as listas não dizem que países pertencem a cada
    região).
  - `produtos`: `_id` = `item_code`, `name` (dos dados; da lista para os 14 sem dados), `cpc` (**texto**: 246
    começam por zero, 23 por `F`, 332 têm ponto, 1 acaba em `f`; a P1 usa prefixos), `quantity_units`
    (`["t"]`, `["t", "head"]`, `["number"]`…; `[]` sem dados). Entram os 572 da lista (um release futuro pode
    trazer os 14 sem dados).
  - `cargas`: `_id` int (= `years.load_id`), `release` (Date, meia-noite UTC — as 17 datas da D3 são todas
    diferentes), `release_type` (`full`/`revision`/`partial`), `years_loaded`, `started_at`/`finished_at` (Date com
    hora; sem `finished_at` = carga que não terminou), `source_files` (`file`, `sha256`), contagens `rows_read`,
    `docs_created`, `docs_updated`, `entries_removed`.
  - `flags`: `_id` = código (`"A"`…), `description` (tabela da FAO, 4 códigos).
- **Validação `$jsonSchema` nas 5 coleções** (`modelacao/T3.5_propostas/AlexandreAlface_validadores.json`):
  tipos exatos (não `number`: com ele, `85.0` vindo do Parquet entraria num campo inteiro — medido),
  `additionalProperties: false` (com `_id` nas `properties` — G15), `year` ≥ 1986 **sem máximo** (cada release
  traz um ano novo), `enum` em `flow` e nas flags (`E`/`I`/`X`: um código novo da FAO faz a carga falhar e
  atualiza-se com `collMod` — G17), `minimum: 0`, `validationLevel: "strict"` + `validationAction: "error"` (G8,
  G14). Medido (script 17): **0 documentos reais rejeitados** (221 países, 572 produtos, 4 flags, 34.870 documentos
  B2 com 269.208 anos); **23 de 23** alterações de teste com o resultado esperado; inserir a amostra levou 0,64 s
  com validador e 0,30 s sem (indicativo → T3.8/T3.9). Não verifica referências entre coleções nem anos repetidos
  em `years` → verificações da carga (T3.9); depois de um `collMod`, `find({$nor: [{$jsonSchema: …}]})` (G18).
  Rejeitado: *Schema Versioning pattern* (G19) — todos os documentos têm a mesma forma. **Proposta inteiramente do
  tutor (IA), a pedido, aceite pelo grupo sem alterações** (declarar na T6.2).
- **Tamanho:** B2 com este esquema = **2.249,8 MiB** de BSON (sem compressão, sem índices), 711 bytes por
  documento, maior documento 4.344 bytes (limite 16 MiB) — script 16, variante VF.
- Propostas do tutor confirmadas pelo grupo: índice único (2a), nomes, tipos, `number`, `years`, flag, *soft delete*,
  coleções de referência; inteiramente do tutor: a validação.
- **Por decidir (T3.7/T3.8):** nome da base (não `mestrado`, CONTEXTO) e da coleção B2; como se escreve "substituir
  o ano se existir, acrescentar se não" (D2) numa atualização.
- *Revisão (2026-12-05) — revisão de mppc-dev:* mppc-dev reproduziu os scripts 16 e 17 na sua máquina (Windows,
  8 GB de RAM, MongoDB 8.0.23 — reportado por ele) e conferiu os números da D11 e do `CONTEXTO.md`; levantou 6 pontos
  e a portabilidade dos scripts. Decisões de AlexandreAlface; medições nos scripts 18 (B2 inteiro carregado num
  MongoDB local) e 19; fontes G20–G27 (a ler).
  1. **Flag por medida, só quando não é A: mantém-se.** A revisão não trouxe facto novo, só os custos já aceites
     (`$ifNull` nas consultas; uma flag perdida na carga passaria a A → conferir contagens na T3.9).
  2. **Soft delete = `removed_in_load_id`** (int ≥ 1, `loads._id` da carga cujo release deixou de trazer o valor) em
     vez de `removed_in` (Date): coerente com `load_id`; a data do release lê-se na coleção de cargas. Nome proposto
     por mppc-dev.
  3. **+ índice `{reporter_code: 1, flow: 1}`** (revê o "um só índice" da revisão da D10). Medido com o B2 inteiro
     (script 18, MongoDB 8.0.38, `explain`, mediana de 5): Portugal (174) como declarante — sem ele `COLLSCAN`,
     3.319.673 documentos examinados, 961 ms; com ele `IXSCAN`, 33.860, 23 ms. Portugal + Export: 1.183 → 13 ms.
     P3 (12 ms, `IXSCAN` na chave única) e "todos os Export" (`COLLSCAN`, ~1 s) não mudam. Custo: 15,3 MiB; inserir
     300.000 documentos +9,2% (6,5 → 7,1 s); acrescentar um ano a documentos existentes (`$push`, como a carga anual)
     não ficou mais lento (−9,8%; causa não investigada). Nenhuma de P1–P3 precisa dele (dedução); serve as consultas
     por país (Portugal; CRUD da T3.12). Rejeitado: só os 2 índices (cada consulta por país lê a coleção toda).
  4. **Coleções em inglês:** `paises` → **`countries`**, `produtos` → **`items`** (como `item_code`), `cargas` →
     **`loads`** (como `load_id`), `flags`. Proposta do tutor, aceite. Nome da base e da coleção B2: T3.7/T3.8.
  5. **Agregados regionais fora de `countries`: mantém-se.**
  6. **Tipos — um só tipo por campo** (G23: *"Consistent types prevent unexpected values"*; misturar tipos não
     estraga filtros nem ordenação — G21 — é uma regra de coerência). `quantity.t` fica **só `double`**: 39,6% das
     toneladas têm casas decimais; o double ocupa 8 bytes e o int32 4 (G27), por isso não "guarda mais"; é aproximado
     em binário (G26), mas reproduz o texto original nas 52,4 M linhas (script 16). Os inteiros (`value_1000usd`,
     `head`, `number`) **mantêm int/long** (confirmado por AlexandreAlface), para estar pronto para valores acima de
     2.147.483.647 (pergunta do grupo):
     hoje há **0** acima; o mais perto é `head`, máx. 871.686.800 = 40,6% do limite (México ← Países Baixos,
     *Other live animals, n.e.c.*, 2011; o maior de cada ano em 2012–2024 está entre 213.756.000 e 363.113.000);
     `value_1000usd` 1,9% (soja, China ← Brasil, 2023); `number` 9,1% (script 19). Acima do limite o pymongo grava
     long e o validador aceita (script 17); o `$sum` de int32 passa a long sozinho (script 19). Rejeitados: só `int`
     (recusaria esses valores); só `long` (dedução: +4 bytes por valor e conversão explícita em todas as escritas,
     porque o pymongo e o mongosh gravam int32 por omissão). **Na escrita:** Python `float()` em `t` e `int()` nos
     inteiros; mongosh `Double(100)` em `t` (o mongosh grava `100` e `100.0` como int — G20, script 18) e
     `Long("…")` acima do limite.
  7. **Ano máximo = ano atual, dinâmico:** `{$and: [<$jsonSchema>, {$expr: … {$lte: ["$$e.year", {$year: "$$NOW"}]}}]}`
     (G24, G25; no ficheiro: `b2` + `b2_expr`). Medido: aceita 2024 e 2026, rejeita 2027 e 20250; o `$nor` continua
     a encontrar inválidos (script 18). Rejeitado: `maximum` fixo (obriga a `collMod` todos os anos — o que a D11
     queria evitar).
  8. **Portabilidade:** limite de memória do DuckDB pela variável `DUCKDB_MEMORY_LIMIT` e `encoding="utf-8"` nos
     ficheiros — feito nos scripts 17–19; nos outros (01, 02, 12–16), no PR de mppc-dev.
  Validação de novo (script 17, validadores revistos): 0 documentos reais rejeitados; **27 de 27** testes como
  esperado; inserir a amostra 0,30 s sem validador e 0,78 s com (indicativo; mppc-dev mediu 1,3× na sua máquina com
  o validador anterior). O B2 inteiro também passa: 0 rejeitados em 3.319.673 (script 18, validador sem o `$expr`);
  no disco 488 MiB (snappy) + índices 95,2 MiB.

- *Revisão (2026-12-06, T3.7 — ver D12, em análise):* os pendentes "nome da base e da coleção B2" e "como se escreve
  substituir o ano" têm proposta de AlexandreAlface: base `faostat_trade`, coleção B2 `trade_flows`, atualização F1.
- *Revisão (2026-12-06, T3.8 — ver D12, revisão T3.8):* o validador de `loads` ganha dois campos opcionais:
  **`reporter_code`** (int, o subconjunto da carga; ausente = todos os declarantes — sem ele, carregar Portugal e depois
  o mundo dos mesmos anos daria "já carregado") e **`docs_before`** (int/long, documentos do B2 antes da carga — para
  `docs_created`/`docs_updated` certos depois de uma retoma). `rows_read` = documentos lidos do intermédio. Proposta do
  tutor, confirmada por AlexandreAlface. Ficheiro: `modelacao/T3.5_propostas/AlexandreAlface_validadores.json`.

- *Revisão (2026-12-06, T3.9 — ponto 3 medido; ver D12, revisão T3.9):* script 25, B2 1986–2024, depois de `fsync`: nomes de
  1 letra poupam **36,8% de BSON** (1.422,1 vs 2.249,8 MiB — o que conta na cache, G9) mas só **7,0% no disco** com o snappy
  (516,0 vs 554,9 MiB). **Os nomes da D11 ficam.** Achado em aberto (proposta do tutor, por decidir com a comparação):
  compressor **zstd** na `trade_flows` — disco −44,5% (308,2 MiB) sem mudar o tempo de inserir (uma corrida); o compressor
  escolhe-se ao criar a coleção (G36), por isso mudá-lo obriga a recarregar.

- *Revisão (2026-12-06, T3.9 — **zstd decidido**):* AlexandreAlface decidiu "usa o [zstd no] `trade_flows`" (proposta do
  tutor, confirmada) **sem a comparação com mppc-dev** (decisão do dono do repositório, como na T3.5). A `trade_flows` é
  criada com `block_compressor=zstd` (`storageEngine`); as outras 4 coleções ficam com o de omissão (são pequenas). O 23
  **recusa** uma `trade_flows` que já exista com outro compressor (só se escolhe ao criar — G36). A `faostat_trade` foi
  apagada e recarregada (`resultados/23_carregar_faostat_trade.txt`): carga 1 336,5 s, carga 2 277,0 s (nas medianas com
  snappy: 341,3 e 283,7 s), todas as verificações ok; no fim `trade_flows` **465,1 MiB no disco** (snappy: 802,4) e a base
  **604,7 MiB** de disco + índices (snappy: 943,0). A `faostat_trade_proto` foi refeita com a demonstração da T3.8 (mesmas
  contagens: 17.971 criados na retoma; 889 e 13.526 em 2024).

- *Revisão (2026-12-06, T3.11 — ver D10, revisão T3.11):* ponto 2 (índices) passa a `_id` + único + `{reporter_code, flow}` +
  **`{flow, item_code}`** (P1); `{years.year}` e `{years.load_id}` rejeitados (script 26).

- *Revisão (2026-12-07, T3.12 — **ponto 8 corrigido**; `modelacao/T3.12_propostas/AlexandreAlface.md`, proposta D do tutor,
  confirmada por AlexandreAlface):* o ponto 8 dizia que as consultas excluem as entradas marcadas com
  `{"years.removed_in…": {$exists: false}}` **no documento**. Medido (script 27, A5 e D2): esse filtro **exclui o documento
  inteiro** quando um só ano está marcado — com a entrada 2024 de X (só 2024) e de Y (39 anos) marcadas devolve 0
  documentos em vez de 1 (Y tem 38 anos em vigor); no protótipo inteiro 33.858 em vez de 33.859. **Regra nova:** filtrar
  **por entrada** — `years: {$elemMatch: {…, removed_in_load_id: {$exists: false}}}` no filtro, ou
  `{"years.removed_in_load_id": {$exists: false}}` **depois** de um `$unwind`; um fluxo "existe" se tiver algum ano em vigor.
  Fontes G47, G48 (a ler); nenhuma fala de `$exists` dentro de listas — o comportamento é o medido. Também medido: o
  validador aceita a marca como int e recusa double/string (121); a F1 apaga a marca quando o ano volta (o valor volta a
  estar em vigor sem código extra). Vale para a T3.13 e para o `esquema_final.md`.

## D12 — Preparação e carga: nomes, dois scripts, forma da atualização, `loads` e verificações
- Estado: **decidida e revista** (2026-12-07, T3.13: ponto 6 da revisão T3.12 — fronteira das consultas; T3.12: ponto 8 implementado no carregador; 2026-12-06) — ver as "Revisões" no fim desta secção (ponto 3: V3; T3.8: pontos 6, 9 e 10;
  T3.9: carga completa, verificação (e), `fsync`, retomas, `find_one`, fecho sem a comparação). Antes: **em análise** — T3.7
  (#19), proposta de AlexandreAlface (`modelacao/T3.7_propostas/AlexandreAlface.md`), confirmada por ele; comparação com
  a nota de mppc-dev em `modelacao/T3.7_propostas/comparacao.md`. Muitas respostas foram pedidas ao tutor
  ("o que a literatura disser") → **propostas do tutor (IA), confirmadas por AlexandreAlface** (declarar na T6.2).
- Evidência: `resultados/20_factos_preparacao.txt` (script 20); fontes G28–G35 (verificadas).
- Concretiza D2 (carga anual, *soft delete*, `loads`), D7 (`1000 An`) e D11 (pendentes de nome e de atualização).
  1. **Nomes:** base `faostat_trade` (`faostat` sozinho é a base inteira da FAO; minúsculas — G28); coleção B2
     `trade_flows` (C na Fase 2: `mirror_flows`). Rejeitado: `faostat_tm` (sigla menos clara). `MONGO_URI` e `MONGO_DB`
     em variáveis de ambiente (G33), como o `DUCKDB_MEMORY_LIMIT`; o protótipo (T3.8) usa outra base.
  2. **Dois scripts:** preparação (T3.7) → ficheiro intermédio → carregador (T3.8/T3.9). Porquê: a T3.9 mede só a
     carga (no script 18 o `insert_many` foi 76 de 117 s); o intermédio confere-se contra o Parquet antes do MongoDB;
     repetir a carga não repete a preparação. Custo: um passo a mais; 200–260 MiB em `dados/` (script 20, B4).
     Rejeitado: um só script.
  3. **Intermédio:** Parquet com os documentos agrupados e os tipos convertidos no DuckDB (valor `int`, `t` `float` —
     script 20, B5), flag A → nula; o carregador só omite os campos nulos (o validador recusa `null` — C4). Rejeitados:
     JSON (o simples perde tipos — G34); BSON com os documentos exatos (dedução: ~2,2 GiB).
  4. **Onde:** o DuckDB faz o trabalho pesado (apóstrofos, `1000 An` × 1000, tipos, flags, agrupar: 2,4 + 9,2 s);
     o Python orquestra, omite nulos e fala com o MongoDB. Rejeitado: agrupar tudo em Python (52,3 s; as 52,4 M linhas
     num ciclo em Python — dedução: mais lento e mais memória).
  5. **Dados inesperados:** a preparação **pára** se houver unidade desconhecida, valor nulo ou `An` + `1000 An` no
     mesmo ano (pelo código dos scripts 17/18 — dedução — perder-se-iam sem erro ou o Python falharia antes do
     validador); flags novas ficam para o validador (`enum`). Rejeitado: deixar tudo ao validador.
  6. **Carga inicial:** `insert_many` com a coleção vazia (amostra: 1,76 s vs 5,05 s com *upsert* — C5).
  7. **Carga anual = F1:** uma atualização com pipeline — `years` = `$filter` (sem os anos que chegam) +
     `$concatArrays` (os novos), *upsert* sobre a chave única (G29, G30). Única forma medida que corre duas vezes sem
     duplicar (2.ª corrida: 0 modificados) e atómica por documento (G31). Rejeitadas: `$push` (9.973 anos repetidos
     na 2.ª corrida) e `$pull` + `$push` (535 `$pull` recusados por `minItems` e 535 repetidos) — script 20, C2.
  8. ***Soft delete*:** só um release `full`, só nos anos que a carga traz (`years_loaded`), só nas entradas que ela
     não escreveu. Sem o limite de anos, a carga de 2024 marcaria 252.898 entradas de 1986–2023 (C3). Código e
     demonstração na T3.12 (o "D" do CRUD): hoje não há nenhum caso real.
  9. **`loads`:** escreve-se no início (sem `finished_at`) e completa-se no fim; carga terminada com o mesmo sha256 e
     os mesmos anos → não carrega; carga não terminada → corre de novo com o mesmo `load_id` (F1 idempotente; o
     `insert_many` com `ordered: false` recusa os que já entraram — C1, G32). `_id` = maior + 1.
  10. **Verificações:** nº de documentos e de anos; nº de cada medida e de flags não A por medida (intermédio na T3.7,
      MongoDB na T3.9); 0 anos repetidos (nem o validador nem o índice os veem — C2); 0 recusados. Rejeitado: `$nor` em
      cada carga (só depois de um `collMod` — G18). Se falha: **pára sem escrever `finished_at`** (a carga fica
      "não terminada"; decisão de AlexandreAlface). Rejeitado: registar a falha num campo novo da `loads` (obrigava a
      rever o validador da D11).
- *Revisão (2026-12-06) — comparação com mppc-dev (`modelacao/T3.7_propostas/comparacao.md`):* mppc-dev correu o script 20
  na sua máquina (Windows, 8 GB, `DUCKDB_MEMORY_LIMIT=4GB` — reportado por ele): os números das partes A e C coincidem,
  mas o agrupamento em listas no DuckDB (ponto 3) **falhou por falta de memória**. Não fez proposta às 16 perguntas:
  ajudou a decidir no chat de AlexandreAlface (segundo este).
  - **Regra nova (de mppc-dev):** escolher pela máquina mais fraca do grupo; cada passo pesado testa-se com 4 GB.
  - **Ponto 3 revisto — V3:** documentos agrupados no DuckDB **sem ordenar os anos** dentro de cada documento (a D11
    não obriga a ordem). Medido com 4 GB (script 21): com `ORDER BY y` na lista falha mesmo com
    `preserve_insertion_order=false` e `threads=4`; sem ele passa (12,8 s, 209 MiB). Rejeitadas: **V5** (linhas
    ordenadas, proposta de mppc-dev: 4,8 s, 158 MiB, mas o agrupamento passa para o carregador e entra no tempo da
    carga da T3.9 — o que o ponto 2 quis separar); Python a agrupar (49,9 s, pico 5,3 GiB). Decisão de AlexandreAlface,
    acompanhada por mppc-dev.
  - **Implementado:** `analises/22_preparar_b2.py` (verificações à partida, V3 com os nomes da D11, `countries`,
    `items`, `flags`, conferência contra o Parquet, `manifesto.json`). B2 inteiro: 21,3 s com 4 GB, também passa com
    3 GB, falha com 2 GB (`resultados/22_margem_memoria.txt`). 1986–2023: 3.264.379 documentos; 2024: 996.310.
  - **Nota (Atlas):** na fase final o grupo pensa usar o MongoDB Atlas (AWS); o `MONGO_URI` (ponto 1) cobre a mudança.
    Por confirmar: se o plano escolhido aguenta 488 MiB de dados no disco + 95 MiB de índices (script 18).
    *Atualização (T3.9):* a base carregada (`faostat_trade`, zstd) tem **604,7 MiB** de disco + índices
    (`resultados/23_carregar_faostat_trade.txt`); o plano do Atlas continua por escolher e sem fonte registada.
- *Revisão (2026-12-06, T3.8 — protótipo do carregador):* proposta de AlexandreAlface
  (`modelacao/T3.8_propostas/AlexandreAlface.md`, 25 perguntas; respostas 3, 7, 8 e 12–25 pedidas ao tutor como
  "o mais *bullet proof*" → **propostas do tutor, confirmadas por AlexandreAlface**); **sem a comparação com mppc-dev**
  (faz a T3.8 em paralelo, com perguntas do seu próprio tutor). Evidência: `resultados/23_carregar_faostat_trade_proto.txt`,
  `resultados/24_variantes_carga_1986-2023_r174.txt`, `resultados/22_preparar_b2_{2024,1986-2024}_r174.txt`.
  1. **Protótipo = Portugal (174)**, base **`faostat_trade_proto`**, que fica no fim (T3.12/T3.13). Exercita os dois
     caminhos da F1 (2024: 889 criados, 13.526 alterados) e todos os tipos de medida; P1/P3 só com as linhas de
     Portugal → as suas consultas usam a carga completa. Serve para verificar e repetir, **não para medir desempenho**
     (1–2 s por carga). Rejeitado: amostra por *hash* (obrigava a mexer no script 22).
  2. **Um só carregador** (`analises/23_carregar.py`) para a T3.8 e a T3.9: recebe só a pasta; o subconjunto vem do
     manifesto; recusa sem manifesto ou com sha256 diferente; **release** (data, tipo) procurado pelos sha256 dos zips
     em `docs/fontes/releases.json` (desconhecido → recusa: o tipo decide o *soft delete*). Proteções: subconjunto,
     `--recomecar` e `--falhar-depois-de` nunca na base `faostat_trade`. Medições de variantes no script 24, fora do
     carregador.
  3. **Ponto 6/7 revistos — a forma escolhe-se pelo estado da coleção no início:** vazia → `insert_many`; com
     documentos → F1, sempre (sem opção na linha de comandos). **Ponto 9 revisto:** a retoma de uma carga inicial
     interrompida usa **F1** (já não `insert_many` com erros 11000 "esperados") → **qualquer recusado é falha**.
     Medido: a retoma após falha simulada (15.000 de 32.971) criou 17.971 e modificou 0; sem o índice único durante a
     carga, retomar com `insert_many` deixou 15.000 duplicados e o índice único deixou de se poder criar (11000).
  4. **`loads` na prática:** "já carregado" = carga com `finished_at` e o mesmo release (sha256 dos zips — o do
     intermédio muda a cada preparação, medido), anos e subconjunto → não escreve, **mas verifica**; uma não terminada
     com a mesma chave → retoma com o mesmo `load_id`; de outra chave ou mais de uma → recusa; **uma base, um
     subconjunto**. `source_files` = zips + `tm_long.parquet` + os 4 intermédios. Contadores **calculados na base** no
     fim (`docs_created` = agora − `docs_before`; `docs_updated` = tocados − criados); os do pymongo conferem-se numa
     carga sem retoma. `entries_removed` ausente até à T3.12.
  5. **Ponto 10 concretizado:** (a) entradas desta carga vs o seu manifesto; (b) 221/572/4 e 0 códigos órfãos;
     (c) 0 anos repetidos, 0 `null` (com `$type: "null"`: `{campo: null}` também apanha os ausentes — medido),
     0 `load_id` desconhecidos, índices presentes; (d) contadores. **`finished_at` = terminou e conferiu** (sem campo
     novo). Falha simulada com `--falhar-depois-de N` (`os._exit`).
  6. **Por confirmar com o B2 inteiro (T3.9):** validador e índices antes da carga (o carregador faz assim). Com
     Portugal (script 24, mediana de 3) as variantes ficam entre 1,6 e 1,8 s — ruído; a variante "índice único
     depois" está excluída por correção (ponto 3).
- *Revisão (2026-12-06, T3.8 — comparação com mppc-dev, `modelacao/T3.8_propostas/comparacao.md`):* mppc-dev fez a sua
  ficha (perguntas do seu próprio tutor, sem código) e correu o script 22 na sua máquina (8 GB, Windows, 4 GB de
  limite — reportado por ele): **passa**, 317,8 s (aqui 21,3 s). Coincidem: Portugal, `faostat_trade_proto`, um só
  carregador, validador e índice único antes, forma automática, *upsert* nas referências, `loads` em dois tempos.
  Decisões de AlexandreAlface sobre as 11 divergências:
  - **"Já carregado"** = sha256 dos zips + anos + subconjunto, e verifica (rejeitado: `source_files` com o sha256 do
    intermédio, que muda a cada preparação — medido; e só recusar). **Retoma automática com F1** (rejeitados:
    `--retomar` e retoma com `insert_many` a ignorar 11000 — incoerente com o modo automático). **Verificações por
    `years.load_id`** (rejeitado: por ano — falsa falha quando um `full` deixa de trazer um valor, dedução).
  - **`--lote` acrescentado ao script 23** (omissão 5.000) — ideia de mppc-dev; com 1.000 o resultado é o mesmo.
  - Rejeitados: `--modo` (forçar não ajuda), `--sem-indices-secundarios` (a T5.3 resolve sem recarregar),
    `ctypes` (fica o `psutil`), `mongodb/carregar_b2.py` (fica `analises/23`, regra do `CLAUDE.md`), conversão
    `float()`/`int()` (o validador recusaria um tipo errado; 0 recusados).
  - **Para a T3.9:** o script 23 na máquina de 8 GB (Portugal e B2 inteiro, lotes 5.000 e 1.000) — mppc-dev não pôde
    agora; o script 24 com o B2 inteiro (validador e 2.º índice antes/depois).

- *Revisão (2026-12-06, T3.9 — carga completa):* proposta de AlexandreAlface (`modelacao/T3.9_propostas/AlexandreAlface.md`,
  22 perguntas; **todas pedidas ao tutor** — "já estou enjoado de perguntas" — e confirmadas sem alterações → **propostas do
  tutor, confirmadas por AlexandreAlface**); **sem a comparação com mppc-dev** (a ficha dele ainda não tem respostas). Evidência:
  `resultados/24_variantes_carga_1986-2023.txt`, `resultados/23_carregar_faostat_trade_snappy.txt` (+ `t39_*`; a recarga com zstd em `23_carregar_faostat_trade.txt`), `resultados/25_nomes_disco_todos.txt`.
  1. **Ponto 6 da revisão T3.8 fechado — validador e os dois índices antes da carga.** Critério fixado antes de medir: só se
     muda com ≥ 20% e abaixo do mínimo das repetições. B2 inteiro (mediana de 3): validador antes 161,1 s vs depois 168,1 s
     (o `$nor` custa 54,1 s); índices (A) 172,6 s vs (C) 169,0 s (2,1%). O carregador não muda.
  2. **Carga completa na `faostat_trade`:** 1986–2023 com `insert_many` 341,3 s (mediana de 3: escrita 108,8, verificações
     129,5, ler e converter 60,7; pico do Python 772 MiB); 2024 com F1 283,7 s (55.294 criados, 941.016 alterados = script 15).
     A base inteira confere com o manifesto `todos`. Disco + índices no fim: 943,0 MiB. A carga em dois tempos deixa o disco
     ~45% maior do que uma carga direta de 1986–2024 (802,4 vs 554,8 MiB; causa não investigada → T5.2).
  3. **Verificações acrescentadas:** (e) **medidas por ano = linhas por ano do `tm_long.parquet`** (cada linha do Parquet é
     uma medida — 50.429.674 + 1.980.956 = 52.410.630), a conferência direta MongoDB vs Parquet da Issue #21; tempo de cada
     verificação. Na carga 1 as verificações levam mais do que a escrita (pesam as que filtram por `years.load_id`, sem índice)
     → ponto para a T3.11; não se muda nada aqui.
  4. **Tamanhos lidos depois de `fsync`** (sem ele o disco saía baixo — G36, G37), com o `dbStats` da base e a memória do
     `mongod`; cabeçalho com a máquina (RAM, CPUs, cache do WiredTiger, `--lote`).
  5. **Retomas com o B2 inteiro:** depois de uma falha do cliente (bloco 326) e de um SIGKILL ao servidor (bloco 142), a
     retoma com F1 completou a carga sem duplicados e com as verificações certas; nenhum documento confirmado se perdeu.
     **Correção (bug encontrado no teste do servidor):** a forma escolhe-se com `find_one` e não com
     `estimated_document_count()`, que fica errada depois de uma paragem brusca (medido 3.125.627 em vez de 3.264.379; G39,
     G40); uma ligação perdida passa a FALHA registada.
  6. **`--lote`:** 1.000 e 5.000 dão o mesmo tempo aqui; 1.000 gasta 14% menos memória no Python (663 vs 772 MiB). Omissão
     mantém-se (5.000); a máquina de 8 GB decide na comparação.
  7. **Script 24** passa a ler em blocos (`--partes`, `--indices`); **script 25** novo (nomes e compressor no disco).
  Por fazer: as mesmas cargas na máquina de 8 GB (mppc-dev) e a comparação.

- *Revisão (2026-12-06, T3.9 — fecho):* **sem a comparação com mppc-dev** — decisão de AlexandreAlface (dono do repositório),
  como na T3.5; a ficha de mppc-dev (`t3.9-carga-mppc-dev`, sem respostas) fica fora do PR. Ideia dele usada: repetir a
  carga de 2024 ("já carregado" com o B2 inteiro). Ver a revisão "zstd decidido" na D11.
- *Revisão (2026-12-06, T3.9 — validação na máquina de 8 GB e confirmação de mppc-dev):* mppc-dev reviu e confirmou as
  decisões dos PRs #48/#49 (`zstd` na `trade_flows`, validador e índices antes da carga, `fsync`, verificação `(e)`,
  correção `find_one`) e executou a carga completa na máquina de 8 GB (Windows, MongoDB 8.0.23, cache WiredTiger
  3.543 MiB): preparação 4 GB (`1986–2023` 255,8 s, `2024` 13,5 s); `faostat_trade` (`zstd`, `--lote 5000`) — Carga 1
  627,4 s (escrita 199,6 s a 16.354 docs/s; verificações 233,2 s; pico Python 347 MiB; cache WiredTiger 2.638/3.543 MiB),
  Carga 2 539,0 s (escrita 296,7 s a 3.358 docs/s; verificações 195,6 s; pico 161 MiB; cache 2.734/3.543 MiB),
  "já carregado" 113,7 s; todas as contagens idênticas às da máquina de 31 GiB (`52.410.630` medidas = linhas do Parquet;
  `3.319.673` docs; `26.313.458` anos); base final **505,9 MiB** (`366,2 MiB` disco + `139,5 MiB` índices). Teste de
  `--lote 1000` na Carga 1 (`t39_lote1000`, apagada): 654,1 s, escrita 198,5 s (16.442 docs/s) e pico 339 MiB vs 627,4 s,
  199,6 s (16.354 docs/s) e 347 MiB com `5.000` → **omissão `--lote 5000` confirmada** também na máquina mais fraca.
  Evidência: `resultados/22_preparar_b2_{1986-2023,2024}_mppc-dev.txt`, `resultados/23_carregar_{faostat_trade,t39_lote1000}_mppc-dev.txt`.

- *Revisão (2026-12-07, T3.12 — CRUD e **ponto 8 implementado**):* proposta de AlexandreAlface
  (`modelacao/T3.12_propostas/AlexandreAlface.md`; 2 perguntas ★ respondidas por ele, propostas A–F do tutor confirmadas
  "desde que faça jus ao enunciado e ao nosso projeto" → declarar na T6.2). **Sem proposta paralela:** desde 2026-12-06
  AlexandreAlface faz a secção 3 e mppc-dev a secção 4 e revê os PRs. Evidência: `resultados/27_crud_factos.txt`,
  `resultados/27_crud_faostat_trade_proto.txt` (+ `…_falha_D1/D2.txt`), `resultados/23_carregar_t312_teste_carga.txt`;
  fontes G46–G48 (a ler).
  1. **★1 = A — o *soft delete* entra no carregador, com o código partilhado** `analises/b2_operacoes.py` (F1, conversão dos
     documentos, *soft delete*), importado pelo 23 e pelo 27: a demonstração corre o código da carga. Rejeitadas: (B) duas
     cópias do código (podem divergir); (C) só na demonstração (um `full` futuro carregado pelo 23 não marcaria nada).
     O módulo não tem número: não é um passo da ordem de execução nem produz resultados.
  2. **Como (proposta C):** uma operação `update_many` + `arrayFilters` (G46) com a regra do ponto 8 (release `full`, anos da
     carga, `load_id` ≠ esta carga, ainda sem marca, subconjunto da carga); **depois** de todos os blocos escritos e **antes**
     das verificações e do `finished_at` (a meio marcaria entradas que a carga ainda ia reescrever); idempotente (retoma);
     `entries_removed` contado na base. Verificação (c) + `removed_in_load_id` desconhecido e marca que não é de uma carga
     posterior. Custo medido: procurar 2–4 s na `faostat_trade` (`COLLSCAN`; ~1% de uma carga); verificação (c) +7,9 s.
     Nas cargas reais: 0 marcas, `entries_removed` 0 (base temporária); teste negativo → FALHA nas duas verificações novas.
  3. **★2 = A — demonstração com uma ausência simulada:** carga 3 no protótipo = o ficheiro real de 2024 de Portugal sem 2
     fluxos (escolhidos pela regra fixa do 23); marca 2 entradas; tudo o que é simulado sai com "[SIMULAÇÃO]" (regra 5 do
     enunciado). Rejeitadas: (B) só o caso real (0 marcas: nunca se vê uma); (C) um release antigo real da FAO (sem fonte de
     que exista para descarregar; 3 dias até à entrega). Argumento do grupo: as cargas 1 e 2 já são uma simulação do mesmo
     tipo (D2).
  4. **CRUD (proposta A):** R1 pela chave natural com nomes e release de cada ano; R2 por país com o ano em vigor; D1 Delete
     físico (anular a carga de 2024 em dois fluxos); C1/U1 pela F1 com as linhas reais do ficheiro do release; U2 repetida
     (0 modificados); C2 (11000) e U3 (121) recusados; D2 *soft delete*. Fora: revisão de um valor e mudança de nomes (sem
     caso real). *Acrescento (pergunta de AlexandreAlface "isso não se faz para as 3 perguntas?"):* **R3 (P1)** cereais
     importados por Portugal em 2016–2023 e **R4 (P3)** importações de Portugal à Rússia com a flag — leituras simples, também
     na `faostat_trade` com o filtro da pergunta (27.484 e 10.792 fluxos, iguais aos scripts 13/26); o caso Y já era da P2
     (azeite). As agregações ficam na T3.13 (e são da Fase 2 no enunciado). Apresentação de cada caso: objetivo, código,
     resultado, interpretação (formato da Fase 2, alínea c). Proposta do tutor, confirmada. **Onde (proposta B):** escritas só no protótipo (o 27 recusa a `faostat_trade` e um protótipo fora do estado
     da T3.8), leituras também na `faostat_trade`; impressão digital (sem o `_id`) igual antes e depois — medido, também com
     falhas simuladas a meio.
  5. **Regras (proposta E):** anos só pela F1; tipos `int()`/`float()`; os 4 campos da chave não se alteram; Delete físico só
     em administração — o que a fonte deixa de trazer é sempre *soft delete* (D2); um fluxo apaga-se inteiro (o `$pull` do
     único ano é recusado, `minItems`).
  6. **Fronteira (proposta F):** T3.12 = um fluxo ou um país (CRUD); T3.13 = agregações de P1–P3 na `faostat_trade`, com o
     filtro por entrada da D11 (revisão T3.12).
- *Revisão (2026-12-07, revisão preliminar do PR #52 por mppc-dev, a partir do diff):* todos os pontos confirmados e
  corrigidos (lista em `modelacao/T3.12_propostas/AlexandreAlface.md`, "Revisão do PR #52"). O que muda nas decisões acima:
  (a) a verificação (c) só faz o 2.º teste das marcas quando há marcas → custo **+2,6 s** na `faostat_trade` (18,7 → 21,3 s;
  antes +7,9 s); (b) o `--conferir-estado` do 23 compara com o manifesto **só as entradas em vigor** (filtro por entrada, como a
  D11 revista) e avisa se houver marcadas; (c) `loads` mostrada com `entries_removed` e o passo 6c com a mesma proteção de
  ligação perdida do passo 6; (d) o 27 recusa correr sem os 4 índices da T3.11, repõe X e Y por conteúdo (falha depois do C1
  testada) e só escreve a saída depois das proteções; `--sufixo` para a máquina de 8 GB. Tempos da ficha corrigidos para os
  da corrida gravada. As posições de mppc-dev sobre os pontos de opinião ainda não foram dadas (o texto recebido tinha
  exemplos por preencher).
- *Revisão (2026-12-07, T3.13 — **ponto 6 revisto: a T3.13 não faz agregações**):* proposta de AlexandreAlface
  (`modelacao/T3.13_propostas/AlexandreAlface.md`; ★1 respondida por ele; propostas A–G do tutor confirmadas "sim, todas" →
  declarar na T6.2). **Sem proposta paralela** (mppc-dev revê). Evidência: `resultados/28_consultas_faostat_trade.txt`
  (script 28, `faostat_trade` só lida); fontes G50–G54 (a ler).
  1. **Contradição corrigida:** o ponto 6 dizia "T3.13 = agregações de P1–P3" (e o acrescento R3/R4 "as agregações ficam na
     T3.13"), contra a D9 e o enunciado (Fase 2, alínea c: *MapReduce / Aggregation*, 25%). **★1 = A:** as consultas de
     demonstração usam só a **linguagem de consulta** — `find` (filtro, projeção com `$filter`/`$map`/`$ifNull`, G52, G54),
     `sort`, `limit`, `countDocuments`, `distinct` — **sem `aggregate()` escrito por nós**; as agregações ficam na Fase 2 (#38).
     Rejeitadas: (B) `aggregate()` sem `$group` (repete R1–R4; esbate a fronteira); (C) um `$group` por pergunta (responde já
     em parte com o subconjunto provisório; contra a D9). Ressalva lida no manual: o `countDocuments` é `$match` + `$group`
     por baixo (G51) e o `distinct` é um método de agregação de uso único (G50) — a fronteira é "nenhuma *pipeline*
     analítica nossa", não "nenhuma agregação"; diz-se no relatório.
  2. **9 consultas** (C1–C9: P1 painel constante, fluxos do painel, um fluxo na janela; P2 exportadores por bloco, unidades,
     quem deixa de declarar; P3 quem declara com a Rússia, flags; 2024 incompleto), cada uma com objetivo, código (o filtro
     executado, escrito como no mongosh), índice (`explain`), resultado, interpretação e conferência. Regras em todas:
     `$elemMatch` nas janelas, entradas marcadas por entrada (0 hoje), flag ausente = A, sem somas (unidade por
     `items.quantity_units`), Import ≠ Export, janelas até 2023.
  3. **Conferências: 71, todas iguais** (64 na 1.ª versão; +7 na revisão do PR #54) — contra o Parquet (DuckDB no mesmo script) e contra os scripts 06, 09, 13/23, 14, 26,
     27 e `02_por_ano.csv`; o 28 sai com código 1 se uma falhar (apanhou um erro do tutor: janela da C5 diferente da do 09).
  4. **Fronteiras:** T5.3 (#37) — candidatos novos, não medidos sem índice: C1 (`flow_item` examina 52,5% da coleção num
     `distinct`), C4 (P2 de um produto: 6.074 documentos, 18 ms), C9 (`COLLSCAN`, 2,4 s, sem índice nos anos — sem par
     "com/sem índice" na `faostat_trade`); F2 (#38) — os
     filtros de C1/C2, C4 e C7/C8 são o `$match` das *pipelines*. Escrito como comentário nas duas Issues.
  5. **Relatório:** C2, C4 e C8 com o formato completo (uma por pergunta); as outras numa tabela.
  - *Revisão do PR #54 por mppc-dev (2026-12-07):* 9 pontos, todos confirmados e corrigidos (lista na ficha, "Revisão do PR
    #54"). O que muda acima: o `explain` das consultas com `countDocuments` passa a ser o da operação que ele corre (`$match` +
    `$group`, G51) — escolha (b) de AlexandreAlface; a ressalva do ponto 1 fica mais precisa (as projeções usam expressões de
    agregação, G52, e o CRUD da T3.12 já usa `aggregate()`; a fronteira é "sem *pipeline* analítica que responda a P1–P3");
    os tempos citados passam a ser os da corrida gravada (antes eram os da 1.ª corrida — erro do tutor); 71 conferências.
- *Correção de unidade (2026-12-07, secção 1 — script 32; sem decisão nova):* na revisão de 2026-12-06 (ponto 3, V3), o
  pico de "Python a agrupar" é **5.333 MiB = 5,2 GiB** (`resultados/21_preparacao_memoria.txt`, V6), não "5,3 GiB".

- *Revisão (2026-12-07, T5.2 — administração; nota `modelacao/T5.2_propostas/AlexandreAlface.md`, AlexandreAlface sozinho,
  mppc-dev só aceita o PR):* evidência `resultados/30_administracao_faostat_trade.txt` (script 30; `faostat_trade` só lida,
  `dbHash` igual no início e no fim; 28 conferências iguais; uma corrida, tempos indicativos); fontes G55–G61 (a ler).
  1. **Causa dos +45% de disco (ponto 2 da revisão T3.9) — medida:** na `faostat_trade` (zstd) a `trade_flows` ocupa 446,8
     MiB no disco, dos quais **145,9 MiB livres para reuso** (`freeStorageSize`, G58) e 300,9 em uso; a mesma coleção
     restaurada de um `mongodump` ocupa 308,0 MiB (≈ carga direta 1986–2024 do script 25: 308,2) → 1,451×, a mesma razão
     medida com snappy (802,4 / 554,8 = 1,446×). Dedução (mecanismo não medido): a carga 2 altera 941.016 documentos, que
     crescem; o WiredTiger escreve-os noutro sítio e deixa o espaço antigo livre, sem encolher o ficheiro. `compact` com
     `dryRun` (só estima, G57): 132,0 MiB recuperáveis.
  2. **Índices (D10, revisão T3.11, ponto 4):** recriados pelo `mongorestore` depois dos dados, 113,7 vs 160,6 MiB
     (`chave_unica` 38,3 vs 80,2, como na T3.11). Disco + índices: 421,7 vs 607,3 MiB (−30,6%).
  3. **Backup:** `mongodump` 8,9 s / 2.249,9 MiB; com `--gzip` 17,7 s / 287,7 MiB; restauro ~95 s (94,1 na mesma instância,
     95,6 num contentor novo), conferido por contagens, índices, opções (validador, zstd) e `dbHash`. Recarregar do Parquet
     (script 23) leva 613,4 s. Sem `--oplog` (exige oplog/replica set, G55): o dump só é de um instante se não houver
     escritas — o 30 recusa bases com cargas por terminar.
  4. **Ambiente:** `mongodb/docker-compose.yml` (mongo:8.0, volume `mongodb-data`, `127.0.0.1:27017`; nomes e porta por
     variáveis) testado num contentor/porta/volume temporários: mesma imagem (ID) e versão 8.0.38, mesmo `dbHash` depois de
     restaurar lá o dump. Diferença registada: o contentor à mão está na rede `mongo-net`; o compose usa a sua.
  5. **Propostas do tutor (por confirmar):** (A) **não compactar** a `faostat_trade` agora (607,3 MiB, disco local com
     folga; o espaço livre é para reuso; para o Atlas, um `mongorestore` já a leva compacta — dedução, plano do Atlas sem
     fonte); (B) **política de backup**: `mongodump --gzip` depois de cada carga terminada, guardado fora desta máquina, e o
     release da FAO (zips + Parquet + manifesto) como 2.º caminho; (C) não declarar a `mongo-net` no compose.
  - *Confirmação (2026-12-07):* AlexandreAlface confirmou as três propostas do ponto 5 ("sim, todas") → **propostas do
    tutor, confirmadas pelo grupo** (declarar na T6.2): não compactar agora; `mongodump --gzip` depois de cada carga, fora
    desta máquina, com o release da FAO como 2.º caminho; sem `mongo-net` no compose.

## D13 — Seleção e justificação do modelo NoSQL (documento / MongoDB)
- Estado: **decidida e revista** (2026-12-07 — T2.1, #11, proposta de `mppc-dev` em `modelacao/T2.1_propostas/mppc-dev.md` e rascunho da Secção 2 em `relatorio/02_modelo_nosql.md`, revista com o feedback do PR #53 de `AlexandreAlface`).
- Alternativas consideradas: **Documento (MongoDB — escolhido)** · Chave-Valor puro (ex.: Redis strings / Memcached; distinguindo extensões como Redis Hashes) · Família de Colunas / *Wide-Column* (ex.: Apache Cassandra, HBase) · Grafo (ex.: Neo4j) · Modelo Relacional como referência crítica (ex.: PostgreSQL).
- Critérios objetivos (7, ligados aos padrões de acesso medidos): (1) filtros por múltiplos atributos / índices secundários; (2) agregações analíticas alargadas (P1 `≤52,5%`, P2 `47,5%`); (3) estrutura dos dados e Variedade; (4) atualização incremental idempotente (D2: `94,5%` alterações em `2024`); (5) relações multi-salto vs referências pequenas (`~15 KB`); (6) integridade e validação; (7) escalabilidade horizontal, replicação e viabilidade em `8 GB` (Fase 2).
- Porquê **Documento (MongoDB)** — **modelo NoSQL que melhor encaixa** no perfil misto **P1–P3 + CRUD + D2 + Veracidade**:
  - **Agregado + 4 índices numa só coleção principal (`trade_flows`, D5):** agrupa a série temporal (`1–39` anos), quantidade, valor e flags num único documento (sem duplicar tabelas nem gerir índices manuais na aplicação). Índices medidos: `IXSCAN` em P3 (`12 ms` filtro / `151 ms` agregação), Portugal (`13–23 ms` filtro / `210 ms` agregação), P1 cereais com `{flow, item_code}` (`2.460 → 362 ms`, `6,8×` mais rápida — `26_indices_faostat_trade.txt`), e P2 com `IXSCAN(flow_item)` (`23.023 ms` vs `22.737 ms` sem ele, `+1,3%`, linha 52). Validação `$jsonSchema` + `$expr` `$$NOW` (`strict`/`error`, D11), atualização atómica idempotente `F1` (D12) e distribuição nativa (*replica set*, *sharding*, *Change Streams* e RBAC na Fase 2).
  - **Modelos NoSQL rejeitados:** **Chave-Valor puro** tem valor opaco (sem índices secundários nem agregação declarativa no servidor; no modelo puro `chave → blob`, atualizar um ano exige *read-modify-write* — embora um Redis `Hash` permita `HSET` por ano [N3], continua sem agregações analíticas multi-atributo nativas; e sistemas como DynamoDB fogem ao K-V puro por terem GSI/LSI e `UpdateItem`); **Família de Colunas (*Wide-Column*, distinto de colunar OLAP como Parquet/DuckDB)** exige modelação *query-driven* sem *joins* [N4]: embora um `INSERT` no Cassandra seja *upsert* idempotente, servir P1, P2, P3 e declarante obrigaria a duplicar dados em múltiplas tabelas desnormalizadas (agravando espaço e manutenção nas `996k` atualizações anuais da D2), com suporte limitado a agregações analíticas (nota: Cassandra é *masterless*, HBase não); **Grafo** otimiza travessias multi-salto [N5], mas P1/P2 nem usam `partner_code`, P3 tem 1 só salto (`12 ms`) e `221` países para `3,32 M` séries / `26,3 M` entradas anuais (distribuídas por `558` produtos — dedução: multigrafo denso) privilegiam agregações numéricas e dificultam o *sharding* (grafo só compensaria em perguntas futuras multi-salto, ex.: reexportação/triangulação).
  - **Tese da Variedade neutra, Relacional como referência e Persistência poliglota (decisão alinhada com `AlexandreAlface` na revisão do PR #53):** assume-se a **Variedade como neutra** neste *dataset* — a origem é tabular uniforme (`16` colunas, D0; distinto de Velocidade anual), e embora haja heterogeneidade medida (7 combinações de medidas, flags opcionais, séries `1–39` anos), uma tabela relacional longa com colunas opcionais guarda-a sem EAV (no PostgreSQL um `NULL` custa apenas 1 bit no *null bitmap* [N6]; os `792,3 MiB` de `V5` vs `V9` no script `16` são apenas uma otimização interna do BSON por repetir nomes de campos, não argumento contra SQL). Reconhece-se honestamente que o **PostgreSQL** oferece **integridade referencial nativa (`FOREIGN KEY`)**, SQL maduro para P1/P2, `INSERT ... ON CONFLICT` por ano mais simples do que a `F1`, e replicação + *logical decoding* nativos [N6] (dedução: suportaria o volume em máquina única, sem equiparar o seu tamanho ao `zstd` do MongoDB). Em contrapartida, o modelo documental ganha pelo **agregado** (dedução: em PostgreSQL, `23 bytes` de cabeçalho de tuplo por linha [N6] custariam `~577 MiB` só em cabeçalhos para `26,3 M` entradas), pela **distribuição horizontal nativa na Fase 2** e pelo **enquadramento da UC [E1]**. Nas agregações pesadas de preparação, o projeto usa já um motor colunar analítico (**Parquet + DuckDB**), ilustrando **persistência poliglota** [N1].
  - **Compromissos explicitamente aceites:** (1) sem *foreign keys* nativas (mitigado no carregador `23_carregar.py`: `0` códigos órfãos); (2) P2 (`47,5%`, `23.023 ms` com `IXSCAN(flow_item)`, quase idêntico a `COLLSCAN` `22.737 ms` — script `26`) e filtros pouco seletivos não beneficiam de índices tradicionais (`{years.year}` piorou P1 `3,3×` e P2 `+45%` — G41, G42); (3) limite de `16 MiB`/doc verificado longe do teto (maior doc `4.344 B`, script `16`). *(O compromisso *soft state*/BASE da coleção derivada C é tratado na Secção 4 / D4.)* Na máquina de `8 GB`, o MongoDB 8.0.23 + WiredTiger `zstd` concluiu a carga completa com `0` falhas (`505,9 MiB` com 3 índices na T3.9 — `2.249,8 MiB` = `2,20 GiB` BSON descomprimido; sem afirmar desempenho comparativo face a outros motores não testados, Regra 5).
- Evidência (só MongoDB medido; restantes modelos da literatura): `resultados/02_perfil.txt`, `11_custo_nomes.txt`, `12_tamanho_modelos.txt`, `13_documentos_por_filtro.txt`, `15_ingestao_incremental.txt`, `16_esquema_campos.txt`, `17_validacao_jsonschema.txt`, `18_revisao_indices_tipos.txt`, `23_carregar_faostat_trade*.txt`, `25_nomes_disco_todos.txt`, `26_indices_faostat_trade*.txt`; ficha `modelacao/T2.1_propostas/mppc-dev.md`; rascunho `relatorio/02_modelo_nosql.md`.
- Fontes: `[N1–N7]` em `docs/fontes/REFERENCIAS.md` (todos os URLs testados em HTTP 200; **estado `a ler`** — validar antes do relatório final); `[G41–G45]` (`a ler`, T3.11); `[G1, G3–G5, G7–G9, G11, G24–G25, G29–G31, G36]`, `[D1–D3, M1–M2, E1]` (verificadas).
- Transparência (Regra 1): resposta guiada de `mppc-dev` em `a2`; intuições de `mppc-dev` com afinamentos do tutor confirmados em `c6`, `c7` e `d8`; **propostas do tutor, confirmadas por `mppc-dev`** em `a1`, `b3–b5`, `d9`, `e10`, `e11` e na opção sem script novo para densidade do grafo; tese da Variedade neutra e reequilíbrio do Relacional propostos na revisão de `AlexandreAlface` e confirmados por `mppc-dev`.

## D14 — Topologia de *replica set* e distribuição de carga (T4.2, #27)
*(Nota de numeração: `D13` está reservada para a T2.1 no PR #53, ainda aberto na criação desta branch.)*
- Estado: **decidida** (2026-12-07 — T4.2, #27; proposta individual de `mppc-dev`, para revisão de `AlexandreAlface`; **proposta do tutor, confirmada por `mppc-dev`** — declarar na T6.2).
- Evidência: `resultados/23_carregar_faostat_trade*.txt`, `26_indices_faostat_trade*.txt`, `28_consultas_faostat_trade.txt`, `29_desempenho_faostat_trade.txt`; `modelacao/T4_propostas/mppc-dev.md` (Bloco B). Fontes: `G3` (verificada); `A5`, `A6`, `A7`, `A10` (`a ler`).
- **Decisão:**
  1. **Topologia-alvo: 3 nós com dados — `P-S-S` (1 *Primary* + 2 *Secondaries*, todos votantes).**
     - Quórum = $\lfloor 3/2 \rfloor + 1 = 2$ votos → tolera a falha simultânea de **1 nó** (inclusive o *Primary*), com eleição automática de novo *Primary* sem perda de redundância (`[A5]`, `[A6]`). Satisfaz também o pré-requisito técnico dos *Change Streams* (D2, `[G3]`).
     - *Alternativas rejeitadas:* **2 nós sem árbitro** (quórum 2/2 → tolera 0 falhas); **4 nós** (quórum 3/4 → mesma tolerância de 1 falha com +33% de custo); **5 nós com dados** (tolera 2 falhas, mas desproporcionado para `607,3 MiB` em disco e 1 carga anual); **`P-S-A` (2 nós com dados + 1 *Arbiter*)** (só 2 nós com dados → combinado com `w: "majority"`, a queda do único *Secondary* bloqueia/expira escritas maioritárias e provoca pressão na cache WiredTiger `[A6]`, `[A10]`).
  2. **Encaminhamento de escritas e leituras:**
     - *Escritas (`23_carregar.py`, CRUD):* sempre no **Primary** (arquitetura *single-primary* `[A5]`), replicadas para os *Secondaries* via `oplog` (`[A7]`).
     - *Consultas analíticas pesadas (P1–P3, ex.: agregação P2 `~23 s`, `COLLSCAN` `~2,5 s`), `mongodump` (T5.2) e Change Streams (Fase 2):* preferencialmente em **Secondaries (`readPreference: "secondaryPreferred"`)** (`[A7]`), isolando o *Primary*; o *replication lag* durante os 2–5 min da carga anual é aceitável num dataset anual com ~1 ano de atraso na fonte.
     - *Exceção obrigatória:* as **verificações pós-carga do `23_carregar.py`** (antes de gravar `loads.finished_at`) correm sempre com **`readPreference: "primary"`** (+ `readConcern: "majority"`, D16) para validar exatamente os dados acabados de carregar.
  3. **Fronteira Fase 1 vs Fase 2 e recursos:** a Fase 1 fundamenta a topologia (execução atual em *standalone*, onde um `SIGKILL` na T3.9 parou o serviço `4 s` e invalidou `estimatedDocumentCount()`); a Fase 2 implementa o `P-S-S`, ensaios de *failover* e *Change Streams*. *Dedução de recursos:* 3 réplicas triplicam disco+índices (`dedução:` `3 × 607,3 MiB ≈ 1,8 GiB`) mais o `oplog` por nó (omissão MongoDB 8.0: 5% do disco livre, `990 MB`–`50 GB` `[A7]` — corrigido de `MiB`/`GiB` na auditoria de fontes de 2026-12-07), exigindo limitar `--wiredTigerCacheSizeGB` em ensaios Docker na máquina de 8 GB (com folga em 31 GiB ou MongoDB Atlas).

## D15 — Estratégia de *sharding* e seleção da *shard key* (T4.3, #28)
- Estado: **decidida** (2026-12-07 — T4.3, #28; proposta individual de `mppc-dev`, para revisão de `AlexandreAlface`; **proposta do tutor, confirmada por `mppc-dev`** — declarar na T6.2).
- Evidência: `resultados/31_perfil_sharding.txt` (`analises/31_perfil_sharding.py`, DuckDB `4GB`, todas as conferências iguais), `resultados/02_por_declarante.csv`, `13_documentos_por_filtro.txt`, `15_ingestao_incremental.txt`, `26_indices_faostat_trade*.txt`; `modelacao/T4_propostas/mppc-dev.md` (Bloco C). Fontes: `A8`, `A9` (`a ler`).
- **Decisão:**
  1. **Necessidade atual vs crescimento futuro (honestidade crítica):** com **`607,3 MiB`** em disco+índices (`446,8 MiB` `zstd` + `160,6 MiB` índices) e `2.249,8 MiB` de BSON descomprimido (crescimento anual de `+55.294` docs = `+1,7%` em 2024), `trade_flows` **não precisa de *sharding* hoje por volume** (cabe inteira até na cache de `3.543 MiB` da máquina de 8 GB). Propõe-se para a implementação experimental da Fase 2 (20%) e para escalar em cenários futuros (multi-domínio FAOSTAT/UN Comtrade mensal, histórico multi-release sem sobrescrever revisões, coleção `mirror_flows` com `18,7 M` docs e paralelização de agregações globais como P2 `~23 s`).
  2. **Coleções *sharded* vs não-*sharded*:** **`trade_flows`** (e, na Fase 2, **`mirror_flows`**) são *sharded*; **`countries` (`221`), `items` (`572`), `flags` (`4`) e `loads` (`2`)** ficam **não-*sharded*** (`< 0,2 MiB` no total, evitando sobrecusto de encaminhamento em `$lookup`).
  3. ***Shard key* de `trade_flows`: `{partner_code: 1, flow: 1, reporter_code: 1}`** (*ranged compound shard key*, prefixo de 3 campos de `chave_unica`).
     - *Medido (`resultados/31_perfil_sharding.txt`):* cardinalidade **`58.215`**; mediana `17` docs, p95 `262`, **máximo `458` docs (`0,0138%` da coleção)** e `14.717` entradas de ano (`0,0559%`; `dedução:` ~1,2 MiB BSON — >100× abaixo do *chunk* por omissão de `128 MB` `[A8]`, eliminando *jumbo chunks*); na carga de `2024`, as `996.310` escritas distribuem-se por **`27.956` chaves distintas** (zero monotonicidade / sem *write hotspot*).
     - *Compatibilidade e zero índice extra:* é **prefixo exato de `chave_unica`** (`{partner_code, flow, reporter_code, item_code}`), requisito do MongoDB para garantir **unicidade global numa coleção *sharded*** (`[A9]`), sem criar qualquer índice novo.
     - *Isolamento (*targeted* vs *scatter-gather*):* ***targeted*** em **P3** (`partner_code: 185, flow: "Import"`, `15.628` docs), **CRUD R1** e **100% dos *upserts* da carga anual `F1`**; ***scatter-gather*** em **P1**, **P2** e consultas só por `reporter_code` — compromisso aceite porque na **P2** (`47,5%` dos docs, `~23 s`) paraleliza a agregação entre *shards* e na **P1** cada *shard* usa localmente o índice `flow_item`. Prefere-se o prefixo de 3 campos à chave completa de 4 campos (`3.319.673` valores, também válida) por manter juntos no mesmo *chunk* todos os produtos de um mesmo par bilateral `(parceiro, sentido, declarante)`.
     - *Alternativas rejeitadas:* `{flow}` (card. `2`, `52,50%` num valor, *jumbo chunks*); `{_id: 1}` (monotónica) e `{_id: "hashed"}` (quebra unicidade global e tudo *scatter-gather*); `{reporter_code}` (card. `195`, máx. `80.024` docs = `2,41%`, rácio `181×` em docs B2 e `833×` em linhas do Parquet `02_por_declarante.csv`), `{reporter_code, flow}` (`390`), `{item_code}` (`558`) e `{flow, item_code}` (`1.107`) — nenhuma é prefixo de `chave_unica`, impedindo unicidade global (`[A9]`); `{partner_code}` (`220`, máx. `2,38%`) e `{partner_code, flow}` (`439`, máx. `1,48%`) — cardinalidade moderada com risco de *jumbo chunks* sob crescimento futuro; *hashed* composto — índices *hashed* não admitem restrição `unique` (`[A9]`).
  4. ***Shard key* de `mirror_flows` (modelo C, Fase 2): `{exporter_code: 1, importer_code: 1}`** (medido: card. `34.495`, máx. `15.490` docs = `0,08%`, `19.295` chaves tocadas em `2024`; prefixo da chave única de C e localidade bilateral; refinável para `{exporter_code: 1, importer_code: 1, item_code: 1}`, card. `2.265.866`, máx. `39` docs, se passar a granularidade mensal). *Rejeitada:* `{year: 1}` (medido: card. `39` e **`card.2024 = 1`** → 100% dos `718.345` docs de 2024 num único *shard* monotónico — *write hotspot*).

## D16 — *Read concern*, *write concern* e posicionamento CAP / PACELC (T4.4, #29)
- Estado: **decidida** (2026-12-07 — T4.4, #29; proposta individual de `mppc-dev`, para revisão de `AlexandreAlface`; **proposta do tutor, confirmada por `mppc-dev`** — declarar na T6.2).
- Evidência: `DECISOES.md` (D2, D4, D5, D12, D14); `modelacao/T4_propostas/mppc-dev.md` (Bloco D). Fontes: `G31` (verificada); `A1`, `A2`, `A3`, `A6`, `A7`, `A10`, `A11`, `A12` (`a ler`).
- **Decisão:**
  1. **Posicionamento CAP e PACELC:** num *replica set* `P-S-S` sob partição de rede (`P`), o MongoDB é **CP** (`[A1]`, `[A6]`, `[A12]`): só o lado com maioria ($\ge 2$ de 3 nós) mantém ou elege um *Primary* e aceita escritas; o nó isolado recusa escritas para impedir *split-brain*. *Nuance:* configurações permissivas (`w: 1` + `readConcern: "local"` + `secondaryPreferred`) degradam garantias para leituras *stale* e *rollbacks*. Em **PACELC (`[A3]`)**: **PC** em partição; em operação normal (**E**), **EC** nas cargas/verificações (`w: "majority"`, `readConcern: "majority"`) e **EL** em leituras analíticas em *Secondaries* (`secondaryPreferred`).
  2. ***Write concern*:** **`{ w: "majority", j: true }`** (com `wtimeout` explícito, ex. `10.000 ms` — `dedução:` ajustável na Fase 2; `w: "majority"` já é omissão no MongoDB 8.0 em `P-S-S` `[A10]`) para **todas as escritas** (`loads`, referências e lotes de `5.000` do `23_carregar.py` em `trade_flows`). *Porquê:* com 1–2 cargas anuais (~5–10 min face a ~1 ano de atraso da FAO), o sobrecusto de latência é irrelevante, enquanto `w: 1` arriscaria *rollback* de lotes ou de `loads.finished_at` após *failover* do *Primary* (`[A10]`, `[A12]`). A Fase 2 mede o impacto real de `w: 1` vs `w: "majority"` no *replay* anual (D2).
  3. ***Read concern*:**
     - *Verificações pós-carga do `23_carregar.py` (antes de gravar `loads.finished_at`):* **`readConcern: "majority"`** + **`readPreference: "primary"`** (`[A11]`) — valida apenas dados duravelmente replicados e imunes a *rollback*.
     - *Consultas analíticas P1–P3:* **`readConcern: "majority"`** + **`readPreference: "secondaryPreferred"`** (`[A7]`, `[A11]`) — lê do *majority-commit point* sem *dirty reads* nem *rollbacks*, descarregando o *Primary*.
     - *Alternativas rejeitadas / reservadas:* **`"linearizable"`** rejeitado (quórum no *Primary* a cada leitura `[A11]`, latência desproporcionada para dados anuais); **`"local"`** preterido (admite leitura de dados sujeitos a *rollback* durante cargas); **`"snapshot"`** (`[A11]`) reservado para eventuais agregações longas (ex.: P2 `~23 s`) executadas durante uma janela de carga que exijam retrato pontual sem mistura entre blocos.
  4. **Síntese integradora CAP + BASE:** sem contradição porque operam em **camadas distintas** — **CP** na camada de replicação/armazenamento (`P-S-S` + `majority` + atomicidade por documento `G31`) e **BASE** na camada aplicacional e dados derivados (cargas incrementais em lotes de `5.000` em `trade_flows` e regeneração assíncrona de `mirror_flows` via *Change Streams*, D4/D5).

## D17 — Enquadramento da arquitetura nas arquiteturas de referência da UC (FB1, #69)
- Estado: **decidida e confirmada** (2026-12-29 — FB1, #69; decidida por `mppc-dev` em modo tutor e **confirmada por `AlexandreAlface`** na revisão do PR #73, com acertos de rigor incorporados).
- Contexto: feedback da docente da Fase 1 (*«Descrever a arquitetura de acordo com as abordadas na aula (Lambda, ...)»*). Inventário confirmado nos slides da UC (*Big Data architectures*, 16 slides, e *IoT, Big Data and Business*, 13 slides): **Lambda**, **Kappa**, **Microsoft Big Data Architecture**, **IoT Architecture**, **Emerging Architecture 1 (*Change Feed*)**, **Emerging Architecture 2 (*Medallion* — Bronze/Silver/Gold)** e **NIST Big Data Reference Architecture**.
- Alternativas consideradas:
  - **(A) Lambda simplificada (apenas *Cold Path*: *Batch Layer* + *Serving Layer*, sem *Speed Layer* de ingestão) + parte reativa do Padrão Emergente *Change Feed* na Fase 2** — **ESCOLHIDA** (`mppc-dev`, confirmada por `AlexandreAlface`).
  - **(B) Medallion (*Bronze → Silver → Gold*) como enquadramento principal** — mantida como visão complementar de qualidade de dados.
  - **(C) Microsoft Big Data Architecture (ramo *batch*) ou NIST como enquadramento principal** — mantidas como alinhamento estrutural e conceptual de papéis na tabela comparativa.
  - **Kappa** (proposta inicial de `mppc-dev`, revista e rejeitada após crítica de tutor) — elimina a *Batch Layer* e exige *streaming* contínuo na entrada (*unified event log*), o que contradiz a dispensa da *Speed Layer* para um dataset em lote (1 a 2 releases completos por ano, mais revisões pontuais).
  - **IoT Architecture** — rejeitada por ser orientada a sensores, gateways e telemetria em tempo real.
- **Decisão (Opção A, revista no PR #73):**
  1. **Arquitetura Lambda simplificada (*Cold Path*):**
     - *Data Source:* FAOSTAT Detailed Trade Matrix (1 a 2 releases completos por ano, mais revisões pontuais — em 2023 houve 4 atualizações, 2 delas revisões [D3]; a FAO corrige dados antigos; CSV `7,91 GiB`).
     - ***Batch Layer*:** *master dataset* imutável formado por **cada release guardado** (zips originais da FAO + `sha256` + `tm_long.parquet`, `404,0 MiB`, `52.410.630` linhas) + processamento em lote com DuckDB (`4 GB` RAM, script 22) e carregador (script 23: 1.ª carga `insert_many`, cargas seguintes com a operação incremental idempotente `F1`).
     - ***Serving Layer*:** MongoDB 8.0 (`faostat_trade`) com as *batch views* indexadas — `trade_flows` (`3.319.673` docs, 4 índices, `zstd`, `$jsonSchema`, `607,3 MiB` disco + índices), coleções de referência (`countries`, `items`, `flags`, `loads`: `0,21 MiB` com índices) e, na Fase 2, a vista derivada `mirror_flows` (`18.740.781` docs, criada inicialmente por `$merge` — D5, `#22`).
     - ***Speed Layer* (*Hot Path*) dispensada:** sem *broker* de *streaming* (ex.: Kafka / Event Hubs) nem motor de *stream processing* na entrada, pois os dados chegam em lote (1 a 2 releases completos/ano + revisões pontuais, atraso ~1 ano na fonte — D3).
  2. **Parte reativa do Padrão Emergente *Change Feed* (Fase 2):** no artigo original de Anthony Mashford `[A15]`, o padrão *Change Feed* funde a *Batch Layer* e a *Speed Layer* numa só camada; **no nosso projeto usamos apenas a parte que reage às alterações da base**, implementada com **MongoDB *Change Streams*** `[G3]` sobre `trade_flows` (`P-S-S`, D14). Depois de `mirror_flows` ser criada inicialmente por `$merge`, os *Change Streams* mantêm-na atualizada (`718.345` docs em 2024 = `3,8%`) e suportam futuros alertas de qualidade (D2). *Porquê usá-los com poucas cargas por ano (D2):* `mirror_flows` fica atualizada mais cedo, apanha alterações feitas fora da carga (CRUD) e a carga não precisa de conhecer `mirror_flows` — reconhecendo honestamente que o ganho de rapidez é pequeno.
  3. **Consumo (*Analytics Client*), Segurança e Papéis:** o consumo (CRUD bidirecional na `trade_flows`, consultas C1–C9, agregações P1–P3 e visualizações) corresponde a **Análise Descritiva** (*«What happened?»*, D6) e ao papel ***Data Consumer*** da NIST `[A17]`; o controlo de acesso **RBAC** vive na base de dados / *Security Fabric* (não no cliente analítico).
- Evidência e artefactos: medições da Fase 1 em `resultados/` (scripts `01`, `15`, `22`, `23`, `26`, `28`, `30`); diagrama vetorial `relatorio/latex/figuras/arquitetura_lambda_changefeed.pdf` (`gerar_fig_arquitetura_lambda.py`); texto em `relatorio/05_enquadramento_arquitetura_fb1.md`.
- Fontes: `G3` (`verificada`); `A13`, `A14`, `A15`, `A16`, `A17` em `docs/fontes/REFERENCIAS.md` (HTTP 200 verificados em `2026-12-29`, estado **`a ler`** até confirmação de leitura pelo grupo — Regra 4).
- Transparência (Regra 1 e 3): `mppc-dev` forneceu os slides da UC e propôs o mapeamento inicial; o tutor apontou dois desvios (localização do MongoDB na *Serving Layer* e natureza *streaming-first* da Kappa) e apresentou as opções A/B/C; `mppc-dev` confirmou as correções e escolheu a Opção A; `AlexandreAlface` confirmou a D17 e propôs os acertos de rigor incorporados na revisão do PR #73.

## D18 — Documentação completa do esquema MongoDB (Normalizado vs. *Embedded*) e alinhamento de `mirror_flows` (FB2, #70)
- Estado: **decidida e confirmada** (2026-12-29 — FB2, #70, feedback da docente da Fase 1; proposta de `mppc-dev` **confirmada por `AlexandreAlface`** na revisão do PR #74, incluindo a confirmação do esquema alvo de `mirror_flows` para a T3.10 `#22`, com acertos de rigor incorporados).
- Contexto: feedback da docente da Fase 1 (*«Apresentar um exemplo da estrutura/esquema do MongoDB usado, permitindo compreender as coleções, os documentos e quais são normalizados ou embedded»*). O esquema das 5 coleções em produção (`trade_flows`, `countries`, `items`, `flags`, `loads`) mantém-se inalterado face à **D11**; faltava apresentá-lo de forma completa (todos os JSON reais + diagrama visual + fronteira explícita *embedded* vs. normalizado) e alinhar a convenção de campos da coleção derivada `mirror_flows` (Fase 2) com a `D11` e a `D15`.
- **Decisão:**
  1. **Exemplos reais determinísticos de todas as 5 coleções e verificação integral (Opção A, escolhida por `mppc-dev`):** extraídos diretamente da `faostat_trade` sem dados sintéticos pelo script só de leitura `analises/36_exemplos_esquema.py` → `resultados/36_exemplos_esquema.txt` (`23/23` verificações OK, `0` falhas), comparando exatamente os 5 validadores da base contra `AlexandreAlface_validadores.json`, validando `block_compressor=zstd`, verificando `0` códigos órfãos em **toda** a `trade_flows` (`195` declarantes, `220` parceiros, `558` produtos, cargas `1`/`2`, flags `E`/`I`/`X`) e usando chaves fixas determinísticas (`174/203/261` Export, `174/68/976` Export, `174/106/831` Import com `flag_t: "I"`, `223/179/1181` Export com `number: 0`).
  2. **Distinção explícita *Embedded* vs. *Normalizado (Referenced)*:**
     - **Embutido (*embedded*):** `trade_flows.years[]` (`1..39` anos, máx. `4.344 B ≪ 16 MiB`), `years[].quantity` (`t`/`head`/`number`, podendo `t` e `head` coexistir), `years[].flag_*` (código opcional, ausente = `"A"`), `items.quantity_units[]`, `loads.years_loaded[]` e `loads.source_files[]`.
     - **Normalizado (*referenced*):** `countries` (`221`), `items` (`572`), `flags` (`4`) e `loads` (ligadas por código e resolvidas por `$lookup` apenas no fim; evitam repetir `151,4 MiB` de nomes nos `3.319.673` documentos de `trade_flows` — `6,7%` do BSON, script `36`, face a `2.467 MiB` nas `52,4 M` linhas do CSV, script `11` — ocupando `0,21 MiB` com índices no conjunto das 4 coleções de referência, `~15 KB` só em texto, e permitindo atualizar `loads.finished_at` num só documento).
  3. **Alinhamento do esquema alvo de `mirror_flows` (Fase 2, Issue `#22` — proposta do tutor, confirmada por `mppc-dev` e confirmada por `AlexandreAlface` na revisão do PR #74):** abandonar a convenção antiga em português com nomes embutidos de `modelacao/padroes_de_acesso.md` e alinhar com `D11`/`D15` — campos normalizados `exporter_code`, `importer_code`, `item_code`, `year` + subdocumentos embutidos opcionais `by_exporter` e `by_importer` (`{quantity, value_1000usd, flag_*, load_id}`), marcados explicitamente como esquema alvo da Fase 2. Os `18.740.781` documentos excluem `30.365` registos de auto-comércio (`exporter_code == importer_code`, medido no script `36`; sem essa exclusão no `$merge` da `#22` seriam `18.771.146`).
- Evidência e artefactos: `analises/36_exemplos_esquema.py` → `resultados/36_exemplos_esquema.txt`; diagrama vetorial `relatorio/latex/figuras/esquema_mongodb_colecoes.pdf` (`15 cm`, `gerar_fig_esquema_mongodb.py`); texto `relatorio/06_esquema_mongodb_fb2.md`.
- Fontes: `N7`, `G1`, `G2`, `G4–G19` (todas já `verificada` em `docs/fontes/REFERENCIAS.md`; sem fontes novas).
- Transparência (Regra 1 e 3): `mppc-dev` apresentou a classificação inicial (trocando inicialmente *embedded* e *referenced*), o tutor corrigiu o conceito com exemplos reais da `faostat_trade` e explicou o alinhamento de `mirror_flows`; `mppc-dev` confirmou a compreensão, escolheu a Opção A e confirmou o esquema alvo alinhado de `mirror_flows`; `AlexandreAlface` confirmou a D18 e o esquema alvo de `mirror_flows` e propôs os acertos de medição (`151,4 MiB`, `0,21 MiB`, `30.365` auto-comércio, `21` recusados + `6` aceites, verificação integral no script `36` e redesenho do diagrama a `15 cm`) incorporados na revisão do PR #74.

## D19 — Verificação formal da relação Índices ↔ *Shard Key* e índice único de `mirror_flows` (FB3, #71)
- Estado: **decidida e confirmada** (2026-12-29 — FB3, #71, feedback da docente da Fase 1; **proposta do tutor, confirmada por `mppc-dev` e confirmada por `AlexandreAlface`** na revisão do PR #75, com acertos de rigor incorporados; validação experimental `FB3.5` pendente do *sharded cluster* da Fase 2).
- Contexto: feedback da docente da Fase 1 (*«Por último, verificar a relação entre os índices e a shard key»*). Complementa `D10`, `D11` e `D15` auditando os 4 índices reais de `trade_flows` face à *shard key* `{partner_code: 1, flow: 1, reporter_code: 1}`, fechando a lacuna dos índices de `mirror_flows` (`#22`) — incluindo a exigência do operador `$merge` `[A18]` — e verificando a compatibilidade das escritas.
- **Decisão (proposta explicada do tutor, confirmada por `mppc-dev` e por `AlexandreAlface`):**
  1. **`trade_flows` — zero índices novos e `sh.shardCollection` sem `unique: true`:** confirmado automaticamente pelo script `37` que `chave_unica` (`{partner_code, flow, reporter_code, item_code}`, `unique: true`, ascendente, não-parcial, não-geoespacial, não-*multikey*, não-texto, não-*wildcard* — cumprindo a lista oficial de limites `[A19]`, onde *sparse* não figura — e não-*hashed* `[A9]`) tem a *shard key* de 3 campos como prefixo exato, suportando-a diretamente sem criar um 5.º índice e sem conflitos de unicidade. Como o mesmo triplo da *shard key* aparece em até `458` documentos (`416` em PT→ES Export; `58.215` triplos no total — medido na `faostat_trade` nas duas máquinas), `sh.shardCollection` corre **sem** `unique: true`, mantendo a unicidade global através dos 4 campos de `chave_unica` `[A9]`.
  2. **Matriz completa dos restantes 3 índices de `trade_flows`:** `_id_` garante unicidade apenas local por *shard* (mitigada por `ObjectId`); *Dedução* (derivada das regras `[A8]`/`[A9]`, por medir no cluster em `FB3.5`): `declarante_flow` (`{reporter_code, flow}`) e `flow_item` (`{flow, item_code}`) não contêm o prefixo `partner_code`, logo fazem *scatter-gather* entre *shards* mantendo `IXSCAN` local em cada *shard* (compromisso aceite: paraleliza a `P2` e reduz documentos lidos na `P1`).
  3. **Compatibilidade das escritas:** auditadas `23_carregar.py` (análise AST no script `37`: apenas `tf.insert_many` na carga inicial L528 e `tf.bulk_write([op_f1(...)])` L530 + `marcar_removidos`), `b2_operacoes.py` e `27_crud.py` — `op_f1`, `apagar_fluxo`, `apagar_ano` e `mudar_valor` filtram pela chave natural completa (*Dedução:* `100%` *targeted* a `1` *shard*); `marcar_removidos` usa `update_many` (*Dedução:* *broadcast* anual controlado).
  4. **`mirror_flows` (Fase 2, `#22`) — especificação de `chave_unica_mirror` e requisito do `$merge` (`[A18]`):** criar o índice único `{exporter_code: 1, importer_code: 1, item_code: 1, year: 1}` (`unique: true`) **antes do primeiro `$merge`**, cujo prefixo exato é a *shard key* `{exporter_code: 1, importer_code: 1}` (`D15`). O `$merge` identifica documentos por `on` e exige um índice único com exatamente esses campos que inclua a *shard key* inteira em coleções *sharded* (`on: ["exporter_code", "importer_code", "item_code", "year"]`; sem `on`, procura também por `_id` — *Dedução:* sendo `_id` novo em cada corrida, nunca encontraria o documento antigo). *Dedução:* garante encaminhamento *targeted* para escritas `$merge`/*Change Streams* e para a `P3` por exportador Rússia (`exporter_code: 185`). Índices secundários opcionais só após medição na Fase 2.
- Evidência e artefactos: `analises/37_auditoria_indices_shardkey.py` → `resultados/37_auditoria_indices_shardkey.txt` (`0` falhas sobre `faostat_trade`, MongoDB `8.0.23`, portátil 8 GB, reproduzido no portátil 32 GB); rascunho `relatorio/07_indices_shard_key_fb3.md`.
- Fontes: `A8`, `A9`, `G11` (`verificada`); `A18` (`$merge`) e `A19` (*MongoDB Limits and Thresholds*) registadas em `docs/fontes/REFERENCIAS.md` (HTTP 200 verificados em `2026-12-29`, estado **`a ler`** até confirmação de leitura humana pelo grupo — Regra 4).
- Transparência (Regra 1 e 3): `mppc-dev` pediu explicação detalhada dos 3 pontos (índice de suporte/`unique: true`, *targeted* vs. *scatter-gather* nos restantes índices e índice único em falta na `mirror_flows`); após explicação passo a passo, confirmou todas as propostas → registar como **proposta do tutor, confirmada por `mppc-dev`** na Declaração de Uso de IA da Fase 2. `AlexandreAlface` confirmou a D19 na revisão do PR #75 e acrescentou os requisitos do `$merge` (`A18`), da lista oficial de limites (`A19`, sem *sparse*), da auditoria explícita a `23_carregar.py` e da marcação `Dedução:` no encaminhamento.

## D20 — Plano da Fase 2, infraestrutura de clusters (Docker/Podman local) e visualização em Python
- Estado: **decidida (proposta de `mppc-dev` para revisão de `AlexandreAlface`)** (2026-12-30 — arranque da Fase 2; revê a intenção preliminar de 2026-12-06 de usar MongoDB Atlas registada na nota da D12).
- Contexto: após o merge dos PRs `#72–#75` (feedback da Fase 1 na `main` @ `14e27d5`) e com prazo indicativo de **30 dias** para a entrega da Fase 2 (`60%` da classificação final), estruturar o mapa completo de tarefas, etiquetas e escolhas técnicas de arranque antes de iniciar implementação.
- **Decisão:**
  1. **Infraestrutura de clusters (*replica set* `P-S-S` e *sharded cluster*): Docker/Podman local** (`docker-compose` versionado em `mongodb/`, respeitando a regra da máquina mais fraca — portátil com 8 GB de RAM, D12 — através de limites de cache WiredTiger). *Porquê:* 100% reprodutível para a docente (coerente com `mongodb/docker-compose.yml` da T5.2), permite configurar `keyFile`, `--auth`, *sharding* real e provocar falhas/partições controladas (*failover* e testes CP). *Alternativa rejeitada:* MongoDB Atlas (o plano gratuito M0 é partilhado e não suporta *sharding* nem testes manuais de *failover*; planos dedicados são pagos).
  2. **Ferramenta de visualizações (≥ 3 gráficos, enunciado §3d): Python** (scripts reprodutíveis em `analises/` sobre resultados reais, gerando figuras vetoriais/PNG diretamente para o relatório LaTeX e apresentação). *Alternativa rejeitada:* Power BI / Tableau (dependência de software externo e menor reprodutibilidade direta em Git).
  3. **Mapa e acompanhamento da Fase 2:** criado `PLANO_FASE2.md` (espelho de `PLANO_FASE1.md`, estado só nas Issues), 5 etiquetas de critério (`f2-1-replicacao`, `f2-2-sharding`, `f2-3-agregacao`, `f2-4-seguranca`, `f2-5-visualizacao`), **19 novas Issues sem responsável atribuído (`#76`–`#94`)** para divisão livre entre os dois membros (juntando-se às 7 `fase-2` já abertas `#10`, `#14`, `#22`, `#38`, `#69`, `#70`, `#71`) e a **Issue mestre `#95`** (*ordem de trabalho em 6 etapas para 30 dias*, fechando a `#39` da Fase 1).
- Evidência e artefactos: `PLANO_FASE2.md`, Issues `#76`–`#95` no GitHub (e etiquetas adicionadas a `#10`, `#14`, `#22`, `#38`, `#69`, `#71`), enunciado `docs/enunciado/ProjetoBigData2026.pdf` (secções 3 e 5).
- Transparência (Regra 1 e 3): a IA estruturou a proposta de mapa por critério de avaliação e apresentou 4 perguntas de decisão; `mppc-dev` decidiu o prazo (30 dias), Docker/Podman local, Python para visualizações e a abertura imediata das Issues livres (`#76`–`#95`) em conjunto com o PR de `PLANO_FASE2.md` para revisão e divisão de tarefas com `AlexandreAlface`.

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
| 2026-12-05 | T3.5: D11 decidida (esquema final: B2, índice único, `paises`/`produtos`/`cargas`/`flags`, validação `$jsonSchema`) **sem a comparação com mppc-dev** (offline; decisão do dono do repositório); revisões de D2 (`load_id`), D7 (nomes em inglês), D10 (um só índice único, `flow`); D3 e D8 apontam para a D11; scripts 16–17; fontes G4–G19 verificadas pelo grupo |
| 2026-12-05 | T3.5, revisão de mppc-dev: D11 revista — `removed_in_load_id`, + índice `{reporter_code, flow}` (D10), coleções `countries`/`items`/`loads`/`flags`, `t` só double e inteiros int/long, ano máximo dinâmico (`$$NOW`); flag e agregados mantêm-se; D2, D3, D8 e D10 apontam para a D11; scripts 18–19; fontes G20–G27 (a ler) |
| 2026-12-06 | T3.7: D12 em análise (proposta de AlexandreAlface, sem a comparação com mppc-dev): `faostat_trade`/`trade_flows`, dois scripts com Parquet intermédio, F1 na carga anual, `insert_many` na inicial, *soft delete* só em `full` e nos anos trazidos, `loads` no início e no fim, verificações; D11 aponta para a D12; script 20; fontes G28–G35 (a ler) |
| 2026-12-06 | T3.7, comparação com mppc-dev: D12 decidida; ponto 3 revisto para V3 (agrupar no DuckDB sem ordenar os anos — com `ORDER BY` falha com 4 GB, achado de mppc-dev); regra "máquina mais fraca"; scripts 21 (variantes com 4 GB) e 22 (script de preparação) |
| 2026-12-06 | T3.8 (sem a comparação com mppc-dev): D12 revista (protótipo Portugal em `faostat_trade_proto`; um só carregador; forma pelo estado da coleção; retoma com F1; `loads` com "já carregado" que verifica, contadores calculados na base; verificações; `finished_at` = terminou e conferiu); D11 revista (`loads.reporter_code`, `loads.docs_before`); `docs/fontes/releases.json`; scripts 23 (carregador) e 24 (variantes) |
| 2026-12-06 | T3.8, comparação com mppc-dev: "já carregado" com o subconjunto e a verificar, retoma automática com F1, verificações por `load_id`; `--lote` no script 23 (ideia de mppc-dev); rejeitados `--modo`, `--sem-indices-secundarios`, `--retomar`; script 22 passa na máquina de 8 GB (317,8 s) |
| 2026-12-06 | T3.9 (sem a comparação com mppc-dev): carga completa na `faostat_trade` (341,3 + 283,7 s, 943 MiB); validador e índices ficam antes (script 24 com o B2 inteiro); verificação (e) medidas = linhas do Parquet; `fsync` antes dos tamanhos; retomas depois de falhas do cliente e do servidor; bug da contagem estimada corrigido no 23; D11 ponto 3 medido (nomes −7,0% no disco; zstd −44,5% em aberto); scripts 24 (blocos) e 25 (novo); fontes G36–G40 (a ler) |
| 2026-12-06 | T3.9, fecho sem a comparação (decisão do dono): zstd na `trade_flows` (D11 revista; o 23 recusa outro compressor); `faostat_trade` recarregada (604,7 MiB disco + índices, era 943,0) e protótipo refeito |
| 2026-12-06 | Atualização dos documentos depois da T3.9: estados da D11/D12, nota do Atlas (604,7 MiB), `esquema_final.md` (campos da `loads`, zstd), `CONTEXTO.md` (máquina de mppc-dev), `PLANO_FASE1.md` (entrega e apresentação a 10/12/2026), fontes G20–G40 verificadas, README com a carga no MongoDB |
| 2026-12-06 | T3.9, validação de mppc-dev na máquina de 8 GB (Windows, MongoDB 8.0.23, zstd): confirmação dos PRs #48/#49 (`zstd`, validador/índices antes, `--lote 5000`); carga completa `faostat_trade` (627,4 + 539,0 s; 505,9 MiB; cache WiredTiger 2.734/3.543 MiB; 0 falhas) e `--lote 1000` (`t39_lote1000`, 654,1 s, pico 339 MiB); correção de 2 notas desatualizadas (`CONTEXTO.md` `fsync`, `DECISOES.md` G28–G35) |
| 2026-12-06 | T3.11 (sem a comparação com mppc-dev): D10/D11 revistas — `{flow, item_code}` criado (P1 6,8× mais rápida, 21,2 MiB), `{years.year}` rejeitado (P1 3,3× mais lenta, 127,4 MiB), `{years.load_id}` rejeitado (+15% na F1); índices antes da carga mantêm-se (+51,7% vs criados depois); `$elemMatch` nas janelas de anos; fronteira T3.13/T5.3; script 26; fontes G41–G45 (a ler) |
| 2026-12-06 | Revisão do PR #51 (mppc-dev): estado da D11 com a T3.11; ficha e `esquema_final.md` com 2.460 → 362 ms (os dois na cópia; na `faostat_trade` 2.500 ms); script 26 corrigido (divisão por zero com 4 índices, bases temporárias protegidas e apagadas em caso de falha, cabeçalho do aquecimento, `--sufixo`); README |
| 2026-12-07 | T3.12 (sem proposta paralela; mppc-dev revê): D12 revista — *soft delete* no carregador (passo 6c, `entries_removed`, 2 verificações novas) com código partilhado `analises/b2_operacoes.py` (★1 A); demonstração com ausência simulada (★2 A); D11 ponto 8 corrigido (filtrar entradas marcadas por entrada, não por documento — medido); D2 com a frase de honestidade do *soft delete*; script 27 (CRUD); fontes G46–G48 (a ler) |
| 2026-12-07 | Revisão preliminar do PR #52 (mppc-dev): tempos da ficha corrigidos; 27 com `--sufixo`, saída só depois das proteções, reposição por conteúdo (+ `--falhar-em C1`), recusa sem os 4 índices, flags não A no R4; 23 com coluna `removidas`, 6c protegido, (c) sem o 2.º teste quando não há marcas (+2,6 s), `--conferir-estado` só com entradas em vigor; G49 |
| 2026-12-07 | T3.13 (sem proposta paralela; mppc-dev revê): D12 revista — a T3.13 não faz agregações (★1 A: `find`/`countDocuments`/`distinct`, sem `aggregate()` nosso; contradição com a D9 corrigida); D9 aponta para lá; 9 consultas C1–C9 com 64 conferências iguais; candidatos para a T5.3 e filtros para a F2 (#37, #38); script 28; fontes G50–G54 (a ler) |
| 2026-12-07 | Revisão do PR #54 (mppc-dev): 9 pontos confirmados — tempos da corrida gravada, `explain` do `countDocuments` (`$match` + `$group`, ★ (b)), C4 com fluxos conferidos, C5 com o recorte do 09 (auto-comércio), C9 com Chile/Maurícia, stdout UTF-8 no 27 e no 28, ressalva da fronteira mais precisa, Issues #37/#38 editadas; 71 conferências |
| 2026-12-07 | Fontes G41–G54 lidas pelo grupo → "verificada" em `REFERENCIAS.md` (segundo AlexandreAlface); as menções "(a ler)" nas revisões acima ficam como histórico |
| 2026-12-07 | T5.3 (sem proposta paralela; mppc-dev revê): D10 revista sem decisão nova — C4 147× mais rápida com o `flow_item`, C1 1,75× mais lenta com ele (só o prefixo `flow`; 0 planos rejeitados), C9 `COLLSCAN` 2,6 s; proposta do tutor: sem `hint` na C1, C4 como exemplo principal no relatório; script 29 |
| 2026-12-07 | T5.3: propostas do tutor confirmadas por AlexandreAlface ("sim, todas") — sem `hint` na C1; C4 exemplo principal no relatório, P1a do 26 a medição que justificou o índice, C1 contra-exemplo |
| 2026-12-07 | T2.1 (#11, `mppc-dev`): D13 decidida e revista após feedback do PR #53 (`AlexandreAlface`) — URLs HTTP 200 de `N1–N7` (`N3`, `N4`, `N6` 5.5.5 + `storage-page-layout` + `logicaldecoding`), correção P2 `IXSCAN(flow_item)` / P1 `2.460–2.500 → 362 ms`, números (`2,20 GiB`, `607,3 MiB` só `trade_flows`, sem `× 558`), deduções marcadas, remoção do argumento `792,3 MiB` vs SQL `NULL`, correção de produtos (DynamoDB, Redis Hashes, HBase, PostgreSQL), Variedade neutra + persistência poliglota e notas do Relacional reequilibradas |
| 2026-12-07 | T5.2 (sem proposta paralela; mppc-dev só aceita): D12 revista — causa dos +45% de disco medida (145,9 MiB livres para reuso; cópia restaurada 308,0 vs 446,8 MiB), backup `mongodump`/`mongorestore` conferido (`dbHash`), `mongodb/docker-compose.yml` testado num contentor temporário; D10 aponta para lá; propostas do tutor A–C por confirmar; script 30; fontes G55–G61 (a ler); correção da ressalva da cache na nota da T5.3 |
| 2026-12-07 | T5.2: propostas do tutor A–C confirmadas por AlexandreAlface ("sim, todas") — não compactar a `faostat_trade` agora; política de backup (`mongodump --gzip` depois de cada carga, fora da máquina; release da FAO como 2.º caminho); sem `mongo-net` no compose |
| 2026-12-07 | Secção 4 (T4.1–T4.4, #26–#29, `mppc-dev`, proposta individual para revisão de `AlexandreAlface`): **D4 fechada** (leituras durante cargas incrementais, `loads.finished_at` vs `years.load_id`, BASE concreto, fronteira CAP vs BASE); **D14 decidida** (*replica set* `P-S-S` de 3 nós, `secondaryPreferred` analítico, `primary` nas verificações pós-carga); **D15 decidida** (*sharding* preparado para crescimento, `trade_flows` com `{partner_code: 1, flow: 1, reporter_code: 1}` — `58.215` chaves, máx. `458` docs, prefixo de `chave_unica`, `27.956` chaves em 2024; `mirror_flows` com `{exporter_code: 1, importer_code: 1}`, rejeitada `{year: 1}`); **D16 decidida** (`w: "majority"` + `j: true`, `readConcern: "majority"`, CAP/PACELC e síntese CP armazenamento + BASE aplicacional); script `31_perfil_sharding.py` → `resultados/31_perfil_sharding.txt`; fontes `A1–A12` (HTTP 200, `a ler`); rascunho `relatorio/04_arquitetura_distribuida.md` |
| 2026-12-07 | Secção 1 (T1.1–T1.6, T1.8; #4–#9, #35), AlexandreAlface: **sem decisão nova** — cap. 2 em LaTeX (5 Vs, Velocidade = D2/D12 implementada e medida, arquitetura, diagrama TikZ); correção de unidade na D12 (5.333 MiB = 5,2 GiB); medido (script 32): a carga incremental de 2024 **não é mais rápida** do que recarregar tudo (escrita 140,6 vs 116,7 s); tabela de factos no apêndice B (formato do relatório — `relatorio/00_mapa.md`) |
| 2026-12-07 | Auditoria de todas as 91 fontes e bibliografia (T6.3 `#33`, `mppc-dev`, branch `t6.3-auditoria-fontes-mppc-dev`, sem decisão nova nem alteração de estados `"a ler"` pela Regra 4): 106 URLs únicos testados + PDFs `A1`, `A3`, `M6` e metadados Crossref (`M1`, `A2`) conferidos; corrigidas unidades do `oplog` em `A7` (`990 MB`–`50 GB` em `REFERENCIAS.md`, D14 e Cap. 5), acrescentados URLs exatos em `A9` (`sharding-shard-key-indexes` e `index-hashed`), atualizado redirect `N5`, escapado `\|` em `G28`, precisado caminho de `D1` e DOI de `M1`; limpo `03-bibliography.bib` (removidos 5 exemplos do template IPBeja e campos `note` internos/`(a ler)` que o `biblatex-apa` imprimiria no PDF; uniformizadas `@online` sem `year` fixo). |
| 2026-12-07 | Relatório (T6.1 #31), AlexandreAlface: **sem itálicos** nos termos em inglês ("fica chato para ler") — alternativa posta de parte: o itálico do modelo do IPBeja (`\ing{}`), que fica a uma linha de distância (`\renewcommand{\ing}` no `01-main-document.tex`); em troca, **Lista de Abreviaturas e Siglas** ligada no modelo (34 siglas + abreviaturas das tabelas e unidades). Revisão da auditoria de fontes do mppc-dev (T6.3 #33): compila sem avisos do `biber`; corpo medido em 21 págs. (`relatorio/00_mapa.md`) |
| 2026-12-07 | Fontes (T6.3 #33), AlexandreAlface: o grupo leu todas as fontes "a ler" ("lemos todas as referências") → 26 passam a **verificada**; **N1 e N2** (livros físicos, não lidos) passam a **não usada** e saem do relatório; G55–G61 verificadas mas **fora do relatório** (decisão de AlexandreAlface). Relatório (T6.1 #31): corte de ~17 linhas no cap. 4 (escolha de AlexandreAlface entre o cap. 4 e o cap. 5) → corpo medido em **20 págs.** (`relatorio/00_mapa.md`) |
| 2026-12-07 | Fontes (T6.3 #33), AlexandreAlface: o RCA passa a citar a **M2** (WITS, online e verificada) em vez da **M1** (Balassa, 1965, artigo sem cópia lida), que passa a "não usada no relatório"; sem livros nem artigos sem cópia nas citações |
| 2026-12-07 | Relatório (T6.1 #31), AlexandreAlface: identificadores explicados num bloco da Lista de Abreviaturas e Siglas (o cap. 1 remete para lá); os casos CRUD mantêm os nomes do script 27 (R, C, U, D) e aparecem no texto como "caso C2" — alternativa posta de parte: renomeá-los, que os desligava da saída gravada |
| 2026-12-08 | Relatório (T6.1 #31), AlexandreAlface: texto dos sete capítulos reescrito em linguagem simples ("qualquer pessoa entende"), com os mesmos números e fontes; listagem das consultas C2/C4/C8 no Apêndice A; nos caps. 2 e 7, "a escrita não é mais rápida, mas com as verificações a carga demora menos do que recarregar tudo" (antes: "não é mais rápida") — alternativa posta de parte: manter o estilo telegráfico, mais curto mas ilegível para quem não fez o trabalho |
| 2026-12-08 | Apresentação (T6.4 #34), AlexandreAlface: PowerPoint `apresentacao_fase1.pptx` com a estrutura, os tempos e os oradores do guião do mppc-dev, texto curto e números do relatório — alternativa posta de parte: converter os slides HTML tal como estão (150–300 palavras por slide e números desatualizados) |
| 2026-12-08 | Apresentação (T6.4 #34), AlexandreAlface ("quero princípio, meio e fim; um slide com o que vai ser falado; explicar o dataset, os campos e as flags; os documentos a que chegámos; o que está feito; slide de conclusão"): PowerPoint revisto de 12 para **19 slides** em quatro partes (contexto e dados · modelo e implementação · arquitetura distribuída · conclusões), com rodapé que mostra a parte atual; slides novos: agenda, o trabalho e o que está feito (requisitos do enunciado → capítulo → estado), uma linha real da FAO com as 16 colunas, unidades e flags, das linhas aos documentos (78 linhas → 1 documento), os campos e as coleções, CRUD, conclusões e fecho; exemplo e contagens do script 33. Oradores em quatro blocos (Alexandre 1–5 e 9–14, Miguel 6–8 e 15–19; 7:50 + 6:50) — **proposta da IA, por confirmar com o mppc-dev**. Alternativas postas de parte: acrescentar os slides sem cortar nas notas (as notas davam ~16 min a 150 palavras/min; encurtadas para ~14 min) e uma divisão por autoria (Alexandre ~9:45, Miguel ~4:55) |
| 2026-12-08 | Apresentação (T6.4 #34), AlexandreAlface (a partir de dois slides de exemplo dele): capa e fecho no estilo escuro com ondas e pontos laranja, a capa com o logótipo da ESTIG e os números de aluno, **sem** os três números (52,4 M, 3,32 M, 607,3 MiB: "não faz sentido estarem logo aqui"); legenda "Como ler" nos gráficos dos slides 9 e 13; slide novo "Dúvidas comuns, já respondidas" depois das conclusões (Parquet, DuckDB, MongoDB vs relacional, release, 2024 incompleto, RCA, soft delete, sha256), com respostas só a partir do relatório e das medições — 20 slides, 14:50 (5 Vs e modelo NoSQL com menos 5 s cada). Referências: nenhum slide de bibliografia (as fontes estão no relatório; o slide das dúvidas remete para lá) |
| 2026-12-08 | Apresentação (T6.4 #34), AlexandreAlface: o slide "O trabalho: o que a Fase 1 pede e o que está feito" passa para depois das Conclusões como **slide de apoio** (só se houver dúvidas sobre o que ficou feito; 0:00 no tempo) — "de resto deixa tudo igual"; única consequência: na agenda, o item passa da parte 1 para a parte 4. Total 14:10 (Alexandre 7:10, Miguel 7:00) |
| 2026-12-08 | Relatório (T6.1 #31), AlexandreAlface (revisão do PDF): cada tamanho de RAM diz que é RAM e de que máquina ("portátil com 32 GB de RAM", "portátil com 8 GB de RAM"; antes "nesta máquina", "máquina de 8 GB", "aqui"); as duas máquinas (processador, threads, RAM, cache do WiredTiger, SO, versões) passam para um **Apêndice D** (script 34; o i7-9750H do portátil com 8 GB de RAM foi indicado pelo grupo, não medido), com remissão nos caps. 2 e 6 e no Apêndice B; "Porquê uma arquitetura Big Data" e "Porquê o MongoDB" (pergunta sem verbo); Tabela 1 fixa depois do parágrafo "Porque não os outros modelos" (antes caía a meio dele); "(proposta do tutor, confirmada pelo grupo)" sai do cap. 6 (fica só na Declaração de Uso de IA, onde explica o registo). Corpo continua em **20 págs.** (12–31) depois de dois cortes de palavras no cap. 4 — alternativa posta de parte: tabela das máquinas no corpo, que não cabia |
| 2026-12-08 | Registo do uso de IA, AlexandreAlface ("retira do main ia/conversas"): as conversas exportadas saem do Git e ficam só no disco de cada membro (`ia/conversas/.gitignore` ignora tudo menos a si próprio; substitui o `.gitkeep`); as 21 que já tinham entrado continuam no histórico (último commit com elas: `8dbeedc`). O resumo de cada sessão continua em `ia/REGISTO_USO_IA.md`, que é o que a Declaração de Uso de IA cita; README, COLABORACAO e CLAUDE.md atualizados — alternativa posta de parte: reescrever o histórico para as apagar de vez (não pedido; obrigaria a forçar o push) |
| 2026-12-08 | Apresentação (T6.4 #34), AlexandreAlface: no PowerPoint, cada tamanho de memória diz que é RAM e de que computador ("portátil com 8 GB de RAM", "computador com 32 GB de RAM", "4 GB de RAM" no DuckDB), no ecrã e nas notas, porque "8 GB" sozinho pode ser lido como disco por quem é leigo. Também corrigido nas notas: "repetimos tudo" no portátil de 8 GB → "repetimos as cargas e as consultas" (as cópias de segurança não foram repetidas lá) |
| 2026-12-08 | Apresentação (T6.4 #34), AlexandreAlface: a agenda (slide 2) deixa de mostrar nomes por parte ("não há cá divisões, não se diz isso"); fica só o capítulo do relatório. Nomes no ecrã só na capa e no fecho; quem fala em cada slide fica apenas nas notas de orador |
| 2026-12-10 | Relatório (T6.1 #31), AlexandreAlface, a partir da revisão do PDF de mppc-dev (ctN, Discord): **sem decisão de modelação nova**. (1) O PDF compilado passa a ir para o Git: a `main` não o tinha porque estava no `.gitignore`. (2) Algarismos alinhados em vez dos "à antiga" do EB Garamond (proposta da IA: o 0 parecia um "o" e o 1 um "I", o que levou a ler "o linhas repetidas"); uma linha no `01-main-document.tex` repõe-nos. (3) Texto: frases soltas tiradas, P1 e P2 reescritas, "Vantagens e limitações do MongoDB", zstd na lista de siglas e snappy, Parquet e pandas explicados no texto, palavras-chave presentes no Resumo e no Abstract; "frete" fica (termo usado em Portugal: CIF = custo, seguro e frete). O corpo continua nas 20 páginas (13–32). |
| 2026-12-10 | Relatório (T6.1 #31), 2.ª ronda da revisão de mppc-dev, **sem decisão de modelação nova**: Tabela 3 transposta e Tabela 4 com linhas finas entre casos; o parágrafo das cargas interrompidas sai do cap. 4 (repetia o cap. 2; números no Apêndice B); ferramentas, bibliotecas e formatos (Parquet, pymongo, …) passam a ter um bloco na Lista de Abreviaturas e Siglas. |
| 2026-12-10 | Relatório (T6.1 #31), AlexandreAlface (proposta da IA, aceite): **sem códigos de tarefa nem de decisão no corpo** (caps. 1–7). As decisões (D0–D16) e as tarefas (Tx.y) ficam no Apêndice C e na Declaração de Uso de IA, para onde a Introdução remete; ficam no texto as perguntas P1–P3, a F1, os números dos scripts (provam a origem de cada número) e os rótulos das tabelas. Alternativa posta de parte para hoje: trocar também a F1 por um nome (15 frases). |
| 2026-12-10 | Relatório (T6.1 #31), AlexandreAlface (pergunta: "quando mencionamos o Dn ou Pn pela 1.ª vez demos alguma introdução antes?"; proposta da IA, aceite "desde que fique legível"), **sem decisão de modelação nova**: cada código passa a ser apresentado antes ou no sítio do primeiro uso. P1–P3 (cap. 1) e F1 (cap. 2) já estavam; corrigidos: (1) consultas — "As nove consultas de demonstração, C1 a C9" e os títulos "Consulta C2/C4/C8" (antes "C2:" ficava na mesma página do caso CRUD C2); (2) Figura 1 — "trade_flows (B2)" passa a "trade_flows (um documento por fluxo)" (B2 só é definido na Secção 4.1); (3) Tabela 4 — a legenda explica as letras (R ler, C criar, U atualizar, D apagar: iniciais em inglês); (4) Declaração — uma frase diz o que são D0–D16 e os códigos T. Para o corpo continuar nas 20 páginas, frases das consultas encurtadas sem mudar números ("num $elemMatch", "Seguem-se três", C8 reordenada). Compilado: capítulos em 13/14/19/21/27/30/32, Declaração na 33, sem Overfull. |
| 2026-12-29 | FB1 (#69, feedback da docente da Fase 1, `mppc-dev`, revista e confirmada por `AlexandreAlface` no PR #73): **D17 decidida** — enquadramento da arquitetura como **Lambda simplificada (apenas *Cold Path*: *Batch Layer* + *Serving Layer*, sem *Speed Layer* de ingestão) + parte reativa do Padrão Emergente *Change Feed* (Fase 2, MongoDB *Change Streams*, após criação inicial da `mirror_flows` por `$merge`)**, rejeitando Kappa e IoT, com comparação às restantes arquiteturas dos slides da UC (Microsoft, Medallion, NIST com os 5 papéis) e Análise Descritiva; diagrama vetorial `relatorio/latex/figuras/arquitetura_lambda_changefeed.pdf` (15 cm, `gerar_fig_arquitetura_lambda.py`), rascunho `relatorio/05_enquadramento_arquitetura_fb1.md` e fontes `A13–A17` (HTTP 200, estado `a ler`). |
| 2026-12-29 | FB2 (#70, feedback da docente da Fase 1, `mppc-dev`, revista e confirmada por `AlexandreAlface` no PR #74): **D18 decidida e confirmada** — documentação completa do esquema MongoDB (exemplos reais determinísticos das 5 coleções, comparação exata dos 5 validadores, `zstd`, `0` órfãos em toda a `trade_flows`, `151,4 MiB` de nomes repetidos em `trade_flows`, `0,21 MiB` das 4 coleções de referência e `30.365` auto-comércio em `mirror_flows` medidos por `analises/36_exemplos_esquema.py` → `resultados/36_exemplos_esquema.txt`, `23/23` verificações OK), tabela explícita *Embedded* vs. *Normalizado (Referenced)*, diagrama vetorial a 15 cm `relatorio/latex/figuras/esquema_mongodb_colecoes.pdf`, rascunho `relatorio/06_esquema_mongodb_fb2.md`, correção de `27/27` (`21` recusados + `6` aceites) em `CONTEXTO.md` e confirmação do esquema alvo de `mirror_flows` (Fase 2, `#22`). |
| 2026-12-29 | FB3 (#71, feedback da docente da Fase 1, `mppc-dev`, revista e confirmada por `AlexandreAlface` no PR #75): **D19 decidida e confirmada** (*proposta do tutor, confirmada por `mppc-dev` e por `AlexandreAlface`*) — auditoria formal Índices ↔ *Shard Key* (`analises/37_auditoria_indices_shardkey.py` → `resultados/37_auditoria_indices_shardkey.txt`, `0` falhas): confirmado `chave_unica` como suporte da *shard key* de `trade_flows` sem índice extra (cumprindo `[A19]`, sem *sparse*) e prova empírica de `sh.shardCollection` sem `unique: true` (`416` docs em PT→ES, máx. `458` em AT←DE, `58.215` triplos), matriz completa de `_id_`/`declarante_flow`/`flow_item` com encaminhamento marcado como `Dedução:` até `FB3.5`, auditoria AST real de `23_carregar.py` + `b2_operacoes.py` + `27_crud.py`, especificação de `chave_unica_mirror` criada antes do primeiro `$merge` (`on` exato contendo a *shard key*, `[A18]`), fontes `A18` e `A19` (`a ler`) e rascunho `relatorio/07_indices_shard_key_fb3.md` (com roteiro experimental `FB3.5`). |
| 2026-12-30 | Planeamento da Fase 2 (`mppc-dev`, para revisão de `AlexandreAlface`): **D20 decidida** — clusters (*replica set* e *sharded cluster*) em **Docker/Podman local** (substituindo a intenção preliminar de 2026-12-06 de usar MongoDB Atlas), visualizações em **Python**, prazo indicativo de **30 dias**, criação de `PLANO_FASE2.md`, 5 etiquetas `f2-*`, 19 novas Issues sem responsável (`#76`–`#94`), Issue mestre de ordem de trabalho `#95` e fecho da `#39` da Fase 1. |
