#!/bin/bash
#SBATCH --job-name=attn_samples
#SBATCH --output=slurm_output/extract_samples_%j.out
#SBATCH --error=slurm_output/extract_samples_%j.err
#SBATCH --time=2:00:00
#SBATCH --partition=gpua40i
#SBATCH --gres=gpu:1
#SBATCH --account=lu2025-2-37
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G

echo "========================================"
echo "Extract Sample-Level Attention Data"
echo "========================================"
echo "Start time: $(date)"
echo "Job ID: $SLURM_JOB_ID"
echo ""

module load Anaconda3
source activate ct-env

echo "Running attention extraction..."
python attention_analysis_with_samples.py

EXIT_CODE=$?

echo ""
echo "========================================"
echo "Exit code: $EXIT_CODE"
echo "End time: $(date)"
echo "========================================"




