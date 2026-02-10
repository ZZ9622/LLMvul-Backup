# Causal Patching 错误修复总结

## 🐛 发现的问题

### 错误信息
```
Warning: Failed sample 0 at layer 0: index 394 is out of bounds for dimension 1 with size 1
Warning: Failed sample 1 at layer 0: index 131 is out of bounds for dimension 1 with size 1
...
```

**结果**: 所有 37 个样本在所有 26 层都失败了（Flipped: 0/37 (0.0%)）

### 根本原因

**问题**: Hook 函数在 `generate()` 过程中被调用，序列长度会动态增长

**错误代码**:
```python
# Step 1: 提取时记录序列长度
seq_len = input_ids.shape[1]  # 例如: 394

# Step 2: Hook 函数
def patch_hook(module, input, output):
    # output shape: (batch, current_seq_len, d_model)
    output[0, seq_len-1, :] = mean_safe_vec  # ❌ 使用提取时的 seq_len
    return output

# Step 3: Generate 时
# 第1次forward: current_seq_len = 394 ✓
# 第2次forward: current_seq_len = 1 (KV cache) ❌
#   尝试访问 output[0, 393, :] 但 size=1 → IndexError!
```

**关键问题**: 
1. 在 `generate()` 的第一次 forward 时，整个 prompt 都会被处理（seq_len = 394）
2. 在后续的 forward 时（生成新 tokens），由于使用了 KV cache，只有新 token 被处理（seq_len = 1）
3. 但我们的 hook 一直尝试访问位置 393，导致 out of bounds

## ✅ 修复方案

### 核心思路

**只 patch 原始 prompt 的最后一个位置，不干预新生成的 tokens**

### 修复代码

```python
# Step 1: 记录原始序列长度
original_seq_len = seq_len  # 例如: 394

# Step 2: 修复后的 Hook 函数
def patch_hook(module, input, output):
    """
    只patch原始prompt的最后位置，不是当前序列的最后位置
    """
    current_len = output.shape[1]  # 当前forward的序列长度
    
    # 只有当前序列包含原始prompt的最后位置时才patch
    if current_len >= original_seq_len:
        output[0, original_seq_len-1, :] = mean_safe_vec  # ✓ 固定位置
    
    return output
```

### 工作流程

```
Generate 过程:

第1次 forward (处理完整 prompt):
  current_len = 394
  394 >= 394 → ✓ Patch position 393
  
第2次 forward (生成 token 1):
  current_len = 1
  1 >= 394 → ✗ 跳过 (避免 IndexError)
  
第3次 forward (生成 token 2):
  current_len = 1
  1 >= 394 → ✗ 跳过
  
...
```

## 🔍 为什么这样修复？

### 1. 符合实验设计

**实验目标**: 替换模型对"prompt最后位置"的理解，观察预测是否改变

- ✓ **第1次 forward**: Patch prompt的最后位置 → 影响模型理解
- ✓ **后续 forward**: 不 patch 新生成的 tokens → 让模型自然生成

### 2. 避免副作用

如果我们一直 patch "当前序列的最后位置"：
- ❌ 会破坏生成过程中的 tokens
- ❌ 可能导致输出混乱

### 3. 与理论一致

**Causal Patching 理论**: 
- 干预某个**特定位置**的表示
- 观察对**输出**的影响
- 不应该干预输出本身

## 📊 预期改进

### 修复前
```
Layer 0-25: Flipped: 0/37 (0.0%)  ❌ 全部失败
```

### 修复后（预期）
```
Layer 0: Flipped: 3/37 (8.1%)     ← 早期层，影响小
Layer 5: Flipped: 8/37 (21.6%)    
Layer 10: Flipped: 18/37 (48.6%)  
Layer 15: Flipped: 28/37 (75.7%)  ← 关键决策层！
Layer 20: Flipped: 15/37 (40.5%)  ← 决策已固化
Layer 25: Flipped: 10/37 (27.0%)
```

## 🔧 其他潜在问题（已预防）

### 1. dtype 不匹配

**问题**: mean_safe_vec 是 float32，但模型是 float16

**解决**: 
```python
mean_safe_vec = mean_safe_cache[target_layer].to(DEVICE, dtype=torch.float16)
```

### 2. 设备不匹配

**问题**: mean_safe_vec 在 CPU，但模型在 GPU

**解决**: 
```python
mean_safe_vec = mean_safe_cache[target_layer].to(DEVICE, ...)
```

### 3. 序列长度差异

**问题**: 不同样本的序列长度不同

**解决**: 每个样本单独记录 `original_seq_len`

## 🚀 重新提交

**Job ID**: 1775988 ✅

```bash
sbatch causal_patching.sbatch
```

**预计时间**: ~1.5-2小时

## 🎯 验证方法

任务完成后，检查：

```bash
# 1. 查看最新日志
tail -100 /home/chun7871/lu2025-17-14/chun7871/log/causal_patching_*/causal_patching_*.txt

# 2. 检查翻转率
grep "Flipped:" /home/chun7871/lu2025-17-14/chun7871/log/causal_patching_*/causal_patching_*.txt | tail -30

# 3. 查看结果
cat /home/chun7871/lu2025-17-14/chun7871/log/causal_patching_*/CAUSAL_PATCHING_SUMMARY.md
```

**成功标准**:
- ✅ 没有 "out of bounds" 错误
- ✅ 翻转率不全是 0%
- ✅ 存在明显的峰值层

## 📚 学到的教训

### 1. Generate 的复杂性

**问题**: `model.generate()` 不是简单的一次 forward
- 第1次: 处理完整 prompt
- 第2次起: 只处理新生成的 token (KV cache 优化)

**解决**: Hook 函数必须考虑序列长度的变化

### 2. Hook 的副作用

**问题**: Hook 会在所有 forward 中被调用
- 包括 prompt 处理
- 包括每个新 token 的生成

**解决**: 使用条件判断，只在需要的时候 patch

### 3. Debugging 策略

**方法**:
1. 添加 `print(output.shape)` 查看实际的 tensor 大小
2. 检查 `current_len` vs `original_seq_len`
3. 确认 patch 只发生在第一次 forward

## 🎓 理论深化

### Causal Intervention 的正确姿势

**核心原则**: 
- **干预**: 修改某个位置的内部表示
- **观察**: 测量对最终输出的影响
- **不干预**: 输出的生成过程

**类比**:
- 就像给病人吃药（干预），然后观察症状（输出）
- 不是在观察时继续给药

### 为什么 patch prompt 的最后位置？

**原因**:
1. 最后位置汇聚了所有前文信息
2. 这是模型做决策的"中心"
3. Patch 这里最能影响最终输出

**验证**:
- 如果峰值在中间层 → 证明这一层是决策层
- 如果所有层都低 → 可能 patch 位置不对

修复完成！现在的实现应该能正确运行了。🎉

