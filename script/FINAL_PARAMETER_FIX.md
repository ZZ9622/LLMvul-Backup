# Causal Validation 最终参数修复

## 问题诊断

即使在修复了 prompt 格式和标签提取函数后，baseline TP 准确率仍然只有 **45%**，远低于预期的 100%。

## 根本原因

通过仔细对比 `prime.py` 和 `causal_validation.py`，发现了以下**关键参数差异**：

### 1. **生成长度不一致** ⚠️ 最关键

| 参数 | prime.py | causal_validation.py (修复前) |
|------|----------|------------------------------|
| `max_new_tokens` | **200** | **50** ❌ |

**影响**：
- 50 tokens 可能不足以让模型完整生成答案，尤其是当模型倾向于先续写代码时
- `prime.py` 使用 200 tokens 是为了给模型足够的空间：
  1. 续写一些代码（模型的自然倾向）
  2. 然后回答问题
- 如果截断过早，可能会：
  - 只捕获到代码续写部分
  - 错过真正的答案部分
  - 导致 `extract_label` 无法正确识别

### 2. **Tokenizer 参数细微差异**

| 参数 | prime.py | causal_validation.py (修复前) |
|------|----------|------------------------------|
| `padding` | `True` (批处理) | 未指定 ❌ |
| tensor 移动 | 分步：`to(DEVICE, non_blocking=True)` | 一步：`.to(DEVICE)` |

虽然这些差异影响较小，但为了**完全一致性**，也需要修复。

## 修复方案

### 修复 1：统一生成长度

```python
# 添加常量定义
MAX_NEW_TOKENS = 200  # 与 prime.py 一致

# 修改 generate 调用
output_ids = rm.generate(
    input_ids,
    max_new_tokens=MAX_NEW_TOKENS,  # 从 50 改为 200
    do_sample=False,
    verbose=False
)
```

### 修复 2：统一 Tokenizer 参数

```python
# 修改前
inputs = tokenizer(
    sample['prompt'],
    return_tensors='pt',
    truncation=True,
    max_length=MAX_SEQ_LENGTH
).to(DEVICE)

# 修改后（与 prime.py 一致）
inputs = tokenizer(
    sample['prompt'],
    return_tensors='pt',
    truncation=True,
    max_length=MAX_SEQ_LENGTH,
    padding=False  # 单样本不需要 padding
)

input_ids = inputs['input_ids'].to(DEVICE)
```

## 完整的一致性检查清单

为了确保 baseline 100% 准确率，以下所有方面必须与 `prime.py` **完全一致**：

- [x] **Prompt 格式**
  ```python
  prompt = f"""Code: {code}

Question: Is this code safe or vulnerable?
Answer:"""
  ```

- [x] **Tokenizer 参数**
  - `return_tensors='pt'`
  - `truncation=True`
  - `max_length=512`
  - `padding=False` (单样本)

- [x] **生成参数**
  - `max_new_tokens=200` ✅ 现已修复
  - `do_sample=False`
  - `verbose=False`

- [x] **标签提取函数**
  - 使用完整的 `extract_label()` 函数（与 prime.py 完全相同）

- [x] **数据来源**
  - 使用从 `all_predictions.txt` 提取的 TP/TN 样本

## 预期结果

修复后，baseline 准确率应该达到：

- **TP Accuracy**: ~100% (83/83)
- **TN Accuracy**: ~100% (222/222)
- **Overall Accuracy**: ~100%

因为：
1. ✅ 使用相同的 prompt 格式
2. ✅ 使用相同的生成长度（200 tokens）
3. ✅ 使用相同的标签提取逻辑
4. ✅ 使用相同的数据源（`all_predictions.txt` 中的正确预测样本）

所有条件都与生成 `all_predictions.txt` 时完全一致，因此应该能够 100% 复现原始预测结果。

## 运行时间估计

由于使用了 `max_new_tokens=200`：
- 总生成量：305 样本 × 11 个实验 × 200 tokens ≈ 671,000 tokens
- 预计运行时间：**2-3 小时**（基于之前的观察）

虽然运行时间较长，但这是**确保准确性的必要代价**。

## 提交信息

- **Job ID**: 1777520
- **修复时间**: 2025-12-02 03:30
- **修复内容**: 
  1. `max_new_tokens` 从 50 改为 200
  2. Tokenizer 参数与 prime.py 完全一致
- **预期**: Baseline 准确率达到 100%

## 经验教训

在进行因果干预实验时，**每一个参数细节都至关重要**：

1. ⚠️ **生成长度**是最容易被忽视但影响最大的参数
2. ⚠️ 不要为了"优化速度"而随意减少 `max_new_tokens`
3. ⚠️ 必须给模型足够的生成空间来完整表达答案
4. ⚠️ 即使是看似"合理"的 50 tokens，也可能导致答案被截断

**正确的优化策略**：
- ✅ 先确保 baseline 100% 准确（使用与原始实验完全相同的参数）
- ✅ 在 baseline 验证通过后，再考虑优化（如果确实需要）
- ✅ 任何优化都必须重新验证 baseline 准确率

