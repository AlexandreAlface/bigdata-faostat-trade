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

## D1 — Perguntas de interesse prioritárias (3–4 de 6)
- Estado: **em aberto**
- Porquê importa: são elas que definem os padrões de acesso e, logo, o modelo de documentos.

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

---

## Versões intermédias
| Data | O que mudou |
|---|---|
| 2026-11-30 | Criação do registo com as decisões em aberto |
| 2026-11-30 | Reorganização da pasta do projeto (ver `README.md`); caminhos dos scripts 00–02 atualizados |
| 2026-11-30 | Validação de 01/02: corrigido total fixo no código (02), tabela vazia no relatório, rótulos de quinquénio, ordem das linhas; criado 03 (validação independente). Números corrigidos face ao prompt inicial: 195 declarantes e 220 parceiros com dados (não 198/221); 26 só-parceiros (não 23) |
