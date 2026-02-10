# Circuit Visualization 导入修复总结

## 问题描述

`circuitplot.py` 中出现错误：
```
Could not import visualize_graph from visualize_custom. Visualization will be skipped.
```

## 原因

1. `circuit_plot.py` 模块被删除了，但 `visualize_custom.py` 还在尝试导入它
2. `circuitplot.py` 尝试导入 `visualize_custom`，但导入语句不够健壮

## 解决方案

### 1. 重新创建 `circuit_plot.py`

创建了新的 `circuit_plot.py` 模块，包含：
- `visualize_circuit_simple()` 函数
- 显示真实 token 文本（通过 tokenizer 解码）
- 过滤孤立的输入节点（只保留有连接的）
- 更松散的布局（增大画布和节点间距）
- 使用 networkx + matplotlib 生成静态图

### 2. 修复 `visualize_custom.py` 导入

更新了导入语句：
```python
try:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    from circuit_plot import visualize_circuit_simple
    HAS_CIRCUIT_PLOT = True
    print("[INFO] Successfully imported circuit_plot module")
except ImportError as e:
    print(f"[WARN] Could not import circuit_plot: {e}")
    HAS_CIRCUIT_PLOT = False
```

### 3. 修复 `circuitplot.py` 导入

更新了导入语句：
```python
try:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    
    from visualize_custom import visualize_graph
    print("[INFO] Successfully imported visualize_graph from visualize_custom.")
except ImportError as e:
    print(f"[WARN] Could not import visualize_graph: {e}")
    visualize_graph = None
```

## 测试验证

单条测试运行成功：
```bash
cd /home/chun7871/lu2025-17-14/chun7871/script
bash run_test.sh
```

生成的文件：
- `test_circuit.pdf` (80KB) - 静态 circuit 图
- `test_circuit.png` (956KB) - PNG 版本
- `test_circuit.txt` (1.9KB) - 统计报告
- `test_circuit.json` (1.5MB) - 用于 web 可视化

## 关键改进

1. **真实 Token 文本**：不再显示 `Token[4]`，而是显示 `strcpy`、`char` 等真实单词
2. **过滤孤立节点**：自动移除没有任何连接的输入 token，减少视觉混乱
3. **松散布局**：
   - 画布从 (15x10) 增加到 (20x14)
   - 层间距从 1.0 增加到 2.5
   - 节点间距从 1.5 增加到 2.5
   - 边添加轻微弧度 (rad=0.1) 防止重叠

## 下一步

现在可以安全地运行完整分析：
```bash
sbatch circuitplot.sbatch
```

这将：
1. **Phase 1**: 收集所有 236+236=472 个样本的统计信息
2. **Phase 2**: 只为选定的 4-6 个样本生成详细可视化（基于 TARGET_IDS）

## 可视化参数调优

当前参数（在 `circuitplot.py` 和 `test_circuit_single.py` 中）：
```python
visualize_graph(
    g, save_path,
    node_threshold=0.70,     # 保留前 30% 重要节点
    edge_threshold=0.85,     # 保留前 15% 重要边
    max_nodes_per_layer=15,  # 每层最多 15 个节点
    show_top_k_edges=100,    # 显示最重要的 100 条边
    tokenizer=tokenizer      # 用于解码真实 token
)
```

如果图仍然太密集，可以：
- 增加 `node_threshold` (例如 0.80) - 更少节点
- 增加 `edge_threshold` (例如 0.90) - 更少边
- 减少 `max_nodes_per_layer` (例如 10)
- 减少 `show_top_k_edges` (例如 50)

如果图太稀疏，可以反向调整。

