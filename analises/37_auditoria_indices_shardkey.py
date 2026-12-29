"""FB3 (#71) — Auditoria formal da relação entre índices e shard key (só de leitura).

Verifica diretamente sobre a base `faostat_trade` (sem alterar nada) e sobre os ficheiros
de código (`b2_operacoes.py`, `23_carregar.py`, `27_crud.py`) todas as regras do MongoDB 8.0
relativas à relação entre índices e shard key:
  1. Inventário real dos 4 índices de `trade_flows` e validação contra os tipos proibidos
     em MongoDB 8.0 Limits [A19]: descendente, parcial, geoespacial, multikey, texto e wildcard
     (sem incluir sparse, que não consta da lista oficial de limites).
  2. Verificação de prefixo da shard key `{partner_code: 1, flow: 1, reporter_code: 1}` sobre
     `chave_unica`, ausência de conflitos de unicidade e prova empírica de que a shard key de
     3 campos não é única por si só (porquê NÃO passar `unique: true` ao `sh.shardCollection`).
  3. Classificação prevista de encaminhamento (`Dedução:` `targeted` vs `scatter-gather` com
     `IXSCAN` local) para os 4 índices e consultas C1–C9 / R1–R4 (por medir em FB3.5 no cluster).
  4. Auditoria estática (AST + texto) das operações de escrita em `23_carregar.py`,
     `b2_operacoes.py` e `27_crud.py`.
  5. Verificação da relação índices <-> shard key <-> `$merge` [A18] na coleção derivada
     `mirror_flows` (Fase 2, #22): `chave_unica_mirror` tem de existir antes do primeiro `$merge`,
     com `on` exato contendo a shard key inteira.

Uso:  .venv/Scripts/python.exe analises/37_auditoria_indices_shardkey.py
"""
from __future__ import annotations

import argparse
import ast
import os
import re
import sys
from pathlib import Path

from pymongo import MongoClient

ROOT = Path(__file__).resolve().parent.parent
OUT_DEFAULT = ROOT / "resultados" / "37_auditoria_indices_shardkey.txt"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SHARD_KEY_TF = [("partner_code", 1), ("flow", 1), ("reporter_code", 1)]
SHARD_KEY_MF = [("exporter_code", 1), ("importer_code", 1)]
UNIQUE_IDX_MF = [("exporter_code", 1), ("importer_code", 1), ("item_code", 1), ("year", 1)]
MERGE_ON_MF = ["exporter_code", "importer_code", "item_code", "year"]

WRITE_METHODS = {
    "insert_one",
    "insert_many",
    "update_one",
    "update_many",
    "replace_one",
    "delete_one",
    "delete_many",
    "bulk_write",
    "find_one_and_update",
    "find_one_and_replace",
    "find_one_and_delete",
}


def is_prefix(prefix: list[tuple[str, int]], full: list[tuple[str, int]]) -> bool:
    return len(prefix) <= len(full) and full[: len(prefix)] == prefix


def routing_for_filter(filter_fields: set[str], shard_key: list[tuple[str, int]]) -> str:
    """Dedução a partir das regras de ranged sharding [A8]/[A9]: uma consulta é targeted se
    incluir pelo menos o 1.º campo (prefixo) da shard key; caso contrário faz scatter-gather.
    (Por validar experimentalmente via explain no mongos em FB3.5.)"""
    sk_names = [k for k, _ in shard_key]
    if all(k in filter_fields for k in sk_names):
        return "Dedução: targeted (shard key completa -> 1 shard)"
    if sk_names[0] in filter_fields:
        matched = []
        for k in sk_names:
            if k in filter_fields:
                matched.append(k)
            else:
                break
        return f"Dedução: targeted (prefixo {'+'.join(matched)} -> subconjunto de shards)"
    return "Dedução: scatter-gather (todos os shards em paralelo)"


def auditar_escritas_23(path: Path) -> tuple[list[tuple[int, str, str]], bool]:
    """Percorre a AST de analises/23_carregar.py e devolve todas as chamadas de escrita
    sobre a coleção `tf` (trade_flows) + confirmação de chamada a `marcar_removidos(tf, ...)`."""
    src = path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(path))
    linhas_src = src.splitlines()
    escritas_tf: list[tuple[int, str, str]] = []
    chama_marcar = False

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "tf"
                and node.func.attr in WRITE_METHODS
            ):
                snippet = linhas_src[node.lineno - 1].strip()
                escritas_tf.append((node.lineno, node.func.attr, snippet))
            elif (
                isinstance(node.func, ast.Name)
                and node.func.id == "marcar_removidos"
                and node.args
                and isinstance(node.args[0], ast.Name)
                and node.args[0].id == "tf"
            ):
                chama_marcar = True

    escritas_tf.sort(key=lambda x: x[0])
    return escritas_tf, chama_marcar


def main() -> int:
    ap = argparse.ArgumentParser(description="Audita relação entre índices e shard key (FB3, #71).")
    ap.add_argument("--uri", default=os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017"))
    ap.add_argument("--db", default="faostat_trade")
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    args = ap.parse_args()

    client = MongoClient(args.uri, serverSelectionTimeoutMS=5000)
    db = client[args.db]
    tf = db.trade_flows

    linhas: list[str] = []
    def out(txt: str = "") -> None:
        linhas.append(txt)

    falhas = 0
    ver = client.admin.command("buildInfo")["version"]
    out(f"=== FB3 (#71) — Auditoria formal: Índices vs. Shard Key ({args.db}) ===")
    out(f"Servidor MongoDB: {ver} | Modo: só leitura (0 alterações)")
    out(f"Shard key proposta (D15) em trade_flows:  {dict(SHARD_KEY_TF)} (ranged)")
    out(f"Shard key proposta (D15) em mirror_flows: {dict(SHARD_KEY_MF)} (ranged, Fase 2)")
    out()

    # 1. Inventário real de índices e regras do MongoDB 8.0 ([A9], [A19])
    out("1. INVENTÁRIO DOS ÍNDICES REAIS DE trade_flows E REGRAS MONGODB 8.0 ([A9], [A19])")
    out("-" * 78)
    stats = db.command("collStats", "trade_flows")
    idx_sizes = stats.get("indexSizes", {})
    indexes = list(tf.list_indexes())

    # Verificar que os 3 campos da shard key são escalares (não array -> nunca multikey) no $jsonSchema
    col_opts = next(c["options"] for c in db.list_collections(filter={"name": "trade_flows"}))
    props = col_opts["validator"]["$and"][0]["$jsonSchema"]["properties"]

    def descrever_tipo(spec: dict) -> tuple[str, bool]:
        if "bsonType" in spec:
            bt = spec["bsonType"]
            eh_escalar = bt != "array" and (not isinstance(bt, list) or "array" not in bt)
            return str(bt), eh_escalar
        if "enum" in spec:
            eh_escalar = all(not isinstance(v, (list, dict)) for v in spec["enum"])
            return f"enum({spec['enum']})", eh_escalar
        return "desconhecido", False

    tipos_sk = {}
    sk_nao_multikey = True
    for k, _ in SHARD_KEY_TF:
        desc, esc = descrever_tipo(props[k])
        tipos_sk[k] = desc
        sk_nao_multikey = sk_nao_multikey and esc

    suporta_sk = []
    unique_conflict = []
    for idx in indexes:
        name = idx["name"]
        key_list = [(k, v) for k, v in idx["key"].items()]
        is_unique = bool(idx.get("unique", False))
        # Lista oficial de tipos proibidos para shard key index em MongoDB 8.0 Limits [A19]:
        # descendente (-1), parcial, geoespacial, multikey, texto e wildcard (sem sparse).
        has_desc = any(v == -1 for _, v in key_list)
        is_partial = "partialFilterExpression" in idx
        has_geo = any(v in ("2d", "2dsphere", "geoHaystack") for _, v in key_list)
        has_text = any(v == "text" for _, v in key_list)
        has_wildcard = any("$**" in k for k, _ in key_list)
        has_hashed = any(v == "hashed" for _, v in key_list)
        pref_ok = is_prefix(SHARD_KEY_TF, key_list)
        size_mib = idx_sizes.get(name, 0) / (1024 * 1024)

        proibido_a19 = has_desc or is_partial or has_geo or has_text or has_wildcard
        if pref_ok and not proibido_a19 and not has_hashed and sk_nao_multikey:
            suporta_sk.append(name)
        if is_unique and name != "_id_" and not pref_ok:
            unique_conflict.append(name)

        rel = (
            "SUPORTA SHARD KEY (prefixo exato, cumpre [A19]) + unicidade global [A9]"
            if pref_ok
            else (
                "unicidade apenas LOCAL por shard (_id)"
                if name == "_id_"
                else "NÃO contém prefixo -> Dedução: scatter-gather + IXSCAN local (por medir em FB3.5)"
            )
        )
        out(
            f"  {name:<16} | {size_mib:>6.1f} MiB | unique={str(is_unique):<5} "
            f"desc={str(has_desc):<5} partial={str(is_partial):<5} geo/txt/wc={str(has_geo or has_text or has_wildcard):<5} hashed={str(has_hashed):<5}"
        )
        out(f"                   | campos: {dict(key_list)}")
        out(f"                   | relação: {rel}")

    ok_suporte = suporta_sk == ["chave_unica"]
    ok_sem_conflito = len(unique_conflict) == 0
    if not (ok_suporte and ok_sem_conflito and sk_nao_multikey):
        falhas += 1

    out()
    out(f"  Índice de suporte à shard key: {suporta_sk} -> {'OK (0 índices extra necessários)' if ok_suporte else 'FALHA'}")
    out(f"  Tipos dos campos da shard key no $jsonSchema: {tipos_sk} (não-multikey: {'OK' if sk_nao_multikey else 'FALHA'})")
    out(f"  Conflitos de índices unique sem prefixo da shard key: {unique_conflict} -> {'OK (0 conflitos)' if ok_sem_conflito else 'FALHA'}")
    out()

    # 2. Prova empírica na base de que sh.shardCollection NÃO deve levar unique: true
    out("2. PROVA EMPÍRICA: PORQUÊ sh.shardCollection SEM unique: true")
    out("-" * 78)
    n_pt_es = tf.count_documents({"partner_code": 203, "flow": "Export", "reporter_code": 174})
    grupos = list(
        tf.aggregate([
            {"$group": {"_id": {"p": "$partner_code", "f": "$flow", "r": "$reporter_code"}, "n": {"$sum": 1}}},
        ], allowDiskUse=True)
    )
    total_triplos = len(grupos)
    top_triplo = max(grupos, key=lambda g: g["n"])
    max_n = top_triplo["n"]
    max_id = top_triplo["_id"]
    p_name = db.countries.find_one({"_id": max_id["p"]})["name"]
    r_name = db.countries.find_one({"_id": max_id["r"]})["name"]
    if not (n_pt_es > 1 and max_n == 458 and total_triplos == 58215):
        falhas += 1

    out(f"  Triplo (partner=203 Espanha, flow=Export, reporter=174 Portugal): {n_pt_es} documentos (produtos distintos)")
    out(f"  Maior triplo da base: ({p_name} {max_id['p']}, {max_id['f']}, {r_name} {max_id['r']}) -> {max_n} documentos")
    out(f"  Total de triplos distintos (cardinalidade): {total_triplos:,} (confere com script 31: 58.215 -> {'OK' if total_triplos == 58215 else 'FALHA'})")
    out("  Conclusão: como um mesmo triplo da shard key tem até 458 documentos, executar")
    out("    sh.shardCollection('faostat_trade.trade_flows', {partner_code: 1, flow: 1, reporter_code: 1}, true)")
    out("  FALHARIA (exigiria unicidade nos 3 campos). O comando correto é SEM unique: true:")
    out("    sh.shardCollection('faostat_trade.trade_flows', {partner_code: 1, flow: 1, reporter_code: 1})")
    out("  mantendo a unicidade global nos 4 campos através do índice composto `chave_unica`.")
    out()

    # 3. Encaminhamento previsto no mongos para consultas (C1–C9 e R1–R4) — DEDUÇÃO
    out("3. ENCAMINHAMENTO PREVISTO NO mongos (Dedução: derivado das regras [A8]/[A9]; por medir em FB3.5)")
    out("-" * 78)
    consultas = [
        ("R1 / C3", {"partner_code", "flow", "reporter_code", "item_code"}, "chave_unica"),
        ("P3 / R4 / C7 / C8", {"partner_code", "flow"}, "chave_unica (prefixo 2 campos)"),
        ("R2 / C6 (por declarante)", {"reporter_code", "flow"}, "declarante_flow (IXSCAN local)"),
        ("P1 cereais / R3 / C2", {"flow", "item_code", "reporter_code"}, "flow_item (IXSCAN local)"),
        ("P2 azeite / C4 / C5", {"flow", "item_code"}, "flow_item (IXSCAN local)"),
        ("P1 painel / C1 (Import 2019)", {"flow"}, "flow_item ou COLLSCAN (52,5%)"),
        ("C9 (declarantes 2023 vs 2024)", set(), "COLLSCAN local em cada shard"),
    ]
    for nome, campos, idx_local in consultas:
        rota = routing_for_filter(campos, SHARD_KEY_TF)
        out(f"  {nome:<30} | {rota}")
        out(f"  {'':<30} | plano local previsto em cada shard: {idx_local}")
    out()

    # 4. Auditoria estática (AST + texto) das operações de escrita no código real
    out("4. AUDITORIA DAS OPERAÇÕES DE ESCRITA (23_carregar.py, b2_operacoes.py, 27_crud.py)")
    out("-" * 78)
    carregar_path = ROOT / "analises" / "23_carregar.py"
    escritas_23, chama_marcar_23 = auditar_escritas_23(carregar_path)
    metodos_23 = [m for _, m, _ in escritas_23]
    usa_op_f1_no_23 = any("op_f1(" in snip for _, m, snip in escritas_23 if m == "bulk_write")
    ok_23 = metodos_23 == ["insert_many", "bulk_write"] and usa_op_f1_no_23 and chama_marcar_23

    b2_ops = (ROOT / "analises" / "b2_operacoes.py").read_text(encoding="utf-8")
    crud_py = (ROOT / "analises" / "27_crud.py").read_text(encoding="utf-8")

    has_campos_chave = all(
        c in b2_ops for c in ('"reporter_code"', '"partner_code"', '"item_code"', '"flow"')
    )
    has_op_f1_chave = "UpdateOne(chave(doc)" in b2_ops
    has_marcar_many = "tf.update_many(f," in b2_ops
    has_crud_k = all(
        sig in crud_py
        for sig in (
            "return tf.delete_one(k)",
            'return tf.update_one(k, {"$pull"',
            'return tf.update_one(k, {"$set"',
        )
    )
    part_a_id_updates = len(re.findall(r'tt\.update_one\(\{"_id":', crud_py))

    if not (ok_23 and has_campos_chave and has_op_f1_chave and has_marcar_many and has_crud_k):
        falhas += 1

    det_23 = ", ".join(f"L{ln} tf.{m}()" for ln, m, _ in escritas_23)
    out(f"  23_carregar.py (AST em trade_flows):                            {'OK' if ok_23 else 'FALHA'} ({det_23} [op_f1] + marcar_removidos)")
    out(f"  b2_operacoes.op_f1 (UpdateOne + upsert por chave completa):     {'OK' if has_op_f1_chave else 'FALHA'} -> Dedução: targeted 1 shard")
    out(f"  b2_operacoes.marcar_removidos (update_many — soft delete):      {'OK' if has_marcar_many else 'FALHA'} -> Dedução: broadcast controlado")
    out(f"  27_crud.py Parte B (delete_one/update_one por chave k):         {'OK' if has_crud_k else 'FALHA'} -> Dedução: targeted 1 shard")
    out(f"  27_crud.py Parte A (testes unitários em base temporária):       {part_a_id_updates} chamadas update_one por _id (fora de produção; registado por rigor)")
    out()

    # 5. Especificação de índices <-> shard key <-> $merge na coleção derivada mirror_flows (Fase 2, #22)
    out("5. RELAÇÃO ÍNDICES <-> SHARD KEY <-> $merge EM mirror_flows (FASE 2, #22; [A18])")
    out("-" * 78)
    mf_prefix_ok = is_prefix(SHARD_KEY_MF, UNIQUE_IDX_MF)
    mf_merge_on_exact = [k for k, _ in UNIQUE_IDX_MF] == MERGE_ON_MF
    mf_merge_has_sk = all(k in MERGE_ON_MF for k, _ in SHARD_KEY_MF)
    if not (mf_prefix_ok and mf_merge_on_exact and mf_merge_has_sk):
        falhas += 1

    out(f"  Shard key proposta (D15):          {dict(SHARD_KEY_MF)} (card. 34.495; máx. 15.490 docs = 0,08%)")
    out(f"  Índice único proposto (D19):       chave_unica_mirror = {dict(UNIQUE_IDX_MF)} (unique=True)")
    out(f"  Shard key é prefixo do único?:     {'OK (unicidade global + 0 índice extra)' if mf_prefix_ok else 'FALHA'}")
    out(f"  $merge on = {MERGE_ON_MF}:")
    out(f"    - Coincide exatamente com chave_unica_mirror?: {'OK' if mf_merge_on_exact else 'FALHA'} [A18]")
    out(f"    - Contém a shard key inteira?:                 {'OK' if mf_merge_has_sk else 'FALHA'} [A18]")
    out("    - Ordem obrigatória: criar chave_unica_mirror ANTES do primeiro $merge (sem índice único o $merge")
    out("      dá erro; sem `on`, procura também por `_id` — Dedução: sendo `_id` novo em cada corrida,")
    out("      nunca encontraria o documento antigo).")
    out("  Comando sh.shardCollection (Fase 2, SEM unique: true):")
    out("    sh.shardCollection('faostat_trade.mirror_flows', {exporter_code: 1, importer_code: 1})")
    out(f"  Rota P3 (Rússia exportador, exporter_code=185): {routing_for_filter({'exporter_code'}, SHARD_KEY_MF)}")
    out(f"  Rota escrita $merge / Change Streams (por chave completa): {routing_for_filter({'exporter_code', 'importer_code', 'item_code', 'year'}, SHARD_KEY_MF)}")
    out("  Índices secundários opcionais (ex.: {year: 1, item_code: 1}): só criar na Fase 2 após medir seletividade.")
    out()
    out(f"Resumo final da auditoria FB3: falhas = {falhas}")

    texto = "\n".join(linhas) + "\n"
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(texto, encoding="utf-8")
    print(f"Gravado: {out_path} ({len(texto.encode('utf-8'))} bytes) | falhas={falhas}")
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main())
