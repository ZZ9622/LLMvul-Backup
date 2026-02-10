#!/bin/bash
#SBATCH --job-name=causal_patching
#SBATCH --output=slurm_output/causal_patching_%j.out
#SBATCH --error=slurm_output/causal_patching_%j.err
#SBATCH --time=8:00:00
#SBATCH --partition=gpua100i
#SBATCH --gres=gpu:1
#SBATCH --account=lu2025-2-37
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G

echo "========================================"
echo "Causal Patching Experiment"
echo "========================================"
echo "Start time: $(date)"
echo "Job ID: $SLURM_JOB_ID"
echo "Node: $SLURM_NODELIST"
echo ""

# Load environment
echo "[1/3] Loading Anaconda module..."
module load Anaconda3
echo "  ✓ Anaconda3 loaded"
echo ""

# Show environment
echo "[2/3] Python environment..."
echo "  Python: /home/chun7871/.conda/envs/ct-env/bin/python"
/home/chun7871/.conda/envs/ct-env/bin/python --version
echo ""

# Navigate to work directory
echo "[3/3] Running causal patching experiment..."
cd /home/chun7871/lu2025-17-14/chun7871/script
echo "  Current directory: $(pwd)"
echo "  Script: $(pwd)/causal_patching.py"
echo ""
echo "  Experiment design:"
echo "    - Extract mean safe vector from TN samples"
echo "    - Select vulnerable samples (baseline: predict 'vul')"
echo "    - Patch each layer with mean safe vector"
echo "    - Measure flip rate (vul → safe)"
echo ""
echo "--- Script Output ---"

/home/chun7871/.conda/envs/ct-env/bin/python causal_patching.py

EXITCODE=$?

echo ""
echo "--- Script Finished ---"
echo ""
echo "========================================"
echo "Job Complete!"
echo "========================================"
echo "Exit code: $EXITCODE"
echo "End time: $(date)"
echo ""

if [ $EXITCODE -eq 0 ]; then
    echo "✓ SUCCESS: Causal patching experiment completed"
    echo ""
    
    # Find latest output
    LATEST_PLOT=$(ls -dt /home/chun7871/lu2025-17-14/chun7871/plots/causal_patching_* 2>/dev/null | head -1)
    LATEST_LOG=$(ls -dt /home/chun7871/lu2025-17-14/chun7871/log/causal_patching_* 2>/dev/null | head -1)
    
    if [ -n "$LATEST_PLOT" ]; then
        echo "Generated plots:"
        echo "  Directory: $LATEST_PLOT"
        echo ""
        echo "  Files:"
        ls -lh "$LATEST_PLOT"/*.png | awk '{print "    " $9 " (" $5 ")"}'
    fi
    
    if [ -n "$LATEST_LOG" ]; then
        echo ""
        echo "Experiment logs:"
        echo "  Directory: $LATEST_LOG"
        ls -lh "$LATEST_LOG"/*.{txt,json,md} 2>/dev/null | awk '{print "    " $9 " (" $5 ")"}'
        
        echo ""
        echo "Key findings:"
        grep "Key Finding" "$LATEST_LOG"/*.txt 2>/dev/null | tail -1
    fi
    
    echo ""
    echo "View summary:"
    echo "  cat $LATEST_LOG/CAUSAL_PATCHING_SUMMARY.md"
    
else
    echo "✗ ERROR: Experiment failed with exit code $EXITCODE"
    echo "  Check logs for details"
fi

echo ""
echo "========================================"

