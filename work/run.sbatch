#!/bin/bash
#SBATCH --job-name=primevul_eval
#SBATCH --output=primevul_eval_%j.out
#SBATCH --error=primevul_eval_%j.err
#SBATCH --time=24:00:00
#SBATCH --partition=gpua100
#SBATCH --gres=gpu:1
#SBATCH --account=lu2025-2-37
#SBATCH --cpus-per-task=4

# Load environment
export PATH="/home/chun7871/.conda/envs/ct-env/bin:$PATH"

# Navigate to work directory
cd /home/chun7871/lu2025-17-14/chun7871/work

# Run the evaluation script
python primevul_eval_all.py