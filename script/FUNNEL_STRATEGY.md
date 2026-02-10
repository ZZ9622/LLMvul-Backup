# 🎯 三阶段漏斗筛选策略

根据 Gemini 的建议，实现"漏斗筛选法"选择最有代表性的2-4个样本进行详细可视化。

## 📋 完整流程

### 阶段 1: 快速筛选（运行 select_samples.py）

**目的：** 扫描所有472个样本，收集关键统计，推荐"三大金刚"

**运行方法：**
```bash
cd /home/chun7871/lu2025-17-14/chun7871/script
sbatch run_select.sbatch
```

**输出文件：**
1. `sample_selection_results.json` - 所有472个样本的统计
2. `recommended_samples.json` - 推荐的样本ID

**筛选标准（三大金刚）：**

#### 1. "教科书级的漏洞" (Textbook Vulnerability)
- **用途**: 论文主图 (Figure 1)
- **标准**:
  - True Positive (标签VUL，预测VUL)
  - 高置信度 (>90%)
  - 适中的活跃节点数 (500-2000)
  - 代码长度适中 (50-200单词)
- **权重**: 
  - 置信度 40%
  - 节点数适中性 30%
  - 代码长度适中性 30%
- **目标**: 证明模型能精准捕捉漏洞逻辑流

#### 2. "完美的防御" (Perfect Defense)
- **用途**: 对比图 (Figure 2)
- **标准**:
  - True Negative (标签NONVUL，预测NONVUL)
  - 高置信度
  - 有深层推理 (Layer 20+节点比例高)
  - 代码长度适中
- **权重**:
  - 置信度 40%
  - 深层节点比例 40%
  - 代码长度适中性 20%
- **预期**: 图中应有蓝色抑制线，显示安全检查的作用

#### 3. "深层推理者" (Deep Reasoner)
- **用途**: 补充材料或Discussion
- **标准**:
  - 涉及最深层 (Layer 20-25大量节点)
  - 复杂推理路径
  - 预测正确
- **权重**:
  - 最深层 50%
  - 深层节点比例 50%
- **目标**: 反驳"只是关键词匹配"的质疑

### 阶段 2: 人工确认

1. **查看推荐结果：**
```bash
cat recommended_samples.json
```

输出示例：
```json
{
  "textbook_vulnerability": [42, 156, 203],
  "perfect_defense": [89, 145, 221],
  "deep_reasoner": [67, 178, 234]
}
```

2. **查看原始代码：**
```bash
# 在 primevul236.jsonl 或 primenonvul236.jsonl 中查找对应idx的代码
grep '"idx": 42' data/primevul236.jsonl
```

3. **人工选择2-3个：**
   - 代码逻辑清晰
   - 不含太多注释
   - 长度适中（避免超过50行）
   - 包含典型漏洞特征（如strcpy, buffer等）

### 阶段 3: 详细可视化（运行 prime2.py）

1. **编辑 prime2.py：**
```python
# 在文件顶部设置
TARGET_IDS = [42, 89, 178]  # 你选择的样本ID
```

2. **运行完整分析：**
```bash
sbatch run2.sbatch
```

3. **输出：**
   - `circuit_statistics.json` - 所有样本统计
   - `circuit_target_vul_42.pdf` - 你选择的样本的详细图
   - `circuit_target_nonvul_89.pdf`
   - `circuit_target_vul_178.pdf`
   - LaTeX section

## 📊 优势

### vs 全部生成472张图：
- ❌ **472张图**: 占用大量空间，极其缓慢，无人阅读
- ✅ **2-3张精选图**: 节省时间，论文合适，重点突出

### vs 随机选择：
- ❌ **随机选择**: 可能选到平庸样本
- ✅ **智能筛选**: 确保代表性和说服力

## 🎨 预期的"三大金刚"图表

### 图1: 教科书级漏洞
```
Input Tokens:
  strcpy ──┐
  char   ──┤
  [10]   ──┴→ 红色箭头 → Layer 10-18 → "复制操作" → Layer 20 → Vulnerable
  
清晰的从底到顶的正向通路
高置信度 (>90%)
```

### 图2: 完美防御
```
Input Tokens:
  if     ──┐
  strlen ──┤
  check  ──┴→ 蓝色箭头（负权重）→ Layer 15 → 抑制 Vulnerable
  
明显的抑制连线
展示模型的辨别能力
```

### 图3: 深层推理
```
复杂的多层推理路径
涉及 Layer 20-25 的大量节点
证明不是简单的关键词匹配
```

## 🚀 执行步骤

### 步骤 1: 运行筛选脚本
```bash
cd /home/chun7871/lu2025-17-14/chun7871/script
sbatch run_select.sbatch

# 等待完成（约2-4小时）
# 查看输出
cat slurm_output/slurmselect_*.out
```

### 步骤 2: 查看推荐结果
```bash
# 查看推荐ID
cat recommended_samples.json

# 查看完整统计（可选）
python -c "
import json
with open('sample_selection_results.json') as f:
    data = json.load(f)
# 查看推荐样本的详细信息
for idx in [42, 89, 178]:  # 替换为推荐的ID
    sample = next(s for s in data if s['idx'] == idx)
    print(f\"ID {idx}: {sample['tag']}, conf={sample['confidence']:.3f}, nodes={sample['active_nodes']}\")
"
```

### 步骤 3: 查看原始代码
```bash
# 假设推荐ID是42（VUL）
grep -A 50 '"idx": 42' data/primevul236.jsonl | head -60

# 查看多个
for id in 42 89 178; do
    echo "=== Sample $id ==="
    grep -A 20 "\"idx\": $id" data/*.jsonl | head -25
done
```

### 步骤 4: 选择最终样本

根据代码质量选择2-3个：
- ✅ 逻辑清晰
- ✅ 典型特征明显
- ✅ 长度适中
- ❌ 避免太多注释
- ❌ 避免超长代码

### 步骤 5: 设置TARGET_IDS并运行
```bash
# 编辑 prime2.py
vim prime2.py
# 修改: TARGET_IDS = [你选的ID]

# 运行完整分析
sbatch run2.sbatch
```

## 📝 输出检查清单

阶段1完成后：
- [ ] `sample_selection_results.json` 存在
- [ ] `recommended_samples.json` 存在
- [ ] 推荐了9个ID (每类3个)

阶段2完成后：
- [ ] 查看了推荐样本的原始代码
- [ ] 选择了2-3个最佳样本
- [ ] 在prime2.py中设置了TARGET_IDS

阶段3完成后：
- [ ] 生成了2-3张高质量PDF图
- [ ] 每张图都显示真实token文本
- [ ] 每张图都有清晰的信息流
- [ ] LaTeX section已生成

## 🎯 论文使用建议

- **Figure 1 (主图)**: 教科书级漏洞 - 放在Results正文
- **Figure 2 (对比)**: 完美防御 - 放在Results正文对比
- **Figure 3 (可选)**: 深层推理 - 放在Discussion或附录

每张图配文字说明：
- 描述代码特征
- 指出关键路径
- 解释模型推理过程

## 🔍 故障排除

**Q: 筛选脚本运行时间太长？**
A: 正常。472个样本约需2-4小时。可以监控进度：
```bash
tail -f slurm_output/slurmselect_*.out
```

**Q: 推荐的样本代码太长？**
A: 在人工选择阶段跳过它，选择次优但更清晰的样本。

**Q: TARGET_IDS设置后还是用自动策略？**
A: 检查ID是否正确，是否在472个样本中。

**Q: 想要更多推荐？**
A: 编辑 `select_samples.py`，修改 `[:3]` 为 `[:5]`。

---

**状态**: 所有脚本已准备就绪！
**下一步**: 运行 `sbatch run_select.sbatch` 开始筛选！

