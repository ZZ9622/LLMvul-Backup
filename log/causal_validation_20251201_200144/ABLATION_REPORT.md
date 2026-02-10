# Causal Validation: Ablation Studies Report

**Generated:** 2025-12-01 20:34:24

## Baseline Performance

- **Overall Accuracy:** 75.41%
- **TP Accuracy (Vulnerable):** 44.58%
- **TN Accuracy (Safe):** 86.94%

## Experiment 1: Layer-wise Ablation

| Layer | Type | Overall Acc | TP Acc | TN Acc | Acc Drop | Impact |
|-------|------|-------------|--------|--------|----------|--------|
| 6 | Key | 68.9% | 4.8% | 92.8% | 6.6% | 🟡 Medium |
| 7 | Key | 38.0% | 1.2% | 51.8% | 37.4% | 🔴 High |
| 10 | Key | 62.0% | 8.4% | 82.0% | 13.4% | 🟡 Medium |
| 11 | Key | 43.0% | 1.2% | 58.6% | 32.5% | 🔴 High |
| 1 | Control | 44.6% | 27.7% | 50.9% | 30.8% | 🔴 High |
| 2 | Control | 40.3% | 3.6% | 54.1% | 35.1% | 🔴 High |
| 15 | Control | 68.5% | 0.0% | 94.1% | 6.9% | 🟡 Medium |
| 16 | Control | 57.7% | 4.8% | 77.5% | 17.7% | 🟡 Medium |

## Experiment 2: Attention Head Ablation

| Head | Overall Acc | TP Acc | TN Acc | Acc Drop | TN Impact |
|------|-------------|--------|--------|----------|----------|
| L0H2 | 75.4% | 44.6% | 86.9% | 0.0% | Balanced |
| L5H2 | 75.4% | 44.6% | 86.9% | 0.0% | Balanced |
| L2H2 | 75.4% | 44.6% | 86.9% | 0.0% | Balanced |

## Experiment 3: MLP Neuron Ablation

| Layer | Neurons | Overall Acc | TP Acc | TN Acc | Acc Drop |
|-------|---------|-------------|--------|--------|----------|
| 6 | Top-20 | 75.1% | 49.4% | 84.7% | 0.3% |
| 7 | Top-20 | 72.8% | 34.9% | 86.9% | 2.6% |
| 10 | Top-20 | 75.4% | 45.8% | 86.5% | 0.0% |
| 11 | Top-20 | 76.1% | 45.8% | 87.4% | -0.7% |

## Key Findings

1. **Most Critical Layer:** Layer 7 (accuracy drop: 37.4%)

## Interpretation

- **High impact (>20% drop):** Component is critical for decision-making
- **Medium impact (5-20% drop):** Component contributes to performance
- **Low impact (<5% drop):** Component is not essential
- **TN-specific drop:** 'Safety detector' - recognizes safe patterns
- **TP-specific drop:** 'Vulnerability detector' - recognizes unsafe patterns
