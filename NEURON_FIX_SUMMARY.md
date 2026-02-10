# Prime2.py Neuron Analysis 修复说明

## 问题诊断

原始代码中 neuron analysis 没有输出的潜在原因：

1. **Hook 可能没有被正确触发**
2. **Activation 捕获与样本信息不同步**
3. **批处理逻辑可能导致数据丢失**
4. **缺少调试信息无法诊断问题**

## 修复内容

### 1. 添加调试输出

#### 在 `register_hooks()` 中：
- 添加首次捕获激活时的调试信息
- 统计成功注册的 hooks 数量
- 检查每一层是否有 'mlp' 属性

#### 在 `run_prediction_batch()` 中：
- 打印 neuron tracking 状态
- 显示注册的 hooks 数量

#### 在分析阶段：
- 打印 tracker 中记录的样本数
- 显示每一层捕获的 activation tensor 数量

### 2. 修复 Activation 处理

#### 在 `analyze_neuron_activations()` 中：
```python
# 确保 tensor 在 CPU 上再转换为 numpy
if act_tensor.is_cuda:
    act_tensor = act_tensor.cpu()
act_per_sample = act_tensor.mean(dim=1).numpy()
```

- 添加 CUDA 到 CPU 的显式转换
- 打印处理的样本数和神经元数
- 添加异常追踪（traceback）

### 3. 修复批处理逻辑

#### 原问题：
- `run_prediction_batch` 可能一次处理所有样本
- 或者按 `PRED_BATCH_SIZE` 分批，但没有正确累积

#### 修复方案：
```python
# 手动分批处理，确保 tracking 正确
vul_batch_size = min(8, len(vul_sample_subset))
for i in range(0, len(vul_sample_subset), vul_batch_size):
    batch = vul_sample_subset[i:i+vul_batch_size]
    _ = run_prediction_batch(batch, track_neurons=True)
```

- 使用固定的小批量（8个样本）
- 逐批处理并累积 activations
- 在每批之后显示进度

### 4. 添加缺失的导入

```python
import time  # 用于 time.sleep
```

### 5. 改进 Hook 注册

- 添加检查每一层是否可访问
- 打印警告如果层不存在或没有 mlp 属性
- 统计成功注册的 hooks

## 测试检查清单

运行 `sbatch run_prime2.sbatch` 后，查看输出日志：

### ✅ 应该看到：
```
[INFO] Registered hook on layer 6 MLP
[INFO] Registered hook on layer 7 MLP
[INFO] Registered hook on layer 10 MLP
[INFO] Registered hook on layer 11 MLP
[INFO] Total hooks registered: 4/4
```

### ✅ 在处理样本时：
```
[DEBUG] First activation captured for layer 6, shape: torch.Size([batch, seq_len, hidden_dim])
[DEBUG] First activation captured for layer 7, shape: ...
...
```

### ✅ 在分析前：
```
[DEBUG] Neuron tracker status:
  - Sample labels recorded: 100
  - Sample indices recorded: 100
  - Sample prompts recorded: 100
  - Layer 6: 100 activation tensors captured
  - Layer 7: 100 activation tensors captured
  - Layer 10: 100 activation tensors captured
  - Layer 11: 100 activation tensors captured
```

### ✅ 在分析阶段：
```
[INFO] Layer 6: Processed 100 samples with 3072 neurons
[INFO] Layer 6: Found 20 top vulnerability-selective neurons
        Top neuron: #1247 (selectivity=2.847)
```

### ✅ 生成的文件：
```
log/{timestamp}/neuron_analysis/
├── neuron_heatmap_layer_6.png
├── neuron_heatmap_layer_7.png
├── neuron_heatmap_layer_10.png
├── neuron_heatmap_layer_11.png
├── neuron_heatmap_all_layers.png
├── neuron_analysis_report.txt
├── neuron_table.tex
└── neuron_activations.csv
```

## 可能的问题及解决方案

### 问题 1: 仍然看到 "No activations recorded"

**原因**: Hooks 可能在 `generate()` 过程中不被触发

**解决方案**: 
- 检查模型架构，确认 `rm.blocks[X].mlp` 存在
- 尝试在 forward pass 而不是 generate 中捕获
- 考虑 hook 到 `rm.model.blocks` 而不是 `rm.blocks`

### 问题 2: Shape 不匹配错误

**原因**: 不同批次的序列长度不同

**解决方案**:
- 已经使用 `.mean(dim=1)` 平均序列长度
- 如果仍有问题，检查 padding 是否正确

### 问题 3: 内存不足

**原因**: 捕获太多 activations

**解决方案**:
- 减少 `N_NEURON_SAMPLES`（目前是 50）
- 在捕获时直接在 CPU 上存储（已实现）
- 考虑只保存聚合统计而不是全部 activations

## 下一步

1. **运行测试**:
   ```bash
   sbatch run_prime2.sbatch
   ```

2. **检查日志**:
   ```bash
   # 查找最新的输出
   ls -lt slurm_output/ | head -5
   tail -100 slurm_output/slurm236_prime2_XXXXX.out
   ```

3. **验证输出**:
   ```bash
   # 找到生成的目录
   ls -lt log/ | head -5
   
   # 检查 neuron analysis 文件
   ls -l log/{timestamp}/neuron_analysis/
   
   # 查看报告
   cat log/{timestamp}/neuron_analysis/neuron_analysis_report.txt
   ```

4. **如果成功**: 复制 LaTeX 表格到论文中

5. **如果失败**: 检查上述调试输出，根据错误信息进一步调试

## 关键修改位置

- **Line ~18**: 添加 `import time`
- **Line ~405-432**: 修改 `register_hooks()` 添加调试
- **Line ~502-515**: 修改 `run_prediction_batch()` 添加追踪信息
- **Line ~995-1008**: 修改 `analyze_neuron_activations()` 确保 CPU 转换
- **Line ~1715-1735**: 修改批处理逻辑，分批处理样本
- **Line ~1737-1745**: 添加调试检查点

## 预期结果

如果一切正常，你将得到：

1. **4层的详细神经元分析**（Layers 6, 7, 10, 11）
2. **每层Top-20神经元**，包含：
   - Neuron ID
   - Selectivity score (Cohen's d)
   - 平均激活值（VUL vs Non-VUL）
   - 推断的模式（如 "unchecked array access"）
3. **Max-activating 代码示例**
4. **可视化热图**
5. **LaTeX 表格**（可直接用于论文）
6. **CSV 数据**（可用于进一步分析）

这些输出将满足你的 LaTeX subsection 要求：
- ✅ 识别 top-k neurons
- ✅ 确定每个神经元检测的模式
- ✅ 生成热图可视化
- ✅ 提供具体示例
