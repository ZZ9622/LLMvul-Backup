#!/bin/bash
#SBATCH --job-name=cwe_stat
#SBATCH --output=slurm_output/cwe_statistical_%j.out
#SBATCH --error=slurm_output/cwe_statistical_%j.err
#SBATCH --time=4:00:00
#SBATCH --partition=gpua40i
#SBATCH --gres=gpu:1
#SBATCH --account=lu2025-2-37
#SBATCH --cpus-per-task=4

# ============================================================================
# CWE Attention Head Statistical Analysis
# ============================================================================

echo "========================================"
echo "CWE Statistical Analysis"
echo "========================================"
echo "Start time: $(date)"
echo "Job ID: $SLURM_JOB_ID"
echo "Node: $(hostname)"
echo ""

# Load Anaconda
echo "[1/3] Loading Anaconda module..."
module load Anaconda3
if [ $? -eq 0 ]; then
    echo "  ✓ Anaconda3 loaded"
else
    echo "  ✗ Failed to load Anaconda3"
    exit 1
fi
echo ""

# Activate conda environment
echo "[2/3] Activating conda environment..."
source activate ct-env
if [ $? -eq 0 ]; then
    echo "  Python: $(which python)"
    python --version
else
    echo "  ✗ Failed to activate ct-env"
    exit 1
fi
echo ""

# Run analysis
echo "[3/3] Running statistical analysis..."
echo "  Script: $PWD/cwe_statistical.py"
echo "  Analysis: Multiple statistical tests for CWE-attention association"
echo ""
echo "  Tests included:"
echo "    1. Kruskal-Wallis H-test (significance)"
echo "    2. Chi-square test (independence)"
echo "    3. Jaccard similarity (overlap)"
echo "    4. Jensen-Shannon divergence (distribution)"
echo "    5. Mutual Information (dependence)"
echo "    6. Cohen's d (effect size)"
echo "    7. Permutation test (10,000 permutations)"
echo "    8. Hierarchical clustering"
echo "    9. Silhouette analysis"
echo "   10. t-SNE visualization"
echo ""

echo "--- Script Output ---"
echo ""

python cwe_statistical.py

EXIT_CODE=$?

echo ""
echo "--- Script Finished ---"
echo ""

# Report results
echo "========================================"
echo "Job Complete!"
echo "========================================"
echo "Exit code: $EXIT_CODE"
echo "End time: $(date)"
echo ""

if [ $EXIT_CODE -eq 0 ]; then
    echo "✓ SUCCESS: Statistical analysis completed"
    echo ""
    
    # Find the most recent output directory
    LATEST_PLOT_DIR=$(ls -td /home/chun7871/lu2025-17-14/chun7871/plots/cwe_statistical_* 2>/dev/null | head -1)
    LATEST_LOG_DIR=$(ls -td /home/chun7871/lu2025-17-14/chun7871/log/cwe_statistical_* 2>/dev/null | head -1)
    
    if [ -n "$LATEST_PLOT_DIR" ]; then
        echo "Generated plots:"
        echo "  Directory: $LATEST_PLOT_DIR"
        echo ""
        echo "  Files:"
        for file in "$LATEST_PLOT_DIR"/*.png; do
            if [ -f "$file" ]; then
                SIZE=$(du -h "$file" | cut -f1)
                echo "    $file ($SIZE)"
            fi
        done
        echo ""
    fi
    
    if [ -n "$LATEST_LOG_DIR" ]; then
        echo "Analysis reports:"
        echo "  Directory: $LATEST_LOG_DIR"
        for file in "$LATEST_LOG_DIR"/*; do
            if [ -f "$file" ]; then
                SIZE=$(du -h "$file" | cut -f1)
                echo "    $file ($SIZE)"
            fi
        done
        echo ""
        
        # Display summary report if exists
        SUMMARY="$LATEST_LOG_DIR/STATISTICAL_ANALYSIS_REPORT.md"
        if [ -f "$SUMMARY" ]; then
            echo "View summary report:"
            echo "  cat $SUMMARY"
            echo ""
        fi
    fi
else
    echo "✗ FAILED: Statistical analysis encountered errors"
    echo ""
fi

echo "========================================"
echo ""

