#!/bin/bash
#SBATCH --job-name=causal_patch_bi
#SBATCH --output=slurm_output/causal_patching_bidirectional_%j.out
#SBATCH --error=slurm_output/causal_patching_bidirectional_%j.err
#SBATCH --time=24:00:00
#SBATCH --partition=gpua40i
#SBATCH --gres=gpu:1
#SBATCH --account=lu2025-2-37
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G

echo "Job ID: $SLURM_JOB_ID | Node: $SLURM_NODELIST | Start: $(date)"

module load Anaconda3

cd /home/chun7871/lu2025-17-14/chun7871/script
echo "Running: $(pwd)/causal_patching_bidirectional.py"

/home/chun7871/.conda/envs/ct-env/bin/python causal_patching_bidirectional.py

EXITCODE=$?
echo "Exit code: $EXITCODE | End: $(date)"

if [ $EXITCODE -eq 0 ]; then
    LATEST_PLOT=$(ls -dt /home/chun7871/lu2025-17-14/chun7871/plots/causal_patching_bidirectional_* 2>/dev/null | head -1)
    LATEST_LOG=$(ls -dt /home/chun7871/lu2025-17-14/chun7871/log/causal_patching_bidirectional_* 2>/dev/null | head -1)
    [ -n "$LATEST_PLOT" ] && echo "Plots: $LATEST_PLOT"
    [ -n "$LATEST_LOG" ] && echo "Logs: $LATEST_LOG"
fi

