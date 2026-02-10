# Attention Head Importance Analysis Summary

**Generated:** 2025-11-30 23:50:50

**Model:** Gemma-2-2B (26 layers, 8 heads per layer)

## Dataset

- **TP Samples (Vulnerable, correctly detected):** 83
- **TN Samples (Safe, correctly detected):** 100
- **Source:** `tp_tn_samples.jsonl`

## Methodology

1. Extract attention patterns from the last token position (prediction position)
2. Compute attention concentration metrics:
   - **Max attention**: Highest attention weight (focus strength)
   - **Entropy**: Distribution uniformity (lower = more focused)
3. Calculate **Importance Score** = (Max_TP - Max_TN) + 0.5 × (Entropy_TN - Entropy_TP)
4. Rank heads by absolute importance

## Top-10 Most Important Attention Heads

| Rank | Layer | Head | Importance | Max(TP) | Max(TN) | Entropy(TP) | Entropy(TN) | Pattern Detected |
|------|-------|------|------------|---------|---------|-------------|-------------|------------------|
| 1 | 0 | 2 | -0.560331 | 0.3834 | 0.5085 | 3.3071 | 2.4366 | _[See heatmap]_ |
| 2 | 5 | 2 | -0.426806 | 0.3728 | 0.4993 | 2.7385 | 2.1380 | _[See heatmap]_ |
| 3 | 2 | 2 | -0.379743 | 0.4391 | 0.5572 | 2.6348 | 2.1115 | _[See heatmap]_ |
| 4 | 7 | 5 | -0.312107 | 0.1466 | 0.1816 | 4.5290 | 3.9749 | _[See heatmap]_ |
| 5 | 6 | 6 | -0.309938 | 0.3787 | 0.4469 | 2.7396 | 2.2562 | _[See heatmap]_ |
| 6 | 8 | 2 | -0.309550 | 0.3341 | 0.4531 | 2.5678 | 2.1867 | _[See heatmap]_ |
| 7 | 0 | 3 | -0.300686 | 0.1084 | 0.1490 | 4.5313 | 4.0111 | _[See heatmap]_ |
| 8 | 6 | 4 | -0.296385 | 0.3658 | 0.4391 | 2.8880 | 2.4417 | _[See heatmap]_ |
| 9 | 1 | 6 | -0.290525 | 0.2031 | 0.2295 | 4.1716 | 3.6433 | _[See heatmap]_ |
| 10 | 1 | 1 | -0.258478 | 0.1326 | 0.1710 | 4.3487 | 3.9084 | _[See heatmap]_ |

## Interpretation

- **Positive Importance:** Head is more focused (higher max, lower entropy) in TP (vulnerable) cases
- **Negative Importance:** Head is more focused in TN (safe) cases
- **Higher absolute value:** More discriminative for vulnerability detection
- **Max attention:** Measures how strongly the head focuses on key tokens
- **Entropy:** Lower entropy = more selective attention pattern

## Generated Files

- **Attention heatmaps:** `attention_rank{1-3}_L{layer}H{head}.png`
- **Importance ranking:** `attention_importance_ranking.png`
- **Layer distribution:** `attention_layer_distribution.png`
- **Raw data:** `attention_head_importance.json`

## Key Findings

**Most important layers:** {0: 1, 5: 1, 2: 1, 7: 1, 6: 1}

**Heads with positive importance (favor TP):** 36/208
**Heads with negative importance (favor TN):** 172/208

## Usage

```bash
# View heatmaps
ls /home/chun7871/lu2025-17-14/chun7871/plots/attention_analysis_20251130_234934/attention_rank*.png

# View summary charts
ls /home/chun7871/lu2025-17-14/chun7871/plots/attention_analysis_20251130_234934/attention_*.png
```
