# 🤖 AI情报增量简报机器人 (AI News Briefing Bot)

自动收集 AI 领域最新情报，结合历史简报生成**增量式简报**，并同步发送到飞书群/多维表格。

- 每天自动从 8 个 AI 情报源搜索最新动态（Hugging Face、GitHub Trending、OpenAI、Anthropic、Google DeepMind、SemiAnalysis、vLLM、LLM 推理）
- 浏览高价值网页，提取核心技术动态
- 对比历史简报，由大模型生成**增量更新**简报（标注「新」「持续推进」等状态）
- 结果通过飞书机器人推送，并写入飞书多维表格存档
- 支持 **Coze 平台模式** 与 **本地模式** 双运行方式

---

## 📋 目录

- [功能特性](#-功能特性)
- [工作原理](#-工作原理)
- [节点说明](#-节点说明)
- [技术栈](#-技术栈)
- [目录结构](#-目录结构)
- [环境要求](#-环境要求)
- [快速开始](#-快速开始)
- [运行模式](#-运行模式)
- [HTTP API](#-http-api)
- [环境变量说明](#-环境变量说明)
- [飞书配置指南](#-飞书配置指南)
- [常见问题](#-常见问题)

---

## ✨ 功能特性

- **8 大 AI 情报源全覆盖**：按日期自动生成搜索词，覆盖论文、开源项目、大厂动态、行业分析
- **增量简报**：从飞书多维表格读取上一期简报，LLM 对比新旧情报，只输出有进展的部分
- **深度纵深**：简报包含「分类情报雷达」「深度纵深」「验证与信噪比」「对比摘要」四步结构
- **双运行模式**：既可在 Coze 平台上运行，也可在本地完全脱离 Coze SDK 运行
- **飞书集成**：webhook 推送 Markdown 消息 + 多维表格自动存档

---

## 🔄 工作原理

```
idea
 ├─▶ generate_queries  生成查询日期 + 8 个 AI 搜索词
 ├─▶ search_plugin     批量搜索，返回搜索结果
 ├─▶ process_search    提取去重 URL（最多 15 个）+ 生成搜索摘要
 ├─▶ browse_plugin     批量浏览网页，提取核心技术动态
 ├─▶ concat_content    拼接搜索摘要与浏览内容 → 原始情报
 ├─▶ feishu_query      查询飞书多维表格，获取最近一条历史简报
 ├─▶ extract_history   从历史记录中提取简报内容
 ├─▶ generate_brief    LLM 对比历史简报，生成增量简报
 ├─▶ feishu_send_message  发送 Markdown 简报到飞书
 └─▶ feishu_add_record    简报写入飞书多维表格存档
```

---

## 🧩 节点说明

| 节点名 | 类型 | 功能描述 | 实现 |
|--------|------|---------|------|
| `generate_queries` | task | 生成查询日期和前一天的 8 个 AI 情报搜索词 | [generate_queries_node.py](src/graphs/nodes/generate_queries_node.py) |
| `search_plugin` | task | 批处理搜索 8 个主题，返回搜索结果 | [graph.py](src/graphs/graph.py) |
| `process_search` | task | 提取去重 URL（最多 15 个）和搜索摘要 | [process_search_results_node.py](src/graphs/nodes/process_search_results_node.py) |
| `browse_plugin` | task | 批处理浏览 URL，提取核心技术动态（前 2000 字符） | [graph.py](src/graphs/graph.py) |
| `concat_content` | task | 拼接浏览内容与搜索摘要为原始情报 | [concat_content_node.py](src/graphs/nodes/concat_content_node.py) |
| `feishu_query` | task | 查询飞书多维表格，获取最近一条历史简报记录 | [graph.py](src/graphs/graph.py) |
| `extract_history` | task | 从历史记录中提取简报内容 | [extract_history_node.py](src/graphs/nodes/extract_history_node.py) |
| `generate_brief` | agent | LLM 基于原始情报与历史简报生成增量简报 | [generate_brief_node.py](src/graphs/nodes/generate_brief_node.py) |
| `feishu_send_message` | task | 发送 Markdown 简报到飞书（webhook / 私信） | [feishu_send_message_node.py](src/graphs/nodes/feishu_send_message_node.py) |
| `feishu_add_record` | task | 将简报新增到飞书多维表格 | [feishu_add_record_node.py](src/graphs/nodes/feishu_add_record_node.py) |

> **类型说明**：`task` = 普通函数节点，`agent` = 大模型节点

### 内置搜索主题（8 个）

| # | 主题 |
|---|------|
| 1 | Hugging Face daily papers |
| 2 | GitHub trending AI |
| 3 | OpenAI blog |
| 4 | Anthropic news |
| 5 | Google DeepMind research |
| 6 | SemiAnalysis |
| 7 | vLLM PagedAttention update |
| 8 | LLM reasoning tokens improvement |

---

## 🛠 技术栈

- **Python ≥ 3.12**
- **LangGraph 1.x** — 工作流图编排
- **LangChain 1.x** — 大模型调用框架
- **FastAPI + Uvicorn** — HTTP 服务
- **uv** — Python 包管理（默认使用阿里云镜像）
- **Coze SDK**（`coze-coding-utils` / `coze-coding-dev-sdk`）— Coze 平台模式
- **requests** — 本地模式的搜索 / 抓取 / 飞书 API 调用

---

## 📁 目录结构

```
├── config/
│   └── brief_generation_llm_cfg.json   # 简报生成 LLM 配置与提示词
├── local/                              # 本地模式实现（脱离 Coze SDK）
│   ├── feishu.py                       # 飞书开放平台 API（token/多维表格/消息）
│   ├── fetch.py                        # 网页抓取与正文提取
│   ├── llm.py                          # OpenAI 兼容大模型客户端
│   └── search.py                       # 搜索客户端（Bing 优先，DuckDuckGo 回退）
├── scripts/
│   ├── local_run.sh                    # 本地运行脚本（flow/node/agent/http）
│   ├── http_run.sh                     # HTTP 服务启动脚本
│   ├── load_env.py / load_env.sh       # 加载 Coze 项目环境变量
│   ├── setup.sh                        # uv 安装依赖
│   └── pack.sh                         # 打包脚本
├── src/
│   ├── main.py                         # FastAPI 入口 + 多模式 CLI
│   ├── agents/
│   ├── graphs/
│   │   ├── graph.py                    # 主图编排
│   │   ├── state.py                    # 全局状态 / 输入输出 schema
│   │   └── nodes/                      # 各节点实现
│   ├── storage/                        # checkpoint / S3 / 数据库存储
│   ├── tools/
│   └── utils/
├── run_local.py                        # 零 Coze 依赖的本地入口
├── diagnose_feishu.py                  # 飞书连通性诊断工具
├── .env.example                        # 环境变量模板
├── .gitignore
└── pyproject.toml
```

---

## 🔧 环境要求

| 依赖 | 说明 |
|------|------|
| macOS / Linux / Windows | 支持三种系统（Windows 可使用 `run.ps1`） |
| Python ≥ 3.12 | 推荐使用 `uv` 自动管理 Python 版本 |
| [uv](https://docs.astral.sh/uv/) | Python 包管理器，安装：`brew install uv` |
| 大模型 API Key | OpenAI 兼容接口（豆包 / OpenAI / DeepSeek 等） |
| 飞书应用 + webhook | 用于消息推送与多维表格存取 |

---

## 🚀 快速开始

### 1. 安装 uv 并安装依赖

```bash
# macOS（Homebrew）
brew install uv

cd AI-News-Briefing-Bot

# 安装依赖（自动创建 .venv，自动下载 Python 3.12，使用阿里云镜像）
uv sync
```

> 首次安装包含 `opencv-python`、`psycopg2-binary` 等编译包，可能需要几分钟。

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，至少填入以下内容：

```ini
LOCAL_MODE=true

# 大模型（OpenAI 兼容接口）
LLM_API_KEY=你的API Key
LLM_API_BASE=https://api.openai.com/v1        # 或火山引擎: https://ark.cn-beijing.volces.com/api/v3
LLM_MODEL=doubao-seed-1-8-251228              # 或 gpt-4o 等

# 飞书应用凭证
FEISHU_APP_ID=
FEISHU_APP_SECRET=

# 飞书群机器人 webhook
FEISHU_WEBHOOK_URL=

# 飞书多维表格
FEISHU_TABLE_ID=tblawksRVjcOwPBX
FEISHU_APP_TOKEN=                              # 留空则默认与 TABLE_ID 相同
```

### 3. 运行

```bash
# 完整流程（搜索 → 生成简报 → 发送飞书）
bash scripts/local_run.sh -m flow

# 指定输入
bash scripts/local_run.sh -m flow -i '{"idea": "关注今天AI大模型动态"}'

# 零 Coze 依赖入口（功能与 flow 相同）
python run_local.py
```

---

## 🏃 运行模式

| 模式 | 命令 | 说明 |
|------|------|------|
| `flow` | `bash scripts/local_run.sh -m flow [-i 输入]` | 运行完整工作流 |
| `node` | `bash scripts/local_run.sh -m node -n <节点ID>` | 单独运行某个节点 |
| `http` | `bash scripts/http_run.sh -p 5000` | 启动 FastAPI HTTP 服务 |
| `agent` | `bash scripts/local_run.sh -m agent` | Agent 模式 |

### 单独运行节点示例

```bash
bash scripts/local_run.sh -m node -n generate_queries
bash scripts/local_run.sh -m node -n process_search -i '{"search_results": [...]}'
```

---

## 🌐 HTTP API

启动服务后（默认端口 8000，可通过 `-p` 指定）：

| 接口 | 方法 | 说明 |
|------|------|------|
| `/run` | POST | 同步运行完整流程，`body: {"idea": "..."}` |
| `/stream_run` | POST | SSE 流式运行 |
| `/node_run/{node_id}` | POST | 单独运行指定节点 |
| `/cancel/{run_id}` | POST | 取消运行中的任务 |
| `/v1/chat/completions` | POST | OpenAI Chat Completions 兼容接口 |
| `/graph_parameter` | GET | 获取工作流输入 / 输出 schema |
| `/health` | GET | 健康检查 |

```bash
# 示例：同步运行
curl -X POST http://localhost:5000/run \
  -H "Content-Type: application/json" \
  -d '{"idea": "关注今天AI大模型动态"}'
```

---

## ⚙️ 环境变量说明

| 变量 | 必填 | 说明 |
|------|------|------|
| `LOCAL_MODE` | 本地模式必填 | `true` 启用本地模式，脱离 Coze 平台 |
| `LLM_API_KEY` | 是 | 大模型 API Key |
| `LLM_API_BASE` | 是 | OpenAI 兼容接口地址 |
| `LLM_MODEL` | 是 | 模型名（默认 `doubao-seed-1-8-251228`） |
| `FEISHU_APP_ID` | 是 | 飞书开放平台应用 App ID |
| `FEISHU_APP_SECRET` | 是 | 飞书开放平台应用 App Secret |
| `FEISHU_WEBHOOK_URL` | 是* | 飞书群机器人 webhook（用于消息推送） |
| `FEISHU_RECEIVE_EMAIL` | 否 | 未配置 webhook 时，通过邮箱定位用户私信 |
| `FEISHU_TABLE_ID` | 是 | 多维表格 table_id |
| `FEISHU_APP_TOKEN` | 否 | 多维表格 app_token（base_id），留空默认与 table_id 相同 |

> \* `FEISHU_WEBHOOK_URL` 与 `FEISHU_RECEIVE_EMAIL` 至少配置一个，否则消息发送节点会失败。

---

## 📘 飞书配置指南

### 1. 创建飞书应用

前往 [飞书开放平台](https://open.feishu.cn/app) 创建企业自建应用，开启以下权限：

- `bitable:app` — 多维表格
- `bitable:app:readonly` — 读取多维表格记录
- `bitable:app:write` — 写入多维表格记录
- `contact:user.base:readonly`（可选）— 通过邮箱查询用户 open_id（私信模式）

### 2. 配置多维表格

- 表结构字段：**查询日期**（日期类型）、**简报内容**（文本类型）
- 从多维表格 URL 中提取 `app_token`（`/base/Bascxxxx`）与 `table_id`（`?table=tblxxxx`）

### 3. 配置群机器人

飞书群设置 → 群机器人 → 添加自定义机器人 → 复制 webhook 地址，填入 `FEISHU_WEBHOOK_URL`。

### 4. 连通性自检

```bash
# 检查飞书 API 连通性与配置是否正确
python diagnose_feishu.py
```

---

## 🏗 双运行模式

| 对比项 | Coze 平台模式 | 本地模式 |
|--------|-------------|---------|
| 启用方式 | 默认（`LOCAL_MODE` 为空） | `.env` 中设置 `LOCAL_MODE=true` |
| 依赖 | `coze-coding-dev-sdk`、`coze-workload-identity` | 仅需 `requests` |
| 搜索 | Coze web-search 插件 | Bing 优先 + DuckDuckGo 回退 |
| 网页抓取 | Coze fetch-url 插件 | 本地 requests 抓取 + HTML 正文提取 |
| 大模型 | Coze LLM 客户端 | OpenAI 兼容接口（豆包/OpenAI 等） |
| 飞书 | Coze 集成凭证 | 应用 App ID/Secret + webhook |

---

## ❓ 常见问题

**Q1: 运行时报 `LLM_API_KEY 未配置`？**
检查 `.env` 文件是否存在且已填入 `LLM_API_KEY`，并确认 `LOCAL_MODE=true`。

**Q2: 搜索不到结果？**
本地模式优先使用 Bing，若失败会回退 DuckDuckGo。网络受限时可尝试更换网络或调整 `local/search.py` 中的超时参数。

**Q3: 飞书消息发送失败？**
- 确认 `FEISHU_WEBHOOK_URL` 配置正确且机器人未被移除
- 使用 `python diagnose_feishu.py` 检查飞书 API 连通性
- 检查飞书应用权限是否已开启

**Q4: 如何修改简报生成模型或提示词？**
编辑 [config/brief_generation_llm_cfg.json](config/brief_generation_llm_cfg.json)，其中 `config` 为模型参数，`sp` 为系统提示词，`up` 为用户提示词（Jinja2 模板）。

---

## 📄 License

本项目仅供学习交流使用。
