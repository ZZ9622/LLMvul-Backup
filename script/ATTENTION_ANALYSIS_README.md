# Attention Head Importance Analysis

## 功能说明

这个脚本按照 Gemini3 的建议，分析哪些 **Attention Heads** 对漏洞检测最重要。

### 核心思路

通过比较模型在正确预测的漏洞代码（TP）和安全代码（TN）上的注意力模式差异，找出对漏洞检测贡献最大的 attention heads。

## 方法论

### 1. 数据源

**tp_tn_samples.jsonl** - 只分析模型能正确判断的样本：
- **TP (True Positive)**: 83 个正确检测的漏洞样本
- **TN (True Negative)**: 222 个正确检测的安全样本

### 2. 指标计算

**Attention Importance Score** 公式：

```
Importance = Mean(TP_attention) - Mean(TN_attention)
```

其中：
- **TP_attention**: 在漏洞样本上，该 head 在最后 token 位置的平均注意力强度
- **TN_attention**: 在安全样本上，该 head 在最后 token 位置的平均注意力强度

### 3. 分析流程

```
[Step 1] 加载 TP/TN 样本
    ↓
[Step 2] 对每个样本运行模型，提取 attention patterns
    ↓
[Step 3] 计算每个 head 的 Importance Score
    ↓
[Step 4] 排序，找出 Top-K 最重要的 heads
    ↓
[Step 5] 为 Top-3 heads 生成 attention heatmaps
```

### 4. 为什么关注最后 token？

最后一个 token 是模型做出预测的位置：
- 模型在这里生成 "vulnerable" 或 "safe"
- 这个位置的 attention 反映了模型从哪里获取信息
- 高 attention 的位置就是模型认为重要的代码片段

## 输出内容

### 1. Top-K Heads 排名

**文件**: `attention_head_importance.json` + Console output

格式：
```
Rank  Layer  Head  Importance    Mean(TP)      Mean(TN)
1     15     3     0.234567     1.234567     1.000000
2     18     7     0.189012     1.189012     1.000000
...
```

**解释**:
- **Positive Importance**: 该 head 在漏洞代码上注意力更强
- **Negative Importance**: 该 head 在安全代码上注意力更强
- **绝对值越大**: 该 head 对区分漏洞/安全越重要

### 2. Attention Heatmaps（核心可视化）

**文件**: `attention_rank{1-3}_L{layer}H{head}.png`

每张图包含左右对比：
- **左侧 (红色)**: TP 样本的 attention pattern
- **右侧 (蓝色)**: TN 样本的 attention pattern

**如何解读**:
- **高亮区域**: 该 head 重点关注的 token 位置
- **对比差异**: TP vs TN 的注意力分布差异
- **Pattern Detected**: 根据高亮位置，你可以推断该 head 在关注什么

### 3. 统计图表

#### a) `attention_importance_ranking.png`
- 横向柱状图，显示 Top-10 heads 的重要性分数
- 红色 = 正分数（偏向漏洞），蓝色 = 负分数（偏向安全）

#### b) `attention_layer_distribution.png`
- 折线图，显示每层的平均重要性
- 帮助识别哪些层对漏洞检测最关键

## 运行方法

### 方法 1: SLURM

```bash
cd /home/chun7871/lu2025-17-14/chun7871/script
sbatch attention_analysis.sbatch
```

### 方法 2: 直接运行

```bash
module load Anaconda3
conda activate /home/chun7871/.conda/envs/ct-env
cd /home/chun7871/lu2025-17-14/chun7871/script
python attention_analysis.py
```

## 预期运行时间

- **TP 样本处理**: ~10-15 分钟（83 samples）
- **TN 样本处理**: ~25-30 分钟（222 samples）
- **分析和可视化**: ~2-3 分钟
- **总计**: ~35-50 分钟

## 输出文件

### 目录结构
```
plots/attention_analysis_YYYYMMDD_HHMMSS/
├── attention_rank1_L15H3.png           # Top-1 head 的 heatmap
├── attention_rank2_L18H7.png           # Top-2 head 的 heatmap
├── attention_rank3_L22H5.png           # Top-3 head 的 heatmap
├── attention_importance_ranking.png    # Top-10 排名柱状图
└── attention_layer_distribution.png    # 层分布折线图

log/attention_analysis_YYYYMMDD_HHMMSS/
├── attention_analysis_YYYYMMDD_HHMMSS.txt  # 详细日志
├── attention_head_importance.json          # 所有 heads 的原始数据
└── ATTENTION_ANALYSIS_SUMMARY.md           # 总结报告
```

## 如何填写论文中的表格

根据生成的 heatmaps，你可以填写类似这样的表格：

| Rank | Layer | Head | Importance | Pattern Detected |
|------|-------|------|------------|------------------|
| 1 | 15 | 3 | 0.235 | Attends to **function names** and **array indices** in vulnerable code |
| 2 | 18 | 7 | 0.189 | Focuses on **bounds-checking statements** (present in safe, absent in vulnerable) |
| 3 | 22 | 5 | 0.156 | Attends to **pointer operations** near the prediction point |

**填写步骤**:
1. 打开 `attention_rank1_L15H3.png`
2. 查看左侧（TP）的高亮区域 - 这些是漏洞样本中被关注的位置
3. 查看右侧（TN）的高亮区域 - 这些是安全样本中被关注的位置
4. 对比差异，推断该 head 的作用
5. 用自然语言描述这个模式

## 示例分析

### 假设 Top-1 Head 的 Heatmap 显示：

**TP (Vulnerable) 侧 - 红色热图**:
- 高亮区域集中在: `strcpy`, `char`, `buffer`
- 解释: 该 head 关注与不安全字符串操作相关的 tokens

**TN (Safe) 侧 - 蓝色热图**:
- 高亮区域集中在: `if`, `strlen`, `<`
- 解释: 该 head 关注与长度检查相关的 tokens

**Pattern Detected**: 
> "Attends to unsafe string operations (strcpy, buffer) in vulnerable code, while focusing on bounds-checking keywords (if, strlen) in safe code"

## 参数调整

### 如果想分析更多样本

```python
MAX_SAMPLES_PER_TYPE = 200  # 增加到200（需要更多GPU内存）
```

### 如果想看更多 heads

```python
TOP_K_HEADS = 20         # 输出 Top-20
VISUALIZE_TOP_N = 5      # 为 Top-5 生成热图
```

### 如果样本太长导致 OOM

```python
MAX_SEQ_LENGTH = 256     # 减少到256 tokens
```

## 与其他分析的关系

### 与 MLP Neuron Analysis 的对比

| 维度 | Attention Analysis | MLP Neuron Analysis |
|------|-------------------|---------------------|
| **分析对象** | Attention Heads | MLP Neurons |
| **关注问题** | 模型从哪里获取信息？ | 模型提取了什么特征？ |
| **输出** | Heatmaps (位置分布) | Activation patterns |
| **层次** | 信息检索层 | 特征提取层 |

### 与 CWE Circuits 的对比

| 维度 | Attention Analysis | CWE Circuits |
|------|-------------------|--------------|
| **粒度** | Single mechanism | Complete pathway |
| **范围** | Only attention | Attention + MLP + Residual |
| **目标** | 找出关键 heads | 展示完整信息流 |

## 论文应用场景

### 1. 机制解释

> "We identified Layer 15, Head 3 as the most important attention head for vulnerability detection (importance score: 0.235). As shown in Figure X, this head selectively attends to unsafe API calls (e.g., strcpy, memcpy) in vulnerable code, while focusing on validation keywords (e.g., if, check) in safe code."

### 2. 多头协作

> "Interestingly, different layers specialize in different aspects: early layers (L6-L10) focus on syntax, middle layers (L12-L18) attend to semantic patterns, and late layers (L20-L25) integrate information for final predictions."

### 3. 与人类注意力对比

> "The model's attention patterns align with human code review practices: vulnerability-detecting heads concentrate on high-risk operations (buffer manipulation, pointer arithmetic), mirroring what security experts look for."

## 故障排除

### OOM (Out of Memory)

**症状**: CUDA out of memory error

**解决**:
1. 减少样本数量: `MAX_SAMPLES_PER_TYPE = 50`
2. 减少序列长度: `MAX_SEQ_LENGTH = 256`
3. 使用更小的 batch size（脚本已经是1）

### 某些 heads 没有数据

**症状**: 某些 (layer, head) 组合缺失

**原因**: 可能是 cache key 格式不对或该层没有 attention

**解决**: 检查日志中的 "Successfully processed" 消息

### Heatmap 看起来很乱

**症状**: 注意力分布太分散，没有明显模式

**原因**: 
- 样本太复杂
- 该 head 不够 specialized

**解决**: 
- 选择更短、更简单的样本
- 关注 importance score 更高的 heads

## 扩展功能

### 1. 分析特定 CWE

修改 `load_tp_tn_samples` 函数，过滤特定 CWE：

```python
if 'CWE-787' in data.get('cwe', []):
    # 只分析 Buffer Overflow 样本
```

### 2. 多位置分析

当前只分析最后一个 token，可以扩展到：
- 第一个 token（输入理解）
- 中间关键 token（特征提取）

### 3. 时序分析

分析同一个 head 在不同层的演化

## 相关文件

- `attention_analysis.py`: 主脚本
- `attention_analysis.sbatch`: SLURM 提交脚本
- `tp_tn_samples.jsonl`: 输入数据

## 参考

这个分析方法受到以下研究启发：
- Attention pattern analysis in transformers
- Mechanistic interpretability of language models
- Circuit discovery in neural networks

感谢 Gemini3 提供的方法论建议！

