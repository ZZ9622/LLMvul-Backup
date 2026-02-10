#!/bin/bash
#SBATCH --job-name=prime2_236
#SBATCH --output=slurm_output/slurm236_prime2_%j.out
#SBATCH --error=slurm_output/slurm236_prime2_%j.err
#SBATCH --time=24:00:00
#SBATCH --partition=gpua100
#SBATCH --gres=gpu:1
#SBATCH --account=lu2025-2-37
#SBATCH --cpus-per-task=4

# Load environment
export PATH="/home/chun7871/.conda/envs/ct-env/bin:$PATH"

# Navigate to work directory
cd /home/chun7871/lu2025-17-14/chun7871/script

# Run the evaluation script with enhanced neuron analysis
echo "[INFO] Running script: prime2.py (Enhanced MLP Neuron Specialization Analysis)"
python prime2.py
