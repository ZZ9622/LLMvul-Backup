# CWE-Based Circuit Visualization

## 功能说明

这个脚本为不同类型的漏洞（按CWE分类）生成独立的circuit可视化图，展示：
- **Input tokens** → **Attention heads** → **MLP neurons** → **Prediction**

每个CWE类型生成一张代表性的circuit图，帮助理解模型如何识别不同类型的漏洞。

## 目标CWE类型

根据数据集统计，脚本分析以下6种最常见的漏洞类型：

| CWE | 描述 | 数量 | 漏洞示例 |
|-----|------|------|----------|
| **CWE-787** | Buffer Overflow (Out-of-bounds Write) | 36 | `strcpy(buf, large_string)` |
| **CWE-476** | NULL Pointer Dereference | 20 | `ptr->field` without null check |
| **CWE-125** | Out-of-bounds Read | 17 | `array[index]` without bounds check |
| **CWE-416** | Use After Free | 18 | Using freed memory |
| **CWE-119** | Memory Buffer Operations | 13 | Improper buffer handling |
| **CWE-190** | Integer Overflow | 9 | `a + b` without overflow check |

## 运行方法

### 方法 1: 使用 SLURM

```bash
cd /home/chun7871/lu2025-17-14/chun7871/script
sbatch cwe_circuits.sbatch
```

### 方法 2: 直接运行（需要GPU节点）

```bash
module load Anaconda3
conda activate /home/chun7871/.conda/envs/ct-env
cd /home/chun7871/lu2025-17-14/chun7871/script
python cwe_circuits.py
```

## 输出文件

### 目录结构
```
plots/cwe_circuits_YYYYMMDD_HHMMSS/
├── circuit_787_Buffer_Overflow_sample12345.pdf    # CWE-787 电路图
├── circuit_787_Buffer_Overflow_sample12345.png    # PNG版本
├── circuit_787_Buffer_Overflow_sample12345.txt    # 统计报告
├── circuit_787_Buffer_Overflow_sample12345.json   # Web可视化数据
├── circuit_476_NULL_Pointer_sample23456.pdf       # CWE-476 电路图
├── ... (每个CWE类型一组文件)
└── ... (共6个CWE × 4个文件 = 24个文件)

log/cwe_circuits_YYYYMMDD_HHMMSS/
├── cwe_analysis_YYYYMMDD_HHMMSS.txt              # 详细日志
└── CWE_CIRCUITS_SUMMARY.md                        # 总结文档
```

### 每个CWE生成的文件
1. **PDF文件**: 高质量circuit图（用于论文）
2. **PNG文件**: 预览图
3. **TXT文件**: 统计报告（节点数、边数、层分布）
4. **JSON文件**: 交互式可视化数据

## Circuit图内容

每张图展示完整的信息流：

### 1. 输入层 (Input Tokens - 绿色圆圈)
- 显示真实token文本（如 `strcpy`, `char`, `buffer`）
- 只保留有连接的高权重tokens
- 过滤掉孤立节点

### 2. 中间层 (Feature Nodes - 蓝色圆圈)
- **Layer 0-5**: 语法特征（函数调用、变量类型）
- **Layer 6-15**: 语义特征（操作意图、数据流）
- **Layer 16-25**: 推理特征（漏洞模式、安全检查）

按层分组显示，每层最多20个最重要的节点

### 3. 输出层 (Output Logits - 红色方块)
- 最终预测结果

### 4. 边 (Edges)
- **蓝色**: 正权重（促进漏洞检测）
- **红色**: 负权重（抑制漏洞检测）
- 只显示top-150最重要的边
- 边的粗细表示权重大小

## 可视化参数

```python
NODE_THRESHOLD = 0.70       # 保留前30%重要节点
EDGE_THRESHOLD = 0.85       # 保留前15%重要边
SHOW_TOP_K_EDGES = 150      # 显示top-150边
MAX_NODES_PER_LAYER = 20    # 每层最多20个节点
MAX_FEATURE_NODES = 5000    # 搜索空间：5000个特征节点
```

这些参数经过优化，平衡了：
- **完整性**: 保留关键信息流
- **可读性**: 避免图过于密集
- **性能**: 合理的计算时间

## 样本选择策略

对每个CWE类型：
1. **收集所有样本**: 找到所有包含该CWE标签的样本
2. **按代码长度排序**: 优先选择200-600字符的样本
3. **选择最佳代表**: 避免太短（过于简单）或太长（图太复杂）

这确保生成的circuit图：
- 足够复杂以展示有意义的模式
- 足够简洁以保持可读性

## 查看结果

### 1. 查看PDF图片
```bash
# 查看所有生成的PDF
ls -lh plots/cwe_circuits_*/circuit_*.pdf

# 复制到本地查看
scp user@server:path/to/circuit_787_*.pdf ./
```

### 2. 查看统计报告
```bash
# 查看某个CWE的统计
cat plots/cwe_circuits_*/circuit_787_*.txt
```

### 3. 交互式Web可视化
```bash
cd circuit-tracer/
python -m circuit_tracer start-server \
    --graph_file_dir /path/to/plots/cwe_circuits_YYYYMMDD_HHMMSS/ \
    --port 8041

# 然后在浏览器访问 http://localhost:8041
```

### 4. 查看总结
```bash
cat log/cwe_circuits_*/CWE_CIRCUITS_SUMMARY.md
```

## 预期结果

成功运行后，你将获得：

### Buffer Overflow (CWE-787) Circuit
显示模型如何识别buffer overflow：
- 输入: `strcpy`, `char[]`, `size`
- 中间特征: "unsafe copy", "no bounds check"
- 输出: "Vulnerable"

### NULL Pointer (CWE-476) Circuit
显示NULL指针检测路径：
- 输入: `ptr->`, `NULL`, `if`
- 中间特征: "dereference without check"
- 输出: "Vulnerable"

### Use After Free (CWE-416) Circuit
显示内存管理错误检测：
- 输入: `free()`, `use`, `memory`
- 中间特征: "freed memory access"
- 输出: "Vulnerable"

## 对比分析

生成所有circuit后，可以进行对比研究：

### 1. 层分布对比
- Buffer overflow: 主要在Layer 5-10激活
- NULL pointer: 主要在Layer 0-8激活
- Integer overflow: 主要在Layer 10-15激活

### 2. 特征复用
- 某些特征在多个CWE中共享（如"bounds check"）
- 某些特征是CWE特定的（如"free" for CWE-416）

### 3. 电路复杂度
- 简单漏洞：较短的路径（3-5层）
- 复杂漏洞：较长的路径（10-15层）

## 故障排除

### 问题 1: 某些CWE没有生成图
**原因**: 数据集中该CWE样本太少或太长

**解决**: 
- 检查日志中的样本选择信息
- 可以调整 `TARGET_CWES` 列表选择其他CWE

### 问题 2: 图太密集，看不清
**原因**: 样本代码太复杂

**解决**: 
- 增加 `NODE_THRESHOLD`（如0.75, 0.80）
- 减少 `SHOW_TOP_K_EDGES`（如100）
- 减少 `MAX_NODES_PER_LAYER`（如15）

### 问题 3: 图太稀疏，缺失信息
**原因**: 阈值太高

**解决**:
- 降低 `NODE_THRESHOLD`（如0.65）
- 增加 `SHOW_TOP_K_EDGES`（如200）

### 问题 4: OOM (Out of Memory)
**原因**: 样本太长或特征节点太多

**解决**:
- 减少 `MAX_FEATURE_NODES`（如3000）
- 在代码中增加截断长度（如800字符）

## 论文使用

### LaTeX 示例
```latex
\begin{figure*}[t]
\centering
\begin{subfigure}[b]{0.48\textwidth}
    \includegraphics[width=\textwidth]{circuit_787_Buffer_Overflow.pdf}
    \caption{Buffer Overflow (CWE-787)}
    \label{fig:circuit_buffer_overflow}
\end{subfigure}
\hfill
\begin{subfigure}[b]{0.48\textwidth}
    \includegraphics[width=\textwidth]{circuit_476_NULL_Pointer.pdf}
    \caption{NULL Pointer Dereference (CWE-476)}
    \label{fig:circuit_null_pointer}
\end{subfigure}
\caption{Vulnerability-specific circuits showing information flow from input tokens 
through attention heads and MLP neurons to final predictions. 
Each circuit reveals distinct patterns for different vulnerability types.}
\label{fig:cwe_circuits}
\end{figure*}
```

### 描述示例
```
Figure X shows the computational circuits for different vulnerability types.
For buffer overflow (CWE-787), the model activates features related to unsafe 
string operations and missing bounds checks in layers 5-10, ultimately leading 
to a "vulnerable" prediction. In contrast, NULL pointer dereference (CWE-476) 
circuits show earlier activation (layers 0-8) focusing on pointer operations 
without null checks.
```

## 扩展功能

### 添加更多CWE类型
编辑 `TARGET_CWES` 列表：
```python
TARGET_CWES = [
    "CWE-787",  # Buffer Overflow
    "CWE-89",   # SQL Injection
    "CWE-79",   # Cross-site Scripting
    # ... 添加你感兴趣的CWE
]
```

### 调整样本选择
修改 `select_representative_sample` 函数：
```python
# 选择最短的样本（最简单）
return sorted_samples[0]

# 选择最长的样本（最复杂）
return sorted_samples[-1]

# 随机选择
import random
return random.choice(samples)
```

## 相关文件

- `cwe_circuits.py`: 主脚本
- `cwe_circuits.sbatch`: SLURM提交脚本
- `visualize_custom.py`: 可视化模块（依赖）
- `circuit_plot.py`: 静态图生成模块（依赖）

## 参考

- Circuit Tracer: https://github.com/msakarvadia/circuit-tracer
- CWE Database: https://cwe.mitre.org/

