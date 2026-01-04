# 战略信息雷达 (Strategic Information Radar)

一个基于 FastAPI 和 HTML/JS 的全栈应用，用于从背景文件中提取重要信息，并通过两阶段扫描收集相关数据。

## 功能特性

- **第一阶段 - Broad Scan（广泛扫描）**：读取 `background` 文件夹中的所有 `.md` 文件，使用 AI 识别 3-5 个适合做广泛新闻搜索的相关方向/领域
- **第二阶段 - Deep Dive Scan（深度分析）**：对每个搜索方向进行网络搜索，获取相关文章，并分析其战略重要性

## 项目结构

```
Assistants/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 主应用
│   ├── routes/
│   │   ├── __init__.py
│   │   └── scan.py          # 扫描路由
│   ├── services/
│   │   ├── __init__.py
│   │   ├── broad_scan.py    # 第一阶段扫描服务
│   │   └── deep_dive_scan.py # 第二阶段扫描服务
│   ├── templates/
│   │   └── index.html       # 前端界面
│   └── static/              # 静态文件目录
├── background/               # 背景文件目录
│   ├── kol.md
│   ├── emotional-companionship-market.md
│   └── ai-context-management.md
├── venv/                    # Python 虚拟环境（已创建）
├── requirements.txt         # Python 依赖
├── .env                     # 环境变量（需要创建）
├── run.sh                   # 启动脚本
└── README.md
```

## 安装和配置

### 1. 虚拟环境（已完成 ✅）

虚拟环境已经创建并安装了所有依赖。如果需要重新激活：

```bash
source venv/bin/activate
```

### 2. 配置环境变量

创建 `.env` 文件（参考 `.env.example`）：

```bash
SUPER_MIND_API_KEY=your_api_key_here
```

### 3. 准备背景文件

确保 `background` 文件夹中包含需要分析的 `.md` 文件。

## 运行应用

### 方式一：使用启动脚本（推荐）

```bash
./run.sh
```

### 方式二：直接运行

首先激活虚拟环境：

```bash
source venv/bin/activate
```

然后运行：

```bash
python -m app.main
```

或者使用 uvicorn：

```bash
uvicorn app.main:app --reload
```

### 生产模式

应用会读取 `PORT` 环境变量（默认 8000）：

```bash
PORT=8000 uvicorn app.main:app --host 0.0.0.0
```

## 使用说明

1. 启动应用后，在浏览器中访问 `http://localhost:8000`
2. 点击 "开始扫描 Start Scan" 按钮
3. 等待两阶段扫描完成（可能需要几分钟）
4. 查看结果：
   - **Broad Scan Report**：显示识别出的搜索方向/领域
   - **Deep Dive Report**：显示每个相关文章的分析结果，包括重要性评级、摘要和原因

## API 端点

- `GET /` - 主页面
- `POST /run-scan` - 执行两阶段扫描
- `GET /health` - 健康检查

## 技术栈

- **后端**：FastAPI
- **前端**：HTML + JavaScript
- **AI API**：AI Builder Student Portal API (supermind-agent-v1)
- **搜索**：Tavily Search API（通过 AI Builder API）

## 注意事项

- ✅ 虚拟环境已创建并配置完成
- 确保 `SUPER_MIND_API_KEY` 已正确配置在 `.env` 文件中
- 扫描过程可能需要几分钟，请耐心等待
- 如果遇到错误，请查看控制台日志
- 确保 `background` 文件夹中有 `.md` 文件

## 日志

应用会记录详细的日志信息，包括：

- 文件读取状态
- AI API 调用情况
- 搜索和分析进度
- 错误信息

日志级别：INFO
