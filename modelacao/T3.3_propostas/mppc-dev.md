# Proposta T3.3 (D2) — Velocidade · `mppc-dev`

Proposta individual para a tarefa **T3.3 (Issue #15)** — medida para minimizar a limitação de **Velocidade** (condição da professora na aprovação do dataset).

> Referências:
> - `DECISOES.md` (D2, D3, D4, D5, D9, D10)
> - `docs/fontes/FAOSTAT_history_updates.pdf` (fonte **D3** — *a ler/verificar pelo grupo*)
> - MongoDB Manual — *Change Streams* (fonte **G3** — *a ler/verificar pelo grupo*)

---

## 1. O ritmo real da fonte (evidência da fonte D3)

O histórico oficial de atualizações da FAOSTAT para o domínio *Detailed Trade Matrix* (`docs/fontes/FAOSTAT_history_updates.pdf`, registos de 2015 a 2025) mostra que o dataset não sofre apenas uma carga estática por ano, mas **três tipos de atualizações reais**:

| Tipo | Frequência / exemplo real (D3) | Impacto nos dados |
|---|---|---|
| **`full`** | Anual, em regra em dezembro (`2025-12-23`, `2024-12-19`, `2023-12-18` + correção em `2023-12-21`, `2022-12-23`, `2021-12-21`, `2020-12-21`…) | Acrescenta um novo ano de referência (com ~1 ano de atraso) e consolida anos anteriores |
| **`partial`** | A meio do ano (ex.: `2022-09-06` — inclusão do Vietname como declarante e parceiro) | Insere novas séries bilaterais sem alterar toda a coleção |
| **`revision`** | Ao longo do ano (ex.: `2023-06-01` troca de flags `T` para `X`; `2023-03-29` inclusão de 9 declarantes; `2019-07-30` recálculo de *Rice milled eq.*; `2018-11-29` remoção de elemento errado em pequenos animais) | Altera valores, flags ou remove registos pontuais em anos passados |

---

## 2. Abordagem escolhida (`mppc-dev`)

**Combinar as duas vertentes**, para uma proposta mais completa:
1. **Ingestão incremental real (arquitetura operacional):** preparar o sistema MongoDB para absorver novos releases da FAO (`full`, `partial`, `revision`) sem apagar e recarregar os 3,3 milhões de documentos da coleção principal (B2).
2. **Reprodução cronológica (*replay*) de dados reais (avaliação experimental na Fase 2):** injetar o dataset real ano a ano (`1986 → 2024`) a ritmo controlado para exercitar o pipeline incremental, os Change Streams e medir desempenho de escrita sob replicação e *sharding*.

---

## 3. Ano de referência vs. atraso de publicação

*(Proposta do tutor, confirmada por `mppc-dev` — prioridade à transparência factual.)*

- **Decisão proposta:** no *replay* cronológico, os lotes seguem o **ano de referência (`year`: 1986, 1987, …, 2024)**, **sem simular nem inventar datas de atraso de publicação**.
- **Porquê:**
  - `year` é um campo real presente nas 52.410.630 linhas do dataset.
  - Embora a fonte **D3** mostre um atraso típico de ~1 ano nos releases `full` recentes (ex.: dados de 2024 publicados em dezembro de 2025), o histórico da D3 só começa em 2015 e o CSV não contém timestamps de publicação nem histórico de revisões por linha.
  - Simular datas de chegada para 1986–2024 introduziria suposições sem fonte. No relatório, o atraso real documentado na D3 é apresentado apenas como **contexto** da baixa velocidade nativa da FAO.

---

## 4. Desenho técnico: ingestão incremental em B2 + Change Streams (G3)

*(Proposta do tutor, confirmada por `mppc-dev`.)*

### 4.1. Atualização incremental na coleção principal (B2)

No modelo **B2** (D5) com **chave única** `{ reporter_code, partner_code, item_code, sentido }` (D10), a chegada de um release não substitui a coleção inteira; aplica operações de **`upsert` em lote (`bulkWrite`)**:

1. **Nova série bilateral** (ex.: entrada de um novo país como o Vietname em `2022-09-06`) → **insere** um novo documento B2 com o respetivo campo `release` (D3).
2. **Novo ano numa série existente** (ex.: release `full` anual) → **acrescenta** a nova entrada `{ year, quantidade, valor_1000usd, flag, release }` ao array `anos` do documento existente.
3. **Revisão de um ano existente** (ex.: troca de `flag` `T→X` ou recálculo de quantidade) → **atualiza** apenas o elemento correspondente no array `anos` e o identificador de `release`.

### 4.2. Processamento reativo com Change Streams (G3)

Segundo o manual do MongoDB (**G3**), os **Change Streams** leem o `oplog` de um **replica set** ou **sharded cluster** (não funcionam numa instância standalone), suportam recuperação após falha via *resume tokens* (`resumeAfter`) e permitem aceder ao documento atualizado (`fullDocument`).

No desenho proposto, um consumidor ligado ao Change Stream de **B2** reage automaticamente a cada inserção/atualização para:
1. **Atualizar incrementalmente a coleção derivada C (Veracidade, D5):** em vez de recalcular os 18,7 M documentos de C do zero, re-emparelha apenas os fluxos `(exportador, importador, produto, ano)` afetados. Isto liga diretamente a **Velocidade (D2)** ao exemplo real de ***soft state* / consistência eventual (BASE, D4)**.
2. **Gerar alertas de qualidade (`alertas_qualidade`):** sinalizar automaticamente saltos bruscos de quantidade (como a anomalia real medida no script 14: Colômbia com 3.570 Mt em *Crude organic material n.e.c.* em 2004) ou aumentos anómalos de flags não oficiais (`E`/`I`).
3. **Registar auditoria de cargas (`historico_cargas`):** contabilizar documentos inseridos/atualizados por `release` e tempos de processamento.

*(Nota operacional de G3: dimensionar a janela do `oplog` para tolerar eventuais paragens do consumidor sem perder o resume token.)*

---

## 5. Separação entre Fase 1 e Fase 2 (alinhada com D9)

| Fase | O que entra |
|---|---|
| **Fase 1** | **Desenho** da arquitetura de ingestão incremental (diagrama T1.8), definição do campo `release` no esquema B2 (T3.5), chave única (D10), demonstração de `upsert` incremental em CRUD (T3.12) e análise CAP/BASE durante cargas incrementais (D4 / T4.1). |
| **Fase 2** | **Implementação** dos Change Streams sobre *replica set* / *sharded cluster*, execução do *replay* cronológico (1986→2024) com dados reais e **avaliação experimental** (débito de escrita, latência de propagação B2→C, comparação `w: 1` vs `w: "majority"`). |

---

## 6. Defesa face à condição da professora e regra anti-dados sintéticos

*(Proposta do tutor, confirmada por `mppc-dev`.)*

1. **Zero dados sintéticos:** tanto a carga real como o *replay* cronológico usam **exclusivamente registos reais** da FAOSTAT; não se inventam valores, países, revisões nem timestamps de publicação.
2. **Problema operacional real (D3):** o histórico da FAO confirma atualizações `full`, `partial` e `revision` ao longo do ano — a ingestão incremental evita recargas completas de 8,5 GB / 3,3 M documentos.
3. **Honestidade técnica:** o relatório assume explicitamente que o dataset tem **baixa velocidade nativa** (*batch* periódico, não *streaming* IoT ao segundo). A proposta **minimiza** a limitação — exatamente como pedido pela professora — transformando a atualização da base de dados num fluxo incremental orientado a eventos.

---

## 7. Pontos em aberto para discussão na comparação com `AlexandreAlface`

- Como gerir **leituras concorrentes durante uma carga incremental** (mistura de dois releases — liga diretamente à **D4 / T4.1**).
- No caso de uma `revision` que **remove** países ou elementos (como ocorreu em `2019-04-02` e `2018-11-29` na D3), usar *soft delete* (flag/estado) ou remoção física?
- Confirmar a leitura e validação humana das fontes **D3** e **G3** em `docs/fontes/REFERENCIAS.md` (passar de `a ler` para `verificada`).
