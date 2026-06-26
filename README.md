# 💛 AI 智能伴侣

> 用 Streamlit + GLM 做的网页版 AI 伴侣:有性格、人设可定制、能记住对话、流式打字回复。
> 一个下午能跑起来,代码分层清晰,适合拿来学「LLM 应用怎么从零搭」。

---

## ✨ 功能特性

- **能聊天** — 浏览器里和 AI 伴侣对话,有性格设定
- **流式输出** — 回复像打字机一样边生成边显示
- **人设可定制** — 侧边栏改名字和性格,**每个会话独立人设**(一个项目里同时养好几个 TA)
- **会话管理** — 新建 / 切换 / 删除会话,关掉浏览器再开对话还在
- **自动起标题** — 聊几轮后 AI 自动总结会话标题
- **纯文件存储** — 每个会话一个 JSON,零依赖,可手动编辑、直接复制文件夹备份

## 🎯 适合谁用

- 想要一个**自己的、有性格的** AI 聊天伴侣,不想用千篇一律的客服腔助手
- 在学 **LLM 应用开发**,想看一个分层清晰、能跑的小项目怎么搭
- 想拿这个当起点,接着做长期记忆 / 语音 / 情感识别等增强功能

## 🛠 技术栈

| 层 | 技术 | 说明 |
|---|---|---|
| 界面 | **Streamlit** | 纯 Python 做 Web 界面,无需前端 |
| LLM | **GLM 系列** | 走 OpenAI 兼容接口,智谱官方或自建中转站都行 |
| LLM 库 | **openai** SDK | 兼容所有 OpenAI 协议服务,换模型只改配置 |
| 配置 | **python-dotenv** | 密钥与代码分离 |
| 存储 | **JSON 文件**(标准库) | 每会话一文件,零依赖,可读可改 |

> **为什么用文件存储而非 SQLite?** 个人使用、会话量小、无并发,文件方案更简单透明、可手动编辑、备份直接复制文件夹。将来会话上千或需搜索再迁数据库不晚。

---

## 🚀 快速开始

### 环境要求

- **Python 3.9+**
- 一个 **GLM 接口**(二选一,见下文「配置」)

### 1. 拉代码

```bash
git clone <你的仓库地址>
cd AI-Lover-Project
```

### 2. 建虚拟环境 + 装依赖

**Windows(PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. 配置 API

把 `.env.example` 复制一份命名为 `.env`,填入你的真实配置:

```bash
cp .env.example .env      # Windows: copy .env.example .env
```

编辑 `.env`:

```ini
# OpenAI 兼容接口地址(末尾通常是 /v1)
# 智谱官方:https://open.bigmodel.cn/api/paas/v4
# 自建中转站(OneAPI/NewAPI):类似 http://你的地址:3000/v1
API_BASE_URL=https://open.bigmodel.cn/api/paas/v4

# 你的 API Key
API_KEY=sk-你的真实key

# 模型名(填你接口支持的,如 GLM-5.2 / glm-4-plus 等)
MODEL_NAME=GLM-5.2
```

> ⚠️ `.env` 已被 `.gitignore` 排除,**永远不会被提交**。千万别把真 Key 写进 `.env.example`。

### 4. 跑起来

```bash
streamlit run app.py
```

浏览器自动打开 http://localhost:8501 ,就能开聊了。

---

## ⚙️ 关于 API 接口(二选一)

这个项目走 **OpenAI 兼容协议**,所以任何符合该协议的 GLM 接口都能用:

### 方式 A:智谱官方(最省事)
1. 去 [智谱开放平台](https://open.bigmodel.cn/) 注册,在 API Keys 页面创建一个 Key
2. `.env` 填:
   - `API_BASE_URL=https://open.bigmodel.cn/api/paas/v4`
   - `API_KEY=你拿到的 key`
   - `MODEL_NAME=` 智谱当前支持的模型名(去官方文档查)

### 方式 B:自建中转站(OneAPI / NewAPI 等)
适合你已经有自建聚合网关、或想统一管理多个模型 key 的情况:
- `API_BASE_URL=` 你的中转站地址,末尾带 `/v1`(如 `http://你的地址:3000/v1`)
- `API_KEY=` 中转站里分配的令牌
- `MODEL_NAME=` 中转站里配置的模型名

> 💡 换模型/换接口**只改 `.env`,代码一行不动**。这就是用 OpenAI 兼容 SDK 的好处。

---

## 📖 使用说明

启动后界面分两块:

**左侧边栏:**
- 🪄 **当前伴侣** — 改名字和性格,只影响当前会话(每个会话独立人设,切换时人设跟着变)
- 💾 **会话管理** — 新建会话、点历史会话切换、🗑️ 删除
- ⚙️ **其他** — 显示当前用的模型

**主区域:**
- 顶部显示当前伴侣名 + 会话标题
- 聊天气泡(user 右侧 / assistant 左侧)
- 底部输入框,回车发送,回复流式打出

**数据在哪?** 所有对话存在项目根目录的 `sessions/` 文件夹,每个会话一个 JSON 文件,文件名是创建时间。想备份?复制整个 `sessions/` 文件夹即可。想手动改某段对话?直接编辑对应 JSON。

---

## 📁 项目结构

```
AI-Lover-Project/
├── app.py              ← 界面层:UI + 交互编排
├── core/               ← 核心逻辑:config / persona / chat / title
├── memory/             ← 记忆层:session_state ↔ 文件 协调
├── storage/            ← 存储层:JSON 文件读写(不依赖 Streamlit)
├── sessions/           ← 会话数据(自动生成,不提交)
├── .env.example        ← 配置模板
├── requirements.txt    ← 依赖
└── 说明.md             ← 详细架构文档(给想深入看代码的人)
```

架构分层、单向依赖:

```
app.py(界面)→ memory/session(状态协调)→ { core(大脑), storage(文件) }
```

想了解每个模块的输入/输出/职责、关键流程、坑点,看 [说明.md](说明.md)。

---

## ❓ 常见问题

**Q:启动报错 `ModuleNotFoundError`?**
A:依赖没装全。确认已激活虚拟环境(`.venv` 前缀出现在命令行),再 `pip install -r requirements.txt`。改了代码后记得**彻底重启 Streamlit**(Ctrl+C 再跑),`.pyc` 缓存可能导致旧代码残留。

**Q:聊天能通,但会话标题一直是"新对话"?**
A:起标题用的是非流式调用,部分中转站只支持流式。若你的中转站不支持非流式,标题功能会静默降级为"新对话",不影响聊天。后续会修复为流式起标题。

**Q:终端里 `print('✅')` 报编码错?**
A:Windows 终端默认 GBK 编码,emoji 输出可能报错。网页里显示 emoji 不受影响,可忽略。

**Q:关浏览器会丢对话吗?**
A:不会。每轮对话结束都会保底存盘到 `sessions/`。浏览器关闭时服务端收不到可靠信号,所以靠「每轮存盘」兜底,正常切换/新建绝不丢。

**Q:想换模型?**
A:只改 `.env` 里的 `MODEL_NAME`(和 `API_BASE_URL`/`API_KEY`),不用动代码。

---

## 🗺 路线图

| 阶段 | 目标 | 状态 |
|---|---|---|
| **P1** | 能聊天 + 有性格 + 流式输出 | ✅ 已完成 |
| **P2** | 会话管理 + 持久化 + 可定制人设 | ✅ 已完成 |
| **P3** | 长期记忆:跨会话记住个人信息并主动提起 | 📋 计划 |
| **P4** | 增强:语音 / 情感 / 主动关怀 | 📋 计划 |

P3 长期记忆规划:接入向量库(chromadb),每轮对话后让 LLM 判断"有没有值得长期记住的信息"存入向量库,每次请求前用当前输入做语义检索,把相关记忆注入 system prompt。

---

## 🤝 贡献

欢迎提 Issue 和 PR。这个项目结构简单、注释齐全,适合新手上手:
- 找个 [路线图](#-路线图) 里的待办做着玩
- 或修复 [常见问题](#-常见问题) 里提到的小毛病

提 PR 前请确认:**不要把你的 `.env` 或 `sessions/` 提交进来**(`.gitignore` 已排除,正常不会)。

---

## 📄 许可证

[MIT License](LICENSE) — 随便用、随便改,出了问题不负责。
