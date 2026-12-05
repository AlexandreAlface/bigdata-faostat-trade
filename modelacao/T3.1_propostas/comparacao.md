# T3.1 — Comparação das duas propostas (AlexandreAlface vs mppc-dev) e decisões do grupo

As duas propostas foram feitas em paralelo, cada uma na sua branch e sem ver a outra:
`AlexandreAlface.md` (respostas do membro, comentários do tutor) e `mppc-dev.md` (respostas do membro; na Parte 6
as respostas e os índices estão marcados como "proposta do tutor, confirmada por mppc-dev").
Comparação feita pelo tutor (IA) em 2026-12-05 e analisada pelos dois membros em conjunto; **as decisões são do
grupo** (secção 4). Evidência:
`resultados/02_elementos_unidades.csv`, `05_cobertura_brics.txt`, `12_tamanho_modelos.txt`,
`13_documentos_por_filtro.txt`, `14_tendencia_pre_pandemia.txt`.

## 1. Onde as propostas coincidem

- **Modelo B2 confirmado** (D5): as três perguntas usam quantidade **e** valor do mesmo fluxo; em A e B1 estão em
  documentos diferentes; C (dois lados do fluxo) não é precisa para P1–P3.
- **P2:** Export, todos os exportadores (`reporter_code` varia), produto varia, destino não interessa, 2000–2023
  em 4 blocos, quantidade (top 5) e valor (RCA, dimensão do mercado).
- **P3:** Rússia = `partner_code` 185, sentido Import, sempre as declarações dos parceiros (CIF com CIF em todos os
  anos), `reporter_code` = quem compra. É a única pergunta que lê poucos documentos.
- **Painel constante da P1:** definido pelo `reporter_code` (+ ano).
- Códigos de elemento usados por mppc-dev (Import 5607–5610, 5622; Export 5907–5910, 5922) conferidos: certos.

## 2. Onde divergem

### P1 — Pandemia

| | AlexandreAlface | mppc-dev | Observação do tutor |
|---|---|---|---|
| Sentido | Import | Export ("FOB, sem frete") | Export perde a Rússia em 2022–2023 (não declara; `05_…`), nos anos da recuperação. O argumento FOB é válido para valores, mas não resolve essa falha. |
| Produtos | subconjunto CPC (critério e fonte por definir) | todos os 558 | Todos inclui produtos não alimentares numa pergunta sobre comércio "alimentar"; ver também secção 3. |
| Anos | 2017–2023 | 1986–2024 | 2024 está incompleto (117 declarantes vs 152 em 2023). |
| `partner_code` | não | sim ("granularidade") | A pergunta não usa o destino (mppc-dev deixou-o como dúvida). |

### Campos e desenho decidido

- mppc-dev marca os **nomes** como "varia, sim": pela D8 não estão nos documentos B2; só entram no fim (`$lookup`).
- mppc-dev marca **`element_code` e `unit`** como necessários: pela D7 a unidade está no próprio campo
  (`quantidade: {t, cabecas}`, `valor_1000usd`) — implícitos no esquema.
- **`flag`:** AlexandreAlface "todas, talvez"; mppc-dev "não" na P1/P2 e **"sim" na P3 (Veracidade: oficial vs
  estimado)** — argumento mais forte; implica guardar a `flag` no esquema.

### Índices (coleção B2)

| Índice | AlexandreAlface | mppc-dev | Observação do tutor |
|---|---|---|---|
| P3 | `{partner_code, sentido}` | `{sentido, partner_code}` | Ambos servem a P3. Com `partner_code` à frente serve também "Rússia nos dois sentidos"; com `sentido` à frente serve "todas as importações", que lê 52,5% (script 13) e quase não beneficia. Regra do prefixo a confirmar no manual do MongoDB. |
| Chave única `{reporter_code, partner_code, item_code, sentido}` | — | **sim** | Impede duplicados e acelera as atualizações em cada carga anual (D2). Pode ser o próprio `_id`? (T3.5) |
| `{sentido, item_code}` | — | sim, "para a P2" | A P2 agrupa por produto mas não filtra; lê todos os documentos Export. Serviria a P1 (filtra por lista de `item_code`). |
| Anos da lista (`anos.year`) | candidato, medir na T5.3 | evitar (custo de RAM), reavaliar | Compatíveis: só se cria se a medição o justificar. |

## 3. Medições feitas durante a comparação

- **Documentos B2 lidos por filtro** (`13_…`, de 3.319.673): P1 Import 1.742.699 (52,5%); P2 Export 1.576.974
  (47,5%); P3 Import + Rússia 15.628 (0,5%).
- **Painel constante vs ano de início** (`14_…`, fim em 2023, Import value): 2010 → 97 declarantes; 2015 → 124;
  2016 → 130; 2017 → 135; 2018 → 136 (160 declarantes em 2019).
- **Saltos anómalos nas séries em toneladas** (`14_…`), ambos no produto *Crude organic material n.e.c.*
  (não alimentar): Colômbia declara exportar 3.570 Mt em 2004 (0,2 Mt em 2003; 222 Mt em 2005) — mais do que o total
  de todas as outras exportações em toneladas do painel; Japão (~251–255 Mt) e África do Sul (~180–193 Mt) declaram
  importações em 2012–2013 que desaparecem do topo em 2014 (queda de −27,6% no total). Dedução: reforça o
  subconjunto de produtos alimentares na P1 e é um exemplo de Veracidade (quantidades suspeitas, não só flags).

## 4. Decisões do grupo (2026-12-05)

1. **P1 sentido: Import** (proposta AlexandreAlface).
2. **P1 produtos: subconjunto CPC**, com fonte por encontrar (proposta AlexandreAlface).
3. **P1 anos: 2016–2023** (meio termo; base 2016–2019, 4 anos; painel constante de 130 declarantes de Import value).
   Alternativas: 2015 (5 anos, 124 países, mas inclui a queda de −8,3% em valor de 2015 com +4,7% em toneladas —
   dedução: efeito de preço); 2017 (3 anos, 135 países, base curta). Ver `14_…`.
4. **`flag` guardada no esquema** — Veracidade (argumento de mppc-dev na P3).
5. Índices:
   1. P3: **`{partner_code, sentido}`** (ordem de AlexandreAlface);
   2. **chave única** `{reporter_code, partner_code, item_code, sentido}` (proposta de mppc-dev); `_id` na T3.5;
   3. `{sentido, item_code}`: só na pergunta em que faz sentido (P1, que filtra por produto) — candidato, porque o
      ganho depende do tamanho do subconjunto; um índice que nenhuma consulta usa só custa espaço e escritas;
   4. `anos.year`: candidato; cria-se só se a medição da T5.3 mostrar que compensa.
