#!/bin/bash
# 测试单条样本的 circuit 可视化

# 设置环境变量 (与 run2.sbatch 相同)
export PATH="/home/chun7871/.conda/envs/ct-env/bin:$PATH"

cd /home/chun7871/lu2025-17-14/chun7871/script

echo "======================================"
echo "运行单条样本 circuit 测试"
echo "======================================"
echo "Python 环境: $(which python)"
echo "Python 版本: $(python --version)"
echo ""

python test_circuit_single.py

echo ""
echo "======================================"
echo "测试完成！"
echo "======================================"
echo "查看生成的文件："
ls -lh test_circuit.* 2>/dev/null || echo "没有找到输出文件"
echo ""
if [ -f test_circuit.txt ]; then
    echo "统计报告内容："
    cat test_circuit.txt
fi
if [ -f test_circuit.json ]; then
    echo ""
    echo "JSON 文件已生成: test_circuit.json"
    echo "文件大小: $(du -h test_circuit.json | cut -f1)"
fi


