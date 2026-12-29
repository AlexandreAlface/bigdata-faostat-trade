"""F2 (#70) — Extração de exemplos reais do esquema MongoDB (só de leitura).

Lê diretamente a base `faostat_trade` (sem alterar nada) e grava em
`resultados/36_exemplos_esquema.txt`:
  1. Inventário das 5 coleções (contagens, validador $jsonSchema, compressor WiredTiger).
  2. Exemplos JSON reais de cada coleção (`trade_flows`, `countries`, `items`, `flags`, `loads`),
     cobrindo todas as unidades (`t`, `head`, `number`), flags não oficiais e `load_id` 1 e 2.
  3. Verificação automática de integridade referencial de todos os códigos dos exemplos
     contra as coleções normalizadas e conferência contra `AlexandreAlface_validadores.json`.

Uso:  .venv/Scripts/python.exe analises/36_exemplos_esquema.py
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from bson import json_util
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parent.parent
VALIDADORES_JSON = ROOT / "modelacao" / "T3.5_propostas" / "AlexandreAlface_validadores.json"
OUT_DEFAULT = ROOT / "resultados" / "36_exemplos_esquema.txt"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def fmt_json(obj) -> str:
    return json_util.dumps(obj, indent=2, ensure_ascii=False)


def main() -> int:
    ap = argparse.ArgumentParser(description="Extrai exemplos reais do esquema MongoDB (F2, #70).")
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
    out(f"=== F2 (#70) — Exemplos reais e verificação do esquema MongoDB ({args.db}) ===")
    out(f"Servidor MongoDB: {ver} | Modo: só leitura (0 alterações)")
    out()

    # 1. Inventário das coleções, validadores e compressor
    cols_info = {c["name"]: c.get("options", {}) for c in db.list_collections()}
    esperadas = ["trade_flows", "countries", "items", "flags", "loads"]
    falhas = 0

    out("1. INVENTÁRIO DAS COLEÇÕES E OPÇÕES")
    out("-" * 72)
    for nome in esperadas:
        if nome not in cols_info:
            out(f"  [FALHA] Coleção em falta: {nome}")
            falhas += 1
            continue
        opts = cols_info[nome]
        n = db[nome].count_documents({})
        v_lvl = opts.get("validationLevel", "ausente")
        v_act = opts.get("validationAction", "ausente")
        has_val = "validator" in opts
        comp = opts.get("storageEngine", {}).get("wiredTiger", {}).get("configString", "(omissão WiredTiger)")
        idx_names = [i["name"] for i in db[nome].list_indexes()]
        ok = has_val and v_lvl == "strict" and v_act == "error"
        if not ok:
            falhas += 1
        out(f"  {nome:<12} | docs={n:>10,} | validador={v_lvl}/{v_act} | compressor={comp}")
        out(f"               | índices: {', '.join(idx_names)}")

    # Conferir chaves do ficheiro de validadores do repositório
    val_repo = json.loads(VALIDADORES_JSON.read_text(encoding="utf-8"))
    chaves_esperadas = {"b2", "b2_expr", "countries", "items", "loads", "flags"}
    chaves_ok = chaves_esperadas.issubset(set(val_repo.keys()))
    if not chaves_ok:
        falhas += 1
    out(f"  Alinhamento com {VALIDADORES_JSON.relative_to(ROOT)}: {'OK' if chaves_ok else 'FALHA'} (chaves: {sorted(val_repo.keys())})")
    out()

    # 2. Exemplos reais das coleções normalizadas (referência)
    out("2. COLEÇÕES NORMALIZADAS (REFERÊNCIA) — DOCUMENTOS REAIS")
    out("-" * 72)

    ex_countries = [db.countries.find_one({"_id": cid}) for cid in (174, 203, 68)]
    out("2.1 countries (221 países; ex.: Portugal 174, Espanha 203, França 68):")
    for d in ex_countries:
        out(fmt_json(d))
    out()

    ex_items = [db.items.find_one({"_id": iid}) for iid in (261, 976, 1181)]
    out("2.2 items (572 produtos; ex.: Azeite 261 [t], Ovinos 976 [head, t], Abelhas 1181 [number]):")
    for d in ex_items:
        out(fmt_json(d))
    out()

    out("2.3 flags (4 códigos de qualidade da FAO):")
    for d in db.flags.find().sort("_id", 1):
        out("  " + json_util.dumps(d, ensure_ascii=False))
    out()

    ex_load2 = db.loads.find_one({"_id": 2})
    out("2.4 loads (registo da carga 2 — 2024; contém arrays embutidos years_loaded[] e source_files[]):")
    out(fmt_json(ex_load2))
    out()

    # 3. Exemplos reais da coleção principal trade_flows
    out("3. COLEÇÃO PRINCIPAL trade_flows — DOCUMENTOS REAIS (COM SUBDOCUMENTOS EMBUTIDOS)")
    out("-" * 72)

    # 3.1 Azeite PT -> ES (Export) — mostra load_id 1 e 2, 39 anos
    doc_azeite = db.trade_flows.find_one(
        {"partner_code": 203, "flow": "Export", "reporter_code": 174, "item_code": 261}
    )
    doc_azeite_amostra = dict(doc_azeite)
    anos_az = sorted(doc_azeite["years"], key=lambda y: y["year"])
    doc_azeite_amostra["years"] = [anos_az[0], anos_az[-2], anos_az[-1]]
    out(f"3.1 Azeite PT (174) -> ES (203), Export (total {len(anos_az)} anos embutidos; mostrados 1986, 2023, 2024):")
    out(fmt_json(doc_azeite_amostra))
    out()

    # 3.2 Ovinos PT -> FR (Export) — mostra t e head juntos no mesmo objeto quantity
    doc_ovinos = db.trade_flows.find_one(
        {"partner_code": 68, "flow": "Export", "reporter_code": 174, "item_code": 976}
    )
    doc_ovinos_amostra = dict(doc_ovinos)
    anos_ov = sorted(
        [y for y in doc_ovinos["years"] if "t" in y.get("quantity", {}) and "head" in y.get("quantity", {})],
        key=lambda y: y["year"],
    )
    doc_ovinos_amostra["years"] = anos_ov[-2:]
    out(f"3.2 Ovinos PT (174) -> FR (68), Export (total {len(doc_ovinos['years'])} anos; mostrados 2 anos com t e head juntos):")
    out(fmt_json(doc_ovinos_amostra))
    out()

    # 3.3 Fluxo real com flag não oficial (preferir PT com flag_t ou flag_value e >= 2 anos, um oficial e um não oficial)
    doc_flag = db.trade_flows.find_one(
        {
            "reporter_code": 174,
            "flow": "Import",
            "years": {"$elemMatch": {"year": {"$gte": 2020}, "flag_t": "I"}},
        }
    )
    if doc_flag is None:
        doc_flag = db.trade_flows.find_one(
            {"reporter_code": 174, "years": {"$elemMatch": {"flag_t": {"$exists": True}}}}
        )
    anos_fl = sorted(doc_flag["years"], key=lambda y: y["year"])
    com_flag = [y for y in anos_fl if any(k.startswith("flag_") for k in y)]
    sem_flag = [y for y in anos_fl if not any(k.startswith("flag_") for k in y)]
    selecao_fl = []
    if sem_flag:
        selecao_fl.append(sem_flag[-1])
    selecao_fl.append(com_flag[-1])
    selecao_fl = sorted(selecao_fl, key=lambda y: y["year"])
    doc_flag_amostra = dict(doc_flag)
    doc_flag_amostra["years"] = selecao_fl
    c_par = db.countries.find_one({"_id": doc_flag["partner_code"]})
    it_fl = db.items.find_one({"_id": doc_flag["item_code"]})
    out(
        f"3.3 Fluxo real com flag não oficial: PT (174) {doc_flag['flow']} com "
        f"{c_par['name']} ({doc_flag['partner_code']}), {it_fl['name']} ({doc_flag['item_code']}) "
        f"(total {len(anos_fl)} anos; contraste entre ano oficial sem campo flag_* e ano com flag não-A):"
    )
    out(fmt_json(doc_flag_amostra))
    out()

    # 3.4 Fluxo real de Abelhas (1181) — mostra quantity.number
    doc_bees = db.trade_flows.find_one(
        {"flow": "Export", "item_code": 1181, "years": {"$elemMatch": {"quantity.number": {"$exists": True}, "year": 2023}}}
    )
    anos_b = sorted([y for y in doc_bees["years"] if "number" in y.get("quantity", {})], key=lambda y: y["year"])
    doc_bees_amostra = dict(doc_bees)
    doc_bees_amostra["years"] = anos_b[-2:]
    c_rep_b = db.countries.find_one({"_id": doc_bees["reporter_code"]})
    c_par_b = db.countries.find_one({"_id": doc_bees["partner_code"]})
    out(
        f"3.4 Fluxo real com unidade number (Abelhas 1181): {c_rep_b['name']} ({doc_bees['reporter_code']}) -> "
        f"{c_par_b['name']} ({doc_bees['partner_code']}), Export (total {len(doc_bees['years'])} anos; mostrados 2 anos):"
    )
    out(fmt_json(doc_bees_amostra))
    out()

    # 4. Verificação de integridade referencial dos exemplos extraídos
    out("4. VERIFICAÇÃO DE INTEGRIDADE REFERENCIAL DOS EXEMPLOS EXTRAÍDOS")
    out("-" * 72)
    exemplos_tf = [doc_azeite, doc_ovinos, doc_flag, doc_bees]
    checks = 0
    for idx, d in enumerate(exemplos_tf, start=1):
        ok_rep = db.countries.find_one({"_id": d["reporter_code"]}) is not None
        ok_par = db.countries.find_one({"_id": d["partner_code"]}) is not None
        ok_it = db.items.find_one({"_id": d["item_code"]}) is not None
        load_ids = {y["load_id"] for y in d["years"]}
        ok_loads = all(db.loads.find_one({"_id": lid}) is not None for lid in load_ids)
        flag_vals = {
            y[k]
            for y in d["years"]
            for k in ("flag_value", "flag_t", "flag_head", "flag_number")
            if k in y
        }
        ok_flags = all(db.flags.find_one({"_id": fv}) is not None for fv in flag_vals)
        ok_all = ok_rep and ok_par and ok_it and ok_loads and ok_flags
        checks += 5
        if not ok_all:
            falhas += 1
        out(
            f"  Exemplo 3.{idx}: reporter={ok_rep}, partner={ok_par}, item={ok_it}, "
            f"loads={sorted(load_ids)}({ok_loads}), flags={sorted(flag_vals)}({ok_flags}) -> {'OK' if ok_all else 'FALHA'}"
        )

    out()
    out(f"Resumo final: {checks} verificações referenciais + 6 verificações estruturais | falhas = {falhas}")

    texto = "\n".join(linhas) + "\n"
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(texto, encoding="utf-8")
    print(f"Gravado: {out_path} ({len(texto.encode('utf-8'))} bytes) | falhas={falhas}")
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main())
