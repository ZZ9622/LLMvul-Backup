#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import json
import csv
from datetime import datetime
import math
import torch
from transformers import AutoTokenizer
from circuit_tracer.replacement_model import ReplacementModel
from circuit_tracer.attribution import attribute

# ========= 配置区域（按需修改） =========
MODEL_PATH = "/home/chun7871/gemma"
PROMPT = "France's capital city is called"
DEVICE = "cpu"                 # "cpu" / "cuda"
TRANSCODER_SET = "gemma"       # 你的 transcoder 名称
TOP_K_LOGITS = 8               # 输出前 k 的预测 token
MAX_FEATURE_NODES = 2000       # attribution 图中保留的最大 feature 节点数
BATCH_SIZE = 256               # attribution 计算时的 batch size
TOP_EDGES_TO_SAVE = 200_000    # CSV 中最多保存的边数（按权重降序）
TOP_EDGES_FOR_LOG = 50         # 文本日志中打印的边条数
TOP_UPSTREAM_FOR_TOP1 = 30     # 面向 top-1 预测，回溯的最强上游节点数量
TOP_DOWNSTREAM_PER_INPUT = 10  # 每个输入 token 记录最强的下游贡献数量
LOG_DIR = "/home/chun7871/lu2025-17-14/chun7871/log"
# ====================================

def ensure_log_paths():
    os.makedirs(LOG_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_txt = os.path.join(LOG_DIR, f"trace_log_{ts}.txt")
    graph_json = os.path.join(LOG_DIR, f"trace_graph_{ts}.json")
    edges_csv = os.path.join(LOG_DIR, f"trace_edges_{ts}.csv")
    meta_json = os.path.join(LOG_DIR, f"trace_meta_{ts}.json")
    return log_txt, graph_json, edges_csv, meta_json

def log_write(fp, text="", mode="a"):
    with open(fp, mode, encoding="utf-8") as f:
        f.write(text + ("\n" if text and not text.endswith("\n") else ""))

def safe_get(obj, name, default=None):
    return getattr(obj, name, default)

def get_model_summary(model):
    """尽可能抽取模型结构信息（层数、头数、宽度等），兼容不同实现"""
    info = {}
    try:
        cfg = None
        # 常见位置：.model.config, .config
        if hasattr(model, "model") and hasattr(model.model, "config"):
            cfg = model.model.config
        elif hasattr(model, "config"):
            cfg = model.config

        if cfg is not None:
            for key in [
                "num_hidden_layers", "n_layer", "num_layers", "n_layers",
                "num_attention_heads", "n_heads",
                "hidden_size", "n_embd", "d_model", "intermediate_size",
                "rope_theta", "rope_scaling",
                "vocab_size", "max_position_embeddings"
            ]:
                val = getattr(cfg, key, None)
                if val is not None:
                    info[key] = val

        # 一些实现把层与模块暴露在 .model.layers 或 .transformer.h
        for path in [
            ("model", "layers"),
            ("transformer", "h"),
            ("model", "decoder", "layers"),
        ]:
            mod = model
            ok = True
            for p in path:
                if hasattr(mod, p):
                    mod = getattr(mod, p)
                else:
                    ok = False
                    break
            if ok and hasattr(mod, "__len__"):
                info["num_layers_in_module"] = len(mod)
                break
    except Exception as e:
        info["summary_error"] = f"{type(e).__name__}: {e}"
    return info

def dump_meta_json(meta_path, tokenizer, replacement_model, graph):
    """保存元信息（对象 introspection + 关键字段存在性）"""
    meta = {}
    try:
        meta["tokenizer"] = {
            "name_or_path": safe_get(tokenizer, "name_or_path", None),
            "pad_token_id": getattr(tokenizer, "pad_token_id", None),
            "eos_token_id": getattr(tokenizer, "eos_token_id", None),
        }
        meta["replacement_model"] = {
            "class": type(replacement_model).__name__,
            "device": str(safe_get(replacement_model, "device", "unknown")),
            "model_summary": get_model_summary(replacement_model),
        }
        # graph 的可能字段检查
        keys = [
            "input_string", "input_tokens", "logit_tokens", "logit_probabilities",
            "adjacency_matrix", "active_features", "node_metadata", "feature_metadata",
            "feature_layers", "node_layers", "edge_metadata", "token_positions",
            "token_nodes", "logit_nodes"
        ]
        meta["graph_fields_available"] = {
            k: hasattr(graph, k) for k in keys
        }
        # 记录对象 dir，便于你后续对照版本
        meta["graph_dir_subset"] = sorted([x for x in dir(graph) if not x.startswith("_")])[:500]
    except Exception as e:
        meta["error"] = f"{type(e).__name__}: {e}"

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

def to_sparse_edges(adj):
    """把稀疏张量拉成 (i, j, w) 列表"""
    nz = torch.nonzero(adj, as_tuple=True)
    src = nz[0].tolist()
    dst = nz[1].tolist()
    weights = adj[nz].tolist()
    return [(int(i), int(j), float(w)) for i, j, w in zip(src, dst, weights)]

def try_get_layer_of_feature(graph, node_or_feature_id):
    """
    尝试推断一个节点/特征所属的 layer。
    兼容多个可能字段：feature_layers / node_layers / feature_metadata / node_metadata。
    若失败则返回 None。
    """
    # 1) 明确提供的映射
    for attr in ["feature_layers", "node_layers"]:
        arr = safe_get(graph, attr, None)
        if isinstance(arr, (list, tuple)) and node_or_feature_id < len(arr):
            return arr[node_or_feature_id]
        if torch.is_tensor(arr):
            try:
                return int(arr[node_or_feature_id].item())
            except Exception:
                pass

    # 2) metadata 字典
    for md_attr in ["feature_metadata", "node_metadata"]:
        md = safe_get(graph, md_attr, None)
        if isinstance(md, dict):
            item = md.get(int(node_or_feature_id))
            if isinstance(item, dict):
                # 常见键名尝试
                for k in ["layer", "l", "block", "transformer_layer", "layer_id"]:
                    if k in item:
                        return item[k]

    return None

def summarize_per_layer(graph, edges_sorted_desc):
    """
    输出每层的总入/出贡献（若能拿到层信息）。否则返回空字典。
    """
    per_layer = {"in": {}, "out": {}}
    any_layer_info = False

    for src, dst, w in edges_sorted_desc:
        src_layer = try_get_layer_of_feature(graph, src)
        dst_layer = try_get_layer_of_feature(graph, dst)
        if src_layer is not None:
            any_layer_info = True
            per_layer["out"][src_layer] = per_layer["out"].get(src_layer, 0.0) + float(abs(w))
        if dst_layer is not None:
            any_layer_info = True
            per_layer["in"][dst_layer] = per_layer["in"].get(dst_layer, 0.0) + float(abs(w))

    if not any_layer_info:
        return {}
    # 归一成排序列表
    out_sorted = sorted(per_layer["out"].items(), key=lambda x: x[1], reverse=True)
    in_sorted = sorted(per_layer["in"].items(), key=lambda x: x[1], reverse=True)
    return {"out": out_sorted, "in": in_sorted}

def format_pct(x):
    try:
        return f"{100.0 * float(x):.2f}%"
    except Exception:
        return str(x)

def analyze_and_save(
    tokenizer,
    replacement_model,
    log_txt_path,
    graph_json_path,
    edges_csv_path,
    graph
):
    # 日志：基本信息
    log_write(log_txt_path, f"=== CIRCUIT-TRACER RUN ({datetime.now()}) ===", "w")
    log_write(log_txt_path, f"Model path: {MODEL_PATH}")
    log_write(log_txt_path, f"Device: {DEVICE}")
    log_write(log_txt_path, f"Prompt: {getattr(graph, 'input_string', PROMPT)}")

    # Token 基本信息
    input_tokens = safe_get(graph, "input_tokens", [])
    log_write(log_txt_path, f"\n-- INPUT TOKENS ({len(input_tokens)}) --")
    for i, tok in enumerate(input_tokens):
        log_write(log_txt_path, f"  {i:>3}: {repr(tok)}")

    # Logits
    logit_tokens = safe_get(graph, "logit_tokens", [])
    logit_probs = safe_get(graph, "logit_probabilities", [])
    log_write(log_txt_path, f"\n-- TOP-{min(TOP_K_LOGITS, len(logit_tokens))} PREDICTIONS --")
    for i, (tid, prob) in enumerate(zip(logit_tokens[:TOP_K_LOGITS], logit_probs[:TOP_K_LOGITS]), start=1):
        try:
            token_str = tokenizer.decode([int(tid)])
        except Exception:
            token_str = f"<decode_error:{tid}>"
        log_write(log_txt_path, f"  {i:>2}. {repr(token_str)} (id={int(tid)}, P={float(prob):.6f})")

    # 图结构基本信息
    adj = safe_get(graph, "adjacency_matrix", None)
    if adj is None:
        log_write(log_txt_path, "\n[WARN] graph.adjacency_matrix 不存在，后续边分析不可用。")
        edges = []
    else:
        # 稀疏边
        edges = to_sparse_edges(adj)
        n_nodes = adj.shape[0]
        n_edges = len(edges)
        density = n_edges / max(1, (n_nodes * n_nodes))
        log_write(log_txt_path, f"\n-- GRAPH --")
        log_write(log_txt_path, f"  Nodes: {n_nodes}, Edges (nonzero): {n_edges}, Density: {density:.6e}")
        # 最大/最小/均值
        try:
            log_write(log_txt_path, f"  Max weight: {float(torch.max(adj)):.6f}")
            log_write(log_txt_path, f"  Min weight: {float(torch.min(adj)):.6f}")
            log_write(log_txt_path, f"  Mean |w|  : {float(torch.mean(torch.abs(adj))):.6f}")
        except Exception:
            pass

    # 活跃特征
    active_features = list(map(int, safe_get(graph, "active_features", []))) if hasattr(graph, "active_features") else []
    log_write(log_txt_path, f"\nActive features: {len(active_features)}")

    # 边按 |w| 排序
    edges_sorted_desc = sorted(edges, key=lambda x: abs(x[2]), reverse=True)

    # 打印最强 TOP_EDGES_FOR_LOG 条
    if edges_sorted_desc:
        log_write(log_txt_path, f"\n-- TOP {min(TOP_EDGES_FOR_LOG, len(edges_sorted_desc))} EDGES BY |WEIGHT| --")
        for i, (s, d, w) in enumerate(edges_sorted_desc[:TOP_EDGES_FOR_LOG], start=1):
            s_layer = try_get_layer_of_feature(graph, s)
            d_layer = try_get_layer_of_feature(graph, d)
            log_write(log_txt_path, f"{i:>3}. ({s} -> {d}) w={w:.6f}  src_layer={s_layer}  dst_layer={d_layer}")

    # 为每个输入 token，找最强的下游贡献
    token_nodes = safe_get(graph, "token_nodes", None)  # 若 graph 提供 token 对应的节点索引
    if token_nodes is not None and edges_sorted_desc:
        log_write(log_txt_path, f"\n-- STRONGEST DOWNSTREAM PER INPUT TOKEN (top {TOP_DOWNSTREAM_PER_INPUT}) --")
        # 建邻接表
        from collections import defaultdict
        out_map = defaultdict(list)
        for s, d, w in edges_sorted_desc:
            out_map[s].append((d, w))
        for idx, tok in enumerate(input_tokens):
            node_id = token_nodes[idx] if idx < len(token_nodes) else None
            if node_id is None:
                continue
            top_down = sorted(out_map.get(node_id, []), key=lambda x: abs(x[1]), reverse=True)[:TOP_DOWNSTREAM_PER_INPUT]
            log_write(log_txt_path, f"  Token[{idx}] {repr(tok)} ->")
            if not top_down:
                log_write(log_txt_path, "    (no strong downstream)")
            else:
                for d, w in top_down:
                    d_layer = try_get_layer_of_feature(graph, d)
                    log_write(log_txt_path, f"    -> node {d}  w={w:.6f}  dst_layer={d_layer}")

    # 面向 top-1 预测 token，回溯最强上游
    if logit_tokens and edges_sorted_desc:
        log_write(log_txt_path, f"\n-- TOP-1 PREDICTION UPSTREAM CONTRIBUTORS (top {TOP_UPSTREAM_FOR_TOP1}) --")
        # 如果 graph 暴露 logit_nodes（每个候选 logit 的节点索引）
        logit_nodes = safe_get(graph, "logit_nodes", None)
        top1_node = None
        if logit_nodes is not None and len(logit_nodes) > 0:
            top1_node = logit_nodes[0]
        # 如果没有 logit_nodes，就简单从 edges 的目标中抽样（启发式）
        if top1_node is None and edges_sorted_desc:
            # 取权重最大的目标节点，作为“输出层代表”
            top1_node = edges_sorted_desc[0][1]

        # 统计入边强度（谁指向 top1_node）
        if top1_node is not None:
            in_edges = [(s, d, w) for (s, d, w) in edges_sorted_desc if d == top1_node]
            in_edges = sorted(in_edges, key=lambda x: abs(x[2]), reverse=True)[:TOP_UPSTREAM_FOR_TOP1]
            log_write(log_txt_path, f"  Target node: {top1_node}")
            if not in_edges:
                log_write(log_txt_path, "  (no strong upstream)")
            else:
                for s, d, w in in_edges:
                    s_layer = try_get_layer_of_feature(graph, s)
                    log_write(log_txt_path, f"    {s} -> {d}  w={w:.6f}  src_layer={s_layer}")

    # 按层聚合（若能推断 layer）
    if edges_sorted_desc:
        per_layer = summarize_per_layer(graph, edges_sorted_desc)
        if per_layer:
            log_write(log_txt_path, f"\n-- LAYER-LEVEL CONTRIBUTIONS (abs weight aggregated) --")
            log_write(log_txt_path, "  Top OUT layers (emit influence):")
            for layer, total in per_layer["out"][:20]:
                log_write(log_txt_path, f"    layer {layer}: {total:.6f}")
            log_write(log_txt_path, "  Top IN layers (receive influence):")
            for layer, total in per_layer["in"][:20]:
                log_write(log_txt_path, f"    layer {layer}: {total:.6f}")
        else:
            log_write(log_txt_path, "\n[INFO] 无法推断层级映射（feature->layer），跳过分层汇总。")

    # 保存 JSON（图与关键字段）
    data = {
        "input_string": safe_get(graph, "input_string", PROMPT),
        "input_tokens": input_tokens,
        "logits": [
            {
                "token_id": int(tid),
                "token_str": tokenizer.decode([int(tid)]) if isinstance(tid, (int, torch.Tensor)) else str(tid),
                "probability": float(prob)
            }
            for tid, prob in zip(logit_tokens, logit_probs)
        ],
        "active_features": active_features,
        "adjacency": {
            "shape": list(adj.shape) if adj is not None else None,
            "nonzero": len(edges),
            "edges": edges_sorted_desc[:TOP_EDGES_TO_SAVE],  # 大文件控制
        },
    }
    with open(graph_json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    # 保存 CSV（边，便于快速载入）
    if edges_sorted_desc:
        with open(edges_csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["src", "dst", "weight", "src_layer", "dst_layer"])
            for (s, d, wt) in edges_sorted_desc[:TOP_EDGES_TO_SAVE]:
                w.writerow([s, d, f"{wt:.9f}", try_get_layer_of_feature(graph, s), try_get_layer_of_feature(graph, d)])
        log_write(log_txt_path, f"\n[Saved edges CSV: {edges_csv_path}]")

    log_write(log_txt_path, f"[Saved graph JSON: {graph_json_path}]")

def main():
    # 环境设置
    os.environ['TOKENIZERS_PARALLELISM'] = 'false'

    # 日志路径
    log_txt, graph_json, edges_csv, meta_json = ensure_log_paths()

    # Tokenizer
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    # 保持你的原导入流程：ReplacementModel → attribute
    print("Creating ReplacementModel ...")
    rm = ReplacementModel.from_pretrained(
        MODEL_PATH,
        transcoder_set=TRANSCODER_SET,
        device=DEVICE
    )
    print("ReplacementModel ready.")

    print(f"Running attribution on prompt: {PROMPT!r}")
    graph = attribute(
        prompt=PROMPT,
        model=rm,
        max_n_logits=TOP_K_LOGITS,
        batch_size=BATCH_SIZE,
        max_feature_nodes=MAX_FEATURE_NODES,
        verbose=True
    )
    print("Attribution done. Saving outputs ...")

    # 元信息
    dump_meta_json(meta_json, tokenizer, rm, graph)

    # 主分析 + 保存
    analyze_and_save(
        tokenizer=tokenizer,
        replacement_model=rm,
        log_txt_path=log_txt,
        graph_json_path=graph_json,
        edges_csv_path=edges_csv,
        graph=graph
    )

    print("\n======================")
    print(f"Text log     : {log_txt}")
    print(f"Graph JSON   : {graph_json}")
    print(f"Edges CSV    : {edges_csv}")
    print(f"Meta JSON    : {meta_json}")
    print("======================\n")
    return graph, (log_txt, graph_json, edges_csv, meta_json)

if __name__ == "__main__":
    main()