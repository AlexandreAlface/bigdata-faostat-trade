# T3.3 — Proposta de AlexandreAlface: medida para a limitação de Velocidade (D2)

Feita sem ver a proposta do outro membro. Responder por palavras próprias; o tutor comenta.
Ler antes: `DECISOES.md` (D2, D3, D4, D5, D9, D10) e as fontes D3 (`docs/fontes/FAOSTAT_history_updates.pdf`)
e G3 (Change Streams) em `docs/fontes/REFERENCIAS.md`. Na Fase 1 a D2 é **proposta (desenho)**; a implementação com
Change Streams é da Fase 2 (exigem replica set — D9).

## 1. O problema, com factos

1. Com que frequência a FAO publica a Detailed Trade Matrix, e com quanto atraso face ao ano a que os dados se
   referem? (citar a fonte D3, com página)
2. A FAO revê anos anteriores em cada release, ou só acrescenta o ano novo? Como sabem? (liga à D3, versionamento)

Respostas:

-

## 2. O que acontece no nosso sistema quando chega um ano novo

3. No modelo B2 (D5), chegar um ano novo cria documentos, atualiza documentos, ou as duas coisas? Quando acontece cada uma?
4. Como garantem que uma carga repetida não duplica dados? (ver a chave única da D10)
5. E a coleção derivada C (D5): quando e como se atualiza? O que vê quem a lê entretanto? (D4, *soft state*)

Respostas:

-

## 3. A proposta

6. Como demonstram a ingestão incremental **com dados reais** (é proibido usar dados sintéticos)? Ex.: carregar até
   um certo ano e depois "fazer chegar" os seguintes — por ano de referência, ou simulando o atraso de publicação?
   O que é honesto dizer sobre cada opção?
7. Que campos de carga/release precisam os documentos (ex.: release, data de carga)? Porquê? (passa para a T3.5)
8. O que fariam os Change Streams na Fase 2? Quem "ouve" as alterações e para fazer o quê?
9. Limitação: a medida torna os dados mais rápidos, ou só prepara o sistema para os receber? Como o dizem no relatório?

Respostas:

-

## 4. Conclusão (vai para a D2 do `DECISOES.md` depois da comparação)

-
