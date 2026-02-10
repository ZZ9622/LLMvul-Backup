# Causal Validation: Ablation Studies Report

**Generated:** 2025-12-02 04:57:49

## Baseline Performance

- **Overall Accuracy:** 83.28%
- **TP Accuracy (Vulnerable):** 53.01%
- **TN Accuracy (Safe):** 94.59%

## Experiment 1: Layer-wise Ablation

| Layer | Type | Overall Acc | TP Acc | TN Acc | Acc Drop | Impact |
|-------|------|-------------|--------|--------|----------|--------|
| 6 | Key | 74.1% | 22.9% | 93.2% | 9.2% | 🟡 Medium |
| 7 | Key | 49.8% | 18.1% | 61.7% | 33.4% | 🔴 High |
| 10 | Key | 74.1% | 14.5% | 96.4% | 9.2% | 🟡 Medium |
| 11 | Key | 46.9% | 4.8% | 62.6% | 36.4% | 🔴 High |
| 1 | Control | 46.6% | 47.0% | 46.4% | 36.7% | 🔴 High |
| 2 | Control | 49.5% | 10.8% | 64.0% | 33.8% | 🔴 High |
| 15 | Control | 73.4% | 12.0% | 96.4% | 9.8% | 🟡 Medium |
| 16 | Control | 69.8% | 16.9% | 89.6% | 13.4% | 🟡 Medium |

## Experiment 2: Attention Head Ablation

| Head | Overall Acc | TP Acc | TN Acc | Acc Drop | TN Impact |
|------|-------------|--------|--------|----------|----------|
| L0H2 | 83.3% | 53.0% | 94.6% | 0.0% | Balanced |
| L5H2 | 83.3% | 53.0% | 94.6% | 0.0% | Balanced |
| L2H2 | 83.3% | 53.0% | 94.6% | 0.0% | Balanced |

## Experiment 3: MLP Neuron Ablation

| Layer | Neurons | Overall Acc | TP Acc | TN Acc | Acc Drop |
|-------|---------|-------------|--------|--------|----------|
| 6 | Top-20 | 82.6% | 57.8% | 91.9% | 0.7% |
| 7 | Top-20 | 80.3% | 43.4% | 94.1% | 3.0% |
| 10 | Top-20 | 82.3% | 54.2% | 92.8% | 1.0% |
| 11 | Top-20 | 83.6% | 54.2% | 94.6% | -0.3% |

## Key Findings

1. **Most Critical Layer:** Layer 11 (accuracy drop: 36.4%)

## Interpretation

- **High impact (>20% drop):** Component is critical for decision-making
- **Medium impact (5-20% drop):** Component contributes to performance
- **Low impact (<5% drop):** Component is not essential
- **TN-specific drop:** 'Safety detector' - recognizes safe patterns
- **TP-specific drop:** 'Vulnerability detector' - recognizes unsafe patterns
