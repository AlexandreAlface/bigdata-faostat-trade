# T3.3 — Comparação das duas propostas de Velocidade (AlexandreAlface vs mppc-dev) e decisões do grupo

As duas propostas foram feitas em paralelo, cada uma na sua branch e sem ver a outra:
`AlexandreAlface.md` (respostas do membro a perguntas do tutor, comentários do tutor; conclusão confirmada pelo
membro) e `mppc-dev.md` (escolha do membro no ponto 1 — "as duas vertentes"; pontos 2–4 marcados como "proposta do
tutor, confirmada por mppc-dev", com a correção do membro "temos de falar a verdade" no ponto 2 — ver
`ia/conversas/2026-12-05_T3.3_mppc-dev_velocidade.md`). Comparação feita pelo tutor (IA) em 2026-12-05;
**as decisões são do grupo** (secção 4; tomadas por AlexandreAlface — mppc-dev revê no PR). Evidência: `docs/fontes/FAOSTAT_history_updates.pdf` (D3, 1 página),
`resultados/02_por_ano.csv`, `resultados/15_ingestao_incremental.txt`, `resultados/12_tamanho_modelos.txt`.

## 1. Onde as propostas coincidem

- **Ingestão incremental com *upsert*** sobre a chave única da D10, em vez de apagar e recarregar os 3,3 M
  documentos de B2. Três casos: série nova → cria; ano novo → altera; revisão de um ano → altera esse ano.
  Medido (script 15): em 2024, 941.016 documentos alterados (94,5%) e 55.294 criados.
- **Ano de referência**, sem simular datas de atraso (os dois rejeitam inventar datas; a D3 só cobre 2015–2025 e só
  há um release).
- **Atraso de ~1 ano** apresentado como contexto da baixa Velocidade da FAO (D3: dados de 2024 publicados em 2025).
- **Campo `release`** nos dados e **diário das cargas** (`cargas` / `historico_cargas`).
- **Change Streams na Fase 2** (exigem replica set ou sharded cluster — G3), com um consumidor que **atualiza só a
  parte de C afetada** em vez dos 18,7 M documentos → *soft state* / consistência eventual (BASE, D4).
- **Zero dados sintéticos** e baixa velocidade nativa assumida no relatório.

## 2. Onde divergem

| # | Tema | AlexandreAlface | mppc-dev | Observação do tutor |
|---|---|---|---|---|
| 1 | Escrever um ano no documento | **Substituir se existir, acrescentar se não** (um só passo para ano novo e revisão; repetir a carga não duplica) | Ano novo → **acrescenta** ao array; revisão → atualiza esse ano | "Acrescentar" duplica o ano se a carga correr duas vezes (ex.: falha a meio). E o carregador não sabe à partida se um ano é novo ou revisto: num release `full` vêm todos os anos. A regra de AlexandreAlface cobre os dois casos de mppc-dev com uma operação. |
| 2 | Onde fica o `release` | Em **cada ano** da lista `anos` (26.313.458 entradas, script 15) | Ambíguo: "documento com o respetivo campo `release`" (4.1.1) e `release` dentro da entrada do ano (4.1.2) | Um release pode rever só um ano de um documento com até 39 anos; ao nível do documento perde-se a origem dos outros anos. |
| 3 | Data de carga | **Em cada ano** + coleção `cargas` | Só `historico_cargas` (contagens por release) | Na demonstração por ano de referência **todos** os valores vêm do mesmo release (23/12/2025): o `release` não distingue a carga de 2024 da inicial. Com Change Streams (Fase 2), os eventos dizem o que mudou; **sem** eles (Fase 1), só a data de carga diz à regeneração de C o que mudou. |
| 4 | Demonstração | Desenho na Fase 1: carregar 1986–2023 e fazer chegar 2024 (com a carga) | Fase 1: *upsert* no CRUD (T3.12); Fase 2: *replay* ano a ano 1986→2024 a ritmo controlado, com medições (débito, latência B2→C, `w:1` vs `w:"majority"`) | Compatíveis: o primeiro é o caso mínimo, o segundo a avaliação experimental. O script 15 já dá, por ano, quantos documentos cada lote cria e altera. |
| 5 | Consumidores dos Change Streams | Só a regeneração de C; vantagens: (a) C mais cedo, (b) apanha alterações fora da carga (CRUD), (c) carga não conhece C; (d) ganho pequeno com cargas anuais | Regeneração de C + **alertas de qualidade** (saltos de quantidade, flags E/I) + auditoria; *resume tokens*, janela do `oplog` | Complementares. Alertas: ideia boa para a Veracidade, mas exigem um critério de "salto" (sem ele são arbitrários) e são trabalho a mais face à D9. A (d) é a parte honesta que falta em mppc-dev. |
| 6 | Formulação da limitação | "**Não torna os dados mais rápidos**; só deixa o sistema pronto a receber" | "A proposta **minimiza** a limitação … fluxo incremental orientado a eventos" | Falam de atrasos diferentes. **Atraso da fonte** (ano → publicação na FAO, ~1 ano): nenhuma medida nossa o reduz. **Atraso de ingestão** (publicação → base atualizada): este a proposta reduz (sem recarga completa). Dizer qual se minimiza evita prometer demais. |
| 7 | Revisões que **removem** dados | Não tratado | Pergunta em aberto: *soft delete* ou remoção física (D3: 2019-04-02 "removed non-reporting countries"; 2018-11-29 "removed wrong element") | Ponto bom de mppc-dev, e há um caso maior que as duas propostas não cobrem: num release `full`, um valor que **deixou de vir** não é apagado por um *upsert* (o *upsert* só cria e altera). Detetar o que deixou de vir exige saber que entradas **não** foram tocadas pela última carga completa — a data de carga em cada ano (linha 3) permite-o. |

## 3. Afirmações conferidas contra a fonte e os dados

| Proposta | Afirmação | Verificação | Estado |
|---|---|---|---|
| mppc-dev | "`2023-12-18` + **correção** em `2023-12-21`" | A D3 lista as duas como `full`, **sem nota**. "Correção" é dedução, não está na fonte. | dedução — marcar como tal |
| mppc-dev | `partial` "insere novas séries bilaterais sem alterar toda a coleção" | A D3 diz só "inclusion of VietNam as reporter and partner country". O efeito em B2 é dedução (plausível). | dedução |
| mppc-dev | "A FAO publica atualizações `full`, `partial` e `revision` **várias vezes por ano**" (6.2) | D3: entradas por ano — 2015: 1; 2018: 2; 2019: 3; 2020: 2; 2021: 1; 2022: 2; 2023: 4; 2024: 1; 2025: 1. Em 4 dos 9 anos houve só uma. | exagerado → "em alguns anos" |
| mppc-dev | Change Streams leem o `oplog`, *resume tokens*, `fullDocument` | Coerente com G3 (lida por AlexandreAlface). Nota: nas atualizações, o documento completo só vem com a opção `fullDocument: "updateLookup"` — confirmar no G3. | confirmar o pormenor |
| AlexandreAlface (comentário do **tutor**) | "release `full` todos os dezembros **desde 2019**" | **Erro do tutor:** o `full` de 2019 foi a 10/10 (outubro). Em dezembro todos os anos desde **2020** (2020-12-21); em 2020 houve também um a 2020-08-07. O resumo
"uma vez por ano, em dezembro" mantém-se como regra desde 2020. | corrigir: "desde 2020" |
| AlexandreAlface | ~1 ano de atraso; 2024 incompleto (117 vs 152 declarantes) | `02_por_ano.csv` | ✔ medido |
| AlexandreAlface | 2024: 941.016 alterados / 55.294 criados; C 2024: 718.345 de 18.740.781 | `15_ingestao_incremental.txt` (total de C igual ao do script 12) | ✔ medido |

## 4. Decisões do grupo (AlexandreAlface, 2026-12-05)

| # | Decisão | Porquê | Estado |
|---|---|---|---|
| 1 | Ano no documento: **substituir se existir, acrescentar se não existir** (regra de AlexandreAlface) | Um só passo para ano novo e revisão; repetir a carga não duplica (idempotente) | ✔ decidida |
| 2 | `release` **em cada ano** da lista `anos` | O grupo lê a proposta de mppc-dev como "trocar o release só no ano onde é preciso" — coincide com AlexandreAlface | ✔ decidida |
| 3 | Data de carga **em cada ano** + coleção **`cargas`** | Sem Change Streams (Fase 1) é o que diz à regeneração de C o que mudou; o `release` não distingue cargas do mesmo release | ✔ decidida |
| 4 | Demonstração: Fase 1 = carregar 1986–2023 e fazer chegar 2024 (AlexandreAlface); Fase 2 = *replay* ano a ano com medições (mppc-dev) | Caso mínimo + avaliação experimental; o script 15 dá os números por ano | ✔ decidida |
| 5 | Alertas de qualidade: **ideia para a Fase 2**, com o critério do valor unitário padrão [M6] — ver secção 5 | Pedida ao tutor com fontes; Fase 1 não os pede (D9); critério com fonte em vez de um "salto" arbitrário | ✔ proposta do tutor, confirmada pelo grupo |
| 6 | Limitação dita com **dois atrasos**: o da **fonte** (~1 ano, FAO) não muda; o de **ingestão** (publicação → base atualizada) é o que a proposta reduz | "Os dois estão um bocadinho certinhos" | ✔ decidida |
| 7 | Valores que deixam de vir num release `full`, ou removidos por revisão: **(b) manter, marcados** como "já não vem no release X" (*soft delete*); encontram-se pelas entradas que a última carga completa **não** tocou (data de carga, decisão 3) | Não se perde histórico e fica explicado porque o número desapareceu (Veracidade) | ✔ decidida |

## 5. Alertas de qualidade — proposta do tutor (pedida pelo grupo), confirmada pelo grupo

- **Proposta:** entram como **ideia para a Fase 2** (consumidor dos Change Streams ou *aggregation pipeline* após a
  carga), **não** na Fase 1: o enunciado não os pede para a Fase 1 (D9) e a Fase 2 avalia agregação e Veracidade.
- **Critério com fonte, em vez de um "salto" arbitrário:** o método da FAO, UNSD e ITC [M6, pp. 5–6] compara o
  **valor unitário** (valor / quantidade) dos fluxos de cada declarante por produto e sentido **agregados ao
  parceiro Mundo** com um **valor unitário padrão** do produto (mediana dos países declarantes no ano anterior, sem
  os extremos) e considera extremo o que fica fora de **×100 / ÷100** desse padrão — um critério conservador
  (mediana de 0,099% dos registos entre os conjuntos de dados da UN Comtrade, com grande dispersão — p. 5).
- **Diferença para nós:** a UNSD apaga os extremos e trata-os como em falta; nós só **assinalamos** (não corrigimos
  dados da FAO — D6, só factos).
- **Nível do teste — inclinação do grupo: bilateral**, decide-se na Fase 2. Bilateral (declarante + parceiro +
  produto + sentido): encaixa no B2/C, aponta o parceiro e apanha extremos que o total esconde; mas é uma
  **adaptação** do M6, os fluxos pequenos dão mais falsos alarmes e sem quantidade (ou com zero) não há valor
  unitário (318.128 linhas de valor sem quantidade; 11–14% de zeros — `CONTEXTO.md`). "Mundo": é o método da fonte,
  mas não diz que parceiro tem o valor estranho. Na Fase 2 medem-se os dois níveis (nº de alertas, se apanham a
  Colômbia 2004, fluxos sem teste) e escolhe-se com esses números.
- *Revisão (2026-12-05, revisão do PR #44 por mppc-dev):* antes dizia "de cada fluxo" e que no B2 "o valor
  unitário calcula-se sem juntar documentos" — errado para o método da fonte, que agrega ao parceiro Mundo (p. 5);
  ao nível Mundo é preciso somar os documentos B2 do mesmo declarante, produto e sentido.
- **Por medir (Fase 2):** quantos valores do dataset o critério assinala (ex.: se apanha *Crude organic material
  n.e.c.*, Colômbia 2004 — `resultados/14_…`). Fonte M6 em estado **a ler**.
