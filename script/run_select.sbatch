#!/bin/bash
#SBATCH --job-name=select_samples
#SBATCH --output=slurm_output/slurmselect_%j.out
#SBATCH --error=slurm_output/slurmselect_%j.err
#SBATCH --time=24:00:00
#SBATCH --partition=gpua100
#SBATCH --gres=gpu:1
#SBATCH --account=lu2025-2-37
#SBATCH --cpus-per-task=4

# Load environment
export PATH="/home/chun7871/.conda/envs/ct-env/bin:$PATH"

# Navigate to work directory
cd /home/chun7871/lu2025-17-14/chun7871/script

# Run the selection script
echo "[INFO] Running sample selection script..."
echo "[INFO] This will scan 472 samples to find the most representative ones"
python select_samples.py

echo ""
echo "[INFO] Selection complete! Check:"
echo "  - sample_selection_results.json (all results)"
echo "  - recommended_samples.json (recommended IDs)"


