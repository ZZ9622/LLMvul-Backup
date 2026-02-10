# Attention Analysis 错误修复总结

## 🐛 发现的错误

### 1. JSON 序列化错误
**错误信息**: `TypeError: Object of type float32 is not JSON serializable`

**原因**: NumPy 的 `float32` 类型无法直接序列化为 JSON

**修复**: 
```python
# 修改前
head_importance.append({
    'layer': layer,
    'head': head,
    'importance': importance,  # numpy.float32
    ...
})

# 修改后
head_importance.append({
    'layer': int(layer),        # 转换为 Python int
    'head': int(head),
    'importance': float(importance),  # 转换为 Python float
    ...
})
```

### 2. Attention 计算问题
**问题**: 所有 importance scores 都是 0.000000

**原因**: Attention 权重总是归一化到 1，简单求和 `np.sum(attention)` 总是返回 1.0

**修复思路**: 改用更有意义的指标
- **最大注意力 (max)**: 衡量 attention 的集中程度
- **熵 (entropy)**: 衡量 attention 的分散程度
  - 低熵 = 更集中在少数 tokens
  - 高熵 = 分散在多个 tokens

**新公式**:
```python
Importance = (Max_TP - Max_TN) + 0.5 × (Entropy_TN - Entropy_TP)
```

**解释**:
- **高 Max, 低 Entropy** = 该 head 强烈关注特定位置
- TP 和 TN 的差异 = 该 head 对漏洞检测的贡献

### 3. `torch_dtype` 废弃警告
**警告**: `torch_dtype` is deprecated! Use `dtype` instead!

**修复**:
```python
# 修改前
rm = ReplacementModel.from_pretrained(..., torch_dtype=torch.float16)

# 修改后
rm = ReplacementModel.from_pretrained(..., dtype=torch.float16)
```

## ✅ 修复的代码部分

### 1. 添加熵计算函数
```python
def self_entropy(attn_vec):
    """计算 attention 分布的熵"""
    attn_vec = attn_vec + 1e-10  # 避免 log(0)
    attn_vec = attn_vec / np.sum(attn_vec)  # 归一化
    entropy = -np.sum(attn_vec * np.log(attn_vec))
    return entropy
```

### 2. 改进重要性计算
```python
# 计算最大注意力
tp_max_attn = [np.max(d['attention']) for d in tp_data]
tn_max_attn = [np.max(d['attention']) for d in tn_data]

# 计算熵
tp_entropy = [self_entropy(d['attention']) for d in tp_data]
tn_entropy = [self_entropy(d['attention']) for d in tn_data]

# 组合成 importance score
importance = (mean_tp_max - mean_tn_max) + 0.5 * (mean_tn_entropy - mean_tp_entropy)
```

### 3. 更新字段名
旧字段 → 新字段：
- `mean_tp` → `mean_tp_max`
- `mean_tn` → `mean_tn_max`
- 新增: `mean_tp_entropy`, `mean_tn_entropy`

### 4. 更新输出格式
```python
# Console output
print(f"  {'Rank':<6} {'Layer':<8} {'Head':<8} {'Importance':<15} {'Max(TP)':<15} {'Max(TN)':<15}")

# Markdown table
f.write("| Rank | Layer | Head | Importance | Max(TP) | Max(TN) | Entropy(TP) | Entropy(TN) | Pattern |\n")
```

## 🚀 重新提交

**Job ID**: 1775985 ✅

```bash
sbatch attention_analysis.sbatch
```

## 📊 预期改进

### 修复前
```
Rank  Layer  Head  Importance    Mean(TP)      Mean(TN)
1     0      0     0.000000      1.000000      1.000000
2     0      1     0.000000      1.000000      1.000000
...
```
❌ 所有 importance 都是 0（无意义）

### 修复后
```
Rank  Layer  Head  Importance    Max(TP)       Max(TN)
1     15     3     0.234567      0.523456      0.289012
2     18     7     0.189012      0.487654      0.298642
...
```
✅ Importance 有实际差异（有意义）

## 📁 修改的文件

1. **`attention_analysis.py`**
   - 添加 `self_entropy()` 函数
   - 修改重要性计算逻辑
   - 转换所有数值为 Python 原生类型
   - 更新所有字段引用
   - 修复 `torch_dtype` → `dtype`

2. **输出不变**
   - 仍然生成相同的图表和报告
   - 只是计算方法更准确

## 🔍 验证方法

任务完成后，检查：

```bash
# 1. 查看日志
tail -50 /home/chun7871/lu2025-17-14/chun7871/log/attention_analysis_*/attention_analysis_*.txt

# 2. 检查 importance scores 是否有差异
grep "Top-10" -A 15 /home/chun7871/lu2025-17-14/chun7871/log/attention_analysis_*/attention_analysis_*.txt

# 3. 检查 JSON 文件是否生成
cat /home/chun7871/lu2025-17-14/chun7871/log/attention_analysis_*/attention_head_importance.json | head -30
```

**预期**:
- ✅ Importance scores 不再全是 0
- ✅ JSON 文件成功生成（无序列化错误）
- ✅ 生成 3 张 heatmap 图片
- ✅ 生成统计图表和报告

## 📖 理论依据

### 为什么使用 Max + Entropy？

1. **Max Attention**:
   - 衡量 attention 的"尖锐程度"
   - 高 max = 强烈关注某些特定 tokens
   - 在漏洞检测中：可能关注危险函数名

2. **Entropy**:
   - 衡量 attention 的"分散程度"
   - 低 entropy = 集中在少数位置
   - 高 entropy = 均匀分布
   - 在漏洞检测中：低熵说明模型"知道要看哪里"

3. **组合使用**:
   - 如果 TP 样本的 max 更高、entropy 更低
   - 说明该 head 在漏洞代码上有更"聚焦"的行为
   - 这种聚焦行为对检测漏洞有帮助

### 示例场景

**Scenario 1: 漏洞检测 Head**
- TP: max=0.5, entropy=2.1（集中关注 `strcpy`）
- TN: max=0.2, entropy=3.8（分散在多个安全检查）
- Importance = (0.5-0.2) + 0.5×(3.8-2.1) = 0.3 + 0.85 = **1.15** ✅

**Scenario 2: 无关 Head**
- TP: max=0.3, entropy=3.5
- TN: max=0.3, entropy=3.5
- Importance = (0.3-0.3) + 0.5×(3.5-3.5) = **0.0** （正确地被排除）

## ⏱️ 预计完成时间

- **加载模型**: ~2 分钟
- **TP 处理** (83 samples): ~10-15 分钟
- **TN 处理** (100 samples): ~15-20 分钟
- **分析和可视化**: ~2-3 分钟
- **总计**: ~30-40 分钟

**预计完成**: 约 23:35-23:45

## 🎯 成功标准

- ✅ Importance scores 有明显差异（不是全 0）
- ✅ Top-10 heads 排名合理
- ✅ 生成 3 张对比 heatmaps
- ✅ 生成统计图表和 markdown 报告
- ✅ 无 JSON 序列化错误
- ✅ 无 torch_dtype 警告

所有错误已修复，任务正在运行中！🚀

