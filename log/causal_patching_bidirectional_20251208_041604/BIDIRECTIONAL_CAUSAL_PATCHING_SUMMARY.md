# Bidirectional Causal Patching Experiment Summary

**Generated:** 2025-12-08 12:58:07

**Model:** Gemma-2-2B (26 layers, d_model=2304)

## Experiment Design

**Two-way causal intervention to validate critical decision layers:**

### Direction 1: Safe → Vulnerable
- Computed mean safe vector from 222 TN samples
- Selected 51 TP samples (baseline: all predict 'vul')
- Patched residual stream with safe vector
- Measured flip rate: % samples changing from 'vul' to 'safe'

### Direction 2: Vulnerable → Safe
- Computed mean vulnerable vector from 83 TP samples
- Selected 211 TN samples (baseline: all predict 'safe')
- Patched residual stream with vulnerable vector
- Measured flip rate: % samples changing from 'safe' to 'vul'

## Key Findings

### Direction 1 (Safe → Vulnerable)
**Critical Layer:** Layer 14 (Flip Rate: 41.2%)

### Direction 2 (Vulnerable → Safe)
**Critical Layer:** Layer 6 (Flip Rate: 4.7%)

**Layer Agreement:** ✗ Differ
Directions differ by 8 layers, suggesting asymmetric processing.

## Stage Analysis

| Stage | S→V Flip Rate | V→S Flip Rate |
|-------|---------------|---------------|
| Early (L0-7) | 9.8% | 2.7% |
| Middle (L8-16) | 27.5% | 2.1% |
| Late (L17-25) | 22.4% | 1.1% |

## Interpretation

- **High flip rate in both directions:** Layer is truly critical for decision-making
- **Asymmetric flip rates:** Model may have different pathways for safety vs vulnerability detection
- **Layer agreement:** Validates causal importance (not just correlation)

## Generated Files

- `flip_rate_bidirectional.png`: Comparison of both directions
- `flip_rate_by_stage_bidirectional.png`: Early vs middle vs late layers
- `causal_patching_bidirectional_results.json`: Full detailed results
