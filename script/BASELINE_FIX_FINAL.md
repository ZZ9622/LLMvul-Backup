# Causal Validation Baseline 准确率修复 - 最终版本

## 问题描述

在修复了 prompt 格式后，baseline 准确率仍然只有 75.41%，远低于预期的 100%。

```
Baseline:
  TP Accuracy: 44.58% (37/83)
  TN Accuracy: 86.94% (193/222)
  Overall Accuracy: 75.41%
```

## 根本原因分析

通过对比 `prime.py` 和 `causal_validation.py`，发现了两个关键差异：

### 1. **生成长度不一致** ⚠️ 最关键

- **prime.py**: `max_new_tokens=200`
- **causal_validation.py**: `max_new_tokens=10` ❌

**影响**：
- 10 个 token 太短，模型无法完整生成答案
- 答案被截断，导致 `extract_label` 无法正确识别
- 例如：模型可能只生成 "It is sa..." 就被截断，无法完成 "safe"

### 2. **标签提取函数不一致**

- **prime.py**: 使用 `extract_label()` - 复杂的多优先级匹配逻辑
- **causal_validation.py**: 使用 `extract_label_simple()` - 简化版本 ❌

**影响**：
- `extract_label()` 有更多的 fallback 策略
- 可以处理各种边缘情况（代码续写、问题回显等）
- `extract_label_simple()` 可能无法识别某些模糊的答案格式

## 修复方案

### 修复 1：统一生成长度

```python
# 修改前
max_new_tokens=10,

# 修改后
max_new_tokens=200,
```

### 修复 2：使用完整的标签提取函数

将 `prime.py` 的完整 `extract_label()` 函数复制到 `causal_validation.py`，并替换所有 `extract_label_simple()` 调用。

## 预期结果

修复后，baseline 准确率应该达到：
- **TP Accuracy**: 接近 100% (83/83)
- **TN Accuracy**: 接近 100% (222/222)
- **Overall Accuracy**: 接近 100%

因为 `tp_tn_samples.jsonl` 中的样本都是从 `all_predictions.txt` 中提取的**正确预测样本**，使用相同的：
- Prompt 格式 ✓
- 生成长度 ✓ (现已修复)
- 标签提取逻辑 ✓ (现已修复)

应该能够 100% 复现原始预测结果。

## 提交信息

- **Job ID**: 1776993
- **修复时间**: 2025-12-01 21:10
- **修复文件**: `/home/chun7871/lu2025-17-14/chun7871/script/causal_validation.py`

## 经验教训

在进行因果干预实验时，**baseline 的一致性至关重要**：

1. ✅ **Prompt 格式必须完全一致**（包括空格、换行）
2. ✅ **生成参数必须完全一致**（max_new_tokens, temperature, top_p 等）
3. ✅ **后处理逻辑必须完全一致**（标签提取、文本清理等）
4. ✅ **数据来源必须一致**（使用同一次预测的结果）

任何一个环节的不一致都会导致 baseline 准确率下降，从而影响消融实验的可解释性。

