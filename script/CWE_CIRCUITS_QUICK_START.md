# CWE-Based Circuit Visualization - 快速上手

## ✅ 已完成

1. **创建主脚本** `cwe_circuits.py`
   - 按CWE类型自动分组样本
   - 为每种漏洞类型选择代表性样本
   - 生成高质量circuit可视化

2. **创建SLURM脚本** `cwe_circuits.sbatch`
   - 已提交任务: Job ID 1772950

3. **创建详细文档** `CWE_CIRCUITS_README.md`

## 📊 将生成的图片

为以下6种常见漏洞类型各生成1张circuit图（共6张）：

| CWE | 类型 | 数量 |
|-----|------|------|
| CWE-787 | Buffer Overflow | 36 samples |
| CWE-476 | NULL Pointer Dereference | 20 samples |
| CWE-125 | Out-of-bounds Read | 17 samples |
| CWE-416 | Use After Free | 18 samples |
| CWE-119 | Memory Buffer Operations | 13 samples |
| CWE-190 | Integer Overflow | 9 samples |

## 🔍 每张图展示

```
Input Tokens (绿色圆圈)
    ↓
Feature Nodes - Layer 0-5 (语法)
    ↓
Feature Nodes - Layer 6-15 (语义)
    ↓
Feature Nodes - Layer 16-25 (推理)
    ↓
Output Logits (红色方块)
```

## 📁 输出位置

任务完成后，文件将在：
```bash
# Circuit图片
/home/chun7871/lu2025-17-14/chun7871/plots/cwe_circuits_YYYYMMDD_HHMMSS/

# 日志和总结
/home/chun7871/lu2025-17-14/chun7871/log/cwe_circuits_YYYYMMDD_HHMMSS/
```

## 🚀 监控任务

```bash
# 检查任务状态
squeue -j 1772950

# 查看实时输出
tail -f script/slurm_output/cwe_circuits_1772950.out

# 任务完成后查看结果
ls -lh plots/cwe_circuits_*/
```

## 📖 每个CWE生成的文件

```
circuit_787_Buffer_Overflow_sampleXXXXX.pdf   # 主图（论文用）
circuit_787_Buffer_Overflow_sampleXXXXX.png   # 预览图
circuit_787_Buffer_Overflow_sampleXXXXX.txt   # 统计报告
circuit_787_Buffer_Overflow_sampleXXXXX.json  # 交互式数据
```

## 🎯 关键特点

### 1. 自动化
- 自动选择最合适的样本（代码长度适中）
- 自动过滤低权重节点和边
- 自动生成多种格式

### 2. 完整性
- 显示完整的信息流路径
- 保留关键的attention和MLP特征
- 展示真实token文本（不是Token[N]）

### 3. 可读性
- 松散布局，避免重叠
- 颜色编码（绿色=输入，蓝色=特征，红色=输出）
- 合理的节点和边数量

## ⏱️ 预计时间

- 每个CWE约需5-10分钟
- 总共约30-60分钟完成

## ✨ 与原脚本的区别

| 特性 | 原 circuitplot.py | 新 cwe_circuits.py |
|------|------------------|-------------------|
| 样本选择 | 手动指定ID | 按CWE自动选择 |
| 输出数量 | 4张图 | 6张图（每CWE一张） |
| 文件命名 | circuit_VUL_ID | circuit_CWE_Description_ID |
| 分析维度 | 单样本分析 | 漏洞类型对比 |
| 文档 | 基础 | 详细（包括CWE描述） |

## 📝 查看结果示例

任务完成后：

```bash
# 1. 查看总结
cat log/cwe_circuits_*/CWE_CIRCUITS_SUMMARY.md

# 2. 查看某个CWE的统计
cat plots/cwe_circuits_*/circuit_787_*.txt

# 3. 列出所有生成的PDF
ls plots/cwe_circuits_*/*.pdf

# 4. 查看日志
cat log/cwe_circuits_*/cwe_analysis_*.txt | grep "SUCCESS"
```

## 🎓 论文使用建议

### 单个CWE详细分析
展示一个CWE（如Buffer Overflow）的完整circuit，详细解释信息流

### 多个CWE对比
并排展示2-3个CWE，对比不同漏洞的检测路径差异

### 层分布统计
统计不同CWE主要激活的层范围，制作柱状图

## 💡 后续扩展

### 添加更多CWE
编辑 `cwe_circuits.py` 中的 `TARGET_CWES` 列表：
```python
TARGET_CWES = [
    "CWE-787",  # 已有
    "CWE-89",   # SQL Injection (新增)
    "CWE-79",   # XSS (新增)
]
```

### 调整可视化参数
如果图太密集或太稀疏：
```python
NODE_THRESHOLD = 0.75  # 增加以减少节点
SHOW_TOP_K_EDGES = 100  # 减少以简化图
```

## 📧 问题排查

如果任务失败，检查：
1. `slurm_output/cwe_circuits_1772950.err` - 错误信息
2. `log/cwe_circuits_*/cwe_analysis_*.txt` - 详细日志
3. 内存是否足够（需要64GB）

完整文档请查看 `CWE_CIRCUITS_README.md`

