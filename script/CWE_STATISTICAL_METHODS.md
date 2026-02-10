# CWE Attention Head 统计分析方法说明

## 研究问题

**不同的CWE类型是否使用了不同的attention heads?**

## 方法概述

本分析使用多种统计方法从不同角度验证CWE类型与attention head使用模式之间的关系。

---

## 统计方法详解

### 1. 统计显著性检验 (Statistical Significance Tests)

#### 1.1 Kruskal-Wallis H 检验
- **目的**: 检验不同CWE类型在同一attention head上的importance分数是否有显著差异
- **原理**: 非参数检验,不假设数据正态分布
- **零假设**: 所有CWE组的分布相同
- **如何解读**:
  - `p < 0.05`: 拒绝零假设,说明不同CWE在该head上有显著差异
  - 显著的head数量越多,说明CWE之间的差异越大

#### 1.2 卡方独立性检验 (Chi-square Test)
- **目的**: 检验CWE类型与top attention head选择是否独立
- **原理**: 比较观察频数与期望频数的差异
- **零假设**: CWE类型与head选择相互独立
- **如何解读**:
  - `p < 0.05`: CWE类型与head选择有显著关联
  - Chi-square值越大,关联越强

---

### 2. 相似性/距离度量 (Similarity and Distance Metrics)

#### 2.1 Jaccard 相似度
- **定义**: `J(A,B) = |A∩B| / |A∪B|`
- **目的**: 测量不同CWE的top-k heads集合的重叠程度
- **取值范围**: [0, 1]
- **如何解读**:
  - `J = 0`: 完全不同,没有共同的top heads
  - `J = 1`: 完全相同,top heads完全一致
  - **平均Jaccard < 0.5**: 说明CWE之间的attention模式差异较大
  - **平均Jaccard > 0.7**: 说明CWE之间使用相似的attention heads

#### 2.2 余弦相似度 (Cosine Similarity)
- **定义**: 基于完整importance向量计算角度相似性
- **目的**: 考虑所有heads的importance,而非仅top-k
- **取值范围**: [-1, 1],通常为[0, 1]
- **如何解读**:
  - 接近1: CWE的attention分布非常相似
  - 接近0: CWE的attention模式正交(不相关)

#### 2.3 Jensen-Shannon 散度 (JS Divergence)
- **定义**: 对称化的KL散度,测量概率分布差异
- **目的**: 量化attention head分布的差异程度
- **取值范围**: [0, 1]
- **如何解读**:
  - `JS = 0`: 分布完全相同
  - `JS = 1`: 分布完全不同
  - **平均JS > 0.3**: 说明CWE之间的分布有明显差异
  - **最大JS > 0.6**: 存在差异极大的CWE对

---

### 3. 效应大小分析 (Effect Size)

#### 3.1 互信息 (Mutual Information)
- **定义**: `I(X;Y) = H(X) + H(Y) - H(X,Y)`
- **目的**: 测量CWE类型与attention head选择之间的信息依赖强度
- **归一化互信息 (NMI)**: 范围[0, 1],便于解释
- **如何解读**:
  - `NMI < 0.1`: 几乎独立
  - `0.1 ≤ NMI < 0.3`: 弱依赖
  - `0.3 ≤ NMI < 0.7`: 中等依赖 ✓
  - `NMI ≥ 0.7`: 强依赖 ✓✓
  - **NMI > 0.3是支持假设的重要证据**

#### 3.2 Cohen's d
- **定义**: `d = (μ₁ - μ₂) / σpooled`
- **目的**: 标准化效应大小,测量两组之间的实际差异大小
- **如何解读**:
  - `|d| < 0.2`: 微小效应
  - `0.2 ≤ |d| < 0.5`: 小效应
  - `0.5 ≤ |d| < 0.8`: 中等效应
  - `|d| ≥ 0.8`: 大效应
  - **有多个d > 0.5的CWE对说明实际差异显著**

---

### 4. 排列检验 (Permutation Test)

- **目的**: 通过随机化建立零假设分布,计算观察统计量的p值
- **原理**:
  1. 计算观察到的统计量(如平均Jaccard相似度)
  2. 随机打乱CWE标签10,000次
  3. 每次计算统计量,建立零假设分布
  4. 计算观察值的p值

- **如何解读**:
  - **零假设**: CWE标签与attention模式无关
  - `p < 0.05`: 拒绝零假设,说明CWE确实与attention模式相关
  - **这是最直接的证据!**
  - 如果观察到的相似度显著**低于**随机期望,说明CWE使用了不同的heads

---

### 5. 聚类分析 (Clustering Analysis)

#### 5.1 层次聚类 (Hierarchical Clustering)
- **目的**: 基于attention模式对CWE进行聚类
- **Cophenetic相关系数**:
  - 衡量聚类树保留原始距离的程度
  - `r > 0.8`: 好的聚类结构 ✓
  - `r > 0.6`: 可接受的结构
  - `r < 0.5`: 聚类结构不清晰

#### 5.2 轮廓系数 (Silhouette Score)
- **定义**: `s = (b - a) / max(a, b)`
  - `a`: 样本到同簇其他点的平均距离
  - `b`: 样本到最近其他簇的平均距离
- **取值范围**: [-1, 1]
- **如何解读**:
  - `s > 0.7`: 强聚类结构 ✓✓
  - `s > 0.5`: 合理的聚类 ✓
  - `s > 0.25`: 弱但存在的结构
  - `s < 0.25`: 无明显聚类结构
  - **如果某个聚类数的silhouette > 0.5,说明CWE可以根据attention模式自然分组**

#### 5.3 t-SNE 可视化
- **目的**: 将高维attention模式投影到2D平面
- **如何解读**:
  - 相似的CWE会在2D空间中聚集在一起
  - 如果CWE明显分成几组,支持"不同CWE使用不同heads"的假设

---

## 综合判断标准

要得出"不同CWE使用不同attention heads"的结论,需要满足以下**至少3条**:

### ✓ 强证据 (满足3-4条即可下结论)

1. **排列检验显著** (`p < 0.05`)
   - 这是最直接的证据

2. **归一化互信息中等以上** (`NMI > 0.3`)
   - 说明CWE类型与head选择有实质性依赖关系

3. **低Jaccard相似度** (`平均 < 0.5`)
   - 说明不同CWE的top heads重叠较少

4. **合理的聚类结构** (`Silhouette > 0.25` 或 `Cophenetic > 0.6`)
   - 说明CWE可以根据attention模式区分

### ⚠️ 中等证据 (满足2条)

可能存在差异,但需要更多数据或改进分析方法

### ❌ 弱证据 (满足0-1条)

不支持假设,可能的原因:
- 样本量不足
- CWE之间本身共享底层模式
- 模型使用分布式而非专门化的表示

---

## 运行分析

### 步骤1: 提交作业

```bash
cd /home/chun7871/lu2025-17-14/chun7871/script
sbatch cwe_statistical.sbatch
```

### 步骤2: 监控进度

```bash
# 查看作业状态
squeue -u $USER

# 实时查看输出
tail -f slurm_output/cwe_statistical_<job_id>.out
```

### 步骤3: 查看结果

```bash
# 查看最新的分析报告
ls -lt log/cwe_statistical_*/STATISTICAL_ANALYSIS_REPORT.md | head -1 | awk '{print $NF}' | xargs cat

# 查看生成的图表
ls plots/cwe_statistical_*/
```

---

## 输出文件说明

### 图表文件 (plots/cwe_statistical_YYYYMMDD_HHMMSS/)

1. **jaccard_similarity.png**
   - Jaccard相似度矩阵热图
   - 颜色越深(红色)表示相似度越低,差异越大

2. **jensen_shannon_divergence.png**
   - JS散度矩阵热图
   - 颜色越深(红色)表示分布差异越大

3. **hierarchical_clustering.png**
   - 层次聚类树状图
   - 高度表示距离,距离越大差异越大

4. **permutation_test.png**
   - 排列检验结果分布图
   - 红色虚线是观察值,灰色是零假设分布
   - 如果红线在灰色分布的尾部,说明显著

5. **tsne_visualization.png**
   - t-SNE 2D投影图
   - CWE之间的距离表示attention模式的差异

### 报告文件 (log/cwe_statistical_YYYYMMDD_HHMMSS/)

1. **STATISTICAL_ANALYSIS_REPORT.md**
   - 完整的分析报告
   - 包含所有测试结果和综合结论

2. **statistical_results.json**
   - 所有统计结果的JSON格式
   - 便于后续程序化处理

---

## 示例解读

### 场景1: 强证据支持

```
✓ Permutation test: p = 0.0023 (significant)
✓ Normalized MI: 0.42 (moderate dependence)
✓ Average Jaccard: 0.31 (low overlap)
✓ Silhouette score: 0.58 (good clustering)

结论: 🎯 STRONG EVIDENCE
不同CWE类型确实使用了显著不同的attention heads
```

### 场景2: 证据不足

```
✗ Permutation test: p = 0.234 (not significant)
✗ Normalized MI: 0.15 (weak dependence)
✗ Average Jaccard: 0.68 (high overlap)
? Silhouette score: 0.23 (weak structure)

结论: ❌ WEAK EVIDENCE
没有足够证据支持CWE使用不同的attention patterns
可能原因: 样本不足,或CWE共享底层检测机制
```

---

## 方法论优势

1. **多角度验证**: 不依赖单一统计量
2. **非参数方法**: 不假设数据分布
3. **排列检验**: 直接估计p值,不依赖理论分布
4. **效应大小**: 除了显著性,还考虑实际差异大小
5. **可视化**: 提供直观的图表支持

---

## 注意事项

### 样本量要求

- 每个CWE至少需要 **5个样本** 才纳入分析
- 样本量越大,统计效力越高
- 如果某些CWE样本过少,考虑:
  - 收集更多数据
  - 将相关CWE分组(如CWE-119/125/787都是内存相关)

### 多重比较校正

- 如果进行大量成对比较,考虑Bonferroni校正
- 调整显著性水平: `α_adjusted = 0.05 / n_comparisons`

### 解释因果关系

- 这些方法只能证明**关联**,不能证明**因果**
- "不同CWE使用不同heads"可能是因为:
  - 模型学到了CWE特定的检测机制 ✓
  - 不同CWE的代码长度/复杂度不同
  - 数据偏差

---

## 参考文献

- Kruskal-Wallis Test: Non-parametric alternative to one-way ANOVA
- Jensen-Shannon Divergence: Information theory measure of distribution similarity
- Permutation Test: Good (2005). Permutation, Parametric and Bootstrap Tests
- Mutual Information: Cover & Thomas (2006). Elements of Information Theory
- Silhouette Coefficient: Rousseeuw (1987). Silhouettes: A graphical aid

---

## 联系与支持

如有问题或需要调整分析参数,请修改脚本中的配置部分:

```python
# Configuration section in cwe_attention_statistical_analysis.py
TOP_K = 5              # 每个CWE考虑的top-k heads
N_PERMUTATIONS = 10000 # 排列检验次数
ALPHA = 0.05           # 显著性水平
```

---

**生成日期**: 2025-12-30
**脚本版本**: v1.0






