"""F3 (#71) — Auditoria formal da relação entre índices e shard key (só de leitura).

Verifica diretamente sobre a base `faostat_trade` (sem alterar nada) e sobre os ficheiros
de código (`b2_operacoes.py`, `23_carregar.py`, `27_crud.py`) todas as regras do MongoDB 8.0
relativas à relação entre índices e shard key:
  1. Inventário real dos 4 índices de `trade_flows` (campos, tamanhos, flags unique/sparse/partial/hashed).
  2. Verificação de prefixo da shard key `{partner_code: 1, flow: 1, reporter_code: 1}` sobre
     `chave_unica`, ausência de conflitos de unicidade e prova empírica de que a shard key de
     3 campos não é única por si só (porquê NÃO passar `unique: true` ao `sh.shardCollection`).
  3. Classificação de encaminhamento (`targeted` vs `scatter-gather` com `IXSCAN` local)
     para os 4 índices e para as consultas C1–C9 / R1–R4.
  4. Verificação da compatibilidade das operações de escrita (`op_f1`, CRUD Parte B, `marcar_removidos`).
  5. Verificação da especificação de índices ↔ shard key da coleção derivada `mirror_flows` (Fase 2, #22).

Uso:  .venv/Scripts/python.exe analises/37_auditoria_indices_shardkey.py
"""
from __future__ import annotations

import argparse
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


def is_prefix(prefix: list[tuple[str, int]], full: list[tuple[str, int]]) -> bool:
    return len(prefix) <= len(full) and full[: len(prefix)] == prefix


def routing_for_filter(filter_fields: set[str], shard_key: list[tuple[str, int]]) -> str:
    """No MongoDB (ranged sharding), uma consulta é targeted se incluir pelo menos o 1.º campo
    (prefixo) da shard key por igualdade/intervalo; caso contrário faz scatter-gather."""
    sk_names = [k for k, _ in shard_key]
    if all(k in filter_fields for k in sk_names):
        return "targeted (shard key completa -> 1 shard)"
    if sk_names[0] in filter_fields:
        matched = []
        for k in sk_names:
            if k in filter_fields:
                matched.append(k)
            else:
                break
        return f"targeted (prefixo {'+'.join(matched)} -> subconjunto de shards)"
    return "scatter-gather (todos os shards em paralelo)"


def main() -> int:
    ap = argparse.ArgumentParser(description="Audita relação entre índices e shard key (F3, #71).")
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
    out(f"=== F3 (#71) — Auditoria formal: Índices vs. Shard Key ({args.db}) ===")
    out(f"Servidor MongoDB: {ver} | Modo: só leitura (0 alterações)")
    out(f"Shard key proposta (D15) em trade_flows:  {dict(SHARD_KEY_TF)} (ranged)")
    out(f"Shard key proposta (D15) em mirror_flows: {dict(SHARD_KEY_MF)} (ranged, Fase 2)")
    out()

    # 1. Inventário real de índices e regras do MongoDB 8.0
    out("1. INVENTÁRIO DOS ÍNDICES REAIS DE trade_flows E REGRAS MONGODB 8.0")
    out("-" * 78)
    stats = db.command("collStats", "trade_flows")
    idx_sizes = stats.get("indexSizes", {})
    indexes = list(tf.list_indexes())

    suporta_sk = []
    unique_conflict = []
    for idx in indexes:
        name = idx["name"]
        key_list = [(k, v) for k, v in idx["key"].items()]
        is_unique = bool(idx.get("unique", False))
        is_sparse = bool(idx.get("sparse", False))
        is_partial = "partialFilterExpression" in idx
        has_hashed = any(v == "hashed" for _, v in key_list)
        pref_ok = is_prefix(SHARD_KEY_TF, key_list)
        size_mib = idx_sizes.get(name, 0) / (1024 * 1024)

        if pref_ok and not is_sparse and not is_partial and not has_hashed:
            suporta_sk.append(name)
        if is_unique and name != "_id_" and not pref_ok:
            unique_conflict.append(name)

        rel = (
            "SUPORTA SHARD KEY (prefixo exato) + unicidade global"
            if pref_ok
            else ("unicidade apenas LOCAL por shard (_id)" if name == "_id_" else "NÃO contém prefixo -> scatter-gather + IXSCAN local")
        )
        out(f"  {name:<16} | {size_mib:>6.1f} MiB | unique={str(is_unique):<5} sparse={str(is_sparse):<5} hashed={str(has_hashed):<5}")
        out(f"                   | campos: {dict(key_list)}")
        out(f"                   | relação: {rel}")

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

    # 3. Encaminhamento no mongos para consultas (C1–C9 e R1–R4)
    out("3. ENCAMINHAMENTO NO mongos E ÍNDICE LOCAL POR CONSULTA (trade_flows)")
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
        out(f"  {'':<30} | plano local em cada shard: {idx_local}")
    out()

    # 4. Auditoria estática das operações de escrita no código real
    out("4. AUDITORIA DAS OPERAÇÕES DE ESCRITA PARA COMPATIBILIDADE COM SHARDING")
    out("-" * 78)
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
    # Apanhar também os update_one por _id da Parte A (base temporária de teste) por rigor
    part_a_id_updates = len(re.findall(r'tt\.update_one\(\{"_id":', crud_py))

    if not (has_campos_chave and has_op_f1_chave and has_marcar_many and has_crud_k):
        falhas += 1

    out(f"  b2_operacoes.op_f1 (UpdateOne + upsert por chave completa):     {'OK (targeted 1 shard)' if has_op_f1_chave else 'FALHA'}")
    out(f"  b2_operacoes.marcar_removidos (update_many — soft delete):      {'OK (broadcast controlado)' if has_marcar_many else 'FALHA'}")
    out(f"  27_crud.py Parte B (delete_one/update_one por chave k):         {'OK (targeted 1 shard)' if has_crud_k else 'FALHA'}")
    out(f"  27_crud.py Parte A (testes unitários em base temporária):       {part_a_id_updates} chamadas update_one por _id (fora de produção; registado por rigor)")
    out()

    # 5. Especificação de índices ↔ shard key da coleção derivada mirror_flows (Fase 2, #22)
    out("5. RELAÇÃO ÍNDICES <-> SHARD KEY NA COLEÇÃO DERIVADA mirror_flows (FASE 2, #22)")
    out("-" * 78)
    mf_prefix_ok = is_prefix(SHARD_KEY_MF, UNIQUE_IDX_MF)
    if not mf_prefix_ok:
        falhas += 1
    out(f"  Shard key proposta (D15):          {dict(SHARD_KEY_MF)} (card. 34.495; máx. 15.490 docs = 0,08%)")
    out(f"  Índice único proposto (D19):       chave_unica_mirror = {dict(UNIQUE_IDX_MF)} (unique=True)")
    out(f"  Shard key é prefixo do único?:     {'OK (unicidade global + 0 índice extra)' if mf_prefix_ok else 'FALHA'}")
    out("  Comando sh.shardCollection (Fase 2, SEM unique: true):")
    out("    sh.shardCollection('faostat_trade.mirror_flows', {exporter_code: 1, importer_code: 1})")
    out(f"  Rota P3 (Rússia exportador, exporter_code=185): {routing_for_filter({'exporter_code'}, SHARD_KEY_MF)}")
    out(f"  Rota escrita $merge / Change Streams (por chave completa): {routing_for_filter({'exporter_code', 'importer_code', 'item_code', 'year'}, SHARD_KEY_MF)}")
    out("  Índices secundários opcionais (ex.: {year: 1, item_code: 1}): só criar na Fase 2 após medir seletividade.")
    out()
    out(f"Resumo final da auditoria F3: falhas = {falhas}")

    texto = "\n".join(linhas) + "\n"
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(texto, encoding="utf-8")
    print(f"Gravado: {out_path} ({len(texto.encode('utf-8'))} bytes) | falhas={falhas}")
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main())
