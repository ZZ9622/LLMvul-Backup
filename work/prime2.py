# primevul_eval_all.py (内存优化版本)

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
VUL_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/primevul1.jsonl"
NONVUL_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/primenonvul1_500.jsonl"
OUT_JSON = f"/home/chun7871/lu2025-17-14/chun7871/analysis/primevul_results_{ts}.json"
LOG_DIR = "/home/chun7871/lu2025-17-14/chun7871/log"
PLOTS_DIR_BASE = "/home/chun7871/lu2025-17-14/chun7871/analysis/plots"
PLOTS_DIR = os.path.join(PLOTS_DIR_BASE, ts)
MODEL_PATH = "/home/chun7871/gemma"
DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

# 内存管理配置
MAX_LENGTH = 4096  # 减少最大长度
BATCH_SIZE = 32    # 减少批次大小
MAX_FEATURE_NODES = 300  # 减少特征节点数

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

# --------------------------
# 内存管理函数
# --------------------------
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
# 使用更小的精度以节省内存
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
# L0 utils
# --------------------------
def extract_feature_info(feature):
    try:
        layer, pos = int(feature[0]), int(feature[1])
        return layer, pos
    except:
        return None, None

def tally_l0(graph):
    l0_per_layer = {}
    positions = set()
    for f in getattr(graph, 'active_features', []):
        layer, pos = extract_feature_info(f)
        if layer is not None:
            l0_per_layer[layer] = l0_per_layer.get(layer, 0) + 1
        if pos is not None:
            positions.add(pos)
    denom = max(len(positions), 1)
    avg_l0 = sum(l0_per_layer.values()) / denom
    return avg_l0, l0_per_layer

# --------------------------
# 安全处理单个样本
# --------------------------
def process_single_sample(prompt, idx, label):
    """安全处理单个样本，包含内存管理"""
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
            # 使用更保守的参数
            g = attribute(
                prompt=prompt.strip(),
                model=rm,
                max_n_logits=3,  # 减少从5到3
                batch_size=BATCH_SIZE,
                max_feature_nodes=MAX_FEATURE_NODES,
                verbose=False
            )

        avg_l0, _ = tally_l0(g)
        
        # 手动清理图对象
        del g
        clear_gpu_cache()
        
        return {"idx": idx, "label": label, "score": avg_l0}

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
            avg_l0, _ = tally_l0(g)
            del g
            clear_gpu_cache()
            print(f"[RETRY_OK] idx={idx} recovered with smaller params, score={avg_l0:.3f}")
            return {"idx": idx, "label": label, "score": avg_l0}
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

# 运行评估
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
        if len(set(y_pred)) == 1:  # 如果预测全是同一类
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

# 统计失败原因
error_types = {}
for result in all_results:
    if result.get("error"):
        error_type = result["error"].split(":")[0] if ":" in result["error"] else result["error"]
        error_types[error_type] = error_types.get(error_type, 0) + 1

result = {
    "timestamp": ts,
    "threshold": best_thr,
    "auc": roc_auc,
    "confusion": best_stats,
    "results": all_results,
    "statistics": {
        "total_samples": len(all_results),
        "successful_samples": len(scores),
        "failed_samples": len(all_results) - len(scores),
        "error_breakdown": error_types
    },
    "paths": {
        "log_file": LOG_FILE,
        "json_file": OUT_JSON,
        "roc_plot": roc_path,
        "confusion_text": cm_path
    }
}

with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(result, f, indent=2, ensure_ascii=False)

print(f"[DONE] Results saved to {OUT_JSON}")
print(f"[STATS] Success rate: {len(scores)}/{len(all_results)} ({100*len(scores)/len(all_results):.1f}%)")
if roc_auc is not None:
    print(f"[STATS] ROC AUC: {roc_auc:.4f}")
sys.stdout.flush()

# 最终清理
clear_gpu_cache()
log_fp.close()