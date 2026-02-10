# CWE Attention Analysis - Sample-Level Statistical Report

**Generated:** 2025-12-31 15:39:01

**CWE Categories:** 6 | **Total Samples:** 50 | **α:** 0.05

---

## Statistical Test Results

### 1. Kruskal-Wallis H-test (Sample-Level)

- **Significant heads:** 16/208
- **Interpretation:** These heads show statistically significant differences across CWE groups

Top 5 most significant heads:

1. **L3H5**: H=48.826, p=0.000000
2. **L8H1**: H=48.826, p=0.000000
3. **L12H3**: H=48.826, p=0.000000
4. **L4H2**: H=48.742, p=0.000000
5. **L6H1**: H=48.742, p=0.000000

### 2. One-Way ANOVA

- **Significant heads:** 16/208

### 3. Pairwise Mann-Whitney U Tests

- **Total pairs tested:** 15
- **Significant pairs:** 8
- **Percentage:** 53.3%

Top 5 pairs:

1. CWE-125 vs CWE-787: p=0.000344 ✓
2. CWE-125 vs CWE-703: p=0.000557 ✓
3. CWE-119 vs CWE-125: p=0.000780 ✓
4. CWE-125 vs CWE-416: p=0.000780 ✓
5. CWE-125 vs CWE-362: p=0.001135 ✓

### 4. Permutation Test (Sample-Level)

- **Test statistic:** Mean F-ratio (between-group / within-group variance)
- **Observed value:** 49.635
- **Null mean:** 1.001
- **p-value:** 0.0000
- **Significant:** ✓ Yes
- **Permutations:** 10000

---

## Effect Size Analysis

### Cohen's d (Pairwise Effect Sizes)

- **Large effects (d≥0.8):** 10 pairs
- **Medium effects (0.5≤d<0.8):** 2 pairs
- **Small effects (0.2≤d<0.5):** 2 pairs

Top 10 largest effect sizes:

1. **CWE-125 vs CWE-416**: d=8.016 (large effect)
2. **CWE-119 vs CWE-125**: d=5.928 (large effect)
3. **CWE-125 vs CWE-362**: d=5.882 (large effect)
4. **CWE-119 vs CWE-416**: d=2.524 (large effect)
5. **CWE-125 vs CWE-787**: d=2.408 (large effect)
6. **CWE-125 vs CWE-703**: d=2.281 (large effect)
7. **CWE-119 vs CWE-362**: d=1.610 (large effect)
8. **CWE-416 vs CWE-787**: d=1.600 (large effect)
9. **CWE-362 vs CWE-787**: d=1.127 (large effect)
10. **CWE-416 vs CWE-703**: d=0.893 (large effect)

---

## Overall Conclusion

**Evidence Strength: 4/4 criteria met**

- ✓ Permutation test is significant
- ✓ Found 16 significant heads (K-W test)
- ✓ 8 significant pairwise differences
- ✓ 10 large effect sizes (d≥0.8)

**🎯 STRONG EVIDENCE:** Different CWE categories show statistically significant differences in attention head usage patterns.

---

## Visualizations

1. `permutation_test_sample_level.png`
2. `effect_size_matrix.png`
3. `statistical_summary.png`

