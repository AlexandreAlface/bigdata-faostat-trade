# T3.3 — Proposta de AlexandreAlface: medida para a limitação de Velocidade (D2)

Feita sem ver a proposta do outro membro. Responder por palavras próprias; o tutor comenta.
Ler antes: `DECISOES.md` (D2, D3, D4, D5, D9, D10) e as fontes D3 (`docs/fontes/FAOSTAT_history_updates.pdf`)
e G3 (Change Streams) em `docs/fontes/REFERENCIAS.md`. Na Fase 1 a D2 é **proposta (desenho)**; a implementação com
Change Streams é da Fase 2 (exigem replica set — D9).

## 1. O problema, com factos

1. Com que frequência a FAO publica a Detailed Trade Matrix, e com quanto atraso face ao ano a que os dados se
   referem? (citar a fonte D3, com página)
2. A FAO revê anos anteriores em cada release, ou só acrescenta o ano novo? Como sabem? (liga à D3, versionamento)

Factos mostrados pelo tutor: tabela da D3 (`docs/fontes/FAOSTAT_history_updates.pdf`, p. 1); declarantes por ano
(`resultados/02_por_ano.csv`: 2021 → 159, 2022 → 158, 2023 → 152, **2024 → 117**); datas dos ficheiros dentro dos
zips originais (`unzip -l`): **18/12/2025**.

| # | Resposta (AlexandreAlface, 2026-12-05) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 1 | Ano a ano; pode haver atualizações pelo meio. | Certo (medido na D3): release "full" todos os dezembros desde 2019 (dois em 2020: agosto e dezembro); revisões/parciais pelo meio em 2018, 2019, 2022 e 2023. | ✔ |
| 2 | Impossível saber (não somos a FAO); modelar para que o sistema fique pronto. | A conclusão de desenho está certa. Mas parte mede-se: o release de dez/2025 traz até 2024 (**~1 ano de atraso**) e 2024 chega **incompleto** (117 vs 152 declarantes). Não se sabe quando 2024 fica completo → só como "dedução". | ✔ com o medido |
| 3 | Mexem no ano novo e nos antigos; temos de atualizar em muitos sítios. | Certo: ex. "inclusão de 9 países declarantes" (2023-03-29) acrescenta dados a anos antigos. Uma carga não só acrescenta: **altera** o que já existe. Limite: com um só release não vemos revisões nos nossos dados; só as citamos da D3 (não inventar — D3 do `DECISOES.md`). | ✔ |
| 4 | Citar 23/12/2025 como data do release. | Os ficheiros têm data de 18/12/2025 (gerados); a FAO publicou a 23/12/2025 (D3). Citar 23/12 e notar a data dos ficheiros. Corrigir "18/12/2025" no `CONTEXTO.md`, `README.md` e `REFERENCIAS.md` (D1). | ✔ decidido |

Resumo (confirmado pelo grupo):

> A FAO publica a Detailed Trade Matrix uma vez por ano, em dezembro, com revisões ocasionais pelo meio (D3).
> O release de 23/12/2025 traz dados até 2024 — cerca de um ano de atraso — e 2024 chega incompleto
> (117 declarantes contra 152 em 2023; `resultados/02_por_ano.csv`). As revisões mexem também em anos antigos
> (ex.: inclusão de 9 declarantes em 2023). Logo, o sistema tem de estar preparado para dados que chegam tarde e
> aos bocados, e para alterações a dados que já estão guardados.

## 2. O que acontece no nosso sistema quando chega um ano novo

3. No modelo B2 (D5), chegar um ano novo cria documentos, atualiza documentos, ou as duas coisas? Quando acontece cada uma?
4. Como garantem que uma carga repetida não duplica dados? (ver a chave única da D10)
5. E a coleção derivada C (D5): quando e como se atualiza? O que vê quem a lê entretanto? (D4, *soft state*)

Medido (`analises/15_ingestao_incremental.py` → `resultados/15_ingestao_incremental.txt`), carga por ano de
referência sobre o release de 23/12/2025: **2024 toca 996.310 documentos B2 — altera 941.016 (94,5%), cria 55.294**;
2.323.363 documentos existentes ficam sem dados de 2024. A fração "altera" sobe de ~70% (1987) para 90–94% (2009–2024).

| # | Resposta (AlexandreAlface, 2026-12-05) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 3a | Fluxo que já existia recebe 2025 → **altera** o documento. | Certo. Medido para 2024: 941.016 alterações (94,5%). Uma carga anual em B2 é **sobretudo atualizações**. | ✔ |
| 3b | Fluxo novo → **cria** documento. | Certo. Medido para 2024: 55.294 documentos novos (5,5%). | ✔ |
| 3c | FAO corrige 2019 → **altera**. | Certo: altera um ano que já está na lista (revisões, secção 1). | ✔ |
| 4 | **(ii)** substituir o ano se já existir, acrescentar se não existir. | Certo. Com (i), repetir a carga punha 2025 duas vezes na lista e as somas contavam-no a dobrar. (ii) também serve as revisões (3c): o mesmo passo trata ano novo e ano corrigido. Junto com a chave única (D10): documento novo se não existir, atualizado se existir (*upsert*). Carga repetível sem duplicar = **idempotente**. | ✔ |
| 5 | **(A) regenerar no sítio** — mais leve, substitui só onde é preciso; (B) regenera tudo. | Certo, com uma condição: o ano faz parte da chave de C, por isso um ano novo só toca os documentos C desse ano — **2024: 718.345 de 18.740.781 (3,8%)** (script 15). B reescreveria os 100%. A condição: a regeneração tem de **saber o que mudou** (ex.: só o ano carregado, ou os fluxos com campo de carga recente — liga à pergunta 7). Custo aceite de A: durante a regeneração, quem lê C vê uma **mistura** (uns documentos com o ano novo, outros não) — *soft state*. | ✔ A, com a condição |
| 5+ | Mistura no B2 durante a carga: **aceitável**, "faz parte do CAP; eventualmente os dados vão estar atualizados". | Conclusão certa; o nome não. "Eventualmente atualizados" é **consistência eventual — BASE** (*Basically Available, Soft state, Eventually consistent*). O CAP trata de outra coisa: o que o sistema escolhe (consistência ou disponibilidade) quando os nós de um cluster deixam de comunicar — fica para a T4.1/T4.4. Porquê é aceitável aqui: os dados mudam uma vez por ano e nenhuma pergunta precisa do ano em carga ao segundo. Risco: uma consulta a meio da carga soma um ano meio carregado → saber o release de cada valor (pergunta 7) permite detetá-lo. | ✔ BASE, não CAP |

## 3. A proposta

6. Como demonstram a ingestão incremental **com dados reais** (é proibido usar dados sintéticos)? Ex.: carregar até
   um certo ano e depois "fazer chegar" os seguintes — por ano de referência, ou simulando o atraso de publicação?
   O que é honesto dizer sobre cada opção?
7. Que campos de carga/release precisam os documentos (ex.: release, data de carga)? Porquê? (passa para a T3.5)
8. O que fariam os Change Streams na Fase 2? Quem "ouve" as alterações e para fazer o quê?
9. Limitação: a medida torna os dados mais rápidos, ou só prepara o sistema para os receber? Como o dizem no relatório?

| # | Resposta (AlexandreAlface, 2026-12-05) | Comentário do tutor (IA) | Estado |
|---|---|---|---|
| 6 | **Opção 1 — por ano de referência**: carregar 1986–2023 e depois fazer chegar 2024. "A mais correta e viável para este dataset; a mais fiel para simular a velocidade." | Certo. A opção 2 (simular o atraso com as datas da D3) poria nos releases antigos os valores de hoje (revistos) e assumiria um atraso só medido para o último release. Cuidado com "simular a velocidade": a demonstração não torna os dados mais rápidos, mostra que o sistema **recebe** um ano novo (pergunta 9). Frase de honestidade proposta pelo tutor, por confirmar: *"A demonstração usa dados reais do release de 23/12/2025: carrega 1986–2023 e depois faz chegar 2024, tal como chegou nesse release (recente e incompleto: 117 declarantes contra 152 em 2023). Prova que o sistema recebe um ano novo sem duplicar dados e mede o trabalho que isso dá (2024: 941.016 documentos B2 alterados, 55.294 criados). Não reproduz a história real das publicações da FAO: os anos anteriores já estão nas versões revistas em 2025."* | ✔ opção 1; frase aceite pelo grupo |
| 7 | **Y — `release` em cada ano** da lista `anos`; release para saber de que publicação da FAO veio o valor (importante para a Veracidade); **data de carga** também, para saber quando nós carregámos os dados. | Y certo: é a única que diz a origem de **cada** valor quando uma revisão mexe só num ano antigo (pergunta 3c). Custo: 26.313.458 entradas de ano (7,93 por documento, script 15). Release e data de carga respondem a perguntas diferentes (de onde veio / quando entrou). Falta decidir onde fica a data de carga (ver a linha seguinte). | ✔ Y; data de carga por localizar |
| 7+ | Data de carga: **(i) em cada ano + (iii) coleção `cargas`**. | Bom par. Facto que o justifica: na demonstração (opção 1) todos os valores vêm do release de 23/12/2025, por isso o `release` não distingue a carga de 2024 da inicial; a **data de carga em cada ano** distingue-a e diz à regeneração de C (pergunta 5, opção A) exatamente que anos de que documentos mudaram. A coleção `cargas` (data, release, nº de documentos criados/alterados, duração) é o diário das cargas e guarda as medições da T3.9. Custo de (i): mais 26,3 M campos. Nomes e tipos dos campos: T3.5. | ✔ |
| 8 | Quem ouve as alterações do B2 **regenera a C**. | Certo: é a única dependência entre coleções no nosso desenho (D5). Faltam as vantagens face à alternativa simples (regenerar no fim da carga) — ver a pergunta seguinte. | ✔ |
| 8+ | Vantagens dos Change Streams face a regenerar no fim da carga: **(a)** C atualizada mais depressa (janela de *soft state* menor); **(b)** apanham também alterações fora da carga (ex.: CRUD da T3.12); **(c)** a carga não precisa de saber que C existe (mais ouvintes sem mexer na carga). Se a FAO publicasse todos os meses: **mudava**, porque os dados chegavam mais vezes. | (a), (b), (c) certas. A resposta à 8.3 implica a (d): com uma carga **por ano**, o ganho de (a) é pequeno — regenerar no fim faz quase o mesmo trabalho; o argumento forte hoje é (b) e (c), e (a) cresce se as cargas forem mais frequentes. Custo: ~996 mil avisos numa carga de 2024 (script 15) e replica set (G3, a ler). | ✔; (d) aceite pelo grupo |
| 9 | A proposta **só deixa o sistema pronto**; o atraso de ~1 ano e o ano mais recente incompleto **continuam a existir**. | Certo — é a limitação a declarar. A Velocidade dos dados é a da FAO (um release por ano, D3); o que a proposta melhora é a capacidade de **receber** cada release sem recarregar tudo nem duplicar. | ✔ |

## 4. Conclusão (vai para a D2 do `DECISOES.md` depois da comparação)

Redigida pelo tutor a partir das respostas acima; confirmada pelo grupo (AlexandreAlface, 2026-12-05).

- **Problema (medido):** a FAO publica a Detailed Trade Matrix uma vez por ano, em dezembro, com revisões
  ocasionais que mexem também em anos antigos (D3). O release de 23/12/2025 traz dados até 2024 (~1 ano de atraso)
  e 2024 chega incompleto (117 declarantes contra 152 em 2023).
- **Medida proposta — ingestão incremental idempotente:** cada release carrega-se em cima do que existe, com
  *upsert* sobre a chave única da D10; dentro do documento, cada ano é **substituído se existir e acrescentado se
  não existir** (o mesmo passo serve anos novos e revisões; repetir a carga não duplica). Em B2 uma carga anual é
  quase só atualizações: 2024 altera 941.016 documentos (94,5%) e cria 55.294 (script 15).
- **Rastreabilidade:** `release` e **data de carga em cada ano** da lista `anos` (26,3 M entradas) + coleção
  `cargas` (diário: data, release, documentos criados/alterados, duração). O release liga à Veracidade (de que
  publicação veio o valor); a data de carga diz o que mudou em cada carga.
- **Coleção derivada C:** regenera-se **só o que mudou** (o ano faz parte da chave: 2024 = 718.345 de 18.740.781
  documentos, 3,8%), escolhidos pela data de carga. Durante a regeneração, quem lê C vê uma mistura — *soft state*,
  consistência eventual (BASE), aceitável porque os dados mudam uma vez por ano. O mesmo vale para B2 durante a carga.
- **Demonstração (Fase 1, desenho; execução com a carga):** por **ano de referência** — carregar 1986–2023 e depois
  fazer chegar 2024. Frase de honestidade: *"A demonstração usa dados reais do release de 23/12/2025: carrega
  1986–2023 e depois faz chegar 2024, tal como chegou nesse release (recente e incompleto). Prova que o sistema
  recebe um ano novo sem duplicar dados e mede o trabalho que isso dá. Não reproduz a história real das publicações
  da FAO: os anos anteriores já estão nas versões revistas em 2025."* Rejeitada: simular o atraso com as datas da D3
  (poria nos releases antigos os valores de hoje; atraso só medido para o último release).
- **Fase 2 — Change Streams** (exigem replica set, G3 — a ler): um ouvinte do B2 regenera C. Vantagens face a
  regenerar no fim da carga: C atualizada mais cedo, apanha alterações fora da carga (CRUD), a carga não precisa de
  conhecer C. Com uma carga por ano o ganho de rapidez é pequeno; cresce se as cargas forem mais frequentes.
  Custo: ~996 mil avisos numa carga como a de 2024.
- **Limitação:** a proposta **não torna os dados mais rápidos** — o atraso e o ano incompleto continuam a ser os da
  FAO; deixa o sistema **pronto a receber** cada release sem recarregar tudo nem duplicar.

Pendente para a versão final (`t3.3-final`): data do release 23/12/2025 em `CONTEXTO.md`, `README.md` e
`REFERENCIAS.md` (D1); factos do script 15 no `CONTEXTO.md`; D2 (e ligações a D3/D4) no `DECISOES.md`; ler G3.
