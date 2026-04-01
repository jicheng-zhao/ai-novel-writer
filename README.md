# AI 小说写作助手

基于 **LangChain + OpenAI + Gradio** 的交互式小说创作 AI Agent。

你来引导剧情走向，AI 为你撰写精彩的小说内容。通过多轮对话，你可以不断推进故事发展、引入新角色、改变剧情走向。

## 功能特点

- **交互式创作**：通过对话指引 AI 推进小说剧情
- **上下文记忆**：Agent 会记住之前的所有情节，保持故事连贯性
- **多风格支持**：科幻、奇幻、悬疑、言情、武侠等各种类型
- **Web 界面**：基于 Gradio 的美观 Web UI，即开即用

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env`，填入你的 OpenAI API Key：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_BASE_URL=https://api.openai.com/v1
MODEL_NAME=gpt-4o
```

> **提示**：如果你使用兼容 OpenAI API 的其他服务（如 Azure OpenAI、各种国内代理），修改 `OPENAI_BASE_URL` 即可。

### 3. 启动应用

```bash
python app.py
```

启动后访问 http://localhost:7860 即可使用。

## 使用方法

1. 在输入框中描述你想要的小说类型和设定，例如：
   - "帮我写一个赛博朋克风格的小说，主角是一个失忆的黑客"
   - "写一个武侠故事，主角是一个在山中隐居十年的剑客"

2. AI 会生成小说开头，之后你可以继续输入来推进剧情：
   - "让主角在废弃仓库里发现一个神秘的U盘"
   - "加入一个反派角色，是一个科技公司的CEO"
   - "写一段主角和反派的对决场景"

3. 点击界面上的清除按钮可以重置故事，从头开始创作。

## 项目结构

```
ai-agent/
├── app.py              # 主入口，启动 Gradio Web UI
├── agent/
│   ├── __init__.py
│   ├── novel_agent.py  # LangChain Agent 核心逻辑
│   └── prompts.py      # System Prompt 模板
├── requirements.txt    # Python 依赖
├── .env.example        # 环境变量模板
└── README.md           # 使用说明
```

## 技术栈

- **LangChain** — LLM 应用框架，管理 Prompt、Memory 和 Chain
- **langchain-openai** — OpenAI 模型集成
- **Gradio** — Web UI 框架
- **python-dotenv** — 环境变量管理
