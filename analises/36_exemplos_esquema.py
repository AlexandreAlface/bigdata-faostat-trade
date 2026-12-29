"""FB2 (#70) — Extração determinística de exemplos reais e verificação completa do esquema MongoDB (só de leitura).

Lê diretamente a base `faostat_trade` (0 alterações) e `dados/processados/tm_long.parquet` (DuckDB 4 GB)
e grava em `resultados/36_exemplos_esquema.txt`:
  1. Inventário das 5 coleções, comparação exata do conteúdo dos 5 validadores `$jsonSchema` contra
     `modelacao/T3.5_propostas/AlexandreAlface_validadores.json`, verificação explícita do compressor `zstd`
     na `trade_flows` e medição dos tamanhos das 4 coleções de referência (`0,21 MiB` com índices).
  2. Verificação de 0 códigos órfãos na base inteira (`trade_flows` completa contra `countries`, `items`,
     `loads` e `flags`).
  3. Medição em DuckDB sobre `tm_long.parquet`:
     - custo de repetir nomes nos 3.319.673 documentos da `trade_flows` (`151,4 MiB` só texto, ~7% do BSON);
     - registos de auto-comércio (`reporter_code = partner_code`) a excluir no `$merge` de `mirror_flows`
       (`30.365` registos: `18.740.781` sem vs `18.771.146` com auto-comércio).
  4. Exemplos JSON reais e determinísticos (chaves fixas) das 5 coleções (`trade_flows` cobrindo `t`, `head`,
     `number` + zero explícito, flag não oficial `I` e `load_id` 1 e 2; `countries`, `items`, `flags`, `loads`).

Uso:  .venv/Scripts/python.exe analises/36_exemplos_esquema.py
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import duckdb
from bson import json_util
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parent.parent
VALIDADORES_JSON = ROOT / "modelacao" / "T3.5_propostas" / "AlexandreAlface_validadores.json"
PARQUET_PATH = ROOT / "dados" / "processados" / "tm_long.parquet"
OUT_DEFAULT = ROOT / "resultados" / "36_exemplos_esquema.txt"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def fmt_json(obj) -> str:
    return json_util.dumps(obj, indent=2, ensure_ascii=False)


def main() -> int:
    ap = argparse.ArgumentParser(description="Extrai exemplos reais e verifica esquema MongoDB (FB2, #70).")
    ap.add_argument("--uri", default=os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017"))
    ap.add_argument("--db", default="faostat_trade")
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    args = ap.parse_args()

    client = MongoClient(args.uri, serverSelectionTimeoutMS=5000)
    db = client[args.db]

    linhas: list[str] = []
    def out(txt: str = "") -> None:
        linhas.append(txt)

    ver = client.admin.command("buildInfo")["version"]
    out(f"=== FB2 (#70) — Exemplos reais e verificação completa do esquema MongoDB ({args.db}) ===")
    out(f"Servidor MongoDB: {ver} | Modo: só leitura (0 alterações)")
    out()

    # 1. Inventário, comparação exata de validadores e verificação explícita de zstd
    cols_info = {c["name"]: c.get("options", {}) for c in db.list_collections()}
    val_repo = json.loads(VALIDADORES_JSON.read_text(encoding="utf-8"))
    validadores_esperados = {
        "trade_flows": {"$and": [{"$jsonSchema": val_repo["b2"]["$jsonSchema"]}, val_repo["b2_expr"]]},
        "countries": val_repo["countries"],
        "items": val_repo["items"],
        "loads": val_repo["loads"],
        "flags": val_repo["flags"],
    }

    esperadas = ["trade_flows", "countries", "items", "flags", "loads"]
    falhas = 0
    verificacoes = 0

    out("1. INVENTÁRIO DAS COLEÇÕES, VALIDADORES ($jsonSchema) E COMPRESSOR")
    out("-" * 78)
    ref_storage_bytes = 0
    ref_idx_bytes = 0
    for nome in esperadas:
        if nome not in cols_info:
            out(f"  [FALHA] Coleção em falta: {nome}")
            falhas += 1
            verificacoes += 1
            continue
        opts = cols_info[nome]
        n = db[nome].count_documents({})
        v_lvl = opts.get("validationLevel", "ausente")
        v_act = opts.get("validationAction", "ausente")
        val_igual = opts.get("validator") == validadores_esperados[nome]
        comp = opts.get("storageEngine", {}).get("wiredTiger", {}).get("configString", "(omissão WiredTiger)")
        idx_names = [i["name"] for i in db[nome].list_indexes()]

        st = db.command("collStats", nome)
        if nome != "trade_flows":
            ref_storage_bytes += st.get("storageSize", 0)
            ref_idx_bytes += st.get("totalIndexSize", 0)

        verificacoes += 2
        if not (v_lvl == "strict" and v_act == "error"):
            falhas += 1
        if not val_igual:
            falhas += 1

        zstd_note = ""
        if nome == "trade_flows":
            verificacoes += 1
            zstd_ok = comp == "block_compressor=zstd"
            if not zstd_ok:
                falhas += 1
            zstd_note = f" (zstd OK: {zstd_ok})"

        out(f"  {nome:<12} | docs={n:>10,} | validador={v_lvl}/{v_act} | igual ao JSON={val_igual} | comp={comp}{zstd_note}")
        out(f"               | índices: {', '.join(idx_names)}")

    ref_total_mib = (ref_storage_bytes + ref_idx_bytes) / (1024 * 1024)
    out(f"  Tamanho em disco das 4 coleções de referência (dados + índices): {ref_total_mib:.2f} MiB "
        f"(dados {ref_storage_bytes / (1024 * 1024):.2f} + índices {ref_idx_bytes / (1024 * 1024):.2f} MiB)")
    out()

    # 2. Verificação de 0 códigos órfãos na BASE INTEIRA
    out("2. VERIFICAÇÃO DE INTEGRIDADE REFERENCIAL NA BASE INTEIRA (trade_flows COMPLETA)")
    out("-" * 78)
    ids_countries = set(db.countries.distinct("_id"))
    ids_items = set(db.items.distinct("_id"))
    ids_loads = set(db.loads.distinct("_id"))
    ids_flags = set(db.flags.distinct("_id"))

    rep_tf = set(db.trade_flows.distinct("reporter_code"))
    par_tf = set(db.trade_flows.distinct("partner_code"))
    it_tf = set(db.trade_flows.distinct("item_code"))
    ld_tf = set(db.trade_flows.distinct("years.load_id"))
    rm_tf = set(db.trade_flows.distinct("years.removed_in_load_id"))
    fl_tf = set()
    for campo_fl in ("years.flag_value", "years.flag_t", "years.flag_head", "years.flag_number"):
        fl_tf.update(db.trade_flows.distinct(campo_fl))

    checks_globais = [
        ("reporter_code -> countries._id", len(rep_tf), rep_tf - ids_countries),
        ("partner_code -> countries._id", len(par_tf), par_tf - ids_countries),
        ("item_code -> items._id", len(it_tf), it_tf - ids_items),
        ("years.load_id -> loads._id", len(ld_tf), ld_tf - ids_loads),
        ("years.removed_in_load_id -> loads._id", len(rm_tf), rm_tf - ids_loads),
        ("years.flag_* -> flags._id", len(fl_tf), fl_tf - ids_flags),
    ]
    for rot, n_dist, orfaos in checks_globais:
        verificacoes += 1
        ok = len(orfaos) == 0
        if not ok:
            falhas += 1
        out(f"  {rot:<40} | distintos={n_dist:>4} | órfãos={len(orfaos)} -> {'OK' if ok else 'FALHA'}")
    out(f"  Valores encontrados: loads={sorted(ld_tf)}, removed_in_load_id={sorted(rm_tf)}, flags={sorted(fl_tf)}")
    out()

    # 3. Medição DuckDB sobre tm_long.parquet: custo real de nomes em trade_flows e auto-comércio em mirror_flows
    out("3. MEDIÇÕES NO PARQUET (DuckDB, 4 GB RAM): NOMES EM trade_flows E AUTO-COMÉRCIO EM mirror_flows")
    out("-" * 78)
    con = duckdb.connect()
    con.execute("SET memory_limit = '4GB'")
    pq = str(PARQUET_PATH).replace("\\", "/")

    n_fluxos_pq, nomes_tf_mib = con.execute(
        f"""
        SELECT count(*), sum(strlen(reporter) + strlen(partner) + strlen(item)) / 1048576.0
        FROM (
            SELECT DISTINCT reporter_code, partner_code, item_code,
                   split_part(element, ' ', 1) AS flow, reporter, partner, item
            FROM read_parquet('{pq}')
        )
        """
    ).fetchone()
    verificacoes += 1
    if n_fluxos_pq != 3319673:
        falhas += 1
    out(f"  Nomes repetidos nos {n_fluxos_pq:,} documentos de trade_flows (só texto UTF-8): {nomes_tf_mib:.1f} MiB "
        f"({nomes_tf_mib / 2249.8 * 100:.1f}% dos 2.249,8 MiB de BSON; vs 2.467 MiB nas 52,4 M linhas do CSV)")

    mf_sem_auto, mf_com_auto, mf_auto = con.execute(
        f"""
        WITH bilat AS (
            SELECT DISTINCT
                CASE WHEN split_part(element, ' ', 1) = 'Export' THEN reporter_code ELSE partner_code END AS exporter_code,
                CASE WHEN split_part(element, ' ', 1) = 'Export' THEN partner_code ELSE reporter_code END AS importer_code,
                item_code, year
            FROM read_parquet('{pq}')
        )
        SELECT
            count(*) FILTER (WHERE exporter_code <> importer_code) AS sem_auto,
            count(*) AS com_auto,
            count(*) FILTER (WHERE exporter_code = importer_code) AS so_auto
        FROM bilat
        """
    ).fetchone()
    verificacoes += 1
    if not (mf_sem_auto == 18740781 and mf_auto == 30365 and mf_com_auto == 18771146):
        falhas += 1
    out(f"  mirror_flows (fluxos bilaterais anuais): sem auto-comércio = {mf_sem_auto:,} | "
        f"auto-comércio (exporter=importer) = {mf_auto:,} | total com auto-comércio = {mf_com_auto:,}")
    con.close()
    out()

    # 4. Exemplos reais das coleções normalizadas (chaves fixas)
    out("4. COLEÇÕES NORMALIZADAS (REFERÊNCIA) — DOCUMENTOS REAIS (CHAVES FIXAS)")
    out("-" * 78)
    out("4.1 countries (221 países; ex.: Portugal 174, Espanha 203, França 68):")
    for cid in (174, 203, 68):
        out(fmt_json(db.countries.find_one({"_id": cid})))
    out()

    out("4.2 items (572 produtos; ex.: Azeite 261 [t], Ovinos 976 [head, t], Abelhas 1181 [number]):")
    for iid in (261, 976, 1181):
        out(fmt_json(db.items.find_one({"_id": iid})))
    out()

    out("4.3 flags (4 códigos de qualidade da FAO):")
    for d in db.flags.find().sort("_id", 1):
        out("  " + json_util.dumps(d, ensure_ascii=False))
    out()

    out("4.4 loads (registo da carga 2 — 2024; arrays embutidos years_loaded[] e source_files[]):")
    out(fmt_json(db.loads.find_one({"_id": 2})))
    out()

    # 5. Exemplos reais e determinísticos da coleção principal trade_flows
    out("5. COLEÇÃO PRINCIPAL trade_flows — DOCUMENTOS REAIS DETERMINÍSTICOS (CHAVES FIXAS)")
    out("-" * 78)

    # 5.1 Azeite PT -> ES (Export)
    doc_az = db.trade_flows.find_one({"partner_code": 203, "flow": "Export", "reporter_code": 174, "item_code": 261})
    anos_az = sorted(doc_az["years"], key=lambda y: y["year"])
    am_az = dict(doc_az, years=[anos_az[0], anos_az[-2], anos_az[-1]])
    out(f"5.1 Azeite PT (174) -> ES (203), Export (total {len(anos_az)} anos; mostrados 1986, 2023, 2024):")
    out(fmt_json(am_az))
    out()

    # 5.2 Ovinos PT -> FR (Export) — t e head juntos
    doc_ov = db.trade_flows.find_one({"partner_code": 68, "flow": "Export", "reporter_code": 174, "item_code": 976})
    anos_ov = sorted([y for y in doc_ov["years"] if "t" in y.get("quantity", {}) and "head" in y.get("quantity", {})], key=lambda y: y["year"])
    am_ov = dict(doc_ov, years=anos_ov[-2:])
    out(f"5.2 Ovinos PT (174) -> FR (68), Export (total {len(doc_ov['years'])} anos; mostrados 2 anos com t e head juntos):")
    out(fmt_json(am_ov))
    out()

    # 5.3 Fluxo fixo com flag não oficial: PT (174) Import com Itália (106), item 831
    doc_fl = db.trade_flows.find_one({"partner_code": 106, "flow": "Import", "reporter_code": 174, "item_code": 831})
    anos_fl = sorted(doc_fl["years"], key=lambda y: y["year"])
    am_fl = dict(doc_fl, years=[y for y in anos_fl if y["year"] in (2021, 2022)])
    out(f"5.3 Fluxo fixo com flag não oficial: PT (174) Import de Itália (106), item 831 (total {len(anos_fl)} anos; 2021 oficial vs 2022 flag_t='I'):")
    out(fmt_json(am_fl))
    out()

    # 5.4 Fluxo fixo com unidade number (Abelhas 1181): Türkiye (223) -> Qatar (179), Export
    doc_be = db.trade_flows.find_one({"partner_code": 179, "flow": "Export", "reporter_code": 223, "item_code": 1181})
    anos_be = sorted(doc_be["years"], key=lambda y: y["year"])
    am_be = dict(doc_be, years=[y for y in anos_be if y["year"] in (2023, 2024)])
    out(f"5.4 Fluxo fixo com unidade number (Abelhas 1181): Türkiye (223) -> Qatar (179), Export (total {len(anos_be)} anos; 2023-2024 com zero explícito):")
    out(fmt_json(am_be))
    out()

    for idx, d in enumerate((doc_az, doc_ov, doc_fl, doc_be), start=1):
        verificacoes += 1
        if d is None:
            falhas += 1
            out(f"  [FALHA] Exemplo fixo 5.{idx} não encontrado.")

    out(f"Resumo final: {verificacoes} verificações executadas (validadores exatos, zstd, 0 órfãos na base inteira, DuckDB Parquet, 4 exemplos fixos) | falhas = {falhas}")

    texto = "\n".join(linhas) + "\n"
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(texto, encoding="utf-8")
    print(f"Gravado: {out_path} ({len(texto.encode('utf-8'))} bytes) | verificacoes={verificacoes} | falhas={falhas}")
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main())
