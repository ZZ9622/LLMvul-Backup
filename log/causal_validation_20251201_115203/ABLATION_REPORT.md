# Causal Validation: Ablation Studies Report

**Generated:** 2025-12-01 12:21:57

## Baseline Performance

- **Overall Accuracy:** 67.54%
- **TP Accuracy (Vulnerable):** 7.23%
- **TN Accuracy (Safe):** 90.09%

## Experiment 1: Layer-wise Ablation

| Layer | Type | Overall Acc | TP Acc | TN Acc | Acc Drop | Impact |
|-------|------|-------------|--------|--------|----------|--------|
| 6 | Key | 56.4% | 2.4% | 76.6% | 11.1% | 🟡 Medium |
| 7 | Key | 29.8% | 0.0% | 41.0% | 37.7% | 🔴 High |
| 10 | Key | 60.3% | 3.6% | 81.5% | 7.2% | 🟡 Medium |
| 11 | Key | 33.8% | 0.0% | 46.4% | 33.8% | 🔴 High |
| 1 | Control | 63.6% | 25.3% | 77.9% | 3.9% | 🟢 Low |
| 2 | Control | 40.3% | 3.6% | 54.1% | 27.2% | 🔴 High |
| 15 | Control | 69.5% | 0.0% | 95.5% | -2.0% | 🟢 Low |
| 16 | Control | 56.1% | 0.0% | 77.0% | 11.5% | 🟡 Medium |

## Experiment 2: Attention Head Ablation

| Head | Overall Acc | TP Acc | TN Acc | Acc Drop | TN Impact |
|------|-------------|--------|--------|----------|----------|
| L0H2 | 67.5% | 7.2% | 90.1% | 0.0% | Balanced |
| L5H2 | 67.5% | 7.2% | 90.1% | 0.0% | Balanced |
| L2H2 | 67.5% | 7.2% | 90.1% | 0.0% | Balanced |

## Experiment 3: MLP Neuron Ablation

| Layer | Neurons | Overall Acc | TP Acc | TN Acc | Acc Drop |
|-------|---------|-------------|--------|--------|----------|
| 6 | Top-20 | 68.9% | 13.3% | 89.6% | -1.3% |
| 7 | Top-20 | 67.9% | 8.4% | 90.1% | -0.3% |
| 10 | Top-20 | 67.2% | 8.4% | 89.2% | 0.3% |
| 11 | Top-20 | 67.5% | 7.2% | 90.1% | 0.0% |

## Key Findings

1. **Most Critical Layer:** Layer 7 (accuracy drop: 37.7%)

## Interpretation

- **High impact (>20% drop):** Component is critical for decision-making
- **Medium impact (5-20% drop):** Component contributes to performance
- **Low impact (<5% drop):** Component is not essential
- **TN-specific drop:** 'Safety detector' - recognizes safe patterns
- **TP-specific drop:** 'Vulnerability detector' - recognizes unsafe patterns
