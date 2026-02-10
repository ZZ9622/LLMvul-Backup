# Attention Analysis - 快速上手

## ✅ 已创建的文件

1. **`attention_analysis.py`** - 主分析脚本
2. **`attention_analysis.sbatch`** - SLURM 提交脚本
3. **`ATTENTION_ANALYSIS_README.md`** - 详细文档

## 🎯 功能概述

按照 **Gemini3 的建议**，分析哪些 Attention Heads 对漏洞检测最重要。

### 核心思路

```
从 TP/TN 样本中提取 attention patterns
    ↓
计算 Importance Score = Mean(TP) - Mean(TN)
    ↓
生成 Top-K Heads 排名 + Attention Heatmaps
```

## 📊 将生成的内容

### 1. Top-10 Most Important Heads（JSON + 文本）
```
Rank  Layer  Head  Importance    Mean(TP)      Mean(TN)
1     15     3     0.234567     1.234567     1.000000
2     18     7     0.189012     1.189012     1.000000
...
```

### 2. Attention Heatmaps（Top-3 Heads）

每张图包含 **TP vs TN 对比**：
- **左侧（红色）**: 漏洞样本的 attention pattern
- **右侧（蓝色）**: 安全样本的 attention pattern
- **高亮区域**: 该 head 重点关注的代码位置

**输出文件**:
- `attention_rank1_L{layer}H{head}.png`
- `attention_rank2_L{layer}H{head}.png`
- `attention_rank3_L{layer}H{head}.png`

### 3. 统计图表

- `attention_importance_ranking.png` - Top-10 heads 柱状图
- `attention_layer_distribution.png` - 层分布折线图

### 4. 总结报告

- `ATTENTION_ANALYSIS_SUMMARY.md` - Markdown 格式的完整报告
- 包含 Top-10 表格，方便填写论文

## 🚀 运行方法

```bash
cd /home/chun7871/lu2025-17-14/chun7871/script
sbatch attention_analysis.sbatch
```

## ⏱️ 预计时间

- TP 样本（83个）: ~10-15 分钟
- TN 样本（222个）: ~25-30 分钟
- 可视化生成: ~2-3 分钟
- **总计: ~35-50 分钟**

## 📁 输出位置

```
plots/attention_analysis_YYYYMMDD_HHMMSS/
├── attention_rank1_*.png        # Top-1 heatmap
├── attention_rank2_*.png        # Top-2 heatmap
├── attention_rank3_*.png        # Top-3 heatmap
├── attention_importance_ranking.png
└── attention_layer_distribution.png

log/attention_analysis_YYYYMMDD_HHMMSS/
├── attention_analysis_*.txt     # 详细日志
├── attention_head_importance.json
└── ATTENTION_ANALYSIS_SUMMARY.md
```

## 🔍 如何使用结果

### 填写论文表格

打开 heatmap 图片，观察高亮区域，填写：

| Rank | Layer | Head | Importance | Pattern Detected |
|------|-------|------|------------|------------------|
| 1 | 15 | 3 | 0.235 | Attends to **unsafe API calls** (strcpy, memcpy) in vulnerable code |
| 2 | 18 | 7 | 0.189 | Focuses on **validation keywords** (if, check) in safe code |
| 3 | 22 | 5 | 0.156 | Attends to **pointer operations** near prediction point |

### 解读 Heatmap

1. **左侧红色（TP）**: 漏洞代码中被关注的位置
2. **右侧蓝色（TN）**: 安全代码中被关注的位置
3. **对比差异**: 该 head 如何区分漏洞/安全

### 示例

如果 Top-1 Head 的 heatmap 显示：
- TP 侧高亮: `strcpy`, `buffer`, `char`
- TN 侧高亮: `if`, `strlen`, `check`

**解释**: 该 head 学会了识别不安全的字符串操作 vs 安全的边界检查

## 🔧 监控任务

```bash
# 检查状态
squeue -u chun7871

# 查看实时日志
tail -f log/attention_analysis_*/attention_analysis_*.txt

# 查看进度
grep "Progress:" log/attention_analysis_*/attention_analysis_*.txt | tail -5
```

## 📖 与其他分析的关系

| 分析类型 | 回答的问题 | 输出 |
|---------|-----------|------|
| **Attention Analysis** | 模型从哪里获取信息？ | Heatmaps（位置） |
| **MLP Neuron Analysis** | 模型提取了什么特征？ | Activation patterns |
| **CWE Circuits** | 完整的信息流是怎样的？ | Complete pathways |

**组合使用**: 
1. Attention Analysis → 找到关键位置
2. MLP Neuron Analysis → 找到关键特征
3. CWE Circuits → 展示完整路径

## 🎓 论文应用

### 示例段落

> "We analyzed attention patterns across all 676 attention heads (26 layers × 26 heads per layer) to identify which heads are most important for vulnerability detection. As shown in Table X, Layer 15, Head 3 exhibits the strongest discriminative power (importance score: 0.235). Figure Y reveals that this head selectively attends to unsafe API calls in vulnerable code while focusing on validation keywords in safe code, demonstrating learned security knowledge."

### 可能的发现

1. **层次特化**: 
   - 早期层（0-8）: 语法分析
   - 中间层（9-17）: 语义理解
   - 后期层（18-25）: 安全推理

2. **多头协作**: 
   - 不同 heads 关注不同的安全模式
   - 某些 heads 专门识别特定漏洞类型

3. **与人类对齐**: 
   - 模型注意力与安全专家的关注点相似
   - 证明模型学到了可解释的安全知识

## ⚙️ 参数调整

如果需要修改：

```python
# 在 attention_analysis.py 中：
TOP_K_HEADS = 10          # 排名输出数量
VISUALIZE_TOP_N = 3       # 生成热图数量
MAX_SAMPLES_PER_TYPE = 100  # 每类最多样本数
MAX_SEQ_LENGTH = 512      # 最大序列长度
```

## 🆚 优势

1. **直接可视化**: Heatmap 直观展示模型关注点
2. **定量分析**: Importance Score 提供数值依据
3. **对比分析**: TP vs TN 对比揭示差异
4. **可解释性**: 帮助理解模型决策过程

## 📚 完整文档

详见 `ATTENTION_ANALYSIS_README.md`

## 🎉 准备就绪

所有脚本和文档已完成，可以提交任务运行！

```bash
sbatch attention_analysis.sbatch
```

预计 35-50 分钟后完成，将生成所有 heatmaps 和分析报告。

