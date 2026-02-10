#!/usr/bin/env python3
"""
从 all_predictions.txt 直接提取 TP/TN 样本
覆盖 tp_tn_samples.jsonl
"""

import json
import re
from datetime import datetime

# === 配置 ===
INPUT_FILE = "/home/chun7871/lu2025-17-14/chun7871/data/all_predictions.txt"
OUTPUT_FILE = "/home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples.jsonl"
STATS_FILE = "/home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples_stats.txt"

# 原始数据文件（用于获取完整的样本信息）
VUL_DATA = "/home/chun7871/lu2025-17-14/chun7871/data/primevul236.jsonl"
NONVUL_DATA = "/home/chun7871/lu2025-17-14/chun7871/data/primenonvul236.jsonl"

print("="*80)
print("从 all_predictions.txt 提取 TP/TN 样本")
print("="*80)
print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"输入: {INPUT_FILE}")
print(f"输出: {OUTPUT_FILE}")
print("="*80)

# === 步骤 1: 加载原始数据（用于获取完整信息）===
print("\n[1/3] 加载原始数据...")

original_data = {}

# 加载 VUL 数据
with open(VUL_DATA, 'r') as f:
    for line in f:
        try:
            data = json.loads(line)
            idx = data.get('idx')
            if idx is not None:
                original_data[idx] = data
        except:
            continue

# 加载 NONVUL 数据
with open(NONVUL_DATA, 'r') as f:
    for line in f:
        try:
            data = json.loads(line)
            idx = data.get('idx')
            if idx is not None:
                original_data[idx] = data
        except:
            continue

print(f"  ✓ 加载了 {len(original_data)} 个原始样本")

# === 步骤 2: 解析 all_predictions.txt ===
print("\n[2/3] 解析预测结果...")

tp_samples = []
tn_samples = []
fp_samples = []
fn_samples = []

with open(INPUT_FILE, 'r') as f:
    content = f.read()

# 按样本分割
sample_blocks = re.split(r'--- Sample \d+', content)

for block in sample_blocks[1:]:  # 跳过第一个（header）
    try:
        # 提取 idx
        idx_match = re.search(r'\(idx=(\d+)\)', block)
        if not idx_match:
            continue
        idx = int(idx_match.group(1))
        
        # 提取 True Label
        true_label_match = re.search(r'True Label:\s*(\w+)', block)
        if not true_label_match:
            continue
        true_label = true_label_match.group(1).strip()
        
        # 提取 Predicted Label
        pred_label_match = re.search(r'Predicted Label:\s*(\w+)', block)
        if not pred_label_match:
            continue
        pred_label = pred_label_match.group(1).strip()
        
        # 提取 Model Output
        output_match = re.search(r'Model Output:\n(.*?)(?=\n-{80}|\Z)', block, re.DOTALL)
        model_output = output_match.group(1).strip() if output_match else ""
        
        # 获取原始数据
        if idx not in original_data:
            print(f"  警告: idx={idx} 不在原始数据中，跳过")
            continue
        
        sample_data = original_data[idx].copy()
        sample_data['model_output'] = model_output
        
        # 分类
        if true_label == pred_label:
            if true_label == 'vul':
                sample_data['prediction_type'] = 'TP'
                tp_samples.append(sample_data)
            elif true_label == 'nonvul':
                sample_data['prediction_type'] = 'TN'
                tn_samples.append(sample_data)
        else:
            if true_label == 'vul' and pred_label == 'nonvul':
                sample_data['prediction_type'] = 'FN'
                fn_samples.append(sample_data)
            elif true_label == 'nonvul' and pred_label == 'vul':
                sample_data['prediction_type'] = 'FP'
                fp_samples.append(sample_data)
        
    except Exception as e:
        print(f"  警告: 解析样本失败: {e}")
        continue

print(f"  ✓ 解析完成")
print(f"    - TP (True Positive):  {len(tp_samples)}")
print(f"    - TN (True Negative):  {len(tn_samples)}")
print(f"    - FP (False Positive): {len(fp_samples)}")
print(f"    - FN (False Negative): {len(fn_samples)}")

# === 步骤 3: 保存 TP/TN 样本 ===
print(f"\n[3/3] 保存到 {OUTPUT_FILE}...")

all_tp_tn = tp_samples + tn_samples

with open(OUTPUT_FILE, 'w') as f:
    for sample in all_tp_tn:
        f.write(json.dumps(sample, ensure_ascii=False) + '\n')

print(f"  ✓ 保存了 {len(all_tp_tn)} 个样本")
print(f"    - TP: {len(tp_samples)}")
print(f"    - TN: {len(tn_samples)}")

# === 生成统计报告 ===
total_samples = len(tp_samples) + len(tn_samples) + len(fp_samples) + len(fn_samples)
vul_total = len(tp_samples) + len(fn_samples)
nonvul_total = len(tn_samples) + len(fp_samples)

accuracy = (len(tp_samples) + len(tn_samples)) / total_samples if total_samples > 0 else 0
precision = len(tp_samples) / (len(tp_samples) + len(fp_samples)) if (len(tp_samples) + len(fp_samples)) > 0 else 0
recall = len(tp_samples) / (len(tp_samples) + len(fn_samples)) if (len(tp_samples) + len(fn_samples)) > 0 else 0
f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

with open(STATS_FILE, 'w') as f:
    f.write("="*80 + "\n")
    f.write("TP & TN 样本提取统计报告\n")
    f.write("="*80 + "\n\n")
    f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write(f"数据来源: {INPUT_FILE}\n\n")
    
    f.write(f"总样本数: {total_samples}\n")
    f.write(f"  - VUL 样本: {vul_total}\n")
    f.write(f"  - NONVUL 样本: {nonvul_total}\n\n")
    
    f.write("混淆矩阵:\n")
    f.write(f"  - TP (True Positive):   {len(tp_samples):3d} / {vul_total:3d} = {len(tp_samples)/vul_total*100:5.1f}%\n")
    f.write(f"  - TN (True Negative):  {len(tn_samples):3d} / {nonvul_total:3d} = {len(tn_samples)/nonvul_total*100:5.1f}%\n")
    f.write(f"  - FP (False Positive):  {len(fp_samples):3d} / {nonvul_total:3d} = {len(fp_samples)/nonvul_total*100:5.1f}%\n")
    f.write(f"  - FN (False Negative): {len(fn_samples):3d} / {vul_total:3d} = {len(fn_samples)/vul_total*100:5.1f}%\n\n")
    
    f.write("性能指标:\n")
    f.write(f"  - Accuracy:   {accuracy*100:5.1f}%\n")
    f.write(f"  - Precision:  {precision*100:5.1f}%\n")
    f.write(f"  - Recall:     {recall*100:5.1f}%\n")
    f.write(f"  - F1 Score:   {f1*100:5.1f}%\n\n")
    
    f.write("TP/TN 样本说明:\n")
    f.write("  - 这些样本是模型能正确预测的样本\n")
    f.write("  - 用于 Causal Validation 实验的 Baseline\n")
    f.write("  - 预期 Baseline 准确率: 100%\n\n")
    
    f.write("="*80 + "\n")

print(f"  ✓ 统计报告: {STATS_FILE}")

print("\n" + "="*80)
print("完成!")
print("="*80)
print(f"输出文件: {OUTPUT_FILE}")
print(f"统计文件: {STATS_FILE}")
print(f"TP/TN 总数: {len(all_tp_tn)}")
print("="*80)
