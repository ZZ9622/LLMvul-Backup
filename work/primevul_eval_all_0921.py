# primevul_eval_all.py (内存优化版本 + 层级L0分析)

import os
import sys
import json
import torch
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from datetime import datetime
from sklearn.metrics import roc_auc_score, confusion_matrix, RocCurveDisplay
import gc

# --------------------------
# 设置 PyTorch CUDA 内存管理
# --------------------------
# 启用可扩展段以减少内存碎片
os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True'

# --------------------------
# Paths and Config
# --------------------------
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
VUL_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/primevul_cleaned.jsonl"
NONVUL_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/primenonvul1_500.jsonl"
OUT_JSON = f"/home/chun7871/lu2025-17-14/chun7871/analysis/primevul_results_{ts}.json"
LOG_DIR = "/home/chun7871/lu2025-17-14/chun7871/log"
PLOTS_DIR_BASE = "/home/chun7871/lu2025-17-14/chun7871/analysis/plots"
PLOTS_DIR = os.path.join(PLOTS_DIR_BASE, ts)
MODEL_PATH = "/home/chun7871/gemma"
DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

MAX_LENGTH = 2048  
BATCH_SIZE = 8    
MAX_FEATURE_NODES = 200  

os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(PLOTS_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, f"run_{ts}.log")
log_fp = open(LOG_FILE, "w")

class Tee:
    def __init__(self, *files):
        self.files = files
    def write(self, obj):
        for f in self.files:
            f.write(obj)
            f.flush()
    def flush(self):
        for f in self.files:
            f.flush()

sys.stdout = Tee(sys.stdout, log_fp)
sys.stderr = sys.stdout
print(f"[START] Evaluation started at {ts}")
sys.stdout.flush()

def clear_gpu_cache():
    """清理GPU缓存"""
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.ipc_collect()
    gc.collect()

def print_memory_usage():
    """打印内存使用情况"""
    if torch.cuda.is_available():
        allocated = torch.cuda.memory_allocated() / 1024**3
        reserved = torch.cuda.memory_reserved() / 1024**3
        print(f"[MEM] GPU Memory - Allocated: {allocated:.2f}GB, Reserved: {reserved:.2f}GB")

# --------------------------
# Import circuit-tracer
# --------------------------
sys.path.insert(0, "/home/chun7871/lu2025-17-14/chun7871/circuit-tracer/circuit-tracer")
from transformers import AutoTokenizer
from circuit_tracer.replacement_model import ReplacementModel
from circuit_tracer.attribution.attribute import attribute

# --------------------------
# Compatibility patches
# --------------------------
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

# --------------------------
# Init model & tokenizer
# --------------------------
print("[INFO] Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token
print("[INFO] Tokenizer loaded.")
sys.stdout.flush()

print("[INFO] Loading ReplacementModel...")
rm = ReplacementModel.from_pretrained(
    MODEL_PATH,
    transcoder_set="gemma",
    device=DEVICE,
    torch_dtype=torch.float16 if DEVICE.startswith("cuda") else torch.float32
)
print("[INFO] ReplacementModel loaded.")
print_memory_usage()
sys.stdout.flush()

# --------------------------
# Enhanced L0 utils with layer-wise analysis
# --------------------------
def safe_tensor_to_python(x):
    """安全转换tensor到python类型"""
    if isinstance(x, torch.Tensor):
        if x.numel() == 1:
            return x.item()
        return x.detach().cpu().numpy().tolist()
    return x

def extract_feature_info(feature):
    """提取特征的层级和位置信息"""
    info = {}
    try:
        vals = []
        for i in range(min(4, len(feature))):
            v = feature[i]
            vv = safe_tensor_to_python(v)
            vals.append(vv)
        if len(vals) >= 2:
            info['layer'] = int(vals[0]) if isinstance(vals[0], (int, float)) else vals[0]
            info['position'] = int(vals[1]) if isinstance(vals[1], (int, float)) else vals[1]
    except Exception:
        pass
    return info

def tally_l0_per_layer(graph):
    """统计每层的L0指标"""
    l0_per_layer = {}
    unique_positions = set()

    if hasattr(graph, 'active_features'):
        for f in graph.active_features:
            info = extract_feature_info(f)
            layer = info.get('layer', None)
            pos = info.get('position', None)
            if isinstance(layer, int):
                l0_per_layer[layer] = l0_per_layer.get(layer, 0) + 1
            if isinstance(pos, int):
                unique_positions.add(pos)

    denom = max(len(unique_positions), 1)
    l0_avg_per_layer = [
        {"layer": L, "avg_L0_per_pos": l0 / denom, "total_L0": l0}
        for L, l0 in l0_per_layer.items()
    ]
    l0_avg_per_layer.sort(key=lambda x: x["layer"])
    return l0_avg_per_layer

def tally_l0(graph):
    """原有的L0统计函数，保持兼容性"""
    l0_per_layer = {}
    positions = set()
    for f in getattr(graph, 'active_features', []):
        info = extract_feature_info(f)
        layer = info.get('layer', None)
        pos = info.get('position', None)
        if isinstance(layer, int):
            l0_per_layer[layer] = l0_per_layer.get(layer, 0) + 1
        if isinstance(pos, int):
            positions.add(pos)
    denom = max(len(positions), 1)
    avg_l0 = sum(l0_per_layer.values()) / denom
    return avg_l0, l0_per_layer

def process_single_sample(prompt, idx, label):
    """安全处理单个样本，包含内存管理和层级分析"""
    try:
        if not prompt.strip():
            raise ValueError("empty prompt")

        # 预先检查长度并截断
        tokens = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=MAX_LENGTH).input_ids
        
        if tokens.shape[1] > MAX_LENGTH:
            print(f"[WARN] idx={idx} truncated from {tokens.shape[1]} to {MAX_LENGTH} tokens")
            # 重新tokenize with truncation
            prompt = tokenizer.decode(tokens[0][:MAX_LENGTH], skip_special_tokens=True)

        # 清理缓存before processing
        clear_gpu_cache()
        
        with torch.enable_grad():
            g = attribute(
                prompt=prompt.strip(),
                model=rm,
                max_n_logits=3,  
                batch_size=BATCH_SIZE,
                max_feature_nodes=MAX_FEATURE_NODES,
                verbose=False
            )

        # 计算层级L0分析
        l0_per_layer_list = tally_l0_per_layer(g)
        avg_l0, l0_per_layer_dict = tally_l0(g)
        
        result = {
            "idx": idx, 
            "label": label, 
            "score": avg_l0,
            "l0_per_layer": l0_per_layer_list,
            "l0_per_layer_dict": l0_per_layer_dict,
        }
        
        del g
        clear_gpu_cache()
        
        return result

    except torch.cuda.OutOfMemoryError as e:
        print(f"[OOM] idx={idx} label={label} - GPU out of memory, trying cleanup...")
        clear_gpu_cache()
        
        # 尝试使用更小的参数重试
        try:
            with torch.enable_grad():
                g = attribute(
                    prompt=prompt.strip()[:1000],  # 大幅截断
                    model=rm,
                    max_n_logits=1,  # 最小参数
                    batch_size=8,
                    max_feature_nodes=100,
                    verbose=False
                )
            l0_per_layer_list = tally_l0_per_layer(g)
            avg_l0, l0_per_layer_dict = tally_l0(g)
            del g
            clear_gpu_cache()
            
            print(f"[RETRY_OK] idx={idx} recovered with smaller params, score={avg_l0:.3f}")
            return {
                "idx": idx, 
                "label": label, 
                "score": avg_l0,
                "l0_per_layer": l0_per_layer_list,
                "l0_per_layer_dict": l0_per_layer_dict,
                "retry": True
            }
        except Exception as retry_e:
            clear_gpu_cache()
            return {"idx": idx, "label": label, "score": None, "error": f"OOM_retry_failed: {retry_e}"}
            
    except Exception as e:
        clear_gpu_cache()
        return {"idx": idx, "label": label, "score": None, "error": str(e)}

# --------------------------
# Dataset evaluation
# --------------------------
all_results = []

def run_file(path, label):
    print(f"[INFO] Running file: {path} (label={label})")
    processed_count = 0
    
    with open(path, encoding="utf-8") as f:
        for idx, line in enumerate(f):
            try:
                data = json.loads(line)
                prompt = data.get("func") or data.get("text") or ""
                
                # 处理样本
                result = process_single_sample(prompt, idx, label)
                all_results.append(result)
                
                if result.get("score") is not None:
                    print(f"[OK] idx={idx} label={label} score={result['score']:.3f}")
                    # 打印层级信息摘要
                    if result.get("l0_per_layer"):
                        layer_summary = f"layers_active={len(result['l0_per_layer'])}"
                        max_layer_info = max(result['l0_per_layer'], key=lambda x: x['avg_L0_per_pos'], default={})
                        if max_layer_info:
                            layer_summary += f" max_layer={max_layer_info.get('layer', 'N/A')}({max_layer_info.get('avg_L0_per_pos', 0):.2f})"
                        print(f"[LAYER] idx={idx} {layer_summary}")
                    processed_count += 1
                else:
                    print(f"[FAIL] idx={idx} label={label} error={result.get('error', 'unknown')}")
                
                # 每处理10个样本打印一次内存状态
                if (idx + 1) % 10 == 0:
                    print_memory_usage()
                
                sys.stdout.flush()
                
            except Exception as e:
                print(f"[PARSE_FAIL] idx={idx} label={label} parse_error={e}")
                all_results.append({"idx": idx, "label": label, "score": None, "error": f"parse_error: {str(e)}"})
                sys.stdout.flush()
    
    print(f"[INFO] File {path} completed. Processed {processed_count} samples successfully.")


run_file(VUL_PATH, label=1)
clear_gpu_cache()  # 在处理第二个文件之前清理
run_file(NONVUL_PATH, label=0)

# --------------------------
# Evaluation & AUC
# --------------------------
scores = [x["score"] for x in all_results if x["score"] is not None]
labels = [x["label"] for x in all_results if x["score"] is not None]

print(f"[INFO] Total valid samples: {len(scores)}")
print(f"[INFO] Failed samples: {len(all_results) - len(scores)}")

if len(scores) == 0:
    print("[ERROR] No valid scores to compute AUC")
    roc_auc = None
    best_thr, best_stats = None, {}
else:
    roc_auc = roc_auc_score(labels, scores) if len(set(labels)) > 1 else None
    
    thresholds = np.linspace(min(scores), max(scores), 50)
    best_thr, best_stats = None, {}
    best_f1 = -1

    def compute_confusion(y_true, y_pred):
        if len(set(y_pred)) == 1:  
            if y_pred[0] == 1:
                tp = sum(y_true)
                fp = len(y_true) - tp
                tn = fn = 0
            else:
                tn = len(y_true) - sum(y_true)
                fn = sum(y_true)
                tp = fp = 0
            return {"TP": int(tp), "FP": int(fp), "TN": int(tn), "FN": int(fn)}
        else:
            tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
            return {"TP": int(tp), "FP": int(fp), "TN": int(tn), "FN": int(fn)}

    for t in thresholds:
        preds = [1 if s >= t else 0 for s in scores]
        stats = compute_confusion(labels, preds)
        prec = stats["TP"] / (stats["TP"] + stats["FP"] + 1e-6)
        rec = stats["TP"] / (stats["TP"] + stats["FN"] + 1e-6)
        f1 = 2 * prec * rec / (prec + rec + 1e-6)
        if f1 > best_f1:
            best_f1 = f1
            best_thr = t
            best_stats = stats

# --------------------------
# Layer-wise Analysis and Aggregation
# --------------------------
def aggregate_layer_analysis():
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

layer_analysis = aggregate_layer_analysis()

# --------------------------
# Plot Functions
# --------------------------
def plot_aggregated_layer_analysis(layer_analysis, out_path):
    """绘制聚合的层级分析对比图"""
    vul_stats = layer_analysis["vulnerable"]
    nonvul_stats = layer_analysis["non_vulnerable"]
    
    if not vul_stats or not nonvul_stats:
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

def plot_score_distribution(all_results, out_path):
    """绘制L0分数分布图"""
    vul_scores = [r["score"] for r in all_results if r.get("label") == 1 and r.get("score") is not None]
    nonvul_scores = [r["score"] for r in all_results if r.get("label") == 0 and r.get("score") is not None]
    
    if not vul_scores or not nonvul_scores:
        return None
    
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(18, 6))
    
    # 分布直方图
    ax1.hist(vul_scores, bins=30, alpha=0.7, label=f'Vulnerable (n={len(vul_scores)})', color='red', density=True)
    ax1.hist(nonvul_scores, bins=30, alpha=0.7, label=f'Non-vulnerable (n={len(nonvul_scores)})', color='blue', density=True)
    ax1.set_xlabel('L0 Score')
    ax1.set_ylabel('Density')
    ax1.set_title('L0 Score Distribution')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # 箱线图 (修复matplotlib警告)
    ax2.boxplot([vul_scores, nonvul_scores], tick_labels=['Vulnerable', 'Non-vulnerable'])
    ax2.set_ylabel('L0 Score')
    ax2.set_title('L0 Score Box Plot')
    ax2.grid(True, alpha=0.3)
    
    # 散点图（按索引）
    vul_indices = [r["idx"] for r in all_results if r.get("label") == 1 and r.get("score") is not None]
    nonvul_indices = [r["idx"] for r in all_results if r.get("label") == 0 and r.get("score") is not None]
    
    ax3.scatter(vul_indices, vul_scores, alpha=0.6, label='Vulnerable', color='red', s=20)
    ax3.scatter(nonvul_indices, nonvul_scores, alpha=0.6, label='Non-vulnerable', color='blue', s=20)
    ax3.set_xlabel('Sample Index')
    ax3.set_ylabel('L0 Score')
    ax3.set_title('L0 Scores by Sample Index')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches='tight')
    plt.close()
    return out_path

def plot_layer_heatmap(all_results, out_path):
    """绘制每层L0的热力图"""
    # 收集所有样本的层级数据
    vul_layer_data = {}
    nonvul_layer_data = {}
    
    for result in all_results:
        if result.get("l0_per_layer") and result.get("score") is not None:
            layer_dict = {}
            for layer_info in result["l0_per_layer"]:
                layer_dict[layer_info["layer"]] = layer_info["avg_L0_per_pos"]
            
            if result["label"] == 1:
                vul_layer_data[result["idx"]] = layer_dict
            else:
                nonvul_layer_data[result["idx"]] = layer_dict
    
    if not vul_layer_data or not nonvul_layer_data:
        return None
    
    # 找到所有层级
    all_layers = set()
    for data in [vul_layer_data, nonvul_layer_data]:
        for sample_layers in data.values():
            all_layers.update(sample_layers.keys())
    all_layers = sorted(all_layers)
    
    # 构建矩阵
    def build_matrix(layer_data, layers):
        matrix = []
        sample_ids = []
        for sample_id, sample_layers in layer_data.items():
            row = [sample_layers.get(layer, 0) for layer in layers]
            matrix.append(row)
            sample_ids.append(sample_id)
        return np.array(matrix), sample_ids
    
    vul_matrix, vul_ids = build_matrix(vul_layer_data, all_layers)
    nonvul_matrix, nonvul_ids = build_matrix(nonvul_layer_data, all_layers)
    
    # 绘制热力图
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(15, 12))
    
    # 取样本子集以免过于密集
    max_samples = 50
    if len(vul_matrix) > max_samples:
        indices = np.random.choice(len(vul_matrix), max_samples, replace=False)
        vul_matrix_plot = vul_matrix[indices]
    else:
        vul_matrix_plot = vul_matrix
        
    if len(nonvul_matrix) > max_samples:
        indices = np.random.choice(len(nonvul_matrix), max_samples, replace=False)
        nonvul_matrix_plot = nonvul_matrix[indices]
    else:
        nonvul_matrix_plot = nonvul_matrix
    
    # 漏洞样本热力图
    im1 = ax1.imshow(vul_matrix_plot, cmap='Reds', aspect='auto')
    ax1.set_title(f'Vulnerable Samples Layer L0 (n={len(vul_matrix_plot)})')
    ax1.set_xlabel('Layer')
    ax1.set_ylabel('Sample')
    ax1.set_xticks(range(len(all_layers)))
    ax1.set_xticklabels(all_layers)
    plt.colorbar(im1, ax=ax1)
    
    # 非漏洞样本热力图
    im2 = ax2.imshow(nonvul_matrix_plot, cmap='Blues', aspect='auto')
    ax2.set_title(f'Non-vulnerable Samples Layer L0 (n={len(nonvul_matrix_plot)})')
    ax2.set_xlabel('Layer')
    ax2.set_ylabel('Sample')
    ax2.set_xticks(range(len(all_layers)))
    ax2.set_xticklabels(all_layers)
    plt.colorbar(im2, ax=ax2)
    
    # 平均差异
    vul_mean = np.mean(vul_matrix, axis=0)
    nonvul_mean = np.mean(nonvul_matrix, axis=0)
    diff = vul_mean - nonvul_mean
    
    bars = ax3.bar(range(len(all_layers)), diff, 
                   color=['red' if d > 0 else 'blue' for d in diff], alpha=0.7)
    ax3.set_title('Average L0 Difference by Layer (Vulnerable - Non-vulnerable)')
    ax3.set_xlabel('Layer')
    ax3.set_ylabel('L0 Difference')
    ax3.set_xticks(range(len(all_layers)))
    ax3.set_xticklabels(all_layers)
    ax3.axhline(y=0, color='black', linestyle='--', alpha=0.5)
    ax3.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches='tight')
    plt.close()
    return out_path

# --------------------------
# Generate all plots
# --------------------------
print("[INFO] Generating analysis plots...")

# 计算分数分布
vul_scores = [x["score"] for x in all_results if x["label"] == 1 and x["score"] is not None]
nonvul_scores = [x["score"] for x in all_results if x["label"] == 0 and x["score"] is not None]

# 生成所有图表
aggregated_plot = plot_aggregated_layer_analysis(
    layer_analysis, 
    os.path.join(PLOTS_DIR, "aggregated_layer_analysis.png")
)

score_dist_plot = plot_score_distribution(all_results, os.path.join(PLOTS_DIR, "score_distribution.png"))
layer_heatmap_plot = plot_layer_heatmap(all_results, os.path.join(PLOTS_DIR, "layer_heatmap.png"))

print("[INFO] Analysis plots generated.")

# --------------------------
# Output
# --------------------------
roc_path = os.path.join(PLOTS_DIR, "roc_curve.png")
cm_path = os.path.join(PLOTS_DIR, "confusion_text.txt")

if len(set(labels)) > 1 and len(scores) > 0:
    try:
        RocCurveDisplay.from_predictions(labels, scores)
        plt.savefig(roc_path)
        plt.close()
    except Exception as e:
        print(f"[WARN] Could not save ROC curve: {e}")
        roc_path = None
else:
    roc_path = None

with open(cm_path, "w") as f:
    f.write("Confusion Matrix:\n")
    f.write(json.dumps(best_stats, indent=2))

error_types = {}
for result in all_results:
    if result.get("error"):
        error_type = result["error"].split(":")[0] if ":" in result["error"] else result["error"]
        error_types[error_type] = error_types.get(error_type, 0) + 1

# 保存layer analysis摘要
layer_summary_path = os.path.join(PLOTS_DIR, "layer_analysis_summary.txt")
with open(layer_summary_path, "w") as f:
    f.write("=== Layer-wise L0 Analysis Summary ===\n\n")
    f.write(f"Vulnerable samples analyzed: {layer_analysis['sample_counts']['vulnerable']}\n")
    f.write(f"Non-vulnerable samples analyzed: {layer_analysis['sample_counts']['non_vulnerable']}\n\n")
    
    # 基础统计
    if vul_scores and nonvul_scores:
        f.write("=== Score Distribution ===\n")
        f.write(f"Vulnerable L0 scores: mean={np.mean(vul_scores):.3f}±{np.std(vul_scores):.3f}, range=[{min(vul_scores):.3f}, {max(vul_scores):.3f}]\n")
        f.write(f"Non-vulnerable L0 scores: mean={np.mean(nonvul_scores):.3f}±{np.std(nonvul_scores):.3f}, range=[{min(nonvul_scores):.3f}, {max(nonvul_scores):.3f}]\n\n")
    
    f.write("=== Vulnerable Code Layer Patterns ===\n")
    for layer_info in layer_analysis["vulnerable"][:15]:  # Top 15 layers
        f.write(f"Layer {layer_info['layer']:2d}: avg_L0={layer_info['avg_L0_per_pos']:.3f}±{layer_info['std_L0_per_pos']:.3f} (n={layer_info['sample_count']})\n")
    
    f.write("\n=== Non-vulnerable Code Layer Patterns ===\n")
    for layer_info in layer_analysis["non_vulnerable"][:15]:  # Top 15 layers
        f.write(f"Layer {layer_info['layer']:2d}: avg_L0={layer_info['avg_L0_per_pos']:.3f}±{layer_info['std_L0_per_pos']:.3f} (n={layer_info['sample_count']})\n")
    
    # 最大差异层级
    f.write("\n=== Layers with Largest Differences ===\n")
    vul_dict = {d["layer"]: d["avg_L0_per_pos"] for d in layer_analysis["vulnerable"]}
    nonvul_dict = {d["layer"]: d["avg_L0_per_pos"] for d in layer_analysis["non_vulnerable"]}
    common_layers = set(vul_dict.keys()) & set(nonvul_dict.keys())
    if common_layers:
        diffs = [(layer, vul_dict[layer] - nonvul_dict[layer]) for layer in common_layers]
        diffs.sort(key=lambda x: abs(x[1]), reverse=True)
        f.write("Top 10 layers by absolute difference:\n")
        for layer, diff in diffs[:10]:
            f.write(f"Layer {layer:2d}: diff={diff:+.3f} (vul={vul_dict[layer]:.3f}, nonvul={nonvul_dict[layer]:.3f})\n")

result = {
    "timestamp": ts,
    "threshold": best_thr,
    "auc": roc_auc,
    "confusion": best_stats,
    "results": all_results,
    "layer_analysis": layer_analysis,  # 层级分析
    "statistics": {
        "total_samples": len(all_results),
        "successful_samples": len(scores),
        "failed_samples": len(all_results) - len(scores),
        "error_breakdown": error_types,
        "layer_analysis_samples": {
            "vulnerable_analyzed": layer_analysis['sample_counts']['vulnerable'],
            "non_vulnerable_analyzed": layer_analysis['sample_counts']['non_vulnerable']
        }
    },
    "paths": {
        "log_file": LOG_FILE,
        "json_file": OUT_JSON,
        "roc_plot": roc_path,
        "confusion_text": cm_path,
        "aggregated_layer_plot": aggregated_plot,  # 聚合层级图
        "score_distribution_plot": score_dist_plot,  # 分数分布图
        "layer_heatmap_plot": layer_heatmap_plot,  # 层级热力图
        "layer_summary": layer_summary_path  # 层级摘要
    }
}

with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(result, f, indent=2, ensure_ascii=False)

print(f"[DONE] Results saved to {OUT_JSON}")
print(f"[STATS] Success rate: {len(scores)}/{len(all_results)} ({100*len(scores)/len(all_results):.1f}%)")
if roc_auc is not None:
    print(f"[STATS] ROC AUC: {roc_auc:.4f}")

# 打印层级分析摘要
print(f"[LAYER_STATS] Analyzed vulnerable samples: {layer_analysis['sample_counts']['vulnerable']}")
print(f"[LAYER_STATS] Analyzed non-vulnerable samples: {layer_analysis['sample_counts']['non_vulnerable']}")
if vul_scores and nonvul_scores:
    print(f"[SCORE_STATS] Vulnerable mean L0: {np.mean(vul_scores):.3f}±{np.std(vul_scores):.3f}")
    print(f"[SCORE_STATS] Non-vulnerable mean L0: {np.mean(nonvul_scores):.3f}±{np.std(nonvul_scores):.3f}")
if aggregated_plot:
    print(f"[LAYER_PLOTS] Aggregated layer analysis saved to: {aggregated_plot}")
if score_dist_plot:
    print(f"[SUMMARY_PLOTS] Score distribution plot saved to: {score_dist_plot}")
if layer_heatmap_plot:
    print(f"[SUMMARY_PLOTS] Layer heatmap saved to: {layer_heatmap_plot}")
sys.stdout.flush()

clear_gpu_cache()
log_fp.close()