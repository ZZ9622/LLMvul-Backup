#!/bin/bash
#SBATCH --job-name=adv_stats
#SBATCH --output=slurm_output/advanced_statistical_%j.out
#SBATCH --error=slurm_output/advanced_statistical_%j.err
#SBATCH --time=04:00:00
#SBATCH --partition=gpua40i
#SBATCH --gres=gpu:1
#SBATCH --account=lu2025-2-37
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G

echo "Job ID: $SLURM_JOB_ID | Node: $SLURM_NODELIST | Start: $(date)"

module load Anaconda3

cd /home/chun7871/lu2025-17-14/chun7871/script
echo "Running: $(pwd)/advanced_statistical.py"

/home/chun7871/.conda/envs/ct-env/bin/python advanced_statistical.py

EXITCODE=$?
echo "Exit code: $EXITCODE | End: $(date)"

