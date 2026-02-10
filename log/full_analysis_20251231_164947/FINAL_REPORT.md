# CWE Attention Pattern Analysis - Statistical Report

**Date:** 2025-12-31 16:50:13

## 1. Executive Summary

- **CWE Categories Analyzed:** 6
- **Total Attention Heads:** 208 (Layers: 26, Heads per layer: 8)
- **Metrics Analyzed:** entropy, gini, max_attn, mean_attn, std_attn
- **Permutation Tests:** 10000 iterations

## 2. Key Findings

### 2.1 Kruskal-Wallis Test Results

| Metric | Significant Heads | Percentage | Top Head |
|--------|------------------|------------|----------|
| entropy | 0/208 | 0.0% | None |
| gini | 0/208 | 0.0% | None |
| max_attn | 0/208 | 0.0% | None |
| mean_attn | 0/208 | 0.0% | None |
| std_attn | 0/208 | 0.0% | None |

### 2.2 Permutation Test Results

**ENTROPY**: ❌ Not Significant
- Observed F-statistic: 0.077
- P-value: 0.76110
- **Conclusion**: No clear difference in entropy patterns across CWEs.

**GINI**: ❌ Not Significant
- Observed F-statistic: 0.172
- P-value: 0.12290
- **Conclusion**: No clear difference in gini patterns across CWEs.

### 2.3 Overall Conclusion

❌ **No significant differences found.**

The analysis does not show clear differences in attention patterns across different CWE types. This could indicate that:
1. The model processes all vulnerability types similarly
2. Sample size may be insufficient
3. The chosen metrics may not capture the relevant differences

## 3. Generated Visualizations

- **`permutation_tests.png`**: Null distribution and observed statistics for entropy and Gini coefficient
- **`effect_size_heatmap.png`**: Pairwise effect sizes (Cohen's d) between CWE categories
- **`significant_heads_by_metric.png`**: Number of significant attention heads per metric

## 4. Interpretation Guide

**Entropy**: Measures attention distribution uniformity
- Higher entropy = more dispersed attention (model looks at many tokens)
- Lower entropy = more focused attention (model concentrates on few tokens)

**Gini Coefficient**: Measures attention concentration
- Higher Gini = more uniform distribution
- Lower Gini = more concentrated distribution

**Cohen's d**: Effect size between groups
- d < 0.2: negligible difference
- 0.2 ≤ d < 0.5: small difference
- 0.5 ≤ d < 0.8: medium difference
- d ≥ 0.8: large difference
