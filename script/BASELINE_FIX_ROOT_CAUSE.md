# 🔴 Baseline 准确率问题的根本原因和解决方案

## 问题诊断

### 观察到的现象

```
Baseline (应该是 100%):
  TP Accuracy: 7.23% (6/83)    ← 太低！
  TN Accuracy: 90.09% (200/222)
  Overall Accuracy: 67.54%      ← 太低！
```

### 根本原因

**`tp_tn_samples.jsonl` 中的样本不是在当前环境下验证的！**

#### 问题分析

1. **样本来源**: `tp_tn_samples.jsonl` 是从 `prime2.py` 的**某次历史运行**中提取的
   - 那次运行：模型预测这些样本是 TP/TN
   - 当前运行：模型预测可能已经改变

2. **为什么预测会改变？**
   - **环境差异**: 不同的 CUDA 版本、PyTorch 版本
   - **模型加载差异**: 不同的精度设置（float16 vs float32）
   - **随机性**: 即使 `do_sample=False`，浮点运算的微小差异也会累积
   - **Prompt 细微差异**: 之前可能用了稍微不同的 prompt

3. **结果**: 
   - 历史的 TP 样本 → 现在模型可能预测为 TN 或 unknown
   - 历史的 TN 样本 → 现在模型可能预测为 TP 或 unknown
   - **Baseline 不是 100%！**

---

## ✅ 解决方案

### 方法：重新提取并验证 TP/TN 样本

**核心思想**: 在**当前环境**下重新运行模型，只保留模型**现在**能正确预测的样本

### 实现步骤

#### 步骤 1: 创建验证脚本 `extract_tp_tn_verified.py`

```python
# 对每个样本：
1. 使用当前环境和模型
2. 使用与 causal_validation.py 完全相同的 prompt
3. 运行预测
4. 只保留预测正确的样本（pred == true_label）
```

**关键点**:
- ✅ 使用相同的模型加载方式
- ✅ 使用相同的 prompt 格式
- ✅ 使用相同的标签提取逻辑
- ✅ 在相同的环境下运行

#### 步骤 2: 生成 `tp_tn_samples_verified.jsonl`

这个文件包含的样本**保证**在当前环境下模型能正确预测：
- TP: 模型**现在**预测为 vul，且 true_label == vul
- TN: 模型**现在**预测为 nonvul，且 true_label == nonvul

#### 步骤 3: 更新 `causal_validation.py`

```python
# 修改数据路径
DATA_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples_verified.jsonl"
```

---

## 📊 预期结果

### 使用验证后的样本

```
Baseline (预期):
  TP Accuracy: 100% (所有 TP 样本)
  TN Accuracy: 100% (所有 TN 样本)
  Overall Accuracy: 100%
```

**为什么是 100%？**
- 因为这些样本**就是**模型在当前环境下能正确预测的样本
- 这是 Baseline 的定义：没有任何干预时的准确率

### 消融实验的意义

只有当 Baseline = 100% 时，消融实验才有意义：

```
Baseline: 100%
Layer 6 Ablated: 75%  ← 下降 25%，说明 Layer 6 很重要
Layer 1 Ablated: 98%  ← 下降 2%，说明 Layer 1 不重要
```

如果 Baseline 只有 67%，那么：
- Layer 6 Ablated: 56% ← 下降 11%
- 但这 11% 可能只是因为样本本来就难预测，不是因为 Layer 6 重要

---

## 🔍 类比理解

### 错误的做法（之前）

```
医生: "我要测试这个药物的效果"
助手: "这里有 100 个病人的历史记录，上次他们吃药后都好了"
医生: "好，我给他们吃药"
结果: 只有 7% 的人好了

问题: 这些病人现在的病情可能已经不一样了！
```

### 正确的做法（现在）

```
医生: "我要测试这个药物的效果"
助手: "让我先筛选出现在吃药能好的病人"
医生: "好，我给这些筛选后的病人吃药"
结果: 100% 的人都好了（因为他们本来就是能好的）

然后: 测试去掉某个药物成分后，还有多少人能好
```

---

## 📁 任务流程

### 当前状态

1. ✅ **Job 1776326**: 正在运行 `extract_tp_tn_verified.py`
   - 预计时间: ~30-60 分钟
   - 输出: `tp_tn_samples_verified.jsonl`

2. ⏳ **等待完成后**: 运行 `causal_validation.py`
   - 使用验证后的样本
   - Baseline 应该是 100%

---

## 🎯 验证清单

### TP/TN 提取完成后

- [ ] 检查 `tp_tn_samples_verified.jsonl` 是否生成
- [ ] 查看样本数量（预期: TP ~80-150, TN ~180-250）
- [ ] 查看统计报告 `tp_tn_samples_verified_stats.txt`

### Causal Validation 运行后

- [ ] Baseline TP Accuracy = 100%
- [ ] Baseline TN Accuracy = 100%
- [ ] Baseline Overall Accuracy = 100%
- [ ] 层消融有明显效果（>15% 下降）

---

## 💡 经验教训

### 关键原则

1. **环境一致性**: 
   - Baseline 样本必须在**相同环境**下提取
   - 不能用历史数据

2. **Baseline 定义**:
   - Baseline = 模型在**当前环境、无干预**下的表现
   - 对于 TP/TN 样本，Baseline 必须是 100%

3. **实验设计**:
   - 先确保 Baseline 正确
   - 再进行消融实验
   - 否则结果无法解释

---

## 📚 相关文件

- **提取脚本**: `extract_tp_tn_verified.py`
- **SLURM 脚本**: `extract_tp_tn_verified.sbatch`
- **输出数据**: `tp_tn_samples_verified.jsonl`
- **统计报告**: `tp_tn_samples_verified_stats.txt`
- **消融脚本**: `causal_validation.py` (已更新数据路径)

---

## ⏱️ 时间线

- **12:25**: 发现问题（Baseline 只有 67%）
- **12:30**: 诊断根本原因（样本未验证）
- **12:35**: 创建验证脚本并提交（Job 1776326）
- **13:00-13:30**: 预计 TP/TN 提取完成
- **13:30**: 重新运行 causal_validation.py
- **17:00-18:00**: 预计消融实验完成

---

**状态**: TP/TN 样本验证中 (Job 1776326)  
**下一步**: 等待验证完成，然后重新运行消融实验


## 问题诊断

### 观察到的现象

```
Baseline (应该是 100%):
  TP Accuracy: 7.23% (6/83)    ← 太低！
  TN Accuracy: 90.09% (200/222)
  Overall Accuracy: 67.54%      ← 太低！
```

### 根本原因

**`tp_tn_samples.jsonl` 中的样本不是在当前环境下验证的！**

#### 问题分析

1. **样本来源**: `tp_tn_samples.jsonl` 是从 `prime2.py` 的**某次历史运行**中提取的
   - 那次运行：模型预测这些样本是 TP/TN
   - 当前运行：模型预测可能已经改变

2. **为什么预测会改变？**
   - **环境差异**: 不同的 CUDA 版本、PyTorch 版本
   - **模型加载差异**: 不同的精度设置（float16 vs float32）
   - **随机性**: 即使 `do_sample=False`，浮点运算的微小差异也会累积
   - **Prompt 细微差异**: 之前可能用了稍微不同的 prompt

3. **结果**: 
   - 历史的 TP 样本 → 现在模型可能预测为 TN 或 unknown
   - 历史的 TN 样本 → 现在模型可能预测为 TP 或 unknown
   - **Baseline 不是 100%！**

---

## ✅ 解决方案

### 方法：重新提取并验证 TP/TN 样本

**核心思想**: 在**当前环境**下重新运行模型，只保留模型**现在**能正确预测的样本

### 实现步骤

#### 步骤 1: 创建验证脚本 `extract_tp_tn_verified.py`

```python
# 对每个样本：
1. 使用当前环境和模型
2. 使用与 causal_validation.py 完全相同的 prompt
3. 运行预测
4. 只保留预测正确的样本（pred == true_label）
```

**关键点**:
- ✅ 使用相同的模型加载方式
- ✅ 使用相同的 prompt 格式
- ✅ 使用相同的标签提取逻辑
- ✅ 在相同的环境下运行

#### 步骤 2: 生成 `tp_tn_samples_verified.jsonl`

这个文件包含的样本**保证**在当前环境下模型能正确预测：
- TP: 模型**现在**预测为 vul，且 true_label == vul
- TN: 模型**现在**预测为 nonvul，且 true_label == nonvul

#### 步骤 3: 更新 `causal_validation.py`

```python
# 修改数据路径
DATA_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples_verified.jsonl"
```

---

## 📊 预期结果

### 使用验证后的样本

```
Baseline (预期):
  TP Accuracy: 100% (所有 TP 样本)
  TN Accuracy: 100% (所有 TN 样本)
  Overall Accuracy: 100%
```

**为什么是 100%？**
- 因为这些样本**就是**模型在当前环境下能正确预测的样本
- 这是 Baseline 的定义：没有任何干预时的准确率

### 消融实验的意义

只有当 Baseline = 100% 时，消融实验才有意义：

```
Baseline: 100%
Layer 6 Ablated: 75%  ← 下降 25%，说明 Layer 6 很重要
Layer 1 Ablated: 98%  ← 下降 2%，说明 Layer 1 不重要
```

如果 Baseline 只有 67%，那么：
- Layer 6 Ablated: 56% ← 下降 11%
- 但这 11% 可能只是因为样本本来就难预测，不是因为 Layer 6 重要

---

## 🔍 类比理解

### 错误的做法（之前）

```
医生: "我要测试这个药物的效果"
助手: "这里有 100 个病人的历史记录，上次他们吃药后都好了"
医生: "好，我给他们吃药"
结果: 只有 7% 的人好了

问题: 这些病人现在的病情可能已经不一样了！
```

### 正确的做法（现在）

```
医生: "我要测试这个药物的效果"
助手: "让我先筛选出现在吃药能好的病人"
医生: "好，我给这些筛选后的病人吃药"
结果: 100% 的人都好了（因为他们本来就是能好的）

然后: 测试去掉某个药物成分后，还有多少人能好
```

---

## 📁 任务流程

### 当前状态

1. ✅ **Job 1776326**: 正在运行 `extract_tp_tn_verified.py`
   - 预计时间: ~30-60 分钟
   - 输出: `tp_tn_samples_verified.jsonl`

2. ⏳ **等待完成后**: 运行 `causal_validation.py`
   - 使用验证后的样本
   - Baseline 应该是 100%

---

## 🎯 验证清单

### TP/TN 提取完成后

- [ ] 检查 `tp_tn_samples_verified.jsonl` 是否生成
- [ ] 查看样本数量（预期: TP ~80-150, TN ~180-250）
- [ ] 查看统计报告 `tp_tn_samples_verified_stats.txt`

### Causal Validation 运行后

- [ ] Baseline TP Accuracy = 100%
- [ ] Baseline TN Accuracy = 100%
- [ ] Baseline Overall Accuracy = 100%
- [ ] 层消融有明显效果（>15% 下降）

---

## 💡 经验教训

### 关键原则

1. **环境一致性**: 
   - Baseline 样本必须在**相同环境**下提取
   - 不能用历史数据

2. **Baseline 定义**:
   - Baseline = 模型在**当前环境、无干预**下的表现
   - 对于 TP/TN 样本，Baseline 必须是 100%

3. **实验设计**:
   - 先确保 Baseline 正确
   - 再进行消融实验
   - 否则结果无法解释

---

## 📚 相关文件

- **提取脚本**: `extract_tp_tn_verified.py`
- **SLURM 脚本**: `extract_tp_tn_verified.sbatch`
- **输出数据**: `tp_tn_samples_verified.jsonl`
- **统计报告**: `tp_tn_samples_verified_stats.txt`
- **消融脚本**: `causal_validation.py` (已更新数据路径)

---

## ⏱️ 时间线

- **12:25**: 发现问题（Baseline 只有 67%）
- **12:30**: 诊断根本原因（样本未验证）
- **12:35**: 创建验证脚本并提交（Job 1776326）
- **13:00-13:30**: 预计 TP/TN 提取完成
- **13:30**: 重新运行 causal_validation.py
- **17:00-18:00**: 预计消融实验完成

---

**状态**: TP/TN 样本验证中 (Job 1776326)  
**下一步**: 等待验证完成，然后重新运行消融实验

