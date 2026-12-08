# Como trabalhamos os dois (e os nossos Claudes)

Grupo: **AlexandreAlface** e **mppc-dev**. Cada um usa o Claude Code no seu clone do repositório.
Estas regras valem para as pessoas e para a IA (o `CLAUDE.md` manda a IA segui-las).

## Quem está a fazer o quê → GitHub Issues

- Cada tarefa do `PLANO_FASE1.md` (T0.1 … T6.4) é uma **Issue** no GitHub, com o ID no título (ex.: `T3.1 — Fichas fixo/varia`).
- Antes de começar uma tarefa: **atribuir a Issue a si próprio** (`gh issue edit <n> --add-assignee @me`).
  Uma Issue atribuída a outra pessoa não se começa sem combinar.
- Porquê Issues e não um ficheiro: um ficheiro editado numa branch só é visto pelo outro depois do merge;
  a Issue é visível logo e não dá conflitos.

## Uma branch por tarefa

```bash
git switch main && git pull                 # partir sempre da main atualizada
git switch -c t3.1-fichas-fixo-varia        # nome: id da tarefa + descrição curta
# ... trabalhar, commits pequenos ...
git fetch && git merge origin/main          # trazer o que o outro já integrou, resolver conflitos aqui
git push -u origin t3.1-fichas-fixo-varia
gh pr create --fill                         # usa o modelo .github/pull_request_template.md
```

- **Nunca** fazer commit diretamente na `main`.
- O PR liga-se à Issue com `Closes #<n>` na descrição (fecha a Issue no merge).
- O **outro elemento revê** o PR (lê as decisões, confere os números com `resultados/`) e faz o merge.
  Depois do merge: apagar a branch.

## Antes de fazer push / abrir o PR (checklist)

- [ ] `git merge origin/main` feito e conflitos resolvidos
- [ ] Nenhum ficheiro de `dados/` nem `.venv/` no commit (`git status`)
- [ ] Cada script novo de `analises/` foi corrido e tem a saída em `resultados/`; está no README ("Ordem de execução")
- [ ] Decisões novas em `DECISOES.md` (com alternativas e porquê) + linha em "Versões intermédias"
- [ ] Fontes novas em `docs/fontes/REFERENCIAS.md` (URL, data de acesso, estado)
- [ ] Linha da sessão em `ia/REGISTO_USO_IA.md` com **quem** (coluna "Quem")
- [ ] `CONTEXTO.md` atualizado se há um facto medido novo ou algo posto de parte (o estado da tarefa fica na Issue)
- [ ] Conversa exportada (`/export`) para `ia/conversas/` se a sessão terminou (fica só no disco: `ia/conversas/` está fora do Git desde 2026-12-08; não entra no commit)

## Ficheiros partilhados (onde os conflitos acontecem)

`DECISOES.md`, `PLANO_FASE1.md`, `CONTEXTO.md`, `README.md`, `ia/REGISTO_USO_IA.md`:
- Acrescentar **no fim** das tabelas e secções; não reordenar nem reformatar o que já existe.
- Num conflito, **manter as linhas dos dois** (são registos, não se escolhe um lado).
- Decisões: se a tarefa do outro mexe numa decisão que estou a usar, falar antes (na Issue).

## Numeração dos scripts

- Usar o próximo número livre **na `main` atualizada**. Se dois PRs usarem o mesmo número, quem fizer o merge
  em segundo renumera o seu script (e a saída em `resultados/`) antes do merge.

## Conversas exportadas

`ia/conversas/AAAA-MM-DD_<ID-tarefa>_<github-user>_<tema>.md` — ex.: `2026-12-02_T3.1_mppc-dev_fichas.md`.
Desde 2026-12-08 (AlexandreAlface) a pasta está fora do Git (`ia/conversas/.gitignore`): cada membro guarda as suas no
disco; as que já tinham entrado continuam no histórico (último commit com elas: `8dbeedc`). O resumo de cada sessão
continua em `ia/REGISTO_USO_IA.md`.
