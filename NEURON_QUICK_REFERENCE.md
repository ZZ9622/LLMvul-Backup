# Quick Reference: MLP Neuron Specialization Analysis

## 🚀 How to Run

```bash
cd /home/chun7871/lu2025-17-14/chun7871/script
sbatch run_prime2.sbatch
```

## 📊 What Gets Generated

### 1. Visualizations (in `log/{timestamp}/neuron_analysis/`)
- `neuron_heatmap_layer_6.png` - Layer 6 activation heatmap
- `neuron_heatmap_layer_7.png` - Layer 7 activation heatmap  
- `neuron_heatmap_layer_10.png` - Layer 10 activation heatmap
- `neuron_heatmap_layer_11.png` - Layer 11 activation heatmap
- `neuron_heatmap_all_layers.png` - Combined view of all layers

### 2. Reports & Tables
- `neuron_analysis_report.txt` - Detailed text report with:
  - Top-20 neurons per layer
  - Selectivity scores
  - **Inferred patterns** (NEW)
  - **Max-activating code examples** (NEW)
  
- `neuron_table.tex` - LaTeX table for paper (NEW)
  - Ready to \input{} into your document
  - Contains detected patterns column
  
- `neuron_activations.csv` - Data export (NEW)
  - All neurons with metrics
  - Import into Excel/Python for custom analysis

### 3. JSON Data (in `log/{timestamp}/out.json`)
- Enhanced `neuron_analysis` section
- Includes detected patterns
- Max-activating examples for each neuron

## 📝 For Your Paper

### Use the LaTeX table:
```latex
\begin{table}[ht]
\centering
\caption{Top Vulnerability-Selective MLP Neurons}
\label{tab:neuron_specialization}
\input{log/20250826_XXXXXX/neuron_analysis/neuron_table.tex}
\end{table}
```

### Reference specific neurons:
Look in `neuron_analysis_report.txt` under "DETAILED NEURON ANALYSIS" section.

Example claim:
> "Neuron 1247 in Layer 7 exhibits high selectivity (Cohen's d=2.847) 
> and consistently activates for code containing unchecked array accesses,
> as evidenced by its max-activating examples which predominantly feature
> buffer indexing without bounds validation."

### Include heatmap figure:
```latex
\begin{figure}[ht]
\centering
\includegraphics[width=0.8\textwidth]{neuron_heatmap_layer_7.png}
\caption{MLP neuron activation patterns in Layer 7 for top-20 
vulnerability-selective neurons. Neurons are ordered by selectivity score.
Clear separation between vulnerable (left) and non-vulnerable (right) samples
indicates specialized detection capabilities.}
\label{fig:neuron_heatmap}
\end{figure}
```

## 🔍 Key Metrics Explained

### Selectivity (Cohen's d)
- Measures how much more a neuron activates for VUL vs Non-VUL
- Positive value = prefers vulnerable code
- Higher absolute value = stronger specialization
- Typical range: 0.5 (weak) to 3.0+ (strong)

### Activation Ratio
- VUL_activation / NonVUL_activation
- Ratio > 2.0 indicates strong vulnerability detection
- Ratio < 0.5 indicates defensive pattern detection

### Detected Pattern
- Inferred from max-activating code examples
- Based on keyword analysis of code snippets
- Categories include:
  - Unchecked array/buffer access
  - Unsafe memory operations
  - Pointer arithmetic
  - Integer overflow patterns
  - Loop with indexing
  - String operations
  - Bounds/null checks
  - And more...

## 📈 Expected Results

### Layers 6-7 (Early Layers)
- Typically detect low-level patterns
- Array accesses, pointer operations
- Syntactic features

### Layers 10-11 (Later Layers)
- Detect higher-level patterns
- Control flow, function calls
- Semantic features

### Top Neurons
- Should show selectivity > 1.5
- Clear pattern specialization
- Distinct activation heatmaps

## 🔧 Troubleshooting

### If no neurons found:
Check `N_NEURON_SAMPLES` - may need more samples for stable statistics

### If patterns are all "general":
Keyword matching may need tuning in `infer_neuron_function()`

### If heatmaps are unclear:
Try increasing sample size or adjusting normalization

## 📞 Quick Checks

After job completes:
```bash
# Find your output directory
ls -lt log/ | head -5

# Check report
cat log/{timestamp}/neuron_analysis/neuron_analysis_report.txt | less

# View LaTeX table
cat log/{timestamp}/neuron_analysis/neuron_table.tex

# Check CSV
head log/{timestamp}/neuron_analysis/neuron_activations.csv
```

## 🎯 Success Criteria

✅ At least 10+ neurons with selectivity > 1.0 per layer
✅ Clear pattern labels (not all "general")
✅ Max-activating examples show relevant code
✅ Heatmap shows clear VUL/Non-VUL separation
✅ LaTeX table renders properly

## 💡 Pro Tips

1. **For paper**: Focus on top-3 neurons per layer for main text
2. **For appendix**: Include full table from neuron_table.tex
3. **For figures**: Use combined heatmap (all_layers.png) for overview
4. **For claims**: Always cite specific neuron IDs and selectivity values
5. **For examples**: Use code snippets from max-activating section

## 🔄 Next Steps After Results

1. Review `neuron_analysis_report.txt` for interesting findings
2. Copy `neuron_table.tex` into paper
3. Select best heatmap for figure
4. Write interpretations based on detected patterns
5. Optionally: Refine pattern inference keywords if needed
