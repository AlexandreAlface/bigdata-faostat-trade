"""Dicionário de dados do formato longo: todos os campos, significado, tipo e estatísticas medidas.

Os significados vêm das tabelas de códigos da FAO, de docs/fontes/TM_e.pdf e dos resultados 02/03/09;
as estatísticas (distintos, vazios, mín./máx., valores mais frequentes) são calculadas aqui sobre o Parquet.

Uso: .venv/bin/python analises/10_dicionario_dados.py
Saída: resultados/10_dicionario_dados.md
"""
import os
import duckdb

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PQ = os.path.join(BASE, "dados", "processados", "tm_long.parquet")
OUT = os.path.join(BASE, "resultados", "10_dicionario_dados.md")

# (coluna no CSV, coluna no Parquet, tipo no Parquet, significado/notas)
CAMPOS = [
    ("Reporter Country Code", "reporter_code", "inteiro",
     "Código FAO do país **declarante** (quem envia os dados à FAO). Códigos ≥ 5000 são agregados regionais: existem na tabela de códigos mas não nos dados."),
    ("Reporter Country Code (M49)", "reporter_m49_raw", "texto",
     "Código M49 (ONU) do declarante, com apóstrofo inicial (`'004`). Útil para cruzar com outras fontes da ONU."),
    ("Reporter Countries", "reporter", "texto",
     "Nome do declarante. Difere da tabela de códigos só em pontuação (`,` vs `;`) — usar o código como identificador."),
    ("Partner Country Code", "partner_code", "inteiro",
     "Código FAO do país **parceiro** (destino de uma exportação ou origem de uma importação, segundo o declarante)."),
    ("Partner Country Code (M49)", "partner_m49_raw", "texto", "Código M49 do parceiro, com apóstrofo."),
    ("Partner Countries", "partner", "texto", "Nome do parceiro."),
    ("Item Code", "item_code", "inteiro", "Código FAO do **produto**. Identificador estável (1 código = 1 nome = 1 CPC nos dados)."),
    ("Item Code (CPC)", "item_cpc_raw", "texto",
     "Código CPC (classificação de produtos da ONU), com apóstrofo. Códigos começados por `F` são códigos FAO sem CPC oficial."),
    ("Item", "item", "texto", "Nome do produto (em inglês)."),
    ("Element Code", "element_code", "inteiro",
     "Código do **elemento** (o que é medido). Na quantidade, o código muda com a unidade (ex.: 5610 = Import quantity em t; 5608 = em cabeças)."),
    ("Element", "element", "texto",
     "Import quantity, Import value, Export quantity, Export value. Import = declarado pelo importador (valores CIF); Export = declarado pelo exportador (valores FOB) [TM_e.pdf]."),
    ("Year Code", "year_code", "inteiro", "Igual a Year em todas as linhas (redundante)."),
    ("Year", "year", "inteiro", "Ano de referência do fluxo (não é o ano de publicação). 2024 está incompleto (menos declarantes)."),
    ("Unit", "unit", "texto",
     "Unidade do valor: `t` (toneladas), `An` (cabeças), `1000 An` (milhares de cabeças), `No` (número; só no produto Bees), `1000 USD` (milhares de USD; o dataset não indica ajuste à inflação)."),
    ("Value", "value", "real (double)",
     "O número medido, na unidade de `Unit`. Sem negativos; há zeros explícitos. O texto original fica em `value_raw` (6 casas decimais)."),
    ("Flag", "flag", "texto",
     "Qualidade do dado: A = oficial; E = estimado; I = imputado por uma agência recetora; X = de organização externa."),
]

con = duckdb.connect()
con.execute(f"CREATE VIEW t AS SELECT * FROM read_parquet('{PQ}')")
total = con.execute("SELECT count(*) FROM t").fetchone()[0]

linhas = [
    "# Dicionário de dados — FAOSTAT Detailed Trade Matrix (formato longo)",
    "",
    f"Gerado por `analises/10_dicionario_dados.py` sobre `dados/processados/tm_long.parquet` ({total:,} linhas).",
    "",
    "**Chave natural (única, 0 duplicados — `resultados/02_perfil.txt`):** declarante + parceiro + produto + elemento + ano.",
    "Cada linha = um número (`Value`) que um **declarante** reporta sobre o comércio com um **parceiro**,",
    "para um **produto**, um **elemento** (import/export × quantidade/valor) e um **ano**.",
    "",
    "## Resumo",
    "",
    "| # | Coluna no CSV | Coluna no Parquet | Tipo | Distintos | Vazios | Mín. | Máx. |",
    "|---|---|---|---|---|---|---|---|",
]
detalhe = ["", "## Detalhe por campo", ""]

for i, (csv, col, tipo, nota) in enumerate(CAMPOS, 1):
    d, nulos, mn, mx = con.execute(
        f"SELECT count(DISTINCT {col}), sum(({col} IS NULL)::INT), min({col}), max({col}) FROM t").fetchone()
    mn_s, mx_s = (f"{mn:g}", f"{mx:g}") if col == "value" else (str(mn), str(mx))
    linhas.append(f"| {i} | {csv} | `{col}` | {tipo} | {d:,} | {nulos:,} | {mn_s} | {mx_s} |")
    top = con.execute(f"""SELECT {col} AS v, count(*) AS n FROM t GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 5""").fetchall()
    exemplos = "; ".join(f"`{v}` ({100 * n / total:.1f}%)" for v, n in top) if col != "value" else \
        "; ".join(f"`{v:g}` ({100 * n / total:.1f}%)" for v, n in top)
    detalhe += [f"### {i}. {csv} → `{col}` ({tipo})", "", nota, "",
                f"- Valores distintos: {d:,} · vazios: {nulos:,}",
                f"- Mais frequentes: {exemplos}", ""]

detalhe += [
    "## Combinações elemento × unidade (onde a unidade muda o significado do número)", "",
    "| element_code | element | unit | linhas |", "|---|---|---|---|",
    *[f"| {c} | {e} | {u} | {n:,} |" for c, e, u, n in con.execute(
        """SELECT element_code, element, unit, count(*) FROM t GROUP BY ALL ORDER BY element_code""").fetchall()],
    "",
    "## Colunas extra do Parquet (criadas pelo script 01)", "",
    "- `value_raw`: texto original de `Value`, para verificação.",
    "- `cast_fail_codes`, `cast_fail_value`: marcam falhas de conversão para número — 0 linhas com falha "
    "(`resultados/01_csv_para_parquet.txt`).",
    "",
    "## Notas de qualidade já medidas (para não esquecer)", "",
    "- 101.842 fluxos têm quantidade em duas unidades (t e cabeças); 318.128 linhas de valor não têm quantidade; "
    "nenhuma quantidade sem valor (`resultados/03_validacao_01_02.txt`).",
    "- Quantidades não inteiras em ~39% das linhas de quantidade, apesar de o TM_e.pdf dizer que estão arredondadas "
    "à tonelada (`resultados/02_perfil.txt`).",
    "- Os dados não estão reconciliados: o mesmo fluxo pode ser declarado pelos dois lados com números diferentes "
    "[TM_e.pdf].",
]

open(OUT, "w").write("\n".join(linhas + detalhe) + "\n")
print("\n".join(linhas))
