# CWE 类别注意力头分析功能说明

## 新增功能概述

在 `script/attention_analysis.py` 中添加了完整的 CWE（Common Weakness Enumeration）类别特定的注意力头分析功能，用于研究不同类型的漏洞是否使用不同的注意力头模式。

## 添加的代码功能

### 1. **数据加载增强**
- 修改 `load_tp_tn_samples()` 函数，提取每个样本的 CWE 类别信息
- 支持从 JSONL 数据中读取 `cwe` 字段

### 2. **CWE 分组分析**
- 按 CWE 类别对 TP 样本进行分组
- 过滤出样本数量充足的 CWE 类别（默认最少 5 个样本）
- 为每个 CWE 类别单独提取注意力模式

### 3. **CWE 特定的注意力头重要性计算**
- 为每个 CWE 类别计算与 TN（安全代码）对比的注意力头重要性
- 识别每个 CWE 类别的 Top-K 最重要注意力头
- 保存 CWE 特定的分析结果到 JSON 文件

### 4. **可视化输出**

#### a. CWE 注意力头热力图 (`cwe_attention_heatmap.png`)
- 显示所有 CWE 类别在最重要的 30 个注意力头上的激活模式
- 使用红蓝配色方案，红色表示对该 CWE 更重要，蓝色表示相反
- 可直观看出不同 CWE 是否使用不同的注意力头

#### b. 每个 CWE 的 Top 注意力头柱状图 (`cwe_top_heads.png`)
- 为每个 CWE 类别单独显示其 Top-5 最重要的注意力头
- 包含样本数量信息
- 显示正向（红色）和负向（蓝色）重要性

#### c. CWE 注意力头重叠矩阵 (`cwe_head_overlap.png`)
- 计算不同 CWE 类别之间共享的 Top 注意力头数量
- 用热力图显示 CWE 类别之间的相似度
- 低重叠表明不同 CWE 使用不同的检测机制

### 5. **统计摘要**
- 在终端输出每个 CWE 类别的统计信息
- 在生成的 Markdown 摘要报告中添加 CWE 分析章节
- 包含关键观察和解释

## 输出文件

运行脚本后，会在输出目录中生成以下新文件：

### 数据文件
- `log/attention_analysis_{timestamp}/cwe_attention_analysis.json` - CWE 特定的注意力头重要性数据

### 可视化文件
- `plots/attention_analysis_{timestamp}/cwe_attention_heatmap.png` - CWE 注意力头热力图
- `plots/attention_analysis_{timestamp}/cwe_top_heads.png` - 每个 CWE 的 Top 注意力头
- `plots/attention_analysis_{timestamp}/cwe_head_overlap.png` - CWE 类别之间的注意力头重叠

### 报告更新
- 摘要报告 `ATTENTION_ANALYSIS_SUMMARY.md` 中新增 "CWE-Specific Analysis" 章节

## 关键参数

```python
MIN_SAMPLES_PER_CWE = 5      # 每个 CWE 类别的最小样本数
TOP_K_PER_CWE = 5            # 为每个 CWE 保留的 Top 注意力头数量
```

## 分析结果解读

### 重要性分数
- **正值**：该注意力头在检测这个 CWE 时比检测安全代码更活跃
- **负值**：该注意力头在检测安全代码时更活跃
- **绝对值大**：该注意力头对区分该 CWE 和安全代码更有辨别力

### 热力图解读
- **颜色**：红色表示高激活，蓝色表示低激活
- **模式**：垂直方向的颜色差异表明不同 CWE 使用不同的注意力头
- **聚类**：相似颜色模式的 CWE 可能具有相似的检测机制

### 重叠矩阵解读
- **对角线**：总是最大值（自己和自己完全重叠）
- **低重叠**：表明两个 CWE 类别使用不同的注意力机制
- **高重叠**：表明两个 CWE 类别可能共享相似的检测模式

## 研究价值

1. **模型可解释性**：理解模型如何区分不同类型的漏洞
2. **特征工程**：识别对特定漏洞类型重要的注意力头
3. **模型改进**：为不同 CWE 类别设计专门的注意力机制
4. **迁移学习**：了解哪些注意力头可以跨 CWE 类别通用
5. **检测优化**：针对特定 CWE 类别优化注意力权重

## 使用示例

```bash
# 运行分析脚本
python script/attention_analysis.py

# 查看 CWE 分析结果
ls plots/attention_analysis_*/cwe_*.png

# 查看 CWE 数据
cat log/attention_analysis_*/cwe_attention_analysis.json | jq
```

## 未来扩展方向

1. 添加统计显著性检验（如 t-test）来确认不同 CWE 的注意力差异
2. 聚类分析：自动将 CWE 根据注意力模式聚类
3. 注意力头消融实验：测试移除特定头对特定 CWE 检测的影响
4. 时间序列分析：研究注意力模式在不同层之间的演化
5. 跨数据集验证：在其他漏洞检测数据集上验证发现的模式








