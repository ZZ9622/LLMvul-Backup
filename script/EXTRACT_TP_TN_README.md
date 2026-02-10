# TP & TN 样本提取工具

## 功能说明

`extract_tp_tn.py` 脚本从 `all_predictions.txt` 中提取所有**正确预测**的样本（TP 和 TN），并生成新的 JSONL 文件。

### 定义

- **TP (True Positive)**: 真实标签是 `vul`，预测标签也是 `vul` ✅
- **TN (True Negative)**: 真实标签是 `nonvul`，预测标签也是 `nonvul` ✅

## 使用方法

```bash
cd /home/chun7871/lu2025-17-14/chun7871/script
python extract_tp_tn.py
```

## 输出文件

### 1. `tp_tn_samples.jsonl` (561KB, 305 行)

包含所有 TP 和 TN 样本的 JSONL 文件，每行一个样本。

**格式**：原始 JSONL 的所有字段 + 新增字段 `prediction_type`

```json
{
  "idx": 194998,
  "project": "tensorflow",
  "commit_id": "240655511cd3e701155f944a972db71b6c0b1bb6",
  "target": 1,
  "func": "...",
  "cwe": ["CWE-617"],
  "cve": "CVE-2022-23581",
  "prediction_type": "TP"  // 新增字段: "TP" 或 "TN"
}
```

**样本分布**：
- TP 样本: **83 个** (35.2% of VUL samples)
- TN 样本: **222 个** (94.1% of NONVUL samples)
- 总计: **305 个**

### 2. `tp_tn_samples_stats.txt` (632 字节)

统计报告文件，包含：
- 混淆矩阵
- 性能指标（Accuracy, Precision, Recall, F1 Score）

## 统计结果

```
总样本数: 472
  - VUL 样本: 236
  - NONVUL 样本: 236

混淆矩阵:
  - TP (True Positive):   83 / 236 =  35.2%
  - TN (True Negative):  222 / 236 =  94.1%
  - FP (False Positive):  14 / 236 =   5.9%
  - FN (False Negative): 153 / 236 =  64.8%

性能指标:
  - Accuracy:   64.6%
  - Precision:  85.6%
  - Recall:     35.2%
  - F1 Score:   49.8%
```

## 关键发现

1. **模型在安全代码上表现优秀**: TN 率高达 94.1%，说明模型很少将安全代码误判为漏洞
2. **模型在漏洞代码上表现较弱**: TP 率仅 35.2%，说明模型漏掉了大量真实漏洞（FN 率 64.8%）
3. **高精度，低召回**: Precision 85.6%，但 Recall 仅 35.2%
4. **保守策略**: 模型倾向于保守判断，宁可漏报（FN）也不误报（FP）

## 应用场景

提取的 TP & TN 样本可用于：

1. **Circuit 可视化**: 选择高质量的正确预测样本进行深度分析
2. **特征分析**: 研究模型在正确预测时激活了哪些特征
3. **对比研究**: 比较 TP vs TN 的 circuit 差异
4. **模型改进**: 分析 TP 样本的共同特征，指导模型优化

## 脚本逻辑

```python
# 1. 加载原始 JSONL 文件（primevul236.jsonl + primenonvul236.jsonl）
original_samples = load_original_samples()

# 2. 解析 all_predictions.txt，提取 idx 和预测结果
tp_indices, tn_indices = parse_predictions()

# 3. 根据 idx 查找原始样本，添加 prediction_type 字段
generate_jsonl(tp_indices, tn_indices, original_samples)

# 4. 生成统计报告
generate_summary_stats(...)
```

## 验证

```bash
# 查看文件大小
ls -lh /home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples*

# 统计总行数
wc -l /home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples.jsonl
# 输出: 305

# 统计 TP 数量
grep -c '"prediction_type": "TP"' /home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples.jsonl
# 输出: 83

# 统计 TN 数量
grep -c '"prediction_type": "TN"' /home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples.jsonl
# 输出: 222

# 查看第一个样本
head -1 /home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples.jsonl | python -m json.tool
```

## 后续使用示例

### 1. 读取 TP & TN 样本

```python
import json

tp_samples = []
tn_samples = []

with open('/home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples.jsonl', 'r') as f:
    for line in f:
        sample = json.loads(line)
        if sample['prediction_type'] == 'TP':
            tp_samples.append(sample)
        else:
            tn_samples.append(sample)

print(f"加载了 {len(tp_samples)} 个 TP 样本")
print(f"加载了 {len(tn_samples)} 个 TN 样本")
```

### 2. 选择特定样本进行 Circuit 可视化

```python
# 选择前 5 个 TP 样本的 idx
tp_ids = [s['idx'] for s in tp_samples[:5]]
print(f"选中的 TP 样本 IDs: {tp_ids}")

# 在 circuitplot.py 中设置 TARGET_IDS
# TARGET_IDS = tp_ids
```

### 3. 分析 TP vs TN 的代码特征

```python
# 统计 CWE 分布
from collections import Counter

tp_cwes = []
for sample in tp_samples:
    tp_cwes.extend(sample.get('cwe', []))

cwe_counts = Counter(tp_cwes)
print("TP 样本中最常见的 CWE:")
for cwe, count in cwe_counts.most_common(10):
    print(f"  {cwe}: {count}")
```

## 文件路径

- 输入文件:
  - `/home/chun7871/lu2025-17-14/chun7871/data/all_predictions.txt`
  - `/home/chun7871/lu2025-17-14/chun7871/data/primevul236.jsonl`
  - `/home/chun7871/lu2025-17-14/chun7871/data/primenonvul236.jsonl`

- 输出文件:
  - `/home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples.jsonl`
  - `/home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples_stats.txt`

## 注意事项

1. 脚本假设 `all_predictions.txt` 格式为标准格式（包含 `idx=XXXXX`）
2. 如果某个 idx 在原始 JSONL 中找不到，会打印警告但继续处理
3. 输出的 JSONL 文件保留了原始样本的所有字段，只新增了 `prediction_type` 字段

