#!/bin/bash
#SBATCH --job-name=test_env
#SBATCH --output=test_env_%j.out
#SBATCH --error=test_env_%j.err
#SBATCH --gres=gpu:1
#SBATCH --time=00:10:00
#SBATCH -A lu2025-2-37
#SBATCH -p gpua100
#SBATCH --mem=8G
#SBATCH --cpus-per-task=2

module load Anaconda3/2024.06-1
source ~/.bashrc
conda activate ct-env

which python
python -V
python -c "import sys, torch, numpy; print('python', sys.version); print('torch', torch.__version__, 'cuda?', torch.cuda.is_available()); print('numpy', numpy.__version__)"