# ✅ Circuit 分析策略更新 - 两阶段方法

## 🎯 关键改进

### 1. 降低阈值，显示更多边 ✅

**问题诊断 (Gemini的建议)：**
- `edge_threshold=0.98` 太高，过滤掉了太多中间层的信息传递
- 神经网络的中间计算是由**许多中等强度的连接**共同完成的
- 结果：图里只有节点，没有边

**解决方案：**
```python
# 之前（太严格）
node_threshold=0.85  # 只保留前15%节点
edge_threshold=0.98  # 只保留前2%的边 ❌ 太严格！

# 现在（更合理）
node_threshold=0.70  # 保留前30%节点
edge_threshold=0.85  # 保留前15%的边 ✅ 足够显示信息流
```

**效果对比：**
- **之前**: 1769 活跃节点，387965 边（但只显示50条）
- **现在**: 834 活跃节点，11464 边（显示100条）
- **关键**: 现在的图包含更多**可见的边**，能清晰展示信息流！

### 2. 两阶段策略：智能化批量处理 ✅

#### 阶段 1: 批量统计（快速，不生成图）

对所有 236 个样本：
```python
def collect_circuit_statistics(sample, tag):
    """只计算统计，不生成图表"""
    - L0 Norm（活跃节点数）
    - Max Layer（最深层）
    - Prediction Confidence（置信度）
    - 保存到 circuit_statistics.json
```

**优势：**
- ⚡ 快速：不生成图表，只计算统计
- 💾 节省空间：只保存 JSON 统计文件
- 📊 全面：覆盖所有236个样本

#### 阶段 2: 精选可视化（详细，4-6个样本）

根据阶段1的统计，自动选择：

| 类型 | 标准 | 数量 | 目的 |
|------|------|------|------|
| **Best TP** | 最高置信度的正确漏洞样本 | 1-2张 | 论文正文：展示典型漏洞检测 |
| **Best TN** | 最高置信度的正确安全样本 | 1张 | 论文正文：对比安全代码 |
| **Deepest Circuit** | 涉及层数最深的样本 | 1张 | 证明模型使用深层推理 |
| **Interesting FP** | 误报案例 | 1张 | Discussion：模型局限性 |
| **Interesting FN** | 漏报案例 | 1张 | Discussion：失败案例分析 |

**优势：**
- 🎯 精准：只可视化最有代表性的样本
- 📄 适合论文：4-6张图可以放入论文
- 🔍 深入：每个图都有详细的统计报告

## 📊 预期的 Circuit 拓扑（来自 Gemini）

### A. Vulnerable Sample (True Positive)

**预期形态：** 清晰的从底到顶的信息流

```
Layer 0-5 (Input)
  ↓ 红色箭头（正权重）
  strcpy, char, [10] 等 Token 被激活
  
Layer 10-18 (Semantic)
  ↓ 红色箭头（正权重）
  "复制操作"、"定长数组"、"长度不匹配" 特征
  
Layer 20-25 (Decision)
  ↓ 强正权重
  汇聚到 "Vulnerable" Logit
```

### B. Safe Sample (True Negative)

**预期形态：** 存在抑制连线（蓝色/负权重）

```
Layer 10-15 (Safety Check)
  ↓ 蓝色箭头（负权重）
  check, if, strlen < size 等安全检查特征
  
Layer 20-25 (Decision)
  ↓ 强负权重
  抑制 "Vulnerable" Logit
  或 ↓ 强正权重
  促进 "Safe" Logit
```

## 🔧 修改的文件

### 1. `test_circuit_single.py`
```python
# 降低阈值参数
node_threshold=0.70   # 从 0.85 → 0.70
edge_threshold=0.85   # 从 0.98 → 0.85
max_nodes_per_layer=15  # 从 10 → 15
show_top_k_edges=100   # 从 50 → 100
```

### 2. `prime2.py`
新增功能：
- ✅ `collect_circuit_statistics()` - 快速统计函数
- ✅ 两阶段流程：
  - Phase 1: 批量统计所有样本
  - Phase 2: 精选4-6个样本可视化
- ✅ 自动筛选代表性样本：
  - 按置信度排序
  - 按层深度排序
  - 分类 TP/TN/FP/FN
- ✅ 更新 LaTeX 输出，包含两阶段说明

## 📈 测试结果

### 单条样本测试（降低阈值后）

```bash
节点统计:
  总节点数: 3597
  活跃节点数: 834 (23.2%)  ← 更合理的保留率
    - 特征节点: 580
    - 错误节点: 229
    - 嵌入节点: 22
    - 输出节点: 3

边统计:
  活跃边数: 11464 ← 足够多的边来展示信息流！

可视化:
  - 选中 296 个节点
  - 显示 100 条最重要的边 ← 现在可以看到清晰的路径了！
  - 覆盖所有26层
```

### 生成的文件

```bash
test_circuit.pdf   (75KB)  ← 包含清晰的边和信息流
test_circuit.png   (548KB)
test_circuit.txt   (1.9KB)
test_circuit.json  (1.5MB)
```

## 🚀 运行完整分析

### 单条测试（验证参数）
```bash
cd /home/chun7871/lu2025-17-14/chun7871/script
bash run_test.sh
# 查看 test_circuit.png，应该能看到明显的边和信息流
```

### 批量分析（所有236个样本）
```bash
cd /home/chun7871/lu2025-17-14/chun7871/script
sbatch run2.sbatch
```

**预期输出：**
1. **circuit_statistics.json** - 所有236个样本的统计
2. **4-6个 PDF/PNG 图** - 精选的代表性样本
3. **circuit_section.tex** - LaTeX 论文部分

## 📝 LaTeX 论文结构（更新后）

```latex
\subsubsection{Computational Circuits}

Two-Phase Analysis Methodology:
  Phase 1: Batch statistics for all 236 samples
  Phase 2: Representative visualization (4-6 samples)

Circuit Topology:
  - Vulnerable Pattern: Clear pathway with positive weights
  - Safe Pattern: Inhibitory connections (negative weights)

Representative Samples:
  - Best TP: circuit_best_tp_*.pdf
  - Best TN: circuit_best_tn_*.pdf  
  - Deepest Circuit: circuit_deepest_*.pdf
  - Error Analysis: circuit_interesting_fp/fn_*.pdf
```

## 🎯 关键收获

1. **阈值很重要**：
   - 太高（0.98）= 只有节点，没有边
   - 适中（0.85）= 清晰的信息流路径

2. **策略很重要**：
   - 236张图 = 不现实
   - 4-6张精选图 = 完美适合论文

3. **自动化很重要**：
   - 统计驱动选择
   - 不需要人工挑选样本

## ⚠️ 注意事项

1. **Edge threshold 的含义**：
   - 0.85 = 保留前15%最重要的边
   - 不是"保留权重>0.85的边"
   - 基于 cumulative influence score

2. **预期看到的图**：
   - 应该有明显的**箭头**（边）连接节点
   - VUL: 红色箭头从底到顶
   - NONVUL: 蓝色箭头（抑制）

3. **如果还是没有边**：
   - 进一步降低 `edge_threshold`（例如 0.80 或 0.75）
   - 增加 `show_top_k_edges`（例如 150 或 200）

---

**状态**: ✅ 已完成所有修改，准备运行批量分析！



