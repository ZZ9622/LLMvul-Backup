#!/bin/bash
#SBATCH --job-name=attention_analysis
#SBATCH --output=slurm_output/attention_analysis_%j.out
#SBATCH --error=slurm_output/attention_analysis_%j.err
#SBATCH --time=2:00:00
#SBATCH --partition=gpua100
#SBATCH --gres=gpu:1
#SBATCH --account=lu2025-2-37
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G

echo "========================================"
echo "Attention Head Importance Analysis"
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
echo "[3/3] Running attention analysis..."
cd /home/chun7871/lu2025-17-14/chun7871/script
echo "  Current directory: $(pwd)"
echo "  Script: $(pwd)/attention_analysis.py"
echo "  Data source: tp_tn_samples.jsonl"
echo ""
echo "  Analysis will:"
echo "    - Extract attention patterns from TP/TN samples"
echo "    - Compute importance scores for all attention heads"
echo "    - Generate heatmaps for Top-3 most important heads"
echo "    - Create summary visualizations and reports"
echo ""
echo "--- Script Output ---"

/home/chun7871/.conda/envs/ct-env/bin/python attention_analysis.py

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
    echo "✓ SUCCESS: Attention analysis completed"
    echo ""
    
    # Find latest output
    LATEST_PLOT=$(ls -dt /home/chun7871/lu2025-17-14/chun7871/plots/attention_analysis_* 2>/dev/null | head -1)
    LATEST_LOG=$(ls -dt /home/chun7871/lu2025-17-14/chun7871/log/attention_analysis_* 2>/dev/null | head -1)
    
    if [ -n "$LATEST_PLOT" ]; then
        echo "Generated plots:"
        echo "  Directory: $LATEST_PLOT"
        echo ""
        echo "  Files:"
        ls -lh "$LATEST_PLOT"/*.png | awk '{print "    " $9 " (" $5 ")"}'
    fi
    
    if [ -n "$LATEST_LOG" ]; then
        echo ""
        echo "Analysis logs:"
        echo "  Directory: $LATEST_LOG"
        ls -lh "$LATEST_LOG"/*.{txt,json,md} 2>/dev/null | awk '{print "    " $9 " (" $5 ")"}'
    fi
    
    echo ""
    echo "View summary:"
    echo "  cat $LATEST_LOG/ATTENTION_ANALYSIS_SUMMARY.md"
    
else
    echo "✗ ERROR: Analysis failed with exit code $EXITCODE"
    echo "  Check logs for details"
fi

echo ""
echo "========================================"

