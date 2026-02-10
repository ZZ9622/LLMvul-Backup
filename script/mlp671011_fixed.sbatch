#!/bin/bash
#SBATCH --job-name=mlp_neuron_analysis
#SBATCH --output=slurm_output/slurm67_fixed_%j.out
#SBATCH --error=slurm_output/slurm67_fixed_%j.err
#SBATCH --time=2:00:00
#SBATCH --partition=gpua100
#SBATCH --gres=gpu:1
#SBATCH --account=lu2025-2-37
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G

echo "[INFO] Running script: $PWD/MLP671011.py"

# Load environment
module load Anaconda3

# Navigate to work directory
cd /home/chun7871/lu2025-17-14/chun7871/script

# Activate conda environment and run
/home/chun7871/.conda/envs/ct-env/bin/python MLP671011.py

echo ""
echo "[DONE] Job complete. Check output in log/ and plots/ directories."

