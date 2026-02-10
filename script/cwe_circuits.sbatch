#!/bin/bash
#SBATCH --job-name=cwe_circuits
#SBATCH --output=slurm_output/cwe_circuits_%j.out
#SBATCH --error=slurm_output/cwe_circuits_%j.err
#SBATCH --time=3:00:00
#SBATCH --partition=gpua100
#SBATCH --gres=gpu:1
#SBATCH --account=lu2025-2-37
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G

echo "Job ID: $SLURM_JOB_ID | Node: $SLURM_NODELIST | Start: $(date)"

module load Anaconda3

cd /home/chun7871/lu2025-17-14/chun7871/script
echo "Running: $(pwd)/cwe_circuits.py"

/home/chun7871/.conda/envs/ct-env/bin/python cwe_circuits.py

EXITCODE=$?
echo "Exit code: $EXITCODE | End: $(date)"

if [ $EXITCODE -eq 0 ]; then
    LATEST_PLOT=$(ls -dt /home/chun7871/lu2025-17-14/chun7871/plots/cwe_circuits_* 2>/dev/null | head -1)
    LATEST_LOG=$(ls -dt /home/chun7871/lu2025-17-14/chun7871/log/cwe_circuits_* 2>/dev/null | head -1)
    [ -n "$LATEST_PLOT" ] && echo "Plots: $LATEST_PLOT"
    [ -n "$LATEST_LOG" ] && echo "Logs: $LATEST_LOG"
fi
