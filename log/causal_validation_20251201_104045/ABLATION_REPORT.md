# Causal Validation: Ablation Studies Report

**Generated:** 2025-12-01 10:59:35

## Baseline Performance

- **Overall Accuracy:** 74.85%
- **TP Accuracy (Vulnerable):** 52.11%
- **TN Accuracy (Safe):** 91.00%

## Experiment 1: Layer-wise Ablation

| Layer | Type | Overall Acc | TP Acc | TN Acc | Acc Drop | Impact |
|-------|------|-------------|--------|--------|----------|--------|
| 6 | Key | 58.5% | 5.6% | 96.0% | 16.4% | 🟡 Medium |
| 7 | Key | 31.0% | 1.4% | 52.0% | 43.9% | 🔴 High |
| 10 | Key | 50.3% | 9.9% | 79.0% | 24.6% | 🔴 High |
| 11 | Key | 28.7% | 1.4% | 48.0% | 46.2% | 🔴 High |
| 1 | Control | 40.9% | 32.4% | 47.0% | 33.9% | 🔴 High |
| 2 | Control | 38.0% | 4.2% | 62.0% | 36.8% | 🔴 High |
| 15 | Control | 56.7% | 0.0% | 97.0% | 18.1% | 🟡 Medium |
| 16 | Control | 46.8% | 5.6% | 76.0% | 28.1% | 🔴 High |

## Experiment 2: Attention Head Ablation

| Head | Overall Acc | TP Acc | TN Acc | Acc Drop | TN Impact |
|------|-------------|--------|--------|----------|----------|
| L0H2 | 74.9% | 52.1% | 91.0% | 0.0% | Balanced |
| L5H2 | 74.9% | 52.1% | 91.0% | 0.0% | Balanced |
| L2H2 | 74.9% | 52.1% | 91.0% | 0.0% | Balanced |

## Experiment 3: MLP Neuron Ablation

| Layer | Neurons | Overall Acc | TP Acc | TN Acc | Acc Drop |
|-------|---------|-------------|--------|--------|----------|
| 6 | Top-20 | 76.6% | 54.9% | 92.0% | -1.8% |
| 7 | Top-20 | 74.9% | 52.1% | 91.0% | 0.0% |
| 10 | Top-20 | 74.3% | 50.7% | 91.0% | 0.6% |
| 11 | Top-20 | 74.9% | 52.1% | 91.0% | 0.0% |

## Key Findings

1. **Most Critical Layer:** Layer 11 (accuracy drop: 46.2%)

## Interpretation

- **High impact (>20% drop):** Component is critical for decision-making
- **Medium impact (5-20% drop):** Component contributes to performance
- **Low impact (<5% drop):** Component is not essential
- **TN-specific drop:** 'Safety detector' - recognizes safe patterns
- **TP-specific drop:** 'Vulnerability detector' - recognizes unsafe patterns
