# MLP Neuron Analysis 修复总结

## 问题诊断

### 原始错误
```
[WARN] Insufficient data for Layer 6
[WARN] Insufficient data for Layer 7
[WARN] Insufficient data for Layer 10
[WARN] Insufficient data for Layer 11
```

所有层都没有捕获到激活值，导致 `neuron_storage` 为空。

### 根本原因

1. **错误的激活捕获方法**: 原代码使用 `register_forward_hook`，但 `ReplacementModel` 的结构特殊，hook 没有正确触发
2. **错误的 cache key**: 最初尝试使用 `blocks.{layer}.hook_mlp_out`，但这是 residual stream 输出（维度 2304），不是 MLP 中间神经元激活

## 解决方案

### 1. 使用 `run_with_cache` 方法

替换 hook 机制，改用 `HookedTransformer` 的 `run_with_cache` 方法：

```python
with torch.inference_mode():
    _, cache = rm.run_with_cache(input_ids, return_type=None)
```

### 2. 正确的 Cache Key

通过测试脚本 `test_mlp_quick.py` 发现正确的 cache 结构：

```
blocks.{layer}.mlp.old_mlp.hook_post  # MLP 中间激活 (维度 9216)
blocks.{layer}.hook_mlp_out           # Residual stream 输出 (维度 2304)
```

我们需要的是 **MLP 中间激活**（`hook_post`），这才是真正的"神经元"层。

### 3. 改进的可视化

- **热图 (Heatmap)**: 显示 Top-20 vulnerability-selective neurons 在 TP 样本上的激活模式
- **柱状图 (Bar Chart)**: 显示每个神经元的 selectivity 分数
- 使用 `RdYlBu_r` 配色方案（红色=高激活）
- 添加网格线和更好的标签

## 修复后的代码结构

### `MLP671011.py` 关键修改

1. **激活捕获函数**:
```python
def capture_activations_batch(input_ids, attention_mask, batch_indices, sample_type="vul"):
    with torch.inference_mode():
        _, cache = rm.run_with_cache(input_ids, return_type=None)
    
    for layer_idx in TARGET_LAYERS:
        cache_key = f"blocks.{layer_idx}.mlp.old_mlp.hook_post"
        if cache_key in cache:
            batch_acts = cache[cache_key].detach().cpu().to(torch.float16)
            # Extract last token activation and store
            ...
```

2. **分析函数增强**:
```python
def analyze_neuron_specialization():
    for layer in TARGET_LAYERS:
        # Calculate selectivity: Mean(VUL) - Mean(NONVUL)
        diff = mean_vul - mean_nonvul
        top_indices = np.argsort(diff)[-TOP_K_NEURONS:][::-1]
        
        # Generate heatmap
        sns.heatmap(heatmap_data, cmap="RdYlBu_r", ...)
        plt.savefig(f"layer_{layer}_mlp_neuron_heatmap.png")
        
        # Generate selectivity bar chart
        plt.barh(neuron_labels, selectivity_values, ...)
        plt.savefig(f"layer_{layer}_neuron_selectivity.png")
```

3. **调试函数**:
```python
def debug_model_structure():
    # Print model structure and cache keys
    test_input = tokenizer("test", return_tensors="pt")["input_ids"].to(DEVICE)
    _, cache = rm.run_with_cache(test_input, return_type=None)
    print("Available cache keys:", list(cache.keys())[:20])
```

## 预期输出

### 文件结构
```
log/YYYYMMDD_HHMMSS_tptn_analysis/
  ├── log_YYYYMMDD_HHMMSS.txt          # 运行日志
  └── neuron_analysis.json             # 分析结果 (JSON)

plots/YYYYMMDD_HHMMSS_tptn_analysis/
  ├── layer_6_mlp_neuron_heatmap.png   # Layer 6 热图
  ├── layer_6_neuron_selectivity.png   # Layer 6 柱状图
  ├── layer_7_mlp_neuron_heatmap.png   # Layer 7 热图
  ├── layer_7_neuron_selectivity.png   # Layer 7 柱状图
  ├── layer_10_mlp_neuron_heatmap.png  # Layer 10 热图
  ├── layer_10_neuron_selectivity.png  # Layer 10 柱状图
  ├── layer_11_mlp_neuron_heatmap.png  # Layer 11 热图
  └── layer_11_neuron_selectivity.png  # Layer 11 柱状图
```

### 每个热图包含
- **标题**: "MLP Neuron Activation Patterns in Layer {X} - Top-20 Vulnerability-Selective Neurons (TP Samples)"
- **X轴**: Vulnerable Code Samples (Correctly Detected, n=83 或更少)
- **Y轴**: Neuron Index (N0, N1, ..., N19)
- **颜色**: Red (高激活) → Yellow → Blue (低激活)

### 每个柱状图包含
- **标题**: "Layer {X}: Top-20 Vulnerability-Selective Neurons"
- **X轴**: Selectivity (Mean_VUL - Mean_NONVUL)
- **Y轴**: Neuron Index
- **颜色**: Red (正 selectivity) vs Blue (负 selectivity)

## 运行方法

```bash
# 方法 1: 使用 sbatch
cd /home/chun7871/lu2025-17-14/chun7871/script
sbatch mlp671011_fixed.sbatch

# 方法 2: 直接运行（需要在 GPU 节点）
module load Anaconda3
conda activate /home/chun7871/.conda/envs/ct-env
python MLP671011.py
```

## 验证步骤

### 1. 检查日志
```bash
# 查看最新的日志
ls -lt /home/chun7871/lu2025-17-14/chun7871/log/ | head -3

# 查看日志内容
cat /home/chun7871/lu2025-17-14/chun7871/log/YYYYMMDD_HHMMSS_tptn_analysis/log_*.txt
```

应该看到：
```
[INFO] Layer 6: Capturing from 'blocks.6.mlp.old_mlp.hook_post', shape=torch.Size([8, seq_len, 9216])
[LAYER 6] Analyzing...
  - VUL samples captured: 83
  - NONVUL samples captured: 222
  - VUL activation shape: (83, 9216)
  - NONVUL activation shape: (222, 9216)
[SAVED] .../layer_6_mlp_neuron_heatmap.png
[SAVED] .../layer_6_neuron_selectivity.png
```

### 2. 检查图片
```bash
# 查看生成的图片
ls -lh /home/chun7871/lu2025-17-14/chun7871/plots/YYYYMMDD_HHMMSS_tptn_analysis/

# 应该有 8 张图片（4层 × 2种图）
```

### 3. 检查分析结果
```bash
# 查看 JSON 结果
cat /home/chun7871/lu2025-17-14/chun7871/log/YYYYMMDD_HHMMSS_tptn_analysis/neuron_analysis.json | head -50
```

应该包含每层的 top-20 neurons 及其 selectivity 分数。

## 技术细节

### Gemma-2B MLP 结构
- **输入维度**: 2304 (residual stream)
- **中间维度**: 9216 (neurons, 4x expansion)
- **输出维度**: 2304 (back to residual stream)

### Selectivity 计算
```python
selectivity = mean_activation_on_VUL - mean_activation_on_NONVUL
```

- **正值**: 该神经元在漏洞代码上更活跃
- **负值**: 该神经元在安全代码上更活跃
- **Top-K**: 选择 selectivity 最高的 K 个神经元

### 为什么选择 Layer 6, 7, 10, 11？
这些是中间层，通常负责：
- **Layer 6-7**: 语法和局部语义特征
- **Layer 10-11**: 更抽象的语义和推理特征

## 故障排除

### 如果仍然显示 "Insufficient data"
1. 检查 `tp_tn_samples.jsonl` 是否存在且有内容
2. 检查日志中是否有 "[INFO] Layer X: Capturing from..." 消息
3. 运行 `test_mlp_quick.py` 验证 cache keys

### 如果图片为空或异常
1. 检查 `neuron_analysis.json` 是否有数据
2. 检查日志中的 activation shape 是否正确（应该是 (n_samples, 9216)）
3. 检查是否有 matplotlib 相关的错误

### 如果 OOM (Out of Memory)
1. 减少 `PRED_BATCH_SIZE`（当前是 8）
2. 减少 `MAX_INPUT_TOKENS`（当前是 512）
3. 在分析时只使用部分样本（修改 `sample_limit`）

## 后续分析

生成的图片可用于：
1. **论文插图**: 展示模型如何通过特定神经元识别漏洞
2. **特征解释**: 分析高 selectivity 神经元的激活模式
3. **模型改进**: 识别关键神经元，指导模型压缩或优化
4. **对比研究**: 比较不同层的神经元特化程度

## 相关文件

- `MLP671011.py`: 主分析脚本
- `mlp671011_fixed.sbatch`: SLURM 提交脚本
- `test_mlp_quick.py`: 快速测试脚本
- `tp_tn_samples.jsonl`: 输入数据（83 TP + 222 TN）

