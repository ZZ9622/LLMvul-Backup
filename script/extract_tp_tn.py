#!/usr/bin/env python3
"""
从 all_predictions.txt 中提取所有 TP 和 TN 样本，生成新的 JSONL 文件

TP (True Positive): True Label = vul, Predicted Label = vul
TN (True Negative): True Label = nonvul, Predicted Label = nonvul
"""

import json
import re
import os
from collections import defaultdict

# 路径配置
PREDICTIONS_FILE = "/home/chun7871/lu2025-17-14/chun7871/data/all_predictions.txt"
VUL_JSONL = "/home/chun7871/lu2025-17-14/chun7871/data/primevul236.jsonl"
NONVUL_JSONL = "/home/chun7871/lu2025-17-14/chun7871/data/primenonvul236.jsonl"
OUTPUT_FILE = "/home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples.jsonl"

def load_original_samples():
    """加载原始的 JSONL 文件，建立 idx -> sample 的映射"""
    samples = {}
    
    # 加载 VUL 样本
    print("[INFO] 加载 VUL 样本...")
    with open(VUL_JSONL, 'r') as f:
        for line in f:
            try:
                obj = json.loads(line.strip())
                idx = obj.get('idx')
                if idx is not None:
                    samples[idx] = obj
            except json.JSONDecodeError:
                continue
    
    # 加载 NONVUL 样本
    print("[INFO] 加载 NONVUL 样本...")
    with open(NONVUL_JSONL, 'r') as f:
        for line in f:
            try:
                obj = json.loads(line.strip())
                idx = obj.get('idx')
                if idx is not None:
                    samples[idx] = obj
            except json.JSONDecodeError:
                continue
    
    print(f"[INFO] 总共加载了 {len(samples)} 个原始样本")
    return samples

def parse_predictions():
    """解析 all_predictions.txt，提取 TP 和 TN 的 idx"""
    tp_indices = []  # True Positives
    tn_indices = []  # True Negatives
    
    print("[INFO] 解析预测结果...")
    
    with open(PREDICTIONS_FILE, 'r') as f:
        content = f.read()
    
    # 使用正则表达式提取每个样本的信息
    # 匹配格式: --- Sample N (idx=XXXXX) ---
    # 然后是 True Label: xxx
    # 然后是 Predicted Label: xxx
    
    pattern = r'--- Sample \d+ \(idx=(\d+)\) ---\s+True Label: (\w+)\s+Predicted Label: (\w+)'
    matches = re.findall(pattern, content)
    
    print(f"[INFO] 找到 {len(matches)} 个样本的预测结果")
    
    for idx_str, true_label, pred_label in matches:
        idx = int(idx_str)
        
        # TP: 真实是 vul，预测也是 vul
        if true_label == 'vul' and pred_label == 'vul':
            tp_indices.append(idx)
        
        # TN: 真实是 nonvul，预测也是 nonvul
        elif true_label == 'nonvul' and pred_label == 'nonvul':
            tn_indices.append(idx)
    
    print(f"[INFO] TP (True Positive) 样本数: {len(tp_indices)}")
    print(f"[INFO] TN (True Negative) 样本数: {len(tn_indices)}")
    
    return tp_indices, tn_indices

def generate_jsonl(tp_indices, tn_indices, original_samples):
    """生成包含 TP 和 TN 样本的 JSONL 文件"""
    
    print(f"[INFO] 生成 JSONL 文件: {OUTPUT_FILE}")
    
    tp_count = 0
    tn_count = 0
    missing_count = 0
    
    with open(OUTPUT_FILE, 'w') as f:
        # 写入 TP 样本
        for idx in tp_indices:
            if idx in original_samples:
                sample = original_samples[idx].copy()
                sample['prediction_type'] = 'TP'  # 添加预测类型标记
                f.write(json.dumps(sample, ensure_ascii=False) + '\n')
                tp_count += 1
            else:
                print(f"[WARN] 找不到 idx={idx} 的原始样本 (TP)")
                missing_count += 1
        
        # 写入 TN 样本
        for idx in tn_indices:
            if idx in original_samples:
                sample = original_samples[idx].copy()
                sample['prediction_type'] = 'TN'  # 添加预测类型标记
                f.write(json.dumps(sample, ensure_ascii=False) + '\n')
                tn_count += 1
            else:
                print(f"[WARN] 找不到 idx={idx} 的原始样本 (TN)")
                missing_count += 1
    
    print(f"[SUCCESS] JSONL 文件已生成!")
    print(f"  - TP 样本: {tp_count}")
    print(f"  - TN 样本: {tn_count}")
    print(f"  - 总计: {tp_count + tn_count}")
    if missing_count > 0:
        print(f"  - 缺失样本: {missing_count}")
    
    return tp_count, tn_count

def generate_summary_stats(tp_indices, tn_indices, original_samples):
    """生成统计摘要"""
    
    print("\n" + "="*80)
    print("统计摘要 (Summary Statistics)")
    print("="*80)
    
    # 计算准确率
    total_vul = 236
    total_nonvul = 236
    total = total_vul + total_nonvul
    
    tp = len(tp_indices)
    tn = len(tn_indices)
    fn = total_vul - tp  # False Negatives
    fp = total_nonvul - tn  # False Positives
    
    accuracy = (tp + tn) / total if total > 0 else 0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    
    print(f"总样本数: {total}")
    print(f"  - VUL 样本: {total_vul}")
    print(f"  - NONVUL 样本: {total_nonvul}")
    print()
    print(f"混淆矩阵:")
    print(f"  - TP (True Positive):  {tp:3d} / {total_vul:3d} = {tp/total_vul*100:5.1f}%")
    print(f"  - TN (True Negative):  {tn:3d} / {total_nonvul:3d} = {tn/total_nonvul*100:5.1f}%")
    print(f"  - FP (False Positive): {fp:3d} / {total_nonvul:3d} = {fp/total_nonvul*100:5.1f}%")
    print(f"  - FN (False Negative): {fn:3d} / {total_vul:3d} = {fn/total_vul*100:5.1f}%")
    print()
    print(f"性能指标:")
    print(f"  - Accuracy:  {accuracy*100:5.1f}%")
    print(f"  - Precision: {precision*100:5.1f}%")
    print(f"  - Recall:    {recall*100:5.1f}%")
    print(f"  - F1 Score:  {f1*100:5.1f}%")
    print("="*80)
    
    # 保存统计信息到文件
    stats_file = OUTPUT_FILE.replace('.jsonl', '_stats.txt')
    with open(stats_file, 'w') as f:
        f.write("="*80 + "\n")
        f.write("TP & TN 样本提取统计报告\n")
        f.write("="*80 + "\n\n")
        f.write(f"总样本数: {total}\n")
        f.write(f"  - VUL 样本: {total_vul}\n")
        f.write(f"  - NONVUL 样本: {total_nonvul}\n\n")
        f.write(f"混淆矩阵:\n")
        f.write(f"  - TP (True Positive):  {tp:3d} / {total_vul:3d} = {tp/total_vul*100:5.1f}%\n")
        f.write(f"  - TN (True Negative):  {tn:3d} / {total_nonvul:3d} = {tn/total_nonvul*100:5.1f}%\n")
        f.write(f"  - FP (False Positive): {fp:3d} / {total_nonvul:3d} = {fp/total_nonvul*100:5.1f}%\n")
        f.write(f"  - FN (False Negative): {fn:3d} / {total_vul:3d} = {fn/total_vul*100:5.1f}%\n\n")
        f.write(f"性能指标:\n")
        f.write(f"  - Accuracy:  {accuracy*100:5.1f}%\n")
        f.write(f"  - Precision: {precision*100:5.1f}%\n")
        f.write(f"  - Recall:    {recall*100:5.1f}%\n")
        f.write(f"  - F1 Score:  {f1*100:5.1f}%\n")
        f.write("="*80 + "\n")
    
    print(f"\n[INFO] 统计报告已保存到: {stats_file}")

def main():
    print("="*80)
    print("提取 TP 和 TN 样本")
    print("="*80)
    print()
    
    # 1. 加载原始样本
    original_samples = load_original_samples()
    
    # 2. 解析预测结果
    tp_indices, tn_indices = parse_predictions()
    
    # 3. 生成 JSONL 文件
    tp_count, tn_count = generate_jsonl(tp_indices, tn_indices, original_samples)
    
    # 4. 生成统计摘要
    generate_summary_stats(tp_indices, tn_indices, original_samples)
    
    print(f"\n[DONE] 完成！输出文件: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()

