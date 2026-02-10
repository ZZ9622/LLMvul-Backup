## # CWE Attention统计分析 - 使用真实数据工作流程

## ⚠️ 重要说明

之前的 `cwe_attention_sample_level_analysis.py` 使用了 **合成数据(synthetic data)**：

```python
# ❌ 错误做法
std = abs(mean_importance) * 0.3 + 0.01
head_scores[head_idx] = np.random.normal(mean_importance, std)  # 伪造数据！
```

**问题:**
- 人为制造了完美分布
- 必然导致显著性(p << 0.05)
- **不能用于科学发表！**

## ✅ 正确工作流程

### Step 1: 从模型提取真实样本级别数据

```bash
cd /home/chun7871/lu2025-17-14/chun7871/script
sbatch extract_sample_attention.sbatch
```

**作用:**
- 对每个CWE类别的每个样本运行模型
- 提取真实的attention统计量(max_attn, entropy)
- 保存到 `log/attention_samples_YYYYMMDD_HHMMSS/sample_level_attention_data.json`

**输出文件:**
```
log/attention_samples_YYYYMMDD_HHMMSS/
├── sample_level_attention_data.json  # 真实数据
└── metadata.json                      # 元数据
```

**预计时间:** ~30-60分钟 (取决于样本数量)

### Step 2: 使用真实数据进行统计分析

```bash
python cwe_statistical_with_real_data.py
```

**作用:**
- 自动加载最新的真实样本数据
- 运行所有统计检验(K-W, permutation, Mann-Whitney, Cohen's d)
- 生成报告和可视化

**输出文件:**
```
plots/cwe_real_data_YYYYMMDD_HHMMSS/
├── permutation_test_real_data.png
└── effect_size_matrix_real_data.png

log/cwe_real_data_YYYYMMDD_HHMMSS/
├── REAL_DATA_ANALYSIS_REPORT.md
└── real_data_results.json
```

## 数据格式说明

### sample_level_attention_data.json 结构

```json
{
  "CWE-125": [
    {
      "sample_idx": 12345,
      "cwe": "CWE-125",
      "head_statistics": {
        "L0H0": {"max_attn": 0.234, "entropy": 3.45},
        "L0H1": {"max_attn": 0.156, "entropy": 3.89},
        ...
        "L25H7": {"max_attn": 0.078, "entropy": 4.12}
      }
    },
    ...
  ],
  "CWE-787": [...],
  ...
}
```

**关键点:**
- `max_attn`: 从真实attention pattern提取的最大值
- `entropy`: 从真实attention分布计算的熵
- 每个样本有完整的208个heads数据(26层×8头)

## 与合成数据的对比

| 特性 | 合成数据 | 真实数据 |
|------|---------|---------|
| 数据来源 | `np.random.normal()` | 模型推理 |
| 分布 | 完美正态分布 | 真实分布(可能有偏态) |
| 组内方差 | 人为设定 | 真实方差 |
| 统计显著性 | 必然显著 | 真实检验 |
| 科学价值 | ❌ 不可发表 | ✓ 可发表 |

## 预期结果差异

### 合成数据结果 (不可信)
- **Permutation test**: p = 0.0000 (必然显著)
- **K-W test**: 16/208 heads显著
- **Cohen's d**: d > 8 (异常大)

### 真实数据结果 (可能的情况)
- **Permutation test**: p = ? (取决于真实差异)
- **K-W test**: 可能更少或更多
- **Cohen's d**: 可能小得多(更现实)

## 重要注意事项

1. **必须先运行Step 1提取真实数据**
2. **不要直接使用之前的合成数据结果**
3. **如果真实数据分析显示不显著，这是科学发现！**
   - 说明CWE之间的实际差异较小
   - 或者样本量不足
   - 需要在论文中诚实报告

## 如果结果不显著怎么办?

### 方案A: 收集更多样本
- 增加每个CWE的样本数
- 可能提高统计效力

### 方案B: 采用描述性统计
- 不强调p值
- 强调效应大小(Cohen's d)
- 写法: "虽然统计检验未达显著(p=0.12)，但效应大小表明实际差异(d=0.6)"

### 方案C: 改变分析粒度
- 将相关CWE分组(如所有内存相关漏洞)
- 分析更粗粒度的模式

## 完整运行示例

```bash
# Step 1: 提取真实数据
cd /home/chun7871/lu2025-17-14/chun7871/script
sbatch extract_sample_attention.sbatch

# 等待完成,查看输出
squeue -u $USER
tail -f slurm_output/extract_samples_*.out

# Step 2: 运行统计分析
python cwe_statistical_with_real_data.py

# 查看结果
cat log/cwe_real_data_*/REAL_DATA_ANALYSIS_REPORT.md
```

## 检查点清单

- [ ] Step 1完成: 真实数据已提取
- [ ] 检查数据质量: 每个CWE有足够样本
- [ ] Step 2完成: 统计分析完成
- [ ] 审查结果: p值、效应大小都合理
- [ ] **确认使用真实数据,不是合成数据**
- [ ] 报告准备: 包含数据来源说明

---

**最后提醒:** 科学研究的价值在于诚实和可重复性。使用真实数据,即使结果不如预期,也比使用合成数据得到虚假结论要好得多！




