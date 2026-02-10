# Bidirectional Steering Experiment Summary

**Generated:** 2025-12-09 10:47:11

**Model:** Gemma-2-2B (26 layers, d_model=2304)

## Experiment Design

**Method:** Vector Addition (Steering)

**Formula:** `output = original + coeff × steering_vector`

**Steering Vector:** `Mean_Vuln - Mean_Safe`

**Steering Coefficient:** 3

This method preserves the original context while pushing the representation in semantic space toward the target direction.

### Direction 1: Safe → Vulnerable
- Computed mean vectors from 222 TN samples and 83 TP samples
- Selected 51 TP samples (baseline: all predict 'vul')
- Applied steering: `output = original - 3 × (Mean_Vuln - Mean_Safe)`
- Steers toward safe direction to flip vulnerable predictions
- Measured flip rate: % samples changing from 'vul' to 'safe'

### Direction 2: Vulnerable → Safe
- Selected 211 TN samples (baseline: all predict 'safe')
- Applied steering: `output = original + 3 × (Mean_Vuln - Mean_Safe)`
- Steers toward vulnerable direction to flip safe predictions
- Measured flip rate: % samples changing from 'safe' to 'vul'

## Key Findings

### Direction 1 (Safe → Vulnerable)
**Critical Layer:** Layer 14 (Flip Rate: 45.1%)

### Direction 2 (Vulnerable → Safe)
**Critical Layer:** Layer 25 (Flip Rate: 59.2%)

**Layer Agreement:** ✗ Differ
Directions differ by 11 layers, suggesting asymmetric processing.

## Stage Analysis

| Stage | S→V Flip Rate | V→S Flip Rate |
|-------|---------------|---------------|
| Early (L0-7) | 5.4% | 3.6% |
| Middle (L8-16) | 29.2% | 11.3% |
| Late (L17-25) | 16.3% | 33.3% |

## Interpretation

- **High flip rate in both directions:** Layer is truly critical for decision-making
- **Asymmetric flip rates:** Model may have different pathways for safety vs vulnerability detection
- **Layer agreement:** Validates causal importance (not just correlation)
- **Steering advantages:** Preserves original context, more realistic intervention than replacement

## Generated Files

- `flip_rate_bidirectional.png`: Comparison of both directions
- `flip_rate_by_stage_bidirectional.png`: Early vs middle vs late layers
- `causal_patching_bidirectional_results.json`: Full detailed results
