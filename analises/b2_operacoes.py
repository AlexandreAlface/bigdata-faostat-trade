"""Operações na coleção B2 (`trade_flows`) partilhadas pelo carregador (`23_carregar.py`), pelo CRUD (`27_crud.py`)
e pelas consultas (`28_consultas.py`, só `EM_VIGOR`).

Não é um passo da ordem de execução (não produz resultados): é código que esses scripts importam, para que a
demonstração do CRUD (T3.12) corra exatamente o que a carga corre. T3.12, ★1 = A (AlexandreAlface, 2026-12-07).

- `documento`   linha do intermédio do script 22 -> documento B2 (sem nulos, `load_id` em cada ano) — D12, ponto 3; T3.8-R7.
- `op_f1`       a F1: substitui os anos que chegam se existirem, acrescenta-os se não, com upsert sobre a chave
                única (D12, ponto 7; script 20, C2). Serve o Create (fluxo novo) e o Update (ano novo).
- `marcar_removidos`  o soft delete (D2; D12, ponto 8): só um release `full`, só nos anos que a carga traz, só nas
                entradas que ela não escreveu, no subconjunto da carga. Marca com `removed_in_load_id` (D11).
- `EM_VIGOR`    condição de uma entrada em vigor, para usar DENTRO de `$elemMatch` ou depois de `$unwind`
                (nunca como filtro do documento: perde o documento inteiro — script 27, A5).
"""
from pymongo import UpdateOne

CAMPOS_CHAVE = ("reporter_code", "partner_code", "item_code", "flow")
EM_VIGOR = {"removed_in_load_id": {"$exists": False}}


def limpar(x):
    """Tira as chaves com None (recursivo nos dicionários): o validador recusa null (T3.8-R7)."""
    return {k: limpar(v) if isinstance(v, dict) else v for k, v in x.items() if v is not None}


def documento(d, load_id):
    """Linha do `trade_flows.parquet` do script 22 -> documento B2 com `load_id` em cada ano."""
    doc = {k: d[k] for k in CAMPOS_CHAVE}
    doc["years"] = [dict(limpar(a), quantity=limpar(a["quantity"]), load_id=load_id) for a in d["years"]]
    return doc


def chave(doc):
    return {k: doc[k] for k in CAMPOS_CHAVE}


def op_f1(doc):
    """F1: `years` = (anos que já lá estavam menos os que chegam) + (os que chegam); upsert pela chave única."""
    novos = [a["year"] for a in doc["years"]]
    return UpdateOne(chave(doc), [{"$set": {"years": {"$concatArrays": [
        {"$filter": {"input": {"$ifNull": ["$years", []]}, "as": "a",
                     "cond": {"$not": [{"$in": ["$$a.year", novos]}]}}},
        {"$literal": doc["years"]}]}}}], upsert=True)


def filtro_soft_delete(load):
    """(filtro do documento, condição da entrada) das entradas que a carga `load` (documento da `loads`) marca."""
    cond = {"year": {"$in": load["years_loaded"]}, "load_id": {"$ne": load["_id"]}, **EM_VIGOR}
    f = {"years": {"$elemMatch": cond}}
    if load.get("reporter_code") is not None:
        f = {"reporter_code": load["reporter_code"], **f}
    return f, cond


def contar_marcadas(tf, load_id):
    """Entradas marcadas pela carga `load_id` (contadas na base, como os outros contadores — D12, revisão T3.8)."""
    r = next(tf.aggregate([{"$match": {"years.removed_in_load_id": load_id}}, {"$unwind": "$years"},
                           {"$match": {"years.removed_in_load_id": load_id}}, {"$count": "n"}]), None)
    return r["n"] if r else 0


def marcar_removidos(tf, load):
    """Soft delete de uma carga terminada de escrever. Devolve as entradas marcadas por ela (None se não é `full`).
    Idempotente: as entradas já marcadas ficam de fora. Correr DEPOIS de todos os blocos escritos (senão marcaria
    entradas que a carga ainda ia reescrever) e ANTES das verificações e do `finished_at`."""
    if load["release_type"] != "full":
        return None
    f, cond = filtro_soft_delete(load)
    tf.update_many(f, {"$set": {"years.$[e].removed_in_load_id": load["_id"]}},
                   array_filters=[{f"e.{k}": v for k, v in cond.items()}])
    return contar_marcadas(tf, load["_id"])
