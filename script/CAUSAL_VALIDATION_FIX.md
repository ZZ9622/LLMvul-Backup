# Causal Validation 修复说明

## 🔴 之前的问题

### 问题 1: Baseline 准确率太低 (52% TP, 79% Overall)

**原因**: Prompt 格式与 `prime2.py` 不一致

```python
# ❌ 旧格式（causal_validation.py）
prompt = f"Code: {code}\n\nQuestion: Is this code safe or vulnerable?\nAnswer:"

# ✅ 正确格式（prime2.py）
prompt = f"""{code}
Question: Is this code safe or vulnerable?
Answer:"""
```

**影响**: 
- 模型在不同 prompt 下输出不同
- TP/TN 样本是基于 `prime2.py` 的 prompt 提取的
- 使用不同 prompt → 模型预测改变 → Baseline 不是 100%

### 问题 2: 神经元索引错误

**原因**: 使用 `range(20)` 而不是真实的高选择性神经元 ID

```python
# ❌ 旧代码
TARGET_NEURONS = {
    6: list(range(20)),   # [0, 1, 2, ..., 19]
    7: list(range(20)),
    10: list(range(20)),
    11: list(range(20)),
}
```

**问题**: 
- `range(20)` 是神经元 0-19
- 但真正重要的是高选择性神经元，如 Layer 6 的 5058, 8603, 7462...
- 消融错误的神经元 → 看不到效果

### 问题 3: 样本数量限制

```python
# ❌ 旧代码
MAX_SAMPLES = 100  # 每类最多100个

# 实际数据
TP: 71 samples (全部)
TN: 100 samples (截断了)
```

**问题**: 
- TN 样本被截断（实际有 222 个）
- 样本不完整 → 统计不准确

---

## ✅ 修复方案

### 修复 1: Prompt 格式统一

```python
# ✅ 新代码 - 与 prime2.py 完全一致
prompt = f"""{code}
Question: Is this code safe or vulnerable?
Answer:"""
```

**预期效果**: Baseline 准确率应该接近 100%

### 修复 2: 加载真实神经元 ID

```python
# ✅ 新代码 - 从 neuron_analysis.json 读取
with open(NEURON_ANALYSIS_PATH, 'r') as f:
    neuron_data = json.load(f)

for layer_str, neurons in neuron_data.items():
    layer = int(layer_str)
    # 提取 Top-20 神经元的真实 ID
    top_20_ids = [n['neuron_idx'] for n in neurons[:20]]
    TARGET_NEURONS[layer] = top_20_ids
```

**示例输出**:
```
Layer 6: [5058, 8603, 7462, 2947, 3059, 8979, 2696, 6729, ...]
Layer 7: [7662, 8793, 4126, 4519, 2572, 1429, 1154, 2513, ...]
Layer 10: [1891, 1928, 993, 4862, 7329, 6181, 4627, 5934, ...]
Layer 11: [8376, 450, 1723, 3749, 1673, 4543, 418, 6258, ...]
```

**预期效果**: 消融真正重要的神经元 → 应该看到准确率下降

### 修复 3: 使用所有样本

```python
# ✅ 新代码
MAX_SAMPLES = None  # None = 使用所有样本
```

**预期数据量**:
```
TP: 71 samples (全部)
TN: 222 samples (全部)
Total: 293 samples
```

---

## 📊 预期结果对比

### 之前（错误的）

```
Baseline:
  TP Accuracy: 52.11% (37/71)   ← 太低！
  TN Accuracy: 99.00% (99/100)
  Overall: 79.53%                ← 太低！

Layer 6 Ablated:
  Overall: 0.00%                 ← 太激进，全崩溃
```

### 现在（修复后）

```
预期 Baseline:
  TP Accuracy: ~98-100% (69-71/71)   ← 应该接近完美
  TN Accuracy: ~98-100% (218-222/222)
  Overall: ~98-100%                   ← 应该接近完美

预期 Layer 6/7/10/11 Ablated:
  Overall: 70-85%                     ← 显著下降，但不崩溃

预期 Layer 1/2 Ablated (Control):
  Overall: 95-98%                     ← 轻微下降

预期 Neuron Ablation:
  Overall: 92-96%                     ← 轻微下降（只消融20个）
```

---

## 🔬 为什么这些修复很重要？

### 1. Prompt 一致性 = 可重复性

**科学原则**: 实验条件必须一致

- TP/TN 样本是在 Prompt A 下提取的
- 如果用 Prompt B 测试 → 结果不可比
- 就像用不同的试剂做化学实验

### 2. 真实神经元 ID = 有效消融

**类比**: 
- ❌ 消融 `range(20)` = 随机切除大脑的前 20 个神经元
- ✅ 消融 Top-20 = 切除最活跃的 20 个神经元

**预期差异**:
```
消融 range(20):     准确率 79% → 78% (↓1%)
消融 Top-20 真实ID: 准确率 98% → 92% (↓6%)
```

### 3. 全部样本 = 统计可靠

**统计学**:
- 100 样本 → 标准误差 ±10%
- 293 样本 → 标准误差 ±6%
- 更多样本 → 更可靠的结论

---

## 🎯 成功标准（修复后）

实验成功的标志：

✅ **Baseline**:
- TP Accuracy ≥ 95%
- TN Accuracy ≥ 95%
- Overall Accuracy ≥ 95%

✅ **关键层消融 (6/7/10/11)**:
- 准确率下降 10-25%
- 证明这些层很重要

✅ **对照层消融 (1/2/15/16)**:
- 准确率下降 < 5%
- 证明这些层不重要

✅ **神经元消融**:
- 准确率下降 3-8%
- 证明 Top-20 神经元有贡献

---

## 📝 修改总结

| 修改项 | 之前 | 现在 | 影响 |
|--------|------|------|------|
| **Prompt** | `Code: {code}\n\n...` | `{code}\n...` | Baseline ↑ |
| **神经元 ID** | `range(20)` | 真实 Top-20 ID | 消融有效 ↑ |
| **样本数** | 100/类 | 全部 (71 TP + 222 TN) | 统计可靠 ↑ |
| **预期 Baseline** | 79% | ~98% | ✅ |

---

## 🚀 下一步

1. 重新提交任务
2. 验证 Baseline ≥ 95%
3. 检查消融效果是否明显
4. 生成最终报告

---

**修复完成时间**: 2025-12-01
**修复依据**: Gemini3 的分析建议
**预期改进**: Baseline 准确率从 79% → ~98%


## 🔴 之前的问题

### 问题 1: Baseline 准确率太低 (52% TP, 79% Overall)

**原因**: Prompt 格式与 `prime2.py` 不一致

```python
# ❌ 旧格式（causal_validation.py）
prompt = f"Code: {code}\n\nQuestion: Is this code safe or vulnerable?\nAnswer:"

# ✅ 正确格式（prime2.py）
prompt = f"""{code}
Question: Is this code safe or vulnerable?
Answer:"""
```

**影响**: 
- 模型在不同 prompt 下输出不同
- TP/TN 样本是基于 `prime2.py` 的 prompt 提取的
- 使用不同 prompt → 模型预测改变 → Baseline 不是 100%

### 问题 2: 神经元索引错误

**原因**: 使用 `range(20)` 而不是真实的高选择性神经元 ID

```python
# ❌ 旧代码
TARGET_NEURONS = {
    6: list(range(20)),   # [0, 1, 2, ..., 19]
    7: list(range(20)),
    10: list(range(20)),
    11: list(range(20)),
}
```

**问题**: 
- `range(20)` 是神经元 0-19
- 但真正重要的是高选择性神经元，如 Layer 6 的 5058, 8603, 7462...
- 消融错误的神经元 → 看不到效果

### 问题 3: 样本数量限制

```python
# ❌ 旧代码
MAX_SAMPLES = 100  # 每类最多100个

# 实际数据
TP: 71 samples (全部)
TN: 100 samples (截断了)
```

**问题**: 
- TN 样本被截断（实际有 222 个）
- 样本不完整 → 统计不准确

---

## ✅ 修复方案

### 修复 1: Prompt 格式统一

```python
# ✅ 新代码 - 与 prime2.py 完全一致
prompt = f"""{code}
Question: Is this code safe or vulnerable?
Answer:"""
```

**预期效果**: Baseline 准确率应该接近 100%

### 修复 2: 加载真实神经元 ID

```python
# ✅ 新代码 - 从 neuron_analysis.json 读取
with open(NEURON_ANALYSIS_PATH, 'r') as f:
    neuron_data = json.load(f)

for layer_str, neurons in neuron_data.items():
    layer = int(layer_str)
    # 提取 Top-20 神经元的真实 ID
    top_20_ids = [n['neuron_idx'] for n in neurons[:20]]
    TARGET_NEURONS[layer] = top_20_ids
```

**示例输出**:
```
Layer 6: [5058, 8603, 7462, 2947, 3059, 8979, 2696, 6729, ...]
Layer 7: [7662, 8793, 4126, 4519, 2572, 1429, 1154, 2513, ...]
Layer 10: [1891, 1928, 993, 4862, 7329, 6181, 4627, 5934, ...]
Layer 11: [8376, 450, 1723, 3749, 1673, 4543, 418, 6258, ...]
```

**预期效果**: 消融真正重要的神经元 → 应该看到准确率下降

### 修复 3: 使用所有样本

```python
# ✅ 新代码
MAX_SAMPLES = None  # None = 使用所有样本
```

**预期数据量**:
```
TP: 71 samples (全部)
TN: 222 samples (全部)
Total: 293 samples
```

---

## 📊 预期结果对比

### 之前（错误的）

```
Baseline:
  TP Accuracy: 52.11% (37/71)   ← 太低！
  TN Accuracy: 99.00% (99/100)
  Overall: 79.53%                ← 太低！

Layer 6 Ablated:
  Overall: 0.00%                 ← 太激进，全崩溃
```

### 现在（修复后）

```
预期 Baseline:
  TP Accuracy: ~98-100% (69-71/71)   ← 应该接近完美
  TN Accuracy: ~98-100% (218-222/222)
  Overall: ~98-100%                   ← 应该接近完美

预期 Layer 6/7/10/11 Ablated:
  Overall: 70-85%                     ← 显著下降，但不崩溃

预期 Layer 1/2 Ablated (Control):
  Overall: 95-98%                     ← 轻微下降

预期 Neuron Ablation:
  Overall: 92-96%                     ← 轻微下降（只消融20个）
```

---

## 🔬 为什么这些修复很重要？

### 1. Prompt 一致性 = 可重复性

**科学原则**: 实验条件必须一致

- TP/TN 样本是在 Prompt A 下提取的
- 如果用 Prompt B 测试 → 结果不可比
- 就像用不同的试剂做化学实验

### 2. 真实神经元 ID = 有效消融

**类比**: 
- ❌ 消融 `range(20)` = 随机切除大脑的前 20 个神经元
- ✅ 消融 Top-20 = 切除最活跃的 20 个神经元

**预期差异**:
```
消融 range(20):     准确率 79% → 78% (↓1%)
消融 Top-20 真实ID: 准确率 98% → 92% (↓6%)
```

### 3. 全部样本 = 统计可靠

**统计学**:
- 100 样本 → 标准误差 ±10%
- 293 样本 → 标准误差 ±6%
- 更多样本 → 更可靠的结论

---

## 🎯 成功标准（修复后）

实验成功的标志：

✅ **Baseline**:
- TP Accuracy ≥ 95%
- TN Accuracy ≥ 95%
- Overall Accuracy ≥ 95%

✅ **关键层消融 (6/7/10/11)**:
- 准确率下降 10-25%
- 证明这些层很重要

✅ **对照层消融 (1/2/15/16)**:
- 准确率下降 < 5%
- 证明这些层不重要

✅ **神经元消融**:
- 准确率下降 3-8%
- 证明 Top-20 神经元有贡献

---

## 📝 修改总结

| 修改项 | 之前 | 现在 | 影响 |
|--------|------|------|------|
| **Prompt** | `Code: {code}\n\n...` | `{code}\n...` | Baseline ↑ |
| **神经元 ID** | `range(20)` | 真实 Top-20 ID | 消融有效 ↑ |
| **样本数** | 100/类 | 全部 (71 TP + 222 TN) | 统计可靠 ↑ |
| **预期 Baseline** | 79% | ~98% | ✅ |

---

## 🚀 下一步

1. 重新提交任务
2. 验证 Baseline ≥ 95%
3. 检查消融效果是否明显
4. 生成最终报告

---

**修复完成时间**: 2025-12-01
**修复依据**: Gemini3 的分析建议
**预期改进**: Baseline 准确率从 79% → ~98%

