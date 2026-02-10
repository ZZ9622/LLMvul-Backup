# 1. 设置项目目录的 HF 缓存路径
export PROJECT_DIR="/home/chun7871/lu2025-17-14/chun7871"
mkdir -p $PROJECT_DIR/hf_cache

# 2. 移动现有的 HF 缓存 (释放 24GB home 空间)
echo "Moving HF cache to project directory..."
mv ~/.cache/huggingface/* $PROJECT_DIR/hf_cache/

# 3. 清理 xet 临时缓存 (释放 7.4GB)
rm -rf ~/.cache/huggingface/xet

# 4. 设置环境变量
export HF_HOME="$PROJECT_DIR/hf_cache"
export TRANSFORMERS_CACHE="$HF_HOME"
export HF_DATASETS_CACHE="$HF_HOME"

# 5. 添加到 ~/.bashrc (永久生效)
cat >> ~/.bashrc << 'EOF'
# Hugging Face cache in project directory
export HF_HOME="/home/chun7871/lu2025-17-14/chun7871/hf_cache"
export TRANSFORMERS_CACHE="$HF_HOME"
export HF_DATASETS_CACHE="$HF_HOME"
EOF

source ~/.bashrc

# 6. 验证磁盘使用
du -sh ~
quota -s