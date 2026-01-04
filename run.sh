#!/bin/bash
# 启动脚本

# 检查 .env 文件是否存在
if [ ! -f .env ]; then
    echo "警告: .env 文件不存在，请创建它并设置 SUPER_MIND_API_KEY"
    echo "参考 .env.example 文件"
fi

# 运行应用
python -m app.main

