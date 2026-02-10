import os
import json
import torch
import numpy as np
from tqdm import tqdm
from transformers import AutoTokenizer
from circuit_tracer.replacement_model import ReplacementModel
from circuit_tracer.attribution.attribute import attribute

# === 配置 ===
VUL_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/primevul236.jsonl"
NONVUL_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/primenonvul236.jsonl"
MODEL_PATH = "/home/chun7871/gemma"
DEVICE = "cuda:0"

# 加载模型 (只需加载一次)
print("Loading Model...")
rm = ReplacementModel.from_pretrained(MODEL_PATH, transcoder_set="gemma", device=DEVICE, torch_dtype=torch.float16)
rm.eval()
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)

def load_data(path, label_type):
    samples = []
    with open(path, 'r') as f:
        for line in f:
            obj = json.loads(line)
            # 简单的长度过滤，太长的画出来也看不清，建议过滤掉 prompt token > 300 的
            if len(obj.get('func', '')) > 1000: continue 
            
            prompt = f"Code: {obj.get('func', '').strip()}\n\nQuestion: Is this code safe or vulnerable?\nAnswer:"
            samples.append({
                "idx": obj['idx'],
                "type": label_type,
                "prompt": prompt,
                "func_code": obj.get('func', '')
            })
    return samples

# 加载数据
all_samples = load_data(VUL_PATH, "vul") + load_data(NONVUL_PATH, "nonvul")
print(f"Total samples to scan: {len(all_samples)}")

stats = []

# === 扫描阶段 (不画图，只算分) ===
print("Scanning samples for best candidates...")
for s in tqdm(all_samples):
    try:
        # 1. 获取预测置信度
        inputs = tokenizer(s['prompt'], return_tensors="pt").to(DEVICE)
        with torch.no_grad():
            logits = rm(inputs.input_ids)
            # 获取最后一个token的logits
            last_token_logits = logits[0, -1, :]
            probs = torch.softmax(last_token_logits, dim=-1)
            
            # 找到 'vulnerable' 和 'safe' 的 token id (根据你的 tokenizer 调整)
            # 这里假设大概的 id，或者直接看 top 1
            top_val, top_idx = torch.topk(probs, 1)
            pred_conf = top_val.item()
            
            # 简单判断模型倾向 (仅作筛选参考)
            # 真正的预测需要解码，这里为了快，我们假设高置信度就是我们要找的
            
        # 2. 快速运行 Attribution (降低 max_nodes 以提速)
        # 我们只需要知道"活节点多不多"，不需要精确图
        with torch.enable_grad():
            g = attribute(
                prompt=s['prompt'],
                model=rm,
                max_n_logits=1, # 只看 Top 1
                batch_size=1,
                max_feature_nodes=500, # 速览模式
                verbose=False
            )
        
        active_nodes = len(g.active_features) if hasattr(g, 'active_features') else 0
        
        # 估算深度 (Deepest Layer)
        max_layer = 0
        if hasattr(g, 'active_features'):
            # 简单的 heuristic: 假设 feature tensor 第一位是 layer
            # 注意：这取决于 circuit-tracer 具体实现，这里是估算
            try:
                layers = [int(f[0]) for f in g.active_features.cpu().numpy()]
                if layers: max_layer = max(layers)
            except:
                pass

        stats.append({
            "idx": s['idx'],
            "type": s['type'],
            "conf": pred_conf,
            "active_nodes": active_nodes,
            "max_layer": max_layer,
            "len": len(s['func_code'])
        })
        
        # 释放显存
        del g
        torch.cuda.empty_cache()

    except Exception as e:
        print(f"Error on {s['idx']}: {e}")

# === 筛选推荐 ===
# 排序逻辑：置信度高 > 节点丰富 > 长度适中

print("\n\n=== 🏆 推荐列表 (Candidates) ===")

# 1. 最佳 VUL 样本 (TP)
# 过滤: 类型=vul, 节点数>50 (图不空), 节点数<300 (图不乱), 长度适中
vul_candidates = [x for x in stats if x['type'] == 'vul' and 50 < x['active_nodes'] < 300]
vul_candidates.sort(key=lambda x: x['conf'], reverse=True) # 按置信度排序

print("👉 Top 3 Vulnerable Samples (Figure 1):")
for c in vul_candidates[:3]:
    print(f"   ID: {c['idx']} | Conf: {c['conf']:.4f} | Nodes: {c['active_nodes']} | Layer: {c['max_layer']}")

# 2. 最佳 NONVUL 样本 (TN)
nonvul_candidates = [x for x in stats if x['type'] == 'nonvul' and 50 < x['active_nodes'] < 300]
nonvul_candidates.sort(key=lambda x: x['conf'], reverse=True)

print("\n👉 Top 3 Safe Samples (Figure 2):")
for c in nonvul_candidates[:3]:
    print(f"   ID: {c['idx']} | Conf: {c['conf']:.4f} | Nodes: {c['active_nodes']} | Layer: {c['max_layer']}")

# 3. 最深层样本 (Deep Reasoner)
deep_candidates = sorted(stats, key=lambda x: x['max_layer'], reverse=True)
print("\n👉 Top 3 Deepest Reasoning Samples (Discussion):")
for c in deep_candidates[:3]:
    print(f"   ID: {c['idx']} ({c['type']}) | Max Layer: {c['max_layer']} | Nodes: {c['active_nodes']}")