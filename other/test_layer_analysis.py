# test_layer_analysis.py - 简化版本测试每层L0分析
import json
import numpy as np
import matplotlib.pyplot as plt
import os
from datetime import datetime

# 模拟一些测试数据
def create_test_data():
    """创建测试数据来验证分析功能"""
    all_results = []
    
    # 模拟一些vulnerable样本
    for i in range(10):
        l0_per_layer = []
        for layer in range(26):  # Gemma 26层
            # 让vulnerable样本在某些层有更高的激活
            if layer in [5, 10, 15, 20]:
                l0_val = np.random.normal(2.0, 0.5)
            else:
                l0_val = np.random.normal(1.0, 0.3)
            l0_per_layer.append({
                "layer": layer,
                "avg_L0_per_pos": max(0, l0_val),
                "total_L0": max(0, l0_val * 10)
            })
        
        all_results.append({
            "idx": i,
            "label": 1,
            "score": np.mean([x["avg_L0_per_pos"] for x in l0_per_layer]),
            "l0_per_layer": l0_per_layer
        })
    
    # 模拟一些non-vulnerable样本
    for i in range(10, 20):
        l0_per_layer = []
        for layer in range(26):
            # 让non-vulnerable样本激活较低
            l0_val = np.random.normal(0.8, 0.2)
            l0_per_layer.append({
                "layer": layer,
                "avg_L0_per_pos": max(0, l0_val),
                "total_L0": max(0, l0_val * 10)
            })
        
        all_results.append({
            "idx": i,
            "label": 0,
            "score": np.mean([x["avg_L0_per_pos"] for x in l0_per_layer]),
            "l0_per_layer": l0_per_layer
        })
    
    return all_results

def aggregate_layer_analysis(all_results):
    """聚合所有样本的层级分析"""
    vul_samples = [r for r in all_results if r.get("label") == 1 and r.get("l0_per_layer")]
    nonvul_samples = [r for r in all_results if r.get("label") == 0 and r.get("l0_per_layer")]
    
    def average_layer_stats(samples):
        if not samples:
            return []
        
        # 收集所有层级的数据
        layer_data = {}
        for sample in samples:
            for layer_info in sample["l0_per_layer"]:
                layer = layer_info["layer"]
                if layer not in layer_data:
                    layer_data[layer] = {"total_L0": [], "avg_L0_per_pos": []}
                layer_data[layer]["total_L0"].append(layer_info["total_L0"])
                layer_data[layer]["avg_L0_per_pos"].append(layer_info["avg_L0_per_pos"])
        
        # 计算平均值
        avg_stats = []
        for layer in sorted(layer_data.keys()):
            avg_total = np.mean(layer_data[layer]["total_L0"])
            avg_per_pos = np.mean(layer_data[layer]["avg_L0_per_pos"])
            std_total = np.std(layer_data[layer]["total_L0"])
            std_per_pos = np.std(layer_data[layer]["avg_L0_per_pos"])
            
            avg_stats.append({
                "layer": layer,
                "avg_total_L0": float(avg_total),
                "std_total_L0": float(std_total),
                "avg_L0_per_pos": float(avg_per_pos),
                "std_L0_per_pos": float(std_per_pos),
                "sample_count": len(layer_data[layer]["total_L0"])
            })
        
        return avg_stats
    
    vul_layer_stats = average_layer_stats(vul_samples)
    nonvul_layer_stats = average_layer_stats(nonvul_samples)
    
    return {
        "vulnerable": vul_layer_stats,
        "non_vulnerable": nonvul_layer_stats,
        "sample_counts": {
            "vulnerable": len(vul_samples),
            "non_vulnerable": len(nonvul_samples)
        }
    }

def plot_score_distribution(all_results, out_path):
    """绘制L0分数分布图"""
    vul_scores = [r["score"] for r in all_results if r.get("label") == 1 and r.get("score") is not None]
    nonvul_scores = [r["score"] for r in all_results if r.get("label") == 0 and r.get("score") is not None]
    
    if not vul_scores or not nonvul_scores:
        print("Warning: No scores to plot")
        return None
    
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(18, 6))
    
    # 分布直方图
    ax1.hist(vul_scores, bins=10, alpha=0.7, label=f'Vulnerable (n={len(vul_scores)})', color='red', density=True)
    ax1.hist(nonvul_scores, bins=10, alpha=0.7, label=f'Non-vulnerable (n={len(nonvul_scores)})', color='blue', density=True)
    ax1.set_xlabel('L0 Score')
    ax1.set_ylabel('Density')
    ax1.set_title('L0 Score Distribution')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # 箱线图
    ax2.boxplot([vul_scores, nonvul_scores], labels=['Vulnerable', 'Non-vulnerable'])
    ax2.set_ylabel('L0 Score')
    ax2.set_title('L0 Score Box Plot')
    ax2.grid(True, alpha=0.3)
    
    # 散点图
    vul_indices = [r["idx"] for r in all_results if r.get("label") == 1 and r.get("score") is not None]
    nonvul_indices = [r["idx"] for r in all_results if r.get("label") == 0 and r.get("score") is not None]
    
    ax3.scatter(vul_indices, vul_scores, alpha=0.8, label='Vulnerable', color='red', s=30)
    ax3.scatter(nonvul_indices, nonvul_scores, alpha=0.8, label='Non-vulnerable', color='blue', s=30)
    ax3.set_xlabel('Sample Index')
    ax3.set_ylabel('L0 Score')
    ax3.set_title('L0 Scores by Sample Index')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches='tight')
    plt.close()
    return out_path

def plot_aggregated_layer_analysis(layer_analysis, out_path):
    """绘制聚合的层级分析对比图"""
    vul_stats = layer_analysis["vulnerable"]
    nonvul_stats = layer_analysis["non_vulnerable"]
    
    if not vul_stats or not nonvul_stats:
        print("Warning: No layer stats to plot")
        return None
    
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))
    
    # 提取数据
    vul_layers = [d["layer"] for d in vul_stats]
    vul_avg_total = [d["avg_total_L0"] for d in vul_stats]
    vul_std_total = [d["std_total_L0"] for d in vul_stats]
    vul_avg_per_pos = [d["avg_L0_per_pos"] for d in vul_stats]
    vul_std_per_pos = [d["std_L0_per_pos"] for d in vul_stats]
    
    nonvul_layers = [d["layer"] for d in nonvul_stats]
    nonvul_avg_total = [d["avg_total_L0"] for d in nonvul_stats]
    nonvul_std_total = [d["std_total_L0"] for d in nonvul_stats]
    nonvul_avg_per_pos = [d["avg_L0_per_pos"] for d in nonvul_stats]
    nonvul_std_per_pos = [d["std_L0_per_pos"] for d in nonvul_stats]
    
    # 绘制图表
    ax1.errorbar(vul_layers, vul_avg_total, yerr=vul_std_total, marker='o', label='Vulnerable', color='red')
    ax1.errorbar(nonvul_layers, nonvul_avg_total, yerr=nonvul_std_total, marker='s', label='Non-vulnerable', color='blue')
    ax1.set_xlabel("Layer")
    ax1.set_ylabel("Average Total L0")
    ax1.set_title("Total L0 by Layer (with std)")
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    ax2.errorbar(vul_layers, vul_avg_per_pos, yerr=vul_std_per_pos, marker='o', label='Vulnerable', color='red')
    ax2.errorbar(nonvul_layers, nonvul_avg_per_pos, yerr=nonvul_std_per_pos, marker='s', label='Non-vulnerable', color='blue')
    ax2.set_xlabel("Layer")
    ax2.set_ylabel("Average L0 per Position")
    ax2.set_title("L0 per Position by Layer (with std)")
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # 差异图
    common_layers = set(vul_layers) & set(nonvul_layers)
    if common_layers:
        common_layers = sorted(common_layers)
        vul_dict_total = {d["layer"]: d["avg_total_L0"] for d in vul_stats}
        nonvul_dict_total = {d["layer"]: d["avg_total_L0"] for d in nonvul_stats}
        vul_dict_per_pos = {d["layer"]: d["avg_L0_per_pos"] for d in vul_stats}
        nonvul_dict_per_pos = {d["layer"]: d["avg_L0_per_pos"] for d in nonvul_stats}
        
        diff_total = [vul_dict_total[l] - nonvul_dict_total[l] for l in common_layers]
        diff_per_pos = [vul_dict_per_pos[l] - nonvul_dict_per_pos[l] for l in common_layers]
        
        ax3.bar(common_layers, diff_total, color='purple', alpha=0.7)
        ax3.set_xlabel("Layer")
        ax3.set_ylabel("Difference (Vul - NonVul)")
        ax3.set_title("Total L0 Difference by Layer")
        ax3.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax3.grid(True, alpha=0.3)
        
        ax4.bar(common_layers, diff_per_pos, color='orange', alpha=0.7)
        ax4.set_xlabel("Layer")
        ax4.set_ylabel("Difference (Vul - NonVul)")
        ax4.set_title("L0 per Position Difference by Layer")
        ax4.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches='tight')
    plt.close()
    return out_path

def main():
    # 创建输出目录
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = f"test_analysis_{ts}"
    os.makedirs(out_dir, exist_ok=True)
    
    print("Creating test data...")
    all_results = create_test_data()
    
    print("Performing layer analysis...")
    layer_analysis = aggregate_layer_analysis(all_results)
    
    # 计算分数
    vul_scores = [r["score"] for r in all_results if r.get("label") == 1 and r.get("score") is not None]
    nonvul_scores = [r["score"] for r in all_results if r.get("label") == 0 and r.get("score") is not None]
    
    print(f"Vulnerable scores: {len(vul_scores)} samples, mean={np.mean(vul_scores):.3f}")
    print(f"Non-vulnerable scores: {len(nonvul_scores)} samples, mean={np.mean(nonvul_scores):.3f}")
    
    print("Creating plots...")
    score_plot = plot_score_distribution(all_results, os.path.join(out_dir, "score_distribution.png"))
    layer_plot = plot_aggregated_layer_analysis(layer_analysis, os.path.join(out_dir, "layer_analysis.png"))
    
    # 保存结果
    result = {
        "timestamp": ts,
        "layer_analysis": layer_analysis,
        "all_results": all_results,
        "summary": {
            "vulnerable_mean": float(np.mean(vul_scores)) if vul_scores else None,
            "nonvulnerable_mean": float(np.mean(nonvul_scores)) if nonvul_scores else None
        }
    }
    
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(result, f, indent=2)
    
    print(f"Results saved to {out_dir}/")
    print(f"Score distribution plot: {score_plot}")
    print(f"Layer analysis plot: {layer_plot}")
    
    # 打印一些层级统计
    print("\nTop 5 layers with highest difference (Vulnerable - Non-vulnerable):")
    vul_dict = {d["layer"]: d["avg_L0_per_pos"] for d in layer_analysis["vulnerable"]}
    nonvul_dict = {d["layer"]: d["avg_L0_per_pos"] for d in layer_analysis["non_vulnerable"]}
    common_layers = set(vul_dict.keys()) & set(nonvul_dict.keys())
    
    if common_layers:
        diffs = [(layer, vul_dict[layer] - nonvul_dict[layer]) for layer in common_layers]
        diffs.sort(key=lambda x: abs(x[1]), reverse=True)
        for layer, diff in diffs[:5]:
            print(f"  Layer {layer:2d}: diff={diff:+.3f} (vul={vul_dict[layer]:.3f}, nonvul={nonvul_dict[layer]:.3f})")

if __name__ == "__main__":
    main()