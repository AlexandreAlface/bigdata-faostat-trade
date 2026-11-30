# Registo de decisões — Projeto Big Data (FAOSTAT Detailed Trade Matrix)

Cada decisão: o que se decidiu, alternativas consideradas, porquê, evidência (script/resultado) e estado.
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
