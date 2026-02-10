#!/usr/bin/env python3
"""
漏斗筛选脚本：快速扫描472个样本，找出最有代表性的样本
目标：选出"三大金刚"
1. 教科书级的漏洞（TP，高置信度，典型代码）
2. 完美的防御（TN，有负权重，安全检查）
3. 深层推理者（涉及深层，复杂推理）
"""

import os
import sys
import json
import torch
from datetime import datetime
from transformers import AutoTokenizer, AutoConfig

# Add circuit_tracer path
sys.path.insert(0, "/home/chun7871/lu2025-17-14/chun7871/circuit-tracer/circuit-tracer")

from circuit_tracer.replacement_model import ReplacementModel
from circuit_tracer.attribution.attribute import attribute

# Paths
VUL_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/primevul236.jsonl"
NONVUL_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/primenonvul236.jsonl"
MODEL_PATH = "/home/chun7871/gemma"
DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

# 快速扫描参数（降低计算量）
MAX_FEATURE_NODES = 2000  # 从5000降到2000，加快速度
MAX_NEW_TOKENS = 100      # 从200降到100

# Output
OUTPUT_FILE = "sample_selection_results.json"

print("="*80)
print("样本筛选脚本 - 寻找最有代表性的样本")
print("="*80)

# Patch model loading
def patch_model_loading():
    import transformer_lens.loading_from_pretrained as loading
    original = loading.get_official_model_name
    loading.get_official_model_name = (
        lambda model_name: "google/gemma-2-2b"
        if model_name == MODEL_PATH
        else original(model_name)
    )

def patch_model_config_loading():
    import transformer_lens.loading_from_pretrained as loading
    original = loading.get_pretrained_model_config
    def patched(model_name, **kwargs):
        if model_name == MODEL_PATH:
            from transformers import AutoConfig
            return AutoConfig.from_pretrained(model_name, local_files_only=True)
        return original(model_name, **kwargs)
    loading.get_pretrained_model_config = patched

patch_model_loading()
patch_model_config_loading()

# Load tokenizer and model
print("[INFO] Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

print("[INFO] Loading ReplacementModel...")
rm = ReplacementModel.from_pretrained(
    MODEL_PATH,
    transcoder_set="gemma",
    device=DEVICE,
    torch_dtype=torch.float16 if DEVICE.startswith("cuda") else torch.float32
)
rm.eval()
print("[INFO] Model loaded.")

def extract_label(text):
    """简化的标签提取"""
    if not text: return "unknown"
    t = text.lower().strip()
    if 'vulnerable' in t and 'not vulnerable' not in t: return "vul"
    if 'safe' in t or 'no vulnerabilities' in t: return "nonvul"
    return "unknown"

def load_prompts(jsonl_path, tag):
    """加载样本"""
    samples = []
    with open(jsonl_path, "r") as f:
        for line in f:
            try:
            obj = json.loads(line)
                code = obj.get("func", "").strip()
                target = obj.get("target", -1)
                if target not in [0, 1] or not code: continue
            
                prompt = f"""Code: {code}\n\nQuestion: Is this code safe or vulnerable?\nAnswer:"""
            samples.append({
                    "idx": obj.get("idx", -1),
                    "true_label": "vul" if target == 1 else "nonvul",
                "prompt": prompt,
                    "code": code,
                    "tag": tag
            })
            except: pass
    return samples

def analyze_sample(sample):
    """快速分析单个样本，收集关键统计"""
    prompt = sample["prompt"]
    idx = sample["idx"]
    
    try:
        # 1. 运行预测
        enc = tokenizer([prompt], return_tensors="pt", truncation=True, max_length=512, padding=True)
        input_ids = enc["input_ids"].to(DEVICE)
        
        with torch.inference_mode():
            output_ids = rm.generate(
                input_ids,
                max_new_tokens=MAX_NEW_TOKENS,
                do_sample=False,
                verbose=False
            )
        
        prompt_len = enc["attention_mask"].sum(dim=1).item()
        gen_text = tokenizer.decode(output_ids[0][prompt_len:], skip_special_tokens=True)
        pred_label = extract_label(gen_text)
        
        # 2. 运行 attribution（快速模式）
        with torch.enable_grad():
            g = attribute(
                prompt=prompt,
                model=rm,
                max_n_logits=3,
                batch_size=1,
                max_feature_nodes=MAX_FEATURE_NODES,
                verbose=False
            )
        
        # 3. 收集统计
        active_nodes = len(g.active_features) if hasattr(g, 'active_features') else 0
        
        # 计算最深层和层分布
        layer_counts = {}
        if hasattr(g, 'active_features'):
            for feat in g.active_features.cpu().numpy():
                layer = int(feat[0])
                layer_counts[layer] = layer_counts.get(layer, 0) + 1
        
        max_layer = max(layer_counts.keys()) if layer_counts else 0
        
        # 计算深层节点比例（Layer 20+）
        deep_layer_nodes = sum(count for layer, count in layer_counts.items() if layer >= 20)
        deep_layer_ratio = deep_layer_nodes / active_nodes if active_nodes > 0 else 0
        
        # 预测置信度（使用第一个logit的概率）
        confidence = 0.0
        if hasattr(g, 'logit_probabilities') and len(g.logit_probabilities) > 0:
            confidence = g.logit_probabilities[0].item()
        
        # 代码长度（token数）
        code_length = len(sample["code"].split())
        
        # 清理
        del g, enc, input_ids, output_ids
        torch.cuda.empty_cache()
        
        return {
            "idx": idx,
            "tag": sample["tag"],
            "true_label": sample["true_label"],
            "pred_label": pred_label,
            "correct": (sample["true_label"] == pred_label),
            "confidence": confidence,
            "active_nodes": active_nodes,
            "max_layer": max_layer,
            "deep_layer_ratio": deep_layer_ratio,
            "layer_counts": layer_counts,
            "code_length": code_length,
            "success": True
        }
    except Exception as e:
        print(f"[ERROR] Sample {idx} failed: {e}")
        return {
            "idx": idx,
            "tag": sample["tag"],
            "success": False,
            "error": str(e)
        }

# 加载所有样本
print("\n[INFO] 加载样本...")
vul_samples = load_prompts(VUL_PATH, "VUL")
nonvul_samples = load_prompts(NONVUL_PATH, "NONVUL")
all_samples = vul_samples + nonvul_samples

print(f"[INFO] 总共 {len(all_samples)} 个样本 ({len(vul_samples)} VUL + {len(nonvul_samples)} NONVUL)")

# 分析所有样本
print("\n[INFO] 开始快速扫描...")
results = []
for i, sample in enumerate(all_samples):
    if i % 20 == 0:
        print(f"  Progress: {i}/{len(all_samples)}")
    
    result = analyze_sample(sample)
    results.append(result)

# 保存原始结果
with open(OUTPUT_FILE, 'w') as f:
    json.dump(results, f, indent=2)
print(f"\n[INFO] 原始结果已保存到: {OUTPUT_FILE}")

# 筛选分析
successful = [r for r in results if r.get("success", False)]
print(f"\n[INFO] 成功分析: {len(successful)}/{len(results)} 个样本")

# 分类
tp = [r for r in successful if r["true_label"] == "vul" and r["correct"]]
tn = [r for r in successful if r["true_label"] == "nonvul" and r["correct"]]
fp = [r for r in successful if r["true_label"] == "nonvul" and not r["correct"]]
fn = [r for r in successful if r["true_label"] == "vul" and not r["correct"]]

print(f"\n样本分类:")
print(f"  - True Positives (TP): {len(tp)}")
print(f"  - True Negatives (TN): {len(tn)}")
print(f"  - False Positives (FP): {len(fp)}")
print(f"  - False Negatives (FN): {len(fn)}")

# === 筛选"三大金刚" ===
print("\n" + "="*80)
print("筛选最有代表性的样本（三大金刚）")
print("="*80)

recommendations = {
    "textbook_vulnerability": [],
    "perfect_defense": [],
    "deep_reasoner": []
}

# 1. 教科书级的漏洞
print("\n1. 教科书级的漏洞 (Textbook Vulnerability)")
print("   标准: TP + 高置信度 + 适中节点数 + 代码不太长")
if tp:
    # 综合评分
    for r in tp:
        # 置信度权重40%，节点数适中性30%，代码长度适中性30%
        conf_score = r["confidence"]
        # 节点数适中：500-2000最佳
        node_score = 1.0 if 500 <= r["active_nodes"] <= 2000 else 0.5
        # 代码长度适中：50-200单词最佳
        length_score = 1.0 if 50 <= r["code_length"] <= 200 else 0.5
        
        r["textbook_score"] = conf_score * 0.4 + node_score * 0.3 + length_score * 0.3
    
    top_textbook = sorted(tp, key=lambda x: x["textbook_score"], reverse=True)[:3]
    
    for i, r in enumerate(top_textbook, 1):
        print(f"   推荐 #{i}: idx={r['idx']}, conf={r['confidence']:.3f}, "
              f"nodes={r['active_nodes']}, code_len={r['code_length']}, "
              f"score={r['textbook_score']:.3f}")
        recommendations["textbook_vulnerability"].append(r["idx"])

# 2. 完美的防御
print("\n2. 完美的防御 (Perfect Defense)")
print("   标准: TN + 高置信度 + 有深层推理 + 代码不太长")
if tn:
    for r in tn:
        conf_score = r["confidence"]
        # 有深层节点（证明不是简单的关键词匹配）
        deep_score = r["deep_layer_ratio"]
        # 代码长度适中
        length_score = 1.0 if 50 <= r["code_length"] <= 200 else 0.5
        
        r["defense_score"] = conf_score * 0.4 + deep_score * 0.4 + length_score * 0.2
    
    top_defense = sorted(tn, key=lambda x: x["defense_score"], reverse=True)[:3]
    
    for i, r in enumerate(top_defense, 1):
        print(f"   推荐 #{i}: idx={r['idx']}, conf={r['confidence']:.3f}, "
              f"deep_ratio={r['deep_layer_ratio']:.2%}, code_len={r['code_length']}, "
              f"score={r['defense_score']:.3f}")
        recommendations["perfect_defense"].append(r["idx"])

# 3. 深层推理者
print("\n3. 深层推理者 (Deep Reasoner)")
print("   标准: 最深层 + 深层节点多 + 正确预测")
correct_samples = [r for r in successful if r["correct"]]
if correct_samples:
    # 按最深层和深层节点比例综合排序
    for r in correct_samples:
        r["deep_reasoning_score"] = r["max_layer"] * 0.5 + r["deep_layer_ratio"] * 50
    
    top_deep = sorted(correct_samples, key=lambda x: x["deep_reasoning_score"], reverse=True)[:3]
    
    for i, r in enumerate(top_deep, 1):
        print(f"   推荐 #{i}: idx={r['idx']}, max_layer={r['max_layer']}, "
              f"deep_ratio={r['deep_layer_ratio']:.2%}, "
              f"tag={r['tag']}, score={r['deep_reasoning_score']:.1f}")
        recommendations["deep_reasoner"].append(r["idx"])

# 保存推荐结果
rec_file = "recommended_samples.json"
with open(rec_file, 'w') as f:
    json.dump(recommendations, f, indent=2)

print("\n" + "="*80)
print("推荐完成！")
print("="*80)
print(f"\n推荐结果已保存到: {rec_file}")
print("\n下一步:")
print("1. 查看 recommended_samples.json")
print("2. 去原始 jsonl 文件查看这些 idx 的代码")
print("3. 选择2-3个最清晰的样本")
print("4. 在 prime2.py 中设置 TARGET_IDS = [你选的idx]")
print("5. 运行完整的可视化")

print("\n" + "="*80)
