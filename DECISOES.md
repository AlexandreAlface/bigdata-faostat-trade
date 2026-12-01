# Registo de decisões — Projeto Big Data (FAOSTAT Detailed Trade Matrix)

Cada decisão: o que se decidiu, alternativas consideradas, porquê, evidência (script/resultado), fontes
([IDs] de `docs/fontes/REFERENCIAS.md`) e estado. Uso de IA: `ia/REGISTO_USO_IA.md`.
Estados: **em aberto** · **decidida** · **revista** (nunca apagar uma decisão revista; acrescentar a nova).

---

## D0 — Manter o dataset FAOSTAT TM
- Estado: **em aberto** (a confirmar pelo grupo)
- Alternativas: manter / trocar de dataset
- A favor: Veracidade rica (declarações espelhadas, flags, FOB/CIF), perguntas com valor, dados reais e aprovados pela professora.
- Contra: Velocidade fraca (atualização anual, um só release); Variedade baixa (esquema tabular uniforme).
- Evidência: `resultados/00_inspecao_inicial.txt`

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

## D2 — Medida para a limitação de Velocidade
- Estado: **em aberto** (proposta: ingestão incremental + reprodução cronológica com Change Streams)
- Dúvida: reproduzir por ano de referência ou assumir atraso de publicação (sem fonte)?

## D3 — Versionamento / revisões
- Estado: **em aberto**
- Problema: só existe um release; não se podem inventar revisões.

## D4 — CAP/BASE durante cargas incrementais
- Estado: **em aberto**
- Dúvida: é aceitável ler dados misturados de dois releases? Efeito de cada documento saber o seu release.

## D5 — Granularidade do documento
- Estado: **em aberto**
- Alternativas: por observação (52 M) · por série (6,6 M) · por fluxo bilateral · outros agrupamentos
- Depende de: D1, análises de unicidade da chave, ordem do ficheiro e tamanhos.

## D6 — Natureza das conclusões: só factos, sem causas
- Estado: **decidida** (2026-11-30)
- Decisão: o relatório constata factos medidos (ex.: "a quota passou de X para Y"); não atribui causas.
- Porquê: os dados mostram fluxos de comércio, não os motivos; a atribuição causal exigiria outros dados e métodos.
- Consequência: acontecimentos (pandemia, guerra, tarifas) servem para delimitar períodos de comparação, não como explicação.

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
