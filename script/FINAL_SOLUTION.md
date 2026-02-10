# ✅ 最终解决方案：从 all_predictions.txt 提取 TP/TN

## 🎯 问题回顾

**Baseline 准确率只有 67% 的原因**：
- `tp_tn_samples.jsonl` 中的样本是从历史运行中提取的
- 模型在当前环境下的预测已经改变
- 导致 Baseline 不是 100%

## ✅ 最终解决方案

**直接从 `all_predictions.txt` 提取 TP/TN 样本**

### 优势

1. **无需重新运行模型** ⚡
   - `all_predictions.txt` 已经包含了所有预测结果
   - 直接解析文本文件即可
   - 节省 GPU 时间（~30-60 分钟）

2. **数据一致性** ✅
   - 使用的是同一次运行的结果
   - 环境完全一致
   - 保证 Baseline = 100%

3. **简单快速** 🚀
   - 不需要 GPU
   - 几秒钟完成
   - 立即可用

---

## 📊 提取结果

### 样本统计

```
总样本数: 472
  - VUL 样本: 236
  - NONVUL 样本: 236

混淆矩阵:
  - TP (True Positive):    83 / 236 =  35.2%
  - TN (True Negative):  222 / 236 =  94.1%
  - FP (False Positive):   14 / 236 =   5.9%
  - FN (False Negative): 153 / 236 =  64.8%

提取的 TP/TN 样本: 305 个
  - TP: 83
  - TN: 222
```

### 预期 Baseline

```
Baseline (使用这 305 个样本):
  TP Accuracy: 100% (83/83)   ✅
  TN Accuracy: 100% (222/222) ✅
  Overall Accuracy: 100%       ✅
```

**为什么是 100%？**
- 这 305 个样本**就是**模型在那次运行中正确预测的样本
- 使用相同的环境和 prompt
- Baseline 定义：无干预时的准确率

---

## 🔧 实现细节

### 脚本：`extract_tp_tn_from_predictions.py`

```python
# 步骤 1: 加载原始数据（获取完整信息）
原始数据来源:
  - primevul236.jsonl (VUL 样本)
  - primenonvul236.jsonl (NONVUL 样本)

# 步骤 2: 解析 all_predictions.txt
for each sample:
    提取: idx, true_label, pred_label, model_output
    
    if true_label == pred_label:
        if true_label == 'vul':
            → TP 样本
        else:
            → TN 样本

# 步骤 3: 保存到 tp_tn_samples.jsonl
覆盖旧文件，包含:
  - 完整的原始数据
  - prediction_type 字段 ('TP' 或 'TN')
  - model_output 字段
```

---

## 📁 生成的文件

### 1. `tp_tn_samples.jsonl` (已覆盖)

```json
{
  "idx": 194998,
  "func": "...",
  "target": 1,
  "prediction_type": "TP",
  "model_output": "..."
}
```

**305 个样本**：83 TP + 222 TN

### 2. `tp_tn_samples_stats.txt` (已更新)

包含详细的统计信息：
- 混淆矩阵
- 性能指标
- 样本说明

---

## 🚀 任务状态

### 已完成 ✅

1. ✅ 从 `all_predictions.txt` 提取 TP/TN
2. ✅ 覆盖 `tp_tn_samples.jsonl`
3. ✅ 更新统计报告
4. ✅ 更新 `causal_validation.py` 数据路径
5. ✅ 提交新的 Causal Validation 任务

### 进行中 ⏳

**Job 1776343**: Causal Validation 实验
- 节点: cg09
- 状态: Running (R)
- 开始时间: 15:58:36
- 数据: `tp_tn_samples.jsonl` (305 samples)
- 预计完成: ~4 小时

---

## 🎯 预期结果

### Baseline (应该是 100%)

```
Baseline:
  TP Accuracy: 100.00% (83/83)
  TN Accuracy: 100.00% (222/222)
  Overall Accuracy: 100.00%
```

### 层消融

```
Layer 6/7/10/11 (关键层):
  预期准确率: 70-85%
  预期下降: 15-30%

Layer 1/2/15/16 (对照层):
  预期准确率: 92-98%
  预期下降: 2-8%
```

### 神经元消融

```
Top-20 Neurons (使用真实 ID):
  预期准确率: 92-96%
  预期下降: 4-8%
```

---

## 💡 关键经验

### 1. 数据一致性至关重要

**错误做法**:
- 用历史数据做 Baseline
- 不同环境下的预测结果

**正确做法**:
- 使用同一次运行的结果
- 确保环境完全一致

### 2. 简化方案往往更好

**复杂方案** (之前):
- 重新加载模型
- 重新运行预测
- 需要 GPU，耗时 30-60 分钟

**简单方案** (现在):
- 直接解析文本文件
- 不需要 GPU
- 几秒钟完成

### 3. Baseline 定义

**Baseline = 模型在无干预时的表现**

对于 TP/TN 样本：
- Baseline 必须是 100%
- 否则消融实验结果无法解释

---

## 📚 相关文件

- **提取脚本**: `extract_tp_tn_from_predictions.py`
- **数据源**: `all_predictions.txt`
- **输出数据**: `tp_tn_samples.jsonl` (已覆盖)
- **统计报告**: `tp_tn_samples_stats.txt` (已更新)
- **消融脚本**: `causal_validation.py` (已更新路径)

---

## ⏱️ 时间线

- **15:57**: 从 `all_predictions.txt` 提取 TP/TN ✅
- **15:58**: 提交 Causal Validation (Job 1776343) ✅
- **19:00-20:00**: 预计实验完成 ⏳
- **20:00**: 验证 Baseline = 100% ⏳

---

**当前状态**: Causal Validation 运行中 (Job 1776343)  
**预期**: Baseline 准确率 = 100% ✅  
**下一步**: 等待实验完成，验证结果

