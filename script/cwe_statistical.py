#!/usr/bin/env python3
"""
CWE Attention Analysis - End-to-End Pipeline
(Extraction + Statistical Analysis)

Process:
1. Load Model & Extract Real Attention Scores (GPU)
2. Perform Statistical Significance Tests (CPU)
3. Generate Visualizations & Report
"""

import os
import sys
import json
import torch
import numpy as np
import argparse
import matplotlib
matplotlib.use('Agg') # 后台绘图，防止无图形界面报错
import matplotlib.pyplot as plt
import seaborn as sns
from tqdm import tqdm
from datetime import datetime
from collections import defaultdict
from scipy import stats
from transformers import AutoTokenizer, AutoModelForCausalLM
import warnings

# 设置环境变量 (与 prime.py 一致)
os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True'
os.environ.setdefault("TOKENIZERS_PARALLELISM", "true")
warnings.filterwarnings('ignore')

# ==============================================================================
# USER CONFIGURATION (请修改此处)
# ==============================================================================
CONFIG = {
    "MODEL_PATH": "/home/chun7871/gemma", 
    
    # 样本数据路径 (input jsonl)
    "DATA_PATH": "/home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples.jsonl",
    
    # 输出日志和结果的基础目录
    "BASE_LOG_DIR": "/home/chun7871/lu2025-17-14/chun7871/log",
    
    # 每个CWE提取的最大样本数 (建议 100-200，太多会跑很久)
    "MAX_SAMPLES_PER_CWE": 100,
    
    # 排列检验次数 (建议 1000-10000)
    "N_PERMUTATIONS": 10000
}
# ==============================================================================

def compute_attention_entropy(attn_weights):
    """
    计算注意力分布的熵
    
    Entropy = -sum(p * log(p))
    - 值越大表示注意力越分散（更均匀）
    - 值越小表示注意力越集中
    
    Args:
        attn_weights: tensor of shape [seq_len, seq_len] or [N, seq_len]
    Returns:
        float: average entropy across all query positions
    """
    # 确保是2D tensor
    if attn_weights.dim() == 1:
        attn_weights = attn_weights.unsqueeze(0)
    
    # 避免log(0)和数值不稳定，使用更大的epsilon
    eps = 1e-8
    attn_weights_safe = torch.clamp(attn_weights, min=eps, max=1.0)
    
    # 重新归一化确保sum=1
    attn_weights_safe = attn_weights_safe / torch.sum(attn_weights_safe, dim=-1, keepdim=True)
    
    # 计算每个query position的熵，使用torch.where避免log(0)
    log_probs = torch.log(attn_weights_safe)
    entropy = -torch.sum(attn_weights_safe * log_probs, dim=-1)
    
    # 检查是否有nan或inf
    entropy = torch.nan_to_num(entropy, nan=0.0, posinf=0.0, neginf=0.0)
    
    # 返回平均熵
    return torch.mean(entropy).item()

def compute_gini_coefficient(attn_weights):
    """
    计算注意力分布的基尼系数（使用Herfindahl指数变体）
    
    Gini = 1 - sum(p^2)
    - 值越大表示注意力越均匀（接近1表示完全均匀）
    - 值越小表示注意力越集中（0表示完全集中在一个位置）
    
    Args:
        attn_weights: tensor of shape [seq_len, seq_len] or [N, seq_len]
    Returns:
        float: average Gini coefficient across all query positions
    """
    # 确保是2D tensor
    if attn_weights.dim() == 1:
        attn_weights = attn_weights.unsqueeze(0)
    
    # 确保数值稳定性
    eps = 1e-8
    attn_weights_safe = torch.clamp(attn_weights, min=eps, max=1.0)
    
    # 重新归一化确保sum=1
    attn_weights_safe = attn_weights_safe / torch.sum(attn_weights_safe, dim=-1, keepdim=True)
    
    # 计算每个query position的Gini系数
    gini = 1.0 - torch.sum(attn_weights_safe ** 2, dim=-1)
    
    # 检查是否有nan或inf
    gini = torch.nan_to_num(gini, nan=0.0, posinf=0.0, neginf=0.0)
    
    # 返回平均Gini系数
    return torch.mean(gini).item()

def setup_directories():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = os.path.join(CONFIG["BASE_LOG_DIR"], f"full_analysis_{ts}")
    os.makedirs(run_dir, exist_ok=True)
    return run_dir

def step_1_extract_data(run_dir):
    print("\n" + "="*60)
    print("STEP 1: Extracting Real Attention Data (GPU)")
    print("="*60)
    
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Device: {device}")
    
    # 1. Load Model
    print(f"Loading model from {CONFIG['MODEL_PATH']}...")
    try:
        # Load tokenizer (与 prime.py 一致)
        print("[INFO] Loading tokenizer...")
        tokenizer = AutoTokenizer.from_pretrained(
            CONFIG['MODEL_PATH'], 
            local_files_only=True,
            trust_remote_code=True
        )
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        print("[INFO] Tokenizer loaded.")
        
        # 允许 TF32 以提速 (与 prime.py 一致)
        if torch.cuda.is_available():
            torch.backends.cuda.matmul.allow_tf32 = True
            torch.backends.cudnn.allow_tf32 = True
            try:
                torch.set_float32_matmul_precision("high")
            except Exception:
                pass
        
        # Load model with local_files_only
        # 重要：必须使用 eager attention 才能提取 attention scores
        print("[INFO] Loading model...")
        model = AutoModelForCausalLM.from_pretrained(
            CONFIG['MODEL_PATH'], 
            torch_dtype=torch.float16 if device == "cuda" else torch.float32,
            local_files_only=True,
            trust_remote_code=True,
            attn_implementation="eager"  # 必须使用 eager 以支持 output_attentions=True
        ).to(device)
        model.eval()
        print("[INFO] Model loaded and set to eval mode (using eager attention).")
        
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # Save Metadata
    meta_path = os.path.join(run_dir, "metadata.json")
    with open(meta_path, 'w') as f:
        json.dump({
            'n_layers': model.config.num_hidden_layers,
            'n_heads': model.config.num_attention_heads,
            'model': CONFIG['MODEL_PATH']
        }, f)

    # 2. Read Data
    print(f"Reading samples from {CONFIG['DATA_PATH']}...")
    samples_by_cwe = defaultdict(list)
    with open(CONFIG['DATA_PATH'], 'r') as f:
        for line in f:
            d = json.loads(line)
            if d.get('prediction_type') == 'TP' and d.get('cwe'):
                cwe = d['cwe'][0]
                samples_by_cwe[cwe].append(d)

    # 3. Extraction Loop
    extracted_data = defaultdict(list)
    out_json_path = os.path.join(run_dir, "sample_level_attention.json")
    
    total_processed = 0
    
    # 过滤样本太少的CWE
    valid_cwes = [c for c, s in samples_by_cwe.items() if len(s) >= 5]
    print(f"Processing {len(valid_cwes)} CWE categories...")

    for cwe in valid_cwes:
        samples = samples_by_cwe[cwe][:CONFIG['MAX_SAMPLES_PER_CWE']]
        
        for sample in tqdm(samples, desc=f"  Extracting {cwe}", leave=False):
            func_code = sample.get('func', '')
            if not func_code: continue
            
            try:
                inputs = tokenizer(func_code, return_tensors="pt", truncation=True, max_length=1024).to(device)
                with torch.no_grad():
                    outputs = model(**inputs, output_attentions=True)
                
                head_stats = {}
                for layer_idx, layer_attn in enumerate(outputs.attentions):
                    attn_tensor = layer_attn[0] # [heads, seq_len, seq_len]
                    n_heads = attn_tensor.size(0)
                    seq_len = attn_tensor.size(1)
                    
                    for head_idx in range(n_heads):
                        # 排除第一个token（position 0），因为它只能看到自己，注意力必然是1.0
                        # 只看 position 1 之后的 query tokens
                        if seq_len > 1:
                            # 只取从第二个token开始的queries (position 1 onwards)
                            attn_without_first = attn_tensor[head_idx, 1:, :]  # [seq_len-1, seq_len]
                            
                            # 计算多个统计指标
                            max_val = torch.max(attn_without_first).item()
                            mean_val = torch.mean(attn_without_first).item()
                            std_val = torch.std(attn_without_first).item()
                            
                            # 计算注意力熵（越大越分散）
                            entropy = compute_attention_entropy(attn_without_first)
                            
                            # 计算基尼系数（越大越均匀）
                            gini = compute_gini_coefficient(attn_without_first)
                            
                        else:
                            # 如果只有一个token，设为默认值
                            max_val = mean_val = std_val = entropy = gini = 0.0
                        
                        head_stats[f"L{layer_idx}H{head_idx}"] = {
                            'max_attn': max_val,
                            'mean_attn': mean_val,
                            'std_attn': std_val,
                            'entropy': entropy,      # 注意力熵
                            'gini': gini            # 基尼系数
                        }
                
                extracted_data[cwe].append({
                    'sample_idx': sample.get('idx', -1),
                    'head_statistics': head_stats
                })
                total_processed += 1
            except Exception as e:
                print(f"[WARN] Failed to extract sample {sample.get('idx', -1)}: {e}")
                continue

    # 4. Data Quality Check
    print("\n[Data Quality Check]")
    for cwe, samples in extracted_data.items():
        if samples:
            sample = samples[0]
            stats = sample['head_statistics']
            first_head = list(stats.keys())[0]
            metrics = stats[first_head]
            print(f"  {cwe}: {len(samples)} samples")
            print(f"    Sample metrics: entropy={metrics.get('entropy', 'N/A'):.4f}, "
                  f"gini={metrics.get('gini', 'N/A'):.4f}, "
                  f"max_attn={metrics.get('max_attn', 'N/A'):.4f}")
    
    # 5. Save to JSON
    with open(out_json_path, 'w') as f:
        json.dump(extracted_data, f)
        
    print(f"\n✅ Extracted {total_processed} samples.")
    print(f"   Data saved to: {out_json_path}")
    
    # Cleanup to free VRAM
    del model
    del tokenizer
    torch.cuda.empty_cache()
    
    return out_json_path, meta_path

def step_2_analyze_data(json_path, meta_path, run_dir):
    print("\n" + "="*60)
    print("STEP 2: Statistical Analysis (CPU)")
    print("="*60)
    
    # 1. Load Data
    with open(json_path, 'r') as f:
        raw_data = json.load(f)
    with open(meta_path, 'r') as f:
        meta = json.load(f)
        
    n_heads = meta['n_heads']
    n_layers = meta['n_layers']
    n_heads_total = n_layers * n_heads
    cwe_list = sorted(raw_data.keys())
    
    # 2. Convert to Numpy Arrays
    # Format: {metric_name: {cwe: matrix of shape (n_samples, n_heads)}}
    # 支持多个指标：entropy, gini, max_attn, mean_attn, std_attn
    metrics_to_analyze = ['entropy', 'gini', 'max_attn', 'mean_attn', 'std_attn']
    sample_data_by_metric = {metric: {} for metric in metrics_to_analyze}
    
    print("Converting data structures for multiple metrics...")
    
    for cwe in cwe_list:
        for metric in metrics_to_analyze:
            mat = []
            for s in raw_data[cwe]:
                vec = np.zeros(n_heads_total)
                stats = s['head_statistics']
                for k, v in stats.items():
                    # k = "L0H1"
                    l = int(k.split('H')[0][1:])
                    h = int(k.split('H')[1])
                    idx = l * n_heads + h
                    vec[idx] = v.get(metric, 0.0)  # 使用当前指标的值
                mat.append(vec)
            if mat:  # 只保存非空的数据
                sample_data_by_metric[metric][cwe] = np.array(mat)
    
    # 验证是否有有效数据（使用entropy作为基准检查）
    if not sample_data_by_metric['entropy']:
        print("❌ Error: No valid attention data extracted. Cannot perform statistical analysis.")
        sys.exit(1)
    
    # 更新CWE列表，只包含有数据的CWE
    cwe_list = sorted(sample_data_by_metric['entropy'].keys())
    print(f"Valid CWE categories with data: {len(cwe_list)}")
    print(f"Metrics to analyze: {', '.join(metrics_to_analyze)}")

    # 3. 验证至少有2个CWE类别
    if len(cwe_list) < 2:
        print(f"❌ Error: Need at least 2 CWE categories for comparison, but only got {len(cwe_list)}.")
        sys.exit(1)
    
    # 4. Kruskal-Wallis Test (对每个指标分别测试)
    print("\n" + "="*60)
    print("Running Kruskal-Wallis H-tests for each metric...")
    print("="*60)
    
    sig_heads_by_metric = {}
    for metric in metrics_to_analyze:
        print(f"\n[Metric: {metric}]")
        sample_data = sample_data_by_metric[metric]
        sig_heads = []
        
        for h_idx in range(n_heads_total):
            groups = [sample_data[cwe][:, h_idx] for cwe in cwe_list]
            try:
                stat, p = stats.kruskal(*groups)
                if p < 0.05:
                    sig_heads.append((h_idx, p))
            except: 
                pass
        
        sig_heads_by_metric[metric] = sig_heads
        print(f"  > {len(sig_heads)}/{n_heads_total} heads show significant difference (p < 0.05)")
        
        # 显示最显著的几个head
        if sig_heads:
            top_5 = sorted(sig_heads, key=lambda x: x[1])[:5]
            print(f"  > Top 5 most significant heads:")
            for h_idx, p in top_5:
                layer = h_idx // n_heads
                head = h_idx % n_heads
                print(f"     - L{layer}H{head}: p={p:.6f}")

    # 5. Permutation Test (对主要指标进行测试)
    print("\n" + "="*60)
    print(f"Running Permutation Tests ({CONFIG['N_PERMUTATIONS']} steps)...")
    print("="*60)
    
    def get_f_score(X, y):
        # Fast vectorised F-like score: Between-Var / Within-Var
        classes = np.unique(y)
        mean_global = np.mean(X, axis=0)
        ss_between = 0
        ss_within = 0
        for c in classes:
            Xc = X[y==c]
            mc = np.mean(Xc, axis=0)
            ss_between += len(Xc) * np.sum((mc - mean_global)**2)
            ss_within += np.sum((Xc - mc)**2)
        
        # 计算F统计量，确保数值稳定性
        f_score = ss_between / (ss_within + 1e-10)
        
        # 替换nan和inf为0
        if np.isnan(f_score) or np.isinf(f_score):
            return 0.0
        
        return f_score
    
    # 对关键指标进行排列测试
    permutation_results = {}
    key_metrics = ['entropy', 'gini']  # 重点分析这两个指标
    
    for metric in key_metrics:
        print(f"\n[Permutation Test for: {metric}]")
        sample_data = sample_data_by_metric[metric]
        
        # Prepare flat arrays
        X_all = np.concatenate([sample_data[cwe] for cwe in cwe_list])
        y_all = np.concatenate([[i]*len(sample_data[cwe]) for i, cwe in enumerate(cwe_list)])
        
        obs_f = get_f_score(X_all, y_all)
        null_dist = []
        
        # Permutation Loop
        for _ in tqdm(range(CONFIG['N_PERMUTATIONS']), desc=f"  Permuting {metric}", leave=False):
            y_perm = np.random.permutation(y_all)
            null_dist.append(get_f_score(X_all, y_perm))
        
        # 过滤null_dist中的nan和inf
        null_dist_array = np.array(null_dist)
        null_dist_clean = null_dist_array[np.isfinite(null_dist_array)]
        
        # 计算p值，处理obs_f为nan的情况
        if np.isfinite(obs_f) and len(null_dist_clean) > 0:
            p_val = np.mean(null_dist_clean >= obs_f)
        else:
            p_val = 1.0  # 如果无法计算，设为非显著
            
        permutation_results[metric] = {
            'observed_stat': obs_f,
            'p_value': p_val,
            'null_distribution': null_dist  # 保留原始数据（包括nan）用于诊断
        }
        
        # 输出时处理nan情况
        if np.isfinite(obs_f):
            print(f"  > Observed Stat: {obs_f:.3f}")
        else:
            print(f"  > Observed Stat: {obs_f} (invalid - possible numerical issue)")
        
        print(f"  > P-value: {p_val:.5f}")
        print(f"  > Valid null samples: {len(null_dist_clean)}/{len(null_dist)}")
        
        if p_val < 0.05 and np.isfinite(obs_f):
            print(f"  > ✅ Significant difference detected!")
        else:
            print(f"  > ❌ No significant difference")

    # 6. Effect Size (Cohen's d) for Heatmap (使用entropy指标)
    print("\n" + "="*60)
    print("Calculating Effect Sizes (using entropy metric)...")
    print("="*60)
    
    # 使用entropy指标的最显著的head
    metric_for_effect = 'entropy'
    sig_heads = sig_heads_by_metric[metric_for_effect]
    sample_data = sample_data_by_metric[metric_for_effect]
    
    if sig_heads:
        best_head_idx = sorted(sig_heads, key=lambda x: x[1])[0][0]
        layer = best_head_idx // n_heads
        head = best_head_idx % n_heads
        print(f"Using most significant head: L{layer}H{head} (p={sig_heads[0][1]:.6f})")
    else:
        best_head_idx = 0
        print("No significant heads found, using first head (L0H0)")
        
    effect_mat = np.zeros((len(cwe_list), len(cwe_list)))
    for i in range(len(cwe_list)):
        for j in range(len(cwe_list)):
            c1, c2 = cwe_list[i], cwe_list[j]
            g1 = sample_data[c1][:, best_head_idx]
            g2 = sample_data[c2][:, best_head_idx]
            
            pooled_std = np.sqrt((np.var(g1, ddof=1) + np.var(g2, ddof=1))/2)
            d = abs(np.mean(g1) - np.mean(g2)) / (pooled_std + 1e-10)
            effect_mat[i, j] = d
    
    print(f"Effect size matrix computed ({len(cwe_list)}x{len(cwe_list)})")

    # 7. Visualization
    print("\n" + "="*60)
    print("Generating Plots...")
    print("="*60)
    
    # Plot 1: Permutation Tests for key metrics
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    
    for idx, metric in enumerate(key_metrics):
        result = permutation_results[metric]
        null_dist = np.array(result['null_distribution'])
        obs_f = result['observed_stat']
        p_val = result['p_value']
        
        # 过滤NaN和Inf值
        null_dist_clean = null_dist[np.isfinite(null_dist)]
        
        if len(null_dist_clean) == 0:
            print(f"  [WARN] No valid data for {metric} permutation plot, skipping...")
            axes[idx].text(0.5, 0.5, f'No valid data for {metric}', 
                          ha='center', va='center', transform=axes[idx].transAxes)
            axes[idx].set_title(f"Permutation Test: {metric.upper()}", fontsize=12, fontweight='bold')
            continue
        
        axes[idx].hist(null_dist_clean, bins=50, color='gray', alpha=0.7, label='Null Distribution')
        
        # 只在obs_f是有限值时绘制观察值线
        if np.isfinite(obs_f):
            axes[idx].axvline(obs_f, color='red', linestyle='--', linewidth=2, 
                             label=f'Observed\np={p_val:.5f}')
        else:
            axes[idx].text(0.5, 0.9, f'Observed: {obs_f}\np={p_val:.5f}', 
                          ha='center', transform=axes[idx].transAxes, 
                          bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        axes[idx].set_title(f"Permutation Test: {metric.upper()}", fontsize=12, fontweight='bold')
        axes[idx].set_xlabel("F-statistic")
        axes[idx].set_ylabel("Frequency")
        axes[idx].legend()
        axes[idx].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(os.path.join(run_dir, "permutation_tests.png"), dpi=150)
    plt.close()
    print(f"  ✓ Saved: permutation_tests.png")
    
    # Plot 2: Effect Size Heatmap (using entropy)
    plt.figure(figsize=(10, 8))
    sns.heatmap(effect_mat, xticklabels=cwe_list, yticklabels=cwe_list, 
                cmap='YlOrRd', annot=True, fmt='.2f', cbar_kws={'label': "Cohen's d"})
    layer = best_head_idx // n_heads
    head = best_head_idx % n_heads
    plt.title(f"Effect Size (Cohen's d) - Entropy @ L{layer}H{head}", 
              fontsize=12, fontweight='bold')
    plt.tight_layout()
    plt.savefig(os.path.join(run_dir, "effect_size_heatmap.png"), dpi=150)
    plt.close()
    print(f"  ✓ Saved: effect_size_heatmap.png")
    
    # Plot 3: Significant Heads Count per Metric
    plt.figure(figsize=(10, 6))
    metric_names = list(sig_heads_by_metric.keys())
    sig_counts = [len(sig_heads_by_metric[m]) for m in metric_names]
    
    bars = plt.bar(metric_names, sig_counts, color=['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8'])
    plt.axhline(y=n_heads_total * 0.05, color='red', linestyle='--', 
                label='Expected (5% false positive rate)', linewidth=2)
    plt.xlabel("Metric", fontsize=12)
    plt.ylabel("Number of Significant Heads", fontsize=12)
    plt.title("Significant Attention Heads by Metric (p < 0.05)", 
              fontsize=14, fontweight='bold')
    plt.legend()
    plt.grid(True, alpha=0.3, axis='y')
    
    # 添加数值标签
    for bar in bars:
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height,
                f'{int(height)}',
                ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(os.path.join(run_dir, "significant_heads_by_metric.png"), dpi=150)
    plt.close()
    print(f"  ✓ Saved: significant_heads_by_metric.png")

    # 8. Final Report
    print("\n" + "="*60)
    print("Generating Final Report...")
    print("="*60)
    
    report_path = os.path.join(run_dir, "FINAL_REPORT.md")
    with open(report_path, 'w') as f:
        f.write("# CWE Attention Pattern Analysis - Statistical Report\n\n")
        f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        f.write("## 1. Executive Summary\n\n")
        f.write(f"- **CWE Categories Analyzed:** {len(cwe_list)}\n")
        f.write(f"- **Total Attention Heads:** {n_heads_total} (Layers: {n_layers}, Heads per layer: {n_heads})\n")
        f.write(f"- **Metrics Analyzed:** {', '.join(metrics_to_analyze)}\n")
        f.write(f"- **Permutation Tests:** {CONFIG['N_PERMUTATIONS']} iterations\n\n")
        
        f.write("## 2. Key Findings\n\n")
        
        # 分析每个指标的显著性
        f.write("### 2.1 Kruskal-Wallis Test Results\n\n")
        f.write("| Metric | Significant Heads | Percentage | Top Head |\n")
        f.write("|--------|------------------|------------|----------|\n")
        
        for metric in metrics_to_analyze:
            sig_heads = sig_heads_by_metric[metric]
            pct = len(sig_heads) / n_heads_total * 100
            if sig_heads:
                top_head_idx, top_p = sorted(sig_heads, key=lambda x: x[1])[0]
                layer = top_head_idx // n_heads
                head = top_head_idx % n_heads
                top_head_str = f"L{layer}H{head} (p={top_p:.6f})"
            else:
                top_head_str = "None"
            f.write(f"| {metric} | {len(sig_heads)}/{n_heads_total} | {pct:.1f}% | {top_head_str} |\n")
        
        f.write("\n### 2.2 Permutation Test Results\n\n")
        
        any_significant = False
        for metric in key_metrics:
            result = permutation_results[metric]
            p_val = result['p_value']
            obs_stat = result['observed_stat']
            
            # 处理NaN情况
            if np.isfinite(obs_stat):
                obs_stat_str = f"{obs_stat:.3f}"
            else:
                obs_stat_str = f"{obs_stat} (numerical issue)"
            
            if p_val < 0.05 and np.isfinite(obs_stat):
                f.write(f"**{metric.upper()}**: ✅ **SIGNIFICANT**\n")
                f.write(f"- Observed F-statistic: {obs_stat_str}\n")
                f.write(f"- P-value: {p_val:.5f}\n")
                f.write(f"- **Conclusion**: Different CWEs show distinct {metric} patterns in attention.\n\n")
                any_significant = True
            else:
                f.write(f"**{metric.upper()}**: ❌ Not Significant\n")
                f.write(f"- Observed F-statistic: {obs_stat_str}\n")
                f.write(f"- P-value: {p_val:.5f}\n")
                if not np.isfinite(obs_stat):
                    f.write(f"- **Note**: Numerical issues detected in computation.\n")
                f.write(f"- **Conclusion**: No clear difference in {metric} patterns across CWEs.\n\n")
        
        f.write("### 2.3 Overall Conclusion\n\n")
        if any_significant:
            f.write("✅ **Significant differences detected!**\n\n")
            f.write("The analysis reveals that different CWE types trigger distinct attention patterns "
                   "in the language model. This suggests that the model processes different vulnerability "
                   "types through different attention mechanisms.\n\n")
        else:
            f.write("❌ **No significant differences found.**\n\n")
            f.write("The analysis does not show clear differences in attention patterns across different "
                   "CWE types. This could indicate that:\n")
            f.write("1. The model processes all vulnerability types similarly\n")
            f.write("2. Sample size may be insufficient\n")
            f.write("3. The chosen metrics may not capture the relevant differences\n\n")
        
        f.write("## 3. Generated Visualizations\n\n")
        f.write("- **`permutation_tests.png`**: Null distribution and observed statistics for entropy and Gini coefficient\n")
        f.write("- **`effect_size_heatmap.png`**: Pairwise effect sizes (Cohen's d) between CWE categories\n")
        f.write("- **`significant_heads_by_metric.png`**: Number of significant attention heads per metric\n\n")
        
        f.write("## 4. Interpretation Guide\n\n")
        f.write("**Entropy**: Measures attention distribution uniformity\n")
        f.write("- Higher entropy = more dispersed attention (model looks at many tokens)\n")
        f.write("- Lower entropy = more focused attention (model concentrates on few tokens)\n\n")
        
        f.write("**Gini Coefficient**: Measures attention concentration\n")
        f.write("- Higher Gini = more uniform distribution\n")
        f.write("- Lower Gini = more concentrated distribution\n\n")
        
        f.write("**Cohen's d**: Effect size between groups\n")
        f.write("- d < 0.2: negligible difference\n")
        f.write("- 0.2 ≤ d < 0.5: small difference\n")
        f.write("- 0.5 ≤ d < 0.8: medium difference\n")
        f.write("- d ≥ 0.8: large difference\n")

    print(f"  ✓ Report saved: {report_path}")
    print(f"\n" + "="*60)
    print("✅ Pipeline Complete!")
    print("="*60)
    print(f"📊 Results directory: {run_dir}")
    print(f"📝 Full report: {report_path}")
    print(f"📈 Visualizations: {run_dir}/*.png")

def main():
    run_dir = setup_directories()
    
    # Step 1: GPU Heavy
    json_path, meta_path = step_1_extract_data(run_dir)
    
    # Step 2: CPU/Stat Heavy
    step_2_analyze_data(json_path, meta_path, run_dir)

if __name__ == "__main__":
    main()