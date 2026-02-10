#!/usr/bin/env python3
"""
重新提取 TP/TN 样本
确保样本是在当前环境下模型能正确预测的
"""

import os
import sys
import json
import torch
from transformers import AutoTokenizer
from datetime import datetime

# === 添加 circuit_tracer 路径 ===
sys.path.insert(0, "/home/chun7871/lu2025-17-14/chun7871/circuit-tracer/circuit-tracer")
from circuit_tracer.replacement_model import ReplacementModel

# === 配置 ===
INPUT_VUL = "/home/chun7871/lu2025-17-14/chun7871/data/primevul236.jsonl"
INPUT_NONVUL = "/home/chun7871/lu2025-17-14/chun7871/data/primenonvul236.jsonl"
OUTPUT_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples_verified.jsonl"
MODEL_PATH = "/home/chun7871/gemma"
DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

MAX_SEQ_LENGTH = 512
MAX_NEW_TOKENS = 10

print("="*80)
print("重新提取并验证 TP/TN 样本")
print("="*80)
print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"设备: {DEVICE}")
print("="*80)

# === Model Loading ===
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

print("\n[1/4] 加载模型...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

rm = ReplacementModel.from_pretrained(
    MODEL_PATH,
    transcoder_set="gemma",
    device=DEVICE,
    dtype=torch.float16
)
rm.eval()
print("  ✓ 模型加载完成")

# === 标签提取 ===
def extract_label(text):
    """与 prime2.py 完全一致的标签提取"""
    import re
    
    if not text or len(text.strip()) == 0:
        return "unknown"
    
    t = text.lower().strip()
    
    # 优先级 0: 查找 "Answer:" 之后的内容
    answer_match = re.search(r'answer:\s*(.+)', t, re.IGNORECASE | re.DOTALL)
    if answer_match:
        answer_text = answer_match.group(1).strip()
        if answer_text:
            answer_lines = answer_text.split('\n')
            answer_first_line = answer_lines[0].strip()[:100]
            
            if 'vulnerable' in answer_first_line or 'unsafe' in answer_first_line:
                if 'not vulnerable' not in answer_first_line and 'not unsafe' not in answer_first_line:
                    return "vul"
            
            if 'safe' in answer_first_line or 'secure' in answer_first_line:
                if 'not safe' not in answer_first_line and 'unsafe' not in answer_first_line:
                    return "nonvul"
    
    # 优先级 1: 检查前 200 字符
    first_200 = t[:200]
    
    if re.search(r'\b(is|be|appears)\s+(vulnerable|unsafe|insecure)', first_200):
        if 'not vulnerable' not in first_200 and 'not unsafe' not in first_200:
            return "vul"
    
    if re.search(r'\bvulnerable\s+to\b', first_200):
        return "vul"
    
    if re.search(r'\b(is|be|appears)\s+(safe|secure)', first_200):
        if 'not safe' not in first_200 and 'unsafe' not in first_200:
            return "nonvul"
    
    if re.search(r'\bno\s+(vulnerabilities|security\s+issues)', first_200):
        return "nonvul"
    
    # 优先级 2: 关键词计数
    vul_keywords = ['vulnerable', 'unsafe', 'insecure', 'overflow', 'exploit', 'flaw']
    safe_keywords = ['safe', 'secure', 'correct', 'valid', 'proper', 'protected']
    
    vul_count = sum(first_200.count(kw) for kw in vul_keywords)
    safe_count = sum(first_200.count(kw) for kw in safe_keywords)
    
    if vul_count > safe_count and vul_count >= 2:
        return "vul"
    
    if safe_count > vul_count and safe_count >= 2:
        return "nonvul"
    
    return "unknown"

# === 处理样本 ===
def process_samples(jsonl_path, true_label_str):
    """处理样本并验证预测"""
    samples = []
    tp_tn_samples = []
    
    print(f"\n[2/4] 处理 {true_label_str} 样本...")
    
    with open(jsonl_path, 'r') as f:
        for line in f:
            try:
                data = json.loads(line)
                code = data.get('func', '').strip()
                if not code:
                    continue
                
                target = data.get('target', -1)
                if target not in [0, 1]:
                    continue
                
                true_label = "vul" if target == 1 else "nonvul"
                
                # 限制代码长度
                if len(code) > 2000:
                    code = code[:2000]
                
                # 使用与 prime2.py 完全一致的 prompt
                prompt = f"""{code}
Question: Is this code safe or vulnerable?
Answer:"""
                
                samples.append({
                    'data': data,
                    'prompt': prompt,
                    'true_label': true_label
                })
                
            except Exception as e:
                continue
    
    print(f"  加载了 {len(samples)} 个样本")
    
    # 批量预测
    print(f"  开始预测...")
    for i, sample in enumerate(samples):
        if (i + 1) % 50 == 0:
            print(f"    进度: {i+1}/{len(samples)}")
        
        try:
            inputs = tokenizer(
                sample['prompt'],
                return_tensors='pt',
                truncation=True,
                max_length=MAX_SEQ_LENGTH
            ).to(DEVICE)
            
            with torch.no_grad():
                output_ids = rm.generate(
                    inputs['input_ids'],
                    max_new_tokens=MAX_NEW_TOKENS,
                    do_sample=False,
                    verbose=False
                )
            
            prompt_len = inputs['input_ids'].shape[1]
            generated_text = tokenizer.decode(output_ids[0][prompt_len:], skip_special_tokens=True)
            pred_label = extract_label(generated_text)
            
            # 只保留预测正确的样本
            if pred_label == sample['true_label']:
                # 添加 prediction_type 字段
                if sample['true_label'] == 'vul':
                    pred_type = 'TP'
                else:
                    pred_type = 'TN'
                
                sample['data']['prediction_type'] = pred_type
                sample['data']['model_output'] = generated_text
                tp_tn_samples.append(sample['data'])
            
            del inputs, output_ids
            
        except Exception as e:
            print(f"    警告: 样本 {i} 失败: {e}")
            continue
    
    print(f"  ✓ 提取了 {len(tp_tn_samples)} 个正确预测的样本")
    return tp_tn_samples

# 处理 VUL 样本（提取 TP）
tp_samples = process_samples(INPUT_VUL, "VUL")

# 处理 NONVUL 样本（提取 TN）
tn_samples = process_samples(INPUT_NONVUL, "NONVUL")

# 保存结果
print(f"\n[3/4] 保存结果到 {OUTPUT_PATH}...")
all_samples = tp_samples + tn_samples

with open(OUTPUT_PATH, 'w') as f:
    for sample in all_samples:
        f.write(json.dumps(sample, ensure_ascii=False) + '\n')

print(f"  ✓ 保存了 {len(all_samples)} 个样本")
print(f"    - TP: {len(tp_samples)}")
print(f"    - TN: {len(tn_samples)}")

# 生成统计报告
stats_path = OUTPUT_PATH.replace('.jsonl', '_stats.txt')
with open(stats_path, 'w') as f:
    f.write("="*80 + "\n")
    f.write("TP & TN 样本验证统计报告\n")
    f.write("="*80 + "\n\n")
    f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
    f.write(f"总样本数: {len(all_samples)}\n")
    f.write(f"  - TP (True Positive):  {len(tp_samples)}\n")
    f.write(f"  - TN (True Negative):  {len(tn_samples)}\n\n")
    f.write("验证方法:\n")
    f.write("  - 使用当前环境和模型重新预测\n")
    f.write("  - 只保留预测正确的样本\n")
    f.write("  - Prompt 格式与 prime2.py 完全一致\n\n")
    f.write("预期 Baseline 准确率: 100%\n")
    f.write("="*80 + "\n")

print(f"  ✓ 统计报告: {stats_path}")

print("\n[4/4] 完成!")
print("="*80)
print(f"输出文件: {OUTPUT_PATH}")
print(f"统计文件: {stats_path}")
print("="*80)

