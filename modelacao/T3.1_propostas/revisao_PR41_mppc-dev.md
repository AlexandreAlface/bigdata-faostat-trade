# Notas de revisão — PR #41 (`t3.1-final` / T3.1)

Data da revisão: 2026-12-05 (por `mppc-dev`, sobre o commit `950c441` na `main`).
Notas de revisão pós-merge do PR #41 com 3 nuances menores detetadas, para corrigir futuramente num próximo PR ou antes de fechar o relatório da Fase 1.

---

## 1. Registo da sessão de IA de `mppc-dev` em falta

- **Onde:** `ia/REGISTO_USO_IA.md` e `ia/conversas/`
- **Nuance:**
  - A tabela `## Ferramentas` só lista *Claude Code* e *Claude (web)* — não inclui a ferramenta usada por `mppc-dev` (Antigravity).
  - A tabela `## Sessões` não tem ainda a linha da sessão individual de `mppc-dev` na T3.1 (em que foi elaborada `modelacao/T3.1_propostas/mppc-dev.md`).
  - Falta também exportar a conversa correspondente para `ia/conversas/2026-12-05_T3.1_mppc-dev_fichas.md`.
- **Porquê importa:** Regras 1 e 6 do enunciado (Declaração de Uso de IA e partilha das sessões/esboços).
- **Como corrigir:** acrescentar a ferramenta e a linha de sessão (`Quem: mppc-dev`) em `ia/REGISTO_USO_IA.md` e colocar a conversa em `ia/conversas/` no próximo PR.

---

## 2. Desfasamento de 1 ano na medição do script 13 citada na D10

- **Onde:** `DECISOES.md` (secção **D10**, ponto 4) e `analises/13_documentos_por_filtro.py`
- **Nuance:**
  - A D10 refere: *"reduz a P1 de 52,5% para ~32% dos documentos (1.075.527, script 13)"*, sem explicitar que `1.075.527` foi medido para `2017–2023` (enquanto `modelacao/padroes_de_acesso.md` refere corretamente `2017–2023`).
  - Como na D1 v8 a janela da P1 foi alargada para **`2016–2023`**, o número real de documentos B2 com algum ano em `2016–2023` será ligeiramente superior a `1.075.527`.
- **Porquê importa:** Regra 5 do enunciado (rigor nos números citados no relatório).
- **Como corrigir:** ou atualizar `analises/13_documentos_por_filtro.py` para medir também `2016–2023` (regenerando `resultados/13_documentos_por_filtro.txt`), ou clarificar explicitamente na D10 e no relatório que `1.075.527` corresponde à medição de `2017–2023`.

---

## 3. Fonte oficial do MongoDB por adicionar/verificar (regra do prefixo)

- **Onde:** `DECISOES.md` (D10, ponto 1) e `docs/fontes/REFERENCIAS.md`
- **Nuance:**
  - Na D10, a justificação de `{partner_code, sentido}` face a `{sentido, partner_code}` menciona *"prefixo — confirmar no manual do MongoDB"*, mas essa página ainda não consta em `docs/fontes/REFERENCIAS.md`.
- **Porquê importa:** Regra 4 do enunciado e regra interna do projeto (só fontes com estado `verificada` em `REFERENCIAS.md` entram no relatório).
- **Como corrigir:** adicionar a documentação oficial de *Compound Indexes / Index Prefixes* do MongoDB (`https://www.mongodb.com/docs/manual/core/indexes/index-types/index-compound/`) a `docs/fontes/REFERENCIAS.md`, ler e passar o estado para `verificada`.
